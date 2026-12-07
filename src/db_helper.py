from config import db, app
from sqlalchemy import text
import os

TAG_ASSOCIATIONS = {
    "book": ("books", "book_tags", "book_id"),
    "article": ("articles", "article_tags", "article_id"),
    "conference_article": (
        "conference_articles",
        "conference_article_tags",
        "conference_article_id",
    ),
}
TAG_ASSOCIATIONS_BY_TABLE = {
    table: (association_table, reference_column)
    for table, association_table, reference_column in TAG_ASSOCIATIONS.values()
}
MAX_TAGS_PER_REFERENCE = 10


class TagLimitExceededError(Exception):
    """Raised when a reference already has the maximum number of tags."""

SORTABLE_COLUMNS = {
    "books": {
        "id": "id",
        "cite_key": "cite_key",
        "author": "author",
        "title": "title",
        "year": "year",
        "publisher": "publisher",
    },
    "articles": {
        "id": "id",
        "cite_key": "cite_key",
        "author": "author",
        "title": "title",
        "year": "year",
        "journal": "journal",
        "volume": "volume",
        "number": "number",
        "pages": "pages",
    },
    "conference_articles": {
        "id": "id",
        "cite_key": "cite_key",
        "author": "author",
        "title": "title",
        "year": "year",
        "booktitle": "booktitle",
    },
}


def _order_by(table, sort_by, sort_order):
    """Return a safe ORDER BY clause for a reference table."""
    columns = SORTABLE_COLUMNS.get(table)
    if columns is None or sort_by not in columns:
        raise ValueError(f"Unsupported sort field {sort_by!r} for {table!r}.")

    if not isinstance(sort_order, str) or sort_order.lower() not in {
        "asc", "desc"
    }:
        raise ValueError("Sort order must be 'asc' or 'desc'.")

    clause = f"{columns[sort_by]} {sort_order.upper()}"
    if sort_by != "id":
        clause += ", id DESC"
    return clause


def reset_db():
    print("Clearing contents from reference tables")
    sql = text("DELETE FROM conference_articles")
    db.session.execute(sql)
    sql = text("DELETE FROM articles")
    db.session.execute(sql)
    sql = text("DELETE FROM books")
    db.session.execute(sql)
    sql = text("DELETE FROM tags")
    db.session.execute(sql)
    db.session.commit()


def tables():
    """Returns all table names from the database"""
    sql = text(
      "SELECT name FROM sqlite_master "
      "WHERE type = 'table' AND name NOT LIKE 'sqlite_%'"
    )

    result = db.session.execute(sql)
    return [row[0] for row in result.fetchall()]


def setup_db():
    """Create missing database tables without removing existing data."""
    print("Creating missing database tables")

    schema_path = os.path.join(os.path.dirname(__file__), "schema.sql")
    with open(schema_path, "r", encoding="utf-8") as f:
        schema_sql = f.read().strip()

    for statement in schema_sql.split(";"):
        statement = statement.strip()
        if statement:
            db.session.execute(text(statement))
    db.session.commit()


def add_tag_to_reference(reference_type, reference_id, name):
    """Attach a tag to a reference; return its id and whether it was added."""
    association = TAG_ASSOCIATIONS.get(reference_type)
    if association is None:
        raise ValueError(f"Unsupported reference type {reference_type!r}.")

    reference_table, association_table, reference_column = association
    reference_exists = db.session.execute(
        text(f"SELECT 1 FROM {reference_table} WHERE id = :reference_id"),
        {"reference_id": reference_id},
    ).first()
    if reference_exists is None:
        return None

    existing_tag_id = db.session.execute(
        text(
            f"SELECT tags.id FROM {association_table} "
            f"JOIN tags ON tags.id = {association_table}.tag_id "
            f"WHERE {association_table}.{reference_column} = :reference_id "
            "AND tags.name = :name"
        ),
        {"reference_id": reference_id, "name": name},
    ).scalar_one_or_none()
    if existing_tag_id is not None:
        return existing_tag_id, False

    tag_count = db.session.execute(
        text(
            f"SELECT COUNT(*) FROM {association_table} "
            f"WHERE {reference_column} = :reference_id"
        ),
        {"reference_id": reference_id},
    ).scalar_one()
    if tag_count >= MAX_TAGS_PER_REFERENCE:
        raise TagLimitExceededError

    db.session.execute(
        text("INSERT OR IGNORE INTO tags (name) VALUES (:name)"),
        {"name": name},
    )
    tag_id = db.session.execute(
        text("SELECT id FROM tags WHERE name = :name"),
        {"name": name},
    ).scalar_one()
    result = db.session.execute(
        text(
            f"INSERT OR IGNORE INTO {association_table} "
            f"({reference_column}, tag_id) "
            f"VALUES (:reference_id, :tag_id)"
        ),
        {"reference_id": reference_id, "tag_id": tag_id},
    )
    db.session.commit()
    return tag_id, result.rowcount == 1


