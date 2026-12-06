import io
from datetime import date
import flask
from config import app
from db_helper import (
    add,
    add_article,
    add_conference_article,
    db,
    delete,
    get_all,
    get_all_articles,
    get_all_conference_articles,
    get_article_by_id,
    get_conference_article_by_id,
    get_by_id,
    delete_article,
    delete_conference_article,
    update,
    update_article,
    update_conference_article,
    search_books,
    search_articles,
    search_conference_articles,
    count_references,
    add_tag_to_reference,
    remove_tag_from_reference,
    get_tags_for_references,
    MAX_TAGS_PER_REFERENCE,
    TagLimitExceededError,
)
from sqlalchemy.exc import IntegrityError
import bibtex
from metadata_lookup import (
    InvalidIdentifierError,
    MetadataLookupError,
    MetadataNotFoundError,
    MetadataServiceError,
    lookup_identifier,
)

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

LISTING_STATE_FIELDS = (
    "q", "author", "title", "year", "tag", "types", "page"
)
REFERENCE_TYPES = ("book", "article", "conference_article")
REFERENCES_PER_PAGE = 10


@app.context_processor
def inject_current_year():
    """Make the current year available to forms."""
    return {
        "current_year": date.today().year,
        "max_tags_per_reference": MAX_TAGS_PER_REFERENCE,
    }


def validate_field_lengths(reference, field_lengths=None):
    """Return an error if any reference field exceeds its character limit."""
    field_lengths = {**MAX_FIELD_LENGTHS, **(field_lengths or {})}
    for field, value in reference.items():
        limit = field_lengths[field]
        if len(value) > limit:
            return (
                f"{FIELD_LABELS[field]} saa olla enintään "
                f"{limit} merkkiä."
            )
    return None


def validate_book_data(form):
    """Return a cleaned book and an error message, if the data is invalid."""
    fields = ("cite_key", "author", "title", "year", "publisher")
    book = {field: form.get(field, "").strip() for field in fields}

    error = validate_field_lengths(book)
    if error:
        return None, error

    required_fields = {
        "cite_key": "Viiteavain",
        "author": "Tekijä",
        "title": "Nimi",
        "year": "Julkaisuvuosi",
        "publisher": "Kustantaja",
    }
    missing = [
        label for field, label in required_fields.items() if not book[field]
    ]
    if missing:
        return None, f"Täytä pakolliset kentät: {', '.join(missing)}."

    try:
        book["year"] = int(book["year"])
    except ValueError:
        return None, "Julkaisuvuoden pitää olla kokonaisluku."

    if book["year"] <= 0:
        return None, "Julkaisuvuoden pitää olla positiivinen kokonaisluku."

    if book["year"] > date.today().year:
        return None, (
            f"Julkaisuvuosi ei voi olla vuotta {date.today().year} myöhempi."
        )

    return book, None


def validate_article_data(form):
    """Return cleaned article data and an error message, if invalid."""
    fields = (
        "cite_key",
        "author",
        "title",
        "year",
        "journal",
        "volume",
        "number",
        "pages",
    )
    article = {field: form.get(field, "").strip() for field in fields}

    error = validate_field_lengths(article)
    if error:
        return None, error

    required_fields = {
        "cite_key": "Viiteavain",
        "author": "Tekijä",
        "title": "Nimi",
        "year": "Julkaisuvuosi",
        "journal": "Julkaisu",
    }
    missing = [
        label for field, label in required_fields.items()
        if not article[field]
    ]
    if missing:
        return None, f"Täytä pakolliset kentät: {', '.join(missing)}."

    try:
        article["year"] = int(article["year"])
    except ValueError:
        return None, "Julkaisuvuoden pitää olla kokonaisluku."

    if article["year"] <= 0:
        return None, "Julkaisuvuoden pitää olla positiivinen kokonaisluku."

    if article["year"] > date.today().year:
        return None, (
            f"Julkaisuvuosi ei voi olla vuotta {date.today().year} myöhempi."
        )

    return article, None


