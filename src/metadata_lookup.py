"""Look up book and article metadata by ISBN or DOI."""

import json
import re
from html.parser import HTMLParser
from urllib.error import HTTPError
from urllib.parse import parse_qs, quote, unquote, urljoin, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener, urlopen


REQUEST_TIMEOUT = 5
MAX_PAGE_BYTES = 1_000_000
USER_AGENT = "LaTeX-viitteiden-hallinta/1.0"
DOI_PATTERN = re.compile(r"^10\.\d{4,9}/\S+$", re.IGNORECASE)
SUPPORTED_SOURCE_HOSTS = {"dl.acm.org", "scholar.google.com"}


class MetadataLookupError(Exception):
    """Base error for metadata lookup failures."""


class InvalidIdentifierError(MetadataLookupError):
    """Raised when an identifier is not a valid DOI or ISBN."""


class MetadataNotFoundError(MetadataLookupError):
    """Raised when a valid identifier has no matching metadata."""


class MetadataServiceError(MetadataLookupError):
    """Raised when a metadata service cannot complete a lookup."""


class _PageMetadataParser(HTMLParser):
    """Collect citation metadata and DOI links from a publisher page."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.metadata = {}
        self.links = []

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if tag == "meta":
            name = (
                attributes.get("name")
                or attributes.get("property")
                or attributes.get("itemprop")
                or ""
            ).lower()
            content = attributes.get("content", "").strip()
            if name and content:
                self.metadata.setdefault(name, []).append(content)
        elif tag == "a":
            href = attributes.get("href", "").strip()
            if href:
                self.links.append(href)


def _validate_source_url(url):
    """Allow HTTPS pages from supported scholarly metadata sources only."""
    if (
        not isinstance(url, str)
        or not url.strip()
        or len(url) > 2048
        or any(ord(character) < 32 for character in url)
    ):
        raise InvalidIdentifierError("Anna kelvollinen ACM- tai Google Scholar -linkki.")

    try:
        parsed = urlsplit(url.strip())
        port = parsed.port
    except ValueError as error:
        raise InvalidIdentifierError(
            "Anna kelvollinen ACM- tai Google Scholar -linkki."
        ) from error
    if (
        parsed.scheme.lower() != "https"
        or parsed.hostname not in SUPPORTED_SOURCE_HOSTS
        or parsed.username is not None
        or parsed.password is not None
        or port not in (None, 443)
    ):
        raise InvalidIdentifierError(
            "Linkin pitää olla HTTPS-osoite ACM:n tai Google Scholarin sivulle."
        )
    return url.strip()


class _SupportedHostRedirectHandler(HTTPRedirectHandler):
    """Prevent redirects from leaving the supported publisher domains."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        _validate_source_url(newurl)
        return super().redirect_request(
            req, fp, code, msg, headers, newurl
        )


def _get_html(url):
    request = Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "text/html,application/xhtml+xml",
        },
    )
    opener = build_opener(_SupportedHostRedirectHandler())
    try:
        with opener.open(request, timeout=REQUEST_TIMEOUT) as response:
            content_type = response.headers.get_content_type()
            if content_type not in {"text/html", "application/xhtml+xml"}:
                raise MetadataServiceError(
                    "Linkistä ei saatu luettavaa verkkosivua."
                )
            content = response.read(MAX_PAGE_BYTES + 1)
            if len(content) > MAX_PAGE_BYTES:
                raise MetadataServiceError("Verkkosivu on liian suuri käsiteltäväksi.")
            charset = response.headers.get_content_charset() or "utf-8"
            return content.decode(charset)
    except HTTPError as error:
        if error.code == 404:
            raise MetadataNotFoundError(
                "Linkistä ei löytynyt viitetietoja."
            ) from error
        raise MetadataServiceError("Verkkosivun haku epäonnistui.") from error
    except (OSError, UnicodeDecodeError, LookupError) as error:
        raise MetadataServiceError("Verkkosivun haku epäonnistui.") from error


def _normalize_doi(identifier):
    value = identifier.strip()
    parsed = urlsplit(value)
    if parsed.scheme:
        if parsed.scheme not in {"http", "https"} or parsed.netloc.lower() not in {
            "doi.org",
            "www.doi.org",
        }:
            raise InvalidIdentifierError("Virheellinen DOI-tunniste.")
        value = unquote(parsed.path.lstrip("/"))

    if value.lower().startswith("doi:"):
        value = value[4:].strip()
    if not DOI_PATTERN.fullmatch(value):
        raise InvalidIdentifierError("Virheellinen DOI-tunniste.")
    return value


