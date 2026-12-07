import os
import unittest
from datetime import date

os.environ.setdefault("DATABASE_URL", "sqlite://")
os.environ.setdefault("SECRET_KEY", "test-secret")

from validation import (
    validate_article_data,
    validate_book_data,
    validate_conference_article_data,
    validate_filter_data,
)


class TestReferenceValidation(unittest.TestCase):
    def test_validates_each_reference_type(self):
        book, book_error = validate_book_data({
            "cite_key": "book-key",
            "author": "Author",
            "title": "Book",
            "year": "2020",
            "publisher": "Publisher",
        })
        article, article_error = validate_article_data({
            "cite_key": "article-key",
            "author": "Author",
            "title": "Article",
            "year": "2021",
            "journal": "Journal",
        })
        conference, conference_error = validate_conference_article_data({
            "cite_key": "conference-key",
            "author": "Author",
            "title": "Conference paper",
            "year": "2022",
            "booktitle": "Proceedings",
        })

        self.assertIsNone(book_error)
        self.assertIsNone(article_error)
        self.assertIsNone(conference_error)
        self.assertEqual(book["year"], 2020)
        self.assertEqual(article["year"], 2021)
        self.assertEqual(conference["year"], 2022)

    def test_rejects_invalid_year_in_every_reference_type(self):
        forms = (
            (validate_book_data, {
                "cite_key": "book",
                "author": "Author",
                "title": "Book",
                "year": "0",
                "publisher": "Publisher",
            }),
            (validate_article_data, {
                "cite_key": "article",
                "author": "Author",
                "title": "Article",
                "year": "not-a-year",
                "journal": "Journal",
            }),
            (validate_conference_article_data, {
                "cite_key": "conference",
                "author": "Author",
                "title": "Paper",
                "year": str(date.today().year + 1),
                "booktitle": "Proceedings",
            }),
        )
        for validator, form in forms:
            with self.subTest(validator=validator.__name__):
                result, error = validator(form)
                self.assertIsNone(result)
                self.assertIsNotNone(error)

    def test_validates_filter_year_with_shared_year_rules(self):
        self.assertIsNone(validate_filter_data("", "", "", "2020"))
        self.assertEqual(
            validate_filter_data("", "", "", "0"),
            "Julkaisuvuoden pitää olla positiivinen kokonaisluku.",
        )
        self.assertIsNotNone(
            validate_filter_data("", "", "", str(date.today().year + 1))
        )

    def test_reports_overlong_fields_from_shared_validator(self):
        _, error = validate_book_data({
            "cite_key": "book-key",
            "author": "Author",
            "title": "x" * 301,
            "year": "2020",
            "publisher": "Publisher",
        })
        self.assertEqual(error, "Nimi saa olla enintään 300 merkkiä.")