def remove_tag_from_reference(reference_type, reference_id, tag_id):
    """Detach a tag from a reference and remove it if no references use it."""
    association = TAG_ASSOCIATIONS.get(reference_type)
    if association is None:
        raise ValueError(f"Unsupported reference type {reference_type!r}.")

    reference_table, association_table, reference_column = association
    reference_exists = db.session.execute(
        text(f"SELECT 1 FROM {reference_table} WHERE id = :reference_id"),
        {"reference_id": reference_id},
    ).first()
    if reference_exists is None:
        return None

    result = db.session.execute(
        text(
            f"DELETE FROM {association_table} "
            f"WHERE {reference_column} = :reference_id AND tag_id = :tag_id"
        ),
        {"reference_id": reference_id, "tag_id": tag_id},
    )
    if result.rowcount:
        db.session.execute(
            text(
                "DELETE FROM tags WHERE id = :tag_id AND NOT EXISTS ("
                "SELECT 1 FROM book_tags WHERE tag_id = :tag_id "
                "UNION ALL "
                "SELECT 1 FROM article_tags WHERE tag_id = :tag_id "
                "UNION ALL "
                "SELECT 1 FROM conference_article_tags "
                "WHERE tag_id = :tag_id)"
            ),
            {"tag_id": tag_id},
        )
    db.session.commit()
    return result.rowcount == 1


def get_tags_for_references(reference_type):
    """Return each reference's tags keyed by its id."""
    association = TAG_ASSOCIATIONS.get(reference_type)
    if association is None:
        raise ValueError(f"Unsupported reference type {reference_type!r}.")

    _, association_table, reference_column = association
    result = db.session.execute(
        text(
            f"SELECT {association_table}.{reference_column} AS reference_id, "
            f"tags.id AS tag_id, tags.name "
            f"FROM {association_table} "
            f"JOIN tags ON tags.id = {association_table}.tag_id "
            "ORDER BY tags.name COLLATE NOCASE, tags.id"
        )
    ).mappings()

    tags_by_reference = {}
    for row in result:
        tags_by_reference.setdefault(row["reference_id"], []).append({
            "id": row["tag_id"],
            "name": row["name"],
        })
    return tags_by_reference


def add(cite_key, author, title, year, publisher):
    """Add a book reference to the database and return its id."""
    sql = text(
        """
        INSERT INTO books (cite_key, author, title, year, publisher)
        VALUES (:cite_key, :author, :title, :year, :publisher)
        """
    )
    result = db.session.execute(sql, {
        "cite_key": cite_key,
        "author": author,
        "title": title,
        "year": year,
        "publisher": publisher,
    })
    db.session.commit()
    return result.lastrowid


def update(book_id, cite_key, author, title, year, publisher):
    """Update a book reference by id."""
    sql = text(
        """
        UPDATE books
        SET cite_key = :cite_key,
            author = :author,
            title = :title,
            year = :year,
            publisher = :publisher
        WHERE id = :id
        """
    )
    result = db.session.execute(sql, {
        "id": book_id,
        "cite_key": cite_key,
        "author": author,
        "title": title,
        "year": year,
        "publisher": publisher,
    })
    db.session.commit()
    return result.rowcount


def get_all(sort_by="id", sort_order="desc"):
    """Return book references ordered by the selected column."""
    sql = text(
        "SELECT id, cite_key, author, title, year, publisher "
        f"FROM books ORDER BY {_order_by('books', sort_by, sort_order)}"
    )
    return db.session.execute(sql).mappings().all()


def get_by_id(book_id):
    """Return a book reference by id, or None if it does not exist."""
    sql = text(
        "SELECT id, cite_key, author, title, year, publisher "
        "FROM books WHERE id = :id"
    )
    return db.session.execute(
        sql, {"id": book_id}
    ).mappings().first()


def delete(book_id):
    """Delete a book reference by id."""
    sql = text("DELETE FROM books WHERE id = :id")
    db.session.execute(sql, {"id": book_id})
    db.session.commit()