def validate_conference_article_data(form):
    """Return cleaned conference article data and an error message."""
    fields = ("cite_key", "author", "title", "year", "booktitle")
    conference_article = {
        field: form.get(field, "").strip() for field in fields
    }

    error = validate_field_lengths(conference_article)
    if error:
        return None, error

    required_fields = {
        "cite_key": "Viiteavain",
        "author": "Tekijä",
        "title": "Nimi",
        "year": "Julkaisuvuosi",
        "booktitle": "Kirja tai konferenssinimi",
    }
    missing = [
        label for field, label in required_fields.items()
        if not conference_article[field]
    ]
    if missing:
        return None, f"Täytä pakolliset kentät: {', '.join(missing)}."

    try:
        conference_article["year"] = int(conference_article["year"])
    except ValueError:
        return None, "Julkaisuvuoden pitää olla kokonaisluku."

    if conference_article["year"] <= 0:
        return None, "Julkaisuvuoden pitää olla positiivinen kokonaisluku."

    if conference_article["year"] > date.today().year:
        return None, (
            f"Julkaisuvuosi ei voi olla vuotta {date.today().year} myöhempi."
        )

    return conference_article, None


def validate_filter_data(author, title, year):
    """Return an error when a source filter is invalid."""
    filters = {"author": author, "title": title}
    if year:
        filters["year"] = year

    error = validate_field_lengths(filters)
    if error:
        return error

    if not year:
        return None

    try:
        filter_year = int(year)
    except ValueError:
        return "Julkaisuvuoden pitää olla kokonaisluku."

    if filter_year <= 0:
        return "Julkaisuvuoden pitää olla positiivinen kokonaisluku."

    if filter_year > date.today().year:
        return (
            f"Julkaisuvuosi ei voi olla vuotta {date.today().year} myöhempi."
        )

    return None


def get_listing_state(source, prefix=""):
    """Read listing filters while preserving repeated reference types."""
    listing_state = {
        field: source.get(f"{prefix}{field}", "").strip()
        for field in LISTING_STATE_FIELDS
        if field != "types"
    }
    listing_state["types"] = list(dict.fromkeys(
        reference_type
        for reference_type in source.getlist(f"{prefix}types")
        if reference_type in REFERENCE_TYPES
    ))
    return listing_state