def _normalize_isbn(identifier):
    value = re.sub(r"[\s-]", "", identifier).upper()
    if len(value) == 10:
        if not re.fullmatch(r"\d{9}[\dX]", value):
            raise InvalidIdentifierError("Virheellinen ISBN-tunniste.")
        checksum = sum(
            (10 - index) * (10 if digit == "X" else int(digit))
            for index, digit in enumerate(value)
        )
        if checksum % 11:
            raise InvalidIdentifierError("Virheellinen ISBN-tunniste.")
    elif len(value) == 13:
        if not value.isdigit() or not value.startswith(("978", "979")):
            raise InvalidIdentifierError("Virheellinen ISBN-tunniste.")
        checksum = sum(
            int(digit) * (1 if index % 2 == 0 else 3)
            for index, digit in enumerate(value)
        )
        if checksum % 10:
            raise InvalidIdentifierError("Virheellinen ISBN-tunniste.")
    else:
        raise InvalidIdentifierError("Virheellinen ISBN-tunniste.")
    return value


def _get_json(url):
    request = Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urlopen(request, timeout=REQUEST_TIMEOUT) as response:
            payload = json.load(response)
    except HTTPError as error:
        if error.code == 404:
            raise MetadataNotFoundError(
                "Tunnisteella ei löytynyt viitteen tietoja."
            ) from error
        raise MetadataServiceError(
            "Viitetietojen haku epäonnistui."
        ) from error
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
        raise MetadataServiceError(
            "Viitetietojen haku epäonnistui."
        ) from error
    if not isinstance(payload, dict):
        raise MetadataServiceError("Viitetietojen haku epäonnistui.")
    return payload


def _first(values):
    if isinstance(values, list) and values:
        return values[0]
    return None


def _doi_metadata(message):
    metadata = {}
    title = _first(message.get("title"))
    if isinstance(title, str) and title:
        metadata["title"] = title

    authors = message.get("author", [])
    if not isinstance(authors, list):
        authors = []
    names = [
        " ".join(
            part
            for part in (author.get("given"), author.get("family"))
            if isinstance(part, str) and part
        )
        for author in authors
        if isinstance(author, dict)
    ]
    names = [name for name in names if name]
    if names:
        metadata["author"] = " and ".join(names)

    for date_field in ("published-print", "published-online", "issued"):
        date_info = message.get(date_field, {})
        if not isinstance(date_info, dict):
            continue
        date_parts = date_info.get("date-parts", [])
        if (
            isinstance(date_parts, list)
            and date_parts
            and isinstance(date_parts[0], list)
            and date_parts[0]
        ):
            metadata["year"] = str(date_parts[0][0])
            break

    journal = _first(message.get("container-title"))
    if isinstance(journal, str) and journal:
        metadata["journal"] = journal
    for source, target in (
        ("volume", "volume"),
        ("issue", "number"),
        ("page", "pages"),
        ("publisher", "publisher"),
    ):
        if isinstance(message.get(source), (str, int, float)):
            if message[source]:
                metadata[target] = str(message[source])
    return metadata


def _isbn_metadata(results):
    documents = results.get("docs", [])
    if not isinstance(documents, list):
        raise MetadataServiceError("Viitetietojen haku epäonnistui.")
    if not documents:
        raise MetadataNotFoundError(
            "Tunnisteella ei löytynyt viitteen tietoja."
        )
    document = documents[0]
    if not isinstance(document, dict):
        raise MetadataServiceError("Viitetietojen haku epäonnistui.")
    metadata = {}
    if isinstance(document.get("title"), str) and document["title"]:
        metadata["title"] = document["title"]
    authors = document.get("author_name", [])
    if not isinstance(authors, list):
        authors = []
    authors = [author for author in authors if isinstance(author, str)]
    if authors:
        metadata["author"] = " and ".join(authors)
    if document.get("first_publish_year"):
        metadata["year"] = str(document["first_publish_year"])
    publisher = _first(document.get("publisher"))
    if isinstance(publisher, str) and publisher:
        metadata["publisher"] = publisher
    return metadata


