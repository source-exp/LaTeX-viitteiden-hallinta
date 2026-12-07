from datetime import date

MAX_FIELD_LENGTHS = {
    "cite_key": 100,
    "author": 200,
    "title": 300,
    "year": 4,
    "publisher": 500,
    "journal": 500,
    "volume": 100,
    "number": 100,
    "pages": 100,
    "booktitle": 300,
}

FIELD_LABELS = {
    "cite_key": "Viiteavain",
    "author": "Tekijä",
    "title": "Nimi",
    "year": "Julkaisuvuosi",
    "publisher": "Kustantaja",
    "journal": "Julkaisu",
    "volume": "Volyymi",
    "number": "Numero",
    "pages": "Sivut",
    "booktitle": "Kirja tai konferenssinimi",
}


def validate_field_lengths(reference, field_lengths=None):
    """Return an error if any reference field exceeds its character limit."""
    field_lengths = {**MAX_FIELD_LENGTHS, **(field_lengths or {})}
    for field, value in reference.items():
        limit = field_lengths[field]
        if len(value) > limit:
            return f"{FIELD_LABELS[field]} saa olla enintään {limit} merkkiä."
    return None


def validate_publication_year(value):
    """Return a parsed publication year or a user-facing validation error."""
    try:
        year = int(value)
    except ValueError:
        return None, "Julkaisuvuoden pitää olla kokonaisluku."

    if year <= 0:
        return None, "Julkaisuvuoden pitää olla positiivinen kokonaisluku."

    if year > date.today().year:
        return None, (
            f"Julkaisuvuosi ei voi olla vuotta {date.today().year} myöhempi."
        )

    return year, None


def _validate_reference(form, fields, required_fields):
    reference = {field: form.get(field, "").strip() for field in fields}

    error = validate_field_lengths(reference)
    if error:
        return None, error

    missing = [
        label for field, label in required_fields.items()
        if not reference[field]
    ]
    if missing:
        return None, f"Täytä pakolliset kentät: {', '.join(missing)}."

    reference["year"], error = validate_publication_year(reference["year"])
    if error:
        return None, error

    return reference, None


def validate_book_data(form):
    """Return a cleaned book and an error message, if the data is invalid."""
    return _validate_reference(
        form,
        ("cite_key", "author", "title", "year", "publisher"),
        {
            "cite_key": "Viiteavain",
            "author": "Tekijä",
            "title": "Nimi",
            "year": "Julkaisuvuosi",
            "publisher": "Kustantaja",
        },
    )


def validate_article_data(form):
    """Return cleaned article data and an error message, if invalid."""
    return _validate_reference(
        form,
        (
            "cite_key",
            "author",
            "title",
            "year",
            "journal",
            "volume",
            "number",
            "pages",
        ),
        {
            "cite_key": "Viiteavain",
            "author": "Tekijä",
            "title": "Nimi",
            "year": "Julkaisuvuosi",
            "journal": "Julkaisu",
        },
    )


def validate_conference_article_data(form):
    """Return cleaned conference article data and an error message."""
    return _validate_reference(
        form,
        ("cite_key", "author", "title", "year", "booktitle"),
        {
            "cite_key": "Viiteavain",
            "author": "Tekijä",
            "title": "Nimi",
            "year": "Julkaisuvuosi",
            "booktitle": "Kirja tai konferenssinimi",
        },
    )


def validate_filter_data(cite_key, author, title, year):
    """Return an error when a source filter is invalid."""
    filters = {"cite_key": cite_key, "author": author, "title": title}
    if year:
        filters["year"] = year

    error = validate_field_lengths(filters)
    if error:
        return error

    if not year:
        return None

    _, error = validate_publication_year(year)
    return error