@app.route('/')
def index():
    query = flask.request.args.get("q", "").strip()
    author = flask.request.args.get("author", "").strip()
    title = flask.request.args.get("title", "").strip()
    year = flask.request.args.get("year", "").strip()
    tag = flask.request.args.get("tag", "").strip()
    selected_types = get_listing_state(flask.request.args)["types"]
    filter_error = validate_filter_data(author, title, year)
    sort_by = flask.request.args.get("sort_by", "id").strip()
    sort_order = flask.request.args.get("sort_order", "desc").strip().lower()

    sortable_columns = {"id", "cite_key", "author", "title", "year"}
    if sort_by not in sortable_columns:
        sort_by = "id"
    if sort_order not in {"asc", "desc"}:
        sort_order = "desc"

    try:
        page = max(1, int(flask.request.args.get("page", "1")))
    except ValueError:
        page = 1

    reference_queries = (
        ("book", "books", search_books),
        ("article", "articles", search_articles),
        (
            "conference_article",
            "conference_articles",
            search_conference_articles,
        ),
    )
    filters = {
        "query": query or None,
        "author": author or None,
        "title": title or None,
        "year": year or None,
        "tag": tag or None,
    }
    counts = {reference_type: 0 for reference_type in REFERENCE_TYPES}
    if not filter_error:
        for reference_type, table, _ in reference_queries:
            if not selected_types or reference_type in selected_types:
                counts[reference_type] = count_references(
                    table, **filters
                )

    total_references = sum(counts.values())
    total_pages = max(
        1,
        (total_references + REFERENCES_PER_PAGE - 1) // REFERENCES_PER_PAGE,
    )
    page = min(page, total_pages)
    page_start = (page - 1) * REFERENCES_PER_PAGE
    references = {reference_type: [] for reference_type in REFERENCE_TYPES}
    if not filter_error:
        for reference_type, _, search_function in reference_queries:
            if counts[reference_type]:
                references[reference_type] = search_function(
                    **filters,
                    sort_by=sort_by,
                    sort_order=sort_order,
                    limit=page_start + REFERENCES_PER_PAGE,
                )

    for reference_type, source_list in (
        ("book", references["book"]),
        ("article", references["article"]),
        ("conference_article", references["conference_article"]),
    ):
        tags_by_reference = get_tags_for_references(reference_type)
        references[reference_type] = [
            {
                **reference,
                "tags": tags_by_reference.get(reference["id"], []),
            }
            for reference in source_list
        ]
    ordered_references = [
        {
            **reference,
            "reference_type": reference_type,
            "type_label": {
                "book": "Kirja",
                "article": "Artikkeli",
                "conference_article": "Konferenssiartikkeli",
            }[reference_type],
        }
        for reference_type in REFERENCE_TYPES
        for reference in references[reference_type]
    ]
    ordered_references.sort(
        key=lambda reference: reference["reference_type"]
    )
    ordered_references.sort(
        key=lambda reference: reference["id"],
        reverse=True,
    )
    ordered_references.sort(
        key=lambda reference: reference[sort_by],
        reverse=sort_order == "desc",
    )
    ordered_references = ordered_references[page_start:page_start + REFERENCES_PER_PAGE]
    references = {
        reference_type: [
            reference for reference in ordered_references
            if reference["reference_type"] == reference_type
        ]
        for reference_type in REFERENCE_TYPES
    }
    suggestion_values = []
    seen_suggestions = set()
    for reference in ordered_references:
        for field in ("cite_key", "title", "author"):
            value = reference[field]
            if value and value not in seen_suggestions:
                seen_suggestions.add(value)
                suggestion_values.append(value)

    listing_state = get_listing_state(flask.request.args)
    listing_state.update(sort_by=sort_by, sort_order=sort_order, page=page)
    page_numbers = range(
        max(1, page - 2),
        min(total_pages, page + 2) + 1,
    )
    pagination = {
        "page": page,
        "total_pages": total_pages,
        "total_references": total_references,
        "first_url": flask.url_for(
            "index", **{**listing_state, "page": 1}
        ),
        "last_url": flask.url_for(
            "index", **{**listing_state, "page": total_pages}
        ),
        "previous_url": (
            flask.url_for(
                "index", **{**listing_state, "page": page - 1}
            )
            if page > 1 else None
        ),
        "next_url": (
            flask.url_for(
                "index", **{**listing_state, "page": page + 1}
            )
            if page < total_pages else None
        ),
        "pages": [
            {
                "number": page_number,
                "url": flask.url_for(
                    "index",
                    **{**listing_state, "page": page_number},
                ),
            }
            for page_number in page_numbers
        ],
    }

    return flask.render_template(
        "index.html",
        references=references,
        ordered_references=ordered_references,
        query=query,
        sort_by=sort_by,
        sort_order=sort_order,
        listing_state=listing_state,
        selected_types=selected_types,
        suggestions=suggestion_values,
        filter_error=filter_error,
        pagination=pagination,
    )

@app.route("/books/new")
def new_book():
    """Render the form for adding a new book."""
    return flask.render_template("add_book.html")


@app.route("/references/lookup", methods=["POST"])
def lookup_reference():
    """Look up reference metadata by DOI or ISBN."""
    identifier_type = flask.request.form.get("identifier_type", "")
    identifier = flask.request.form.get("identifier", "")
    try:
        metadata = lookup_identifier(identifier_type, identifier)
    except InvalidIdentifierError as error:
        return flask.jsonify(error=str(error)), 400
    except MetadataNotFoundError as error:
        return flask.jsonify(error=str(error)), 404
    except MetadataServiceError as error:
        return flask.jsonify(error=str(error)), 502
    except MetadataLookupError as error:
        return flask.jsonify(error=str(error)), 400
    return flask.jsonify(metadata)


