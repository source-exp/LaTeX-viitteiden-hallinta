"""Look up book and article metadata by ISBN or DOI."""

import json
import re
from urllib.error import HTTPError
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


def lookup_identifier(identifier_type, identifier):
    """Return form fields found for a DOI or ISBN."""
    if identifier_type not in {"doi", "isbn"}:
        raise InvalidIdentifierError("Valitse tunnisteen tyypiksi DOI tai ISBN.")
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
