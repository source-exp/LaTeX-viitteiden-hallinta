from collections.abc import Mapping


def _value(reference, field):
    if isinstance(reference, Mapping):
        return reference[field]
    return getattr(reference, field)


def _has_value(reference, field) -> bool:
    if isinstance(reference, Mapping):
        return field in reference
    return hasattr(reference, field)


def _gen_book(book) -> str:
    return f"""@book{{{_value(book, "cite_key")},
    author    = "{_value(book, "author")}",
    title     = "{_value(book, "title")}",
    publisher = "{_value(book, "publisher")}",
    year      = {_value(book, "year")}
}}
"""


def _gen_article(article) -> str:
    optional_fields = ""
    for field in ("volume", "number", "pages"):
        if _has_value(article, field):
            value = _value(article, field)
            optional_fields += f',\n    {field:<9} = "{value}"'

    return f"""@article{{{_value(article, "cite_key")},
    author    = "{_value(article, "author")}",
    title     = "{_value(article, "title")}",
    journal   = "{_value(article, "journal")}",
    year      = {_value(article, "year")}{optional_fields}
}}
"""


def _gen_conference_article(article) -> str:
    return f"""@inproceedings{{{_value(article, "cite_key")},
    author    = "{_value(article, "author")}",
    title     = "{_value(article, "title")}",
    booktitle = "{_value(article, "booktitle")}",
    year      = {_value(article, "year")}
}}
"""


def _dispatch(reference) -> str:
    # This is stupid and brittle but we can't really do any better without rewriting all of the db code.

    if _has_value(reference, "publisher"):
        return _gen_book(reference)
    elif _has_value(reference, "journal"):
        return _gen_article(reference)
    elif _has_value(reference, "booktitle"):
        return _gen_conference_article(reference)
    else:
        assert False # Should be unreachable


def generate(references) -> str:
    """Create BibTeX entries for books, articles, and conference articles."""
    return "\n".join(map(_dispatch, references))