@app.route("/books", methods=["POST"])
def create_book():
    """Store a submitted book and redirect to the front page."""
    reference_type = (
        flask.request.form.get("reference_type")
        or flask.request.form.get("type")
        or "book"
    )
    aliases = {
        "conference": "conference_article",
        "inproceedings": "conference_article",
        "konferenssiartikkeli": "conference_article",
        "artikkeli": "article",
        "kirja": "book",
    }
    reference_type = aliases.get(reference_type, reference_type)

    validators = {
        "book": validate_book_data,
        "article": validate_article_data,
        "conference_article": validate_conference_article_data,
    }
    validator = validators.get(reference_type)
    if validator is None:
        return flask.render_template(
            "add_book.html",
            error="Tuntematon viitteen tyyppi.",
            form=flask.request.form,
        ), 400

    reference, error = validator(flask.request.form)
    if error:
        return flask.render_template(
            "add_book.html", error=error, form=flask.request.form
        ), 400

    tag_names = list(dict.fromkeys(
        name.strip()
        for name in flask.request.form.get("tags", "").split(",")
        if name.strip()
    ))
    if len(tag_names) > MAX_TAGS_PER_REFERENCE:
        return flask.render_template(
            "add_book.html",
            error=(
                f"Lähteelle voi lisätä enintään "
                f"{MAX_TAGS_PER_REFERENCE} tägiä."
            ),
            form=flask.request.form,
        ), 400

    try:
        if reference_type == "article":
            reference_id = add_article(**reference)
        elif reference_type == "conference_article":
            reference_id = add_conference_article(**reference)
        else:
            reference_id = add(**reference)
        for tag_name in tag_names:
            add_tag_to_reference(reference_type, reference_id, tag_name)
    except IntegrityError:
        db.session.rollback()
        return flask.render_template(
            "add_book.html",
            error="Viiteavain on jo käytössä.",
            form=flask.request.form,
        ), 400

    flask.flash("Viite lisättiin onnistuneesti.")
    return flask.redirect("/")

@app.route("/books/<int:book_id>/delete", methods=["POST"])
def delete_book(book_id):
    """Delete a book and redirect to the front page."""
    reference_type = flask.request.args.get("type", "book")
    if reference_type == "article":
        delete_article(book_id)
    elif reference_type == "conference_article":
        delete_conference_article(book_id)
    else:
        delete(book_id)
    return redirect_to_listing()


@app.route(
    "/references/<reference_type>/<int:reference_id>/tags",
    methods=["POST"],
)
def add_reference_tag(reference_type, reference_id):
    """Add a tag to one reference."""
    tag_name = flask.request.form.get("name", "").strip()
    if not tag_name:
        flask.abort(400, description="Tägin nimi ei voi olla tyhjä.")

    try:
        result = add_tag_to_reference(reference_type, reference_id, tag_name)
    except TagLimitExceededError:
        flask.flash(
            f"Lähteellä voi olla enintään {MAX_TAGS_PER_REFERENCE} tägiä."
        )
        return redirect_to_listing()
    except ValueError:
        flask.abort(404)

    if result is None:
        flask.abort(404)
    _, added = result
    if added:
        flask.flash("Tägi lisättiin lähteelle.")
    else:
        flask.flash("Tägi oli jo lisätty lähteelle.")
    return redirect_to_listing()


@app.route(
    "/references/<reference_type>/<int:reference_id>/tags/"
    "<int:tag_id>/delete",
    methods=["POST"],
)
def delete_reference_tag(reference_type, reference_id, tag_id):
    """Remove a tag from one reference."""
    try:
        removed = remove_tag_from_reference(
            reference_type,
            reference_id,
            tag_id,
        )
    except ValueError:
        flask.abort(404)

    if removed is None:
        flask.abort(404)
    if removed:
        flask.flash("Tägi poistettiin lähteeltä.")
    else:
        flask.flash("Tägi ei ollut liitettynä lähteeseen.")
    return redirect_to_listing()


def redirect_to_listing():
    """Redirect to the current listing with its filters and sort preserved."""
    listing_state = get_listing_state(flask.request.args)
    listing_state.update(
        sort_by=flask.request.args.get("sort_by", "id").strip(),
        sort_order=flask.request.args.get("sort_order", "desc").strip(),
    )
    return flask.redirect(flask.url_for("index", **listing_state))


