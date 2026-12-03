"""Look up book and article metadata by ISBN or DOI."""

import json
import re
from urllib.error import HTTPError, URLError
from urllib.parse import quote, unquote, urlsplit
from urllib.request import Request, urlopen


REQUEST_TIMEOUT = 5
USER_AGENT = "LaTeX-viitteiden-hallinta/1.0"
DOI_PATTERN = re.compile(r"^10\.\d{4,9}/\S+$", re.IGNORECASE)


class MetadataLookupError(Exception):
    """Base error for metadata lookup failures."""


class InvalidIdentifierError(MetadataLookupError):
    """Raised when an identifier is not a valid DOI or ISBN."""


class MetadataNotFoundError(MetadataLookupError):
    """Raised when a valid identifier has no matching metadata."""


class MetadataServiceError(MetadataLookupError):
    """Raised when a metadata service cannot complete a lookup."""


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
            return json.load(response)
    except HTTPError as error:
        if error.code == 404:
            raise MetadataNotFoundError(
                "Tunnisteella ei löytynyt viitteen tietoja."
            ) from error
        raise MetadataServiceError(
            "Viitetietojen haku epäonnistui."
        ) from error
    except (URLError, TimeoutError, json.JSONDecodeError) as error:
        raise MetadataServiceError(
            "Viitetietojen haku epäonnistui."
        ) from error


def _first(values):
    if isinstance(values, list) and values:
        return values[0]
    return None


def _doi_metadata(message):
    metadata = {}
    title = _first(message.get("title"))
    if title:
        metadata["title"] = title

    authors = message.get("author", [])
    names = [
        " ".join(part for part in (author.get("given"), author.get("family"))
                 if part)
        for author in authors
    ]
    names = [name for name in names if name]
    if names:
        metadata["author"] = " and ".join(names)

    for date_field in ("published-print", "published-online", "issued"):
        date_parts = message.get(date_field, {}).get("date-parts", [])
        if date_parts and date_parts[0]:
            metadata["year"] = str(date_parts[0][0])
            break

    journal = _first(message.get("container-title"))
    if journal:
        metadata["journal"] = journal
    for source, target in (
        ("volume", "volume"),
        ("issue", "number"),
        ("page", "pages"),
        ("publisher", "publisher"),
    ):
        if message.get(source):
            metadata[target] = str(message[source])
    return metadata


def _isbn_metadata(results):
    documents = results.get("docs", [])
    if not documents:
        raise MetadataNotFoundError(
            "Tunnisteella ei löytynyt viitteen tietoja."
        )
    document = documents[0]
    metadata = {}
    if document.get("title"):
        metadata["title"] = document["title"]
    authors = document.get("author_name", [])
    if authors:
        metadata["author"] = " and ".join(authors)
    if document.get("first_publish_year"):
        metadata["year"] = str(document["first_publish_year"])
    publisher = _first(document.get("publisher"))
    if publisher:
        metadata["publisher"] = publisher
    return metadata


def lookup_identifier(identifier_type, identifier):
    """Return form fields found for a DOI or ISBN."""
    identifier = identifier.strip()
    if identifier_type == "doi":
        doi = _normalize_doi(identifier)
        payload = _get_json(
            f"https://api.crossref.org/works/{quote(doi, safe='')}"
        )
        message = payload.get("message")
        if not isinstance(message, dict):
            raise MetadataServiceError("Viitetietojen haku epäonnistui.")
        return _doi_metadata(message)
    if identifier_type == "isbn":
        isbn = _normalize_isbn(identifier)
        payload = _get_json(
            "https://openlibrary.org/search.json?isbn="
            f"{quote(isbn, safe='')}"
        )
        return _isbn_metadata(payload)
    raise InvalidIdentifierError("Tunnisteen tyyppi ei ole tuettu.")