def add_article(cite_key, author, title, journal, year,
                volume=None, number=None, pages=None):
    """Add an article reference to the database and return its id."""
    sql = text(
        """
        INSERT INTO articles
            (cite_key, author, title, journal, year, volume, number, pages)
        VALUES
            (:cite_key, :author, :title, :journal, :year,
             :volume, :number, :pages)
        """
    )
    result = db.session.execute(sql, {
        "cite_key": cite_key,
        "author": author,
        "title": title,
        "journal": journal,
        "year": year,
        "volume": volume,
        "number": number,
        "pages": pages,
    })
    db.session.commit()
    return result.lastrowid


def update_article(article_id, cite_key, author, title, journal, year,
                   volume=None, number=None, pages=None):
    """Update an article reference by id."""
    sql = text(
        """
        UPDATE articles
        SET cite_key = :cite_key,
            author = :author,
            title = :title,
            journal = :journal,
            year = :year,
            volume = :volume,
            number = :number,
            pages = :pages
        WHERE id = :id
        """
    )
    result = db.session.execute(sql, {
        "id": article_id,
        "cite_key": cite_key,
        "author": author,
        "title": title,
        "journal": journal,
        "year": year,
        "volume": volume,
        "number": number,
        "pages": pages,
    })
    db.session.commit()
    return result.rowcount


def get_all_articles(sort_by="id", sort_order="desc"):
    """Return article references ordered by the selected column."""
    sql = text(
        "SELECT id, cite_key, author, title, journal, year, "
        "volume, number, pages FROM articles "
        f"ORDER BY {_order_by('articles', sort_by, sort_order)}"
    )
    return db.session.execute(sql).mappings().all()


def get_article_by_id(article_id):
    """Return an article reference by id, or None if it does not exist."""
    sql = text(
        "SELECT id, cite_key, author, title, journal, year, "
        "volume, number, pages FROM articles WHERE id = :id"
    )
    return db.session.execute(
        sql, {"id": article_id}
    ).mappings().first()


def delete_article(article_id):
    """Delete an article reference by id."""
    sql = text("DELETE FROM articles WHERE id = :id")
    db.session.execute(sql, {"id": article_id})
    db.session.commit()


def add_conference_article(cite_key, author, title, year, booktitle):
    """Add a conference article reference and return its id."""
    sql = text(
        """
        INSERT INTO conference_articles
            (cite_key, author, title, year, booktitle)
        VALUES
            (:cite_key, :author, :title, :year, :booktitle)
        """
    )
    result = db.session.execute(sql, {
        "cite_key": cite_key,
        "author": author,
        "title": title,
        "year": year,
        "booktitle": booktitle,
    })
    db.session.commit()
    return result.lastrowid


def update_conference_article(conference_article_id, cite_key,
                              author, title, year, booktitle):
    """Update a conference article reference by id."""
    sql = text(
        """
        UPDATE conference_articles
        SET cite_key = :cite_key,
            author = :author,
            title = :title,
            year = :year,
            booktitle = :booktitle
        WHERE id = :id
        """
    )
    result = db.session.execute(sql, {
        "id": conference_article_id,
        "cite_key": cite_key,
        "author": author,
        "title": title,
        "year": year,
        "booktitle": booktitle,
    })
    db.session.commit()
    return result.rowcount


def get_all_conference_articles(sort_by="id", sort_order="desc"):
    """Return conference article references ordered by the selected column."""
    sql = text(
        "SELECT id, cite_key, author, title, year, booktitle "
        "FROM conference_articles "
        f"ORDER BY {_order_by('conference_articles', sort_by, sort_order)}"
    )
    return db.session.execute(sql).mappings().all()


def get_conference_article_by_id(conference_article_id):
    """Return a conference article by id, or None if it does not exist."""
    sql = text(
        "SELECT id, cite_key, author, title, year, booktitle "
        "FROM conference_articles WHERE id = :id"
    )
    return db.session.execute(
        sql, {"id": conference_article_id}
    ).mappings().first()


def delete_conference_article(conference_article_id):
    """Delete a conference article reference by id."""
    sql = text(
        "DELETE FROM conference_articles WHERE id = :id"
    )
    db.session.execute(sql, {"id": conference_article_id})
    db.session.commit()

