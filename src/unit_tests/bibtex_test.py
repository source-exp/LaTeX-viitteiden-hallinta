import unittest
from types import SimpleNamespace

from bibtex import generate


class TestVarasto(unittest.TestCase):
    def test_bibtex(self):
        book = {
            "cite_key": "key1",
            "author": "author1",
            "title": "title1",
            "publisher": "publisher1",
            "year": 1
        }
        output = "".join(generate([book]).split()) # Remove all whitespace characters
        self.assertEqual(output, '@book{key1,author="author1",title="title1",publisher="publisher1",year=1}')

    def test_bibtex_with_articles_and_conference_articles(self):
        article = {
            "cite_key": "article-key",
            "author": "article author",
            "title": "article title",
            "journal": "journal name",
            "year": 2024,
            "volume": "5",
            "number": "2",
            "pages": "10-20",
        }
        conference_article = {
            "cite_key": "conference-key",
            "author": "conference author",
            "title": "conference title",
            "booktitle": "proceedings",
            "year": 2023,
        }

        output = generate([article, conference_article])

        self.assertIn("@article{article-key,", output)
        self.assertIn('author    = "article author"', output)
        self.assertIn('journal   = "journal name"', output)
        self.assertIn('volume    = "5"', output)
        self.assertIn('number    = "2"', output)
        self.assertIn('pages     = "10-20"', output)
        self.assertIn("@inproceedings{conference-key,", output)
        self.assertIn('booktitle = "proceedings"', output)

    def test_bibtex_with_object_references_without_optional_fields(self):
        book = SimpleNamespace(
            cite_key="object-book",
            author="book author",
            title="book title",
            publisher="publisher",
            year=2024,
        )
        article = SimpleNamespace(
            cite_key="object-article",
            author="article author",
            title="article title",
            journal="journal",
            year=2023,
        )
        conference_article = SimpleNamespace(
            cite_key="object-conference",
            author="conference author",
            title="conference title",
            booktitle="proceedings",
            year=2022,
        )

        output = generate([book, article, conference_article])

        self.assertIn("@book{object-book,", output)
        self.assertIn("@article{object-article,", output)
        self.assertIn("@inproceedings{object-conference,", output)
        self.assertNotIn("volume", output)
        self.assertNotIn("number", output)
        self.assertNotIn("pages", output)

    def test_bibtex_for_no_references_is_empty(self):
        self.assertEqual(generate([]), "")