@app.route("/books/<int:book_id>/edit")
def edit_book(book_id):
    """Render the form for editing an existing book."""
    reference_type = flask.request.args.get("type", "book")
    aliases = {
        "conference": "conference_article",
        "inproceedings": "conference_article",
        "konferenssiartikkeli": "conference_article",
        "artikkeli": "article",
        "kirja": "book",
    }
    reference_type = aliases.get(reference_type, reference_type)

    if reference_type == "article":
        reference = get_article_by_id(book_id)
    elif reference_type == "conference_article":
        reference = get_conference_article_by_id(book_id)
    elif reference_type == "book":
        reference = get_by_id(book_id)
    else:
        flask.abort(404)

    if reference is None:
        flask.abort(404)
    listing_state = get_listing_state(flask.request.args)
    listing_state.update(
        sort_by=flask.request.args.get("sort_by", "id").strip(),
        sort_order=flask.request.args.get("sort_order", "desc").strip(),
    )
    return flask.render_template(
        "edit_book.html",
        book=reference,
        reference_type=reference_type,
        listing_state=listing_state,
    )


@app.route("/books/<int:book_id>/edit", methods=["POST"])
@app.route("/books/<int:book_id>/update", methods=["POST"])
def update_book(book_id):
    """Update an existing reference and redirect to the front page."""
    listing_state = get_listing_state(flask.request.form, prefix="listing_")
    listing_state.update(
        sort_by=flask.request.form.get("listing_sort_by", "id").strip(),
        sort_order=flask.request.form.get(
            "listing_sort_order", "desc"
        ).strip(),
    )
    reference_type = (
        flask.request.form.get("reference_type")
        or flask.request.args.get("type")
        or "book"
    )
    aliases = {
        "conference": "conference_article",
        "inproceedings": "conference_article",
        "konferenssiartikkeli": "conference_article",
        "artikkeli": "article",
        "kirja": "book",
    }
    reference_type = aliases.get(reference_type, reference_type)

    validators = {
        "book": validate_book_data,
        "article": validate_article_data,
        "conference_article": validate_conference_article_data,
    }
    validator = validators.get(reference_type)
    if validator is None:
        return flask.render_template(
            "edit_book.html",
            error="Tuntematon viitteen tyyppi.",
            book=flask.request.form,
            reference_type="book",
            listing_state=listing_state,
        ), 400

    reference = flask.request.form
    if reference_type == "article":
        if get_article_by_id(book_id) is None:
            flask.abort(404)
    elif reference_type == "conference_article":
        if get_conference_article_by_id(book_id) is None:
            flask.abort(404)
    elif get_by_id(book_id) is None:
        flask.abort(404)

    updated_reference, error = validator(reference)
    if error:
        return flask.render_template(
            "edit_book.html",
            error=error,
            book=reference,
            reference_type=reference_type,
            listing_state=listing_state,
        ), 400

    try:
        if reference_type == "article":
            update_article(book_id, **updated_reference)
        elif reference_type == "conference_article":
            update_conference_article(book_id, **updated_reference)
        else:
            update(book_id, **updated_reference)
    except IntegrityError:
        db.session.rollback()
        return flask.render_template(
            "edit_book.html",
            error="Viiteavain on jo käytössä.",
            book=reference,
            reference_type=reference_type,
            listing_state=listing_state,
        ), 400

    flask.flash("Viitteen tiedot päivitettiin onnistuneesti.")
    return flask.redirect(flask.url_for("index", **listing_state))


def _send_bibtex(content: str, name: str):
    return flask.send_file(
        io.BytesIO(content.encode()),
        download_name=f"{name}.bib",
        as_attachment=True,
        mimetype="application/x-bibtex"
    )


@app.route("/bibtex")
def generate_bibtex():
    references = get_all() + get_all_articles() + get_all_conference_articles()
    return _send_bibtex(bibtex.generate(references), "viitteet")


def _reference_by_id(type: str, id: int):
    match type:
        case "book": return get_by_id(id)
        case "article": return get_article_by_id(id)
        case "conference_article": return get_conference_article_by_id(id)


@app.route("/bibtex_for/<type>/<int:id>")
def generate_bibtex_for(type: str, id: int):
    reference = _reference_by_id(type, id)
    if reference is None:
        flask.abort(404)
    return _send_bibtex(bibtex.generate([reference]), reference.title)