def _reference_conditions(
    table, author=None, title=None, year=None, query=None, tag=None,
    cite_key=None,
):
    """Build the shared WHERE conditions for reference searches and counts."""
    if table not in TAG_ASSOCIATIONS_BY_TABLE:
        raise ValueError(f"Unsupported reference table {table!r}.")

    conditions = []
    params = {}

    if query and query.strip():
        query_value = query.strip()
        query_conditions = [
            "LOWER(author) LIKE LOWER(:query)",
            "LOWER(title) LIKE LOWER(:query)",
        ]
        association_table, reference_column = TAG_ASSOCIATIONS_BY_TABLE[table]
        query_conditions.append(
            "EXISTS ("
            f"SELECT 1 FROM {association_table} "
            f"JOIN tags ON tags.id = {association_table}.tag_id "
            f"WHERE {association_table}.{reference_column} = {table}.id "
            "AND LOWER(tags.name) LIKE LOWER(:query)"
            ")"
        )
        params["query"] = f"%{query_value}%"
        try:
            query_year = int(query_value)
        except ValueError:
            pass
        else:
            query_conditions.append("year = :query_year")
            params["query_year"] = query_year
        conditions.append(f"({' OR '.join(query_conditions)})")

    if cite_key and cite_key.strip():
        conditions.append("LOWER(cite_key) LIKE LOWER(:cite_key)")
        params["cite_key"] = f"%{cite_key.strip()}%"

    if author and author.strip():
        conditions.append("LOWER(author) LIKE LOWER(:author)")
        params["author"] = f"%{author.strip()}%"

    if title and title.strip():
        conditions.append("LOWER(title) LIKE LOWER(:title)")
        params["title"] = f"%{title.strip()}%"

    if year:
        try:
            year = int(year)
            conditions.append("year = :year")
            params["year"] = year
        except (TypeError, ValueError):
            pass

    if tag and tag.strip():
        association_table, reference_column = TAG_ASSOCIATIONS_BY_TABLE[table]
        conditions.append(
            "EXISTS ("
            f"SELECT 1 FROM {association_table} "
            f"JOIN tags ON tags.id = {association_table}.tag_id "
            f"WHERE {association_table}.{reference_column} = {table}.id "
            "AND LOWER(tags.name) LIKE LOWER(:tag)"
            ")"
        )
        params["tag"] = f"%{tag.strip()}%"

    return conditions, params


def _search_references(
    table, columns, author=None, title=None, year=None,
    sort_by="id", sort_order="desc", query=None, tag=None,
    limit=None, offset=0, cite_key=None,
):
    """Search a reference table with text, field and tag filters."""
    if offset < 0 or (limit is not None and limit < 0):
        raise ValueError("Pagination values must not be negative.")

    conditions, params = _reference_conditions(
        table, author, title, year, query, tag, cite_key
    )
    sql = f"SELECT {columns} FROM {table}"

    if conditions:
        sql += " WHERE " + " AND ".join(conditions)
    sql += f" ORDER BY {_order_by(table, sort_by, sort_order)}"
    if limit is not None:
        sql += " LIMIT :limit"
        params["limit"] = limit
    if offset:
        if limit is None:
            sql += " LIMIT -1"
        sql += " OFFSET :offset"
        params["offset"] = offset

    return db.session.execute(text(sql), params).mappings().all()


def count_references(
    table, author=None, title=None, year=None, query=None, tag=None,
    cite_key=None,
):
    """Count references matching the supplied search filters."""
    conditions, params = _reference_conditions(
        table, author, title, year, query, tag, cite_key
    )
    sql = f"SELECT COUNT(*) FROM {table}"
    if conditions:
        sql += " WHERE " + " AND ".join(conditions)
    return db.session.execute(text(sql), params).scalar_one()


def search_books(
    author=None, title=None, year=None, sort_by="id", sort_order="desc",
    query=None, tag=None, limit=None, offset=0, cite_key=None,
):
    """Search books by text, field, year and tag filters."""
    return _search_references(
        "books",
        "id, cite_key, author, title, year, publisher",
        author,
        title,
        year,
        sort_by,
        sort_order,
        query,
        tag,
        limit,
        offset,
        cite_key,
    )


def search_articles(
    author=None, title=None, year=None, sort_by="id", sort_order="desc",
    query=None, tag=None, limit=None, offset=0, cite_key=None,
):
    """Search articles by text, field, year and tag filters."""
    return _search_references(
        "articles",
        "id, cite_key, author, title, journal, year, volume, number, pages",
        author,
        title,
        year,
        sort_by,
        sort_order,
        query,
        tag,
        limit,
        offset,
        cite_key,
    )


def search_conference_articles(
    author=None, title=None, year=None, sort_by="id", sort_order="desc",
    query=None, tag=None, limit=None, offset=0, cite_key=None,
):
    """Search conference articles by text, field, year and tag filters."""
    return _search_references(
        "conference_articles",
        "id, cite_key, author, title, year, booktitle",
        author,
        title,
        year,
        sort_by,
        sort_order,
        query,
        tag,
        limit,
        offset,
        cite_key,
    )

if __name__ == "__main__":
    with app.app_context():
        setup_db()