def _doi_from_source(value):
    if not isinstance(value, str) or not value.strip():
        return None
    candidate = value.strip()
    try:
        parsed = urlsplit(candidate)
    except ValueError:
        return None
    if parsed.scheme:
        path = unquote(parsed.path.lstrip("/"))
        match = re.search(
            r"(?:^|/)doi/(?:abs/|pdf/)?(10\.\d{4,9}/[^?#]+)",
            path,
            re.IGNORECASE,
        )
        candidate = match.group(1) if match else path
    if candidate.lower().startswith("doi:"):
        candidate = candidate[4:].strip()
    candidate = unquote(candidate)
    return candidate if DOI_PATTERN.fullmatch(candidate) else None


def _metadata_from_page(parser):
    fields = {
        "citation_title": "title",
        "dc.title": "title",
        "citation_journal_title": "journal",
        "citation_conference_title": "booktitle",
        "citation_inbook_title": "booktitle",
        "citation_volume": "volume",
        "citation_issue": "number",
        "citation_firstpage": "pages",
        "citation_publisher": "publisher",
    }
    metadata = {}
    for source, target in fields.items():
        value = _first(parser.metadata.get(source))
        if value:
            metadata[target] = value

    authors = parser.metadata.get("citation_author", [])
    if authors:
        metadata["author"] = " and ".join(authors)

    for date_field in (
        "citation_publication_date",
        "citation_date",
        "dc.date",
    ):
        value = _first(parser.metadata.get(date_field))
        year = re.search(r"\b\d{4}\b", value or "")
        if year:
            metadata["year"] = year.group()
            break
    return metadata


def _doi_from_page(parser, source_url):
    candidates = []
    for field in ("citation_doi", "dc.identifier", "dc.identifier.doi"):
        candidates.extend(parser.metadata.get(field, []))
    candidates.append(source_url)
    links = [source_url, *parser.links]
    for link in links:
        normalized_link = urljoin(source_url, link)
        candidates.extend(
            value
            for values in parse_qs(urlsplit(normalized_link).query).values()
            for value in values
        )
    candidates.extend(parser.links)
    return next(
        (doi for doi in map(_doi_from_source, candidates) if doi),
        None,
    )


def lookup_url(url):
    """Look up metadata from a supported ACM or Google Scholar page."""
    source_url = _validate_source_url(url)
    doi = _doi_from_source(source_url)
    if doi:
        try:
            return lookup_identifier("doi", doi)
        except MetadataNotFoundError:
            pass

    parser = _PageMetadataParser()
    parser.feed(_get_html(source_url))
    metadata = _metadata_from_page(parser)

    page_doi = _doi_from_page(parser, source_url)
    if page_doi and page_doi != doi:
        try:
            doi_metadata = lookup_identifier("doi", page_doi)
        except MetadataNotFoundError:
            if not metadata:
                raise
        else:
            metadata = {**metadata, **doi_metadata}

    if not metadata:
        raise MetadataNotFoundError(
            "Sivulta ei löytynyt viitetietoja. Kokeile DOI-tunnistetta."
        )
    return metadata


def lookup_identifier(identifier_type, identifier):
    """Return form fields found for a DOI, ISBN, or supported source URL."""
    if identifier_type == "url":
        return lookup_url(identifier)
    if identifier_type not in {"doi", "isbn"}:
        raise InvalidIdentifierError(
            "Valitse tunnisteen tyypiksi DOI, ISBN tai verkkosivun linkki."
        )
    if not isinstance(identifier, str) or not identifier.strip():
        raise InvalidIdentifierError("Anna haettava DOI- tai ISBN-tunniste.")
    identifier = identifier.strip()
    if identifier_type == "doi":
        doi = _normalize_doi(identifier)
        payload = _get_json(
            f"https://api.crossref.org/works/{quote(doi, safe='')}"
        )
        message = payload.get("message")
        if not isinstance(message, dict):
            raise MetadataServiceError("Viitetietojen haku epäonnistui.")
        metadata = _doi_metadata(message)
    else:
        isbn = _normalize_isbn(identifier)
        payload = _get_json(
            "https://openlibrary.org/search.json?isbn="
            f"{quote(isbn, safe='')}"
        )
        metadata = _isbn_metadata(payload)
    if not metadata:
        raise MetadataNotFoundError(
            "Tunnisteella ei löytynyt viitteen tietoja."
        )
    return metadata
