import json
import os
import unittest
from email.message import Message
from io import BytesIO
from urllib.error import HTTPError
from unittest.mock import Mock, patch

os.environ.setdefault("DATABASE_URL", "sqlite://")
os.environ.setdefault("SECRET_KEY", "test-secret")

from app import app as flask_app
from metadata_lookup import (
    InvalidIdentifierError,
    MetadataNotFoundError,
    MetadataServiceError,
    lookup_identifier,
    lookup_url,
)


class HtmlResponse(BytesIO):
    def __init__(self, content):
        super().__init__(content)
        self.headers = Message()
        self.headers["Content-Type"] = "text/html; charset=utf-8"


class TestMetadataLookup(unittest.TestCase):
    def test_doi_lookup_returns_article_fields(self):
        response_body = {
            "message": {
                "title": ["Article title"],
                "author": [{"given": "Ada", "family": "Lovelace"}],
                "published-print": {"date-parts": [[2024, 2]]},
                "container-title": ["Research Journal"],
                "volume": "12",
                "issue": "3",
                "page": "1-5",
                "publisher": "Example Publisher",
            }
        }
        with patch(
            "metadata_lookup.urlopen",
            return_value=BytesIO(json.dumps(response_body).encode()),
        ) as open_url:
            result = lookup_identifier("doi", "https://doi.org/10.1234/example")

        self.assertEqual(
            result,
            {
                "title": "Article title",
                "author": "Ada Lovelace",
                "year": "2024",
                "journal": "Research Journal",
                "volume": "12",
                "number": "3",
                "pages": "1-5",
                "publisher": "Example Publisher",
            },
        )
        self.assertEqual(
            open_url.call_args.args[0].full_url,
            "https://api.crossref.org/works/10.1234%2Fexample",
        )

    def test_isbn_lookup_returns_book_fields(self):
        response_body = {
            "docs": [
                {
                    "title": "Book title",
                    "author_name": ["Ada Lovelace", "Grace Hopper"],
                    "first_publish_year": 2020,
                    "publisher": ["Example Publisher"],
                }
            ]
        }
        with patch(
            "metadata_lookup.urlopen",
            return_value=BytesIO(json.dumps(response_body).encode()),
        ) as open_url:
            result = lookup_identifier("isbn", "978-0-306-40615-7")

        self.assertEqual(
            result,
            {
                "title": "Book title",
                "author": "Ada Lovelace and Grace Hopper",
                "year": "2020",
                "publisher": "Example Publisher",
            },
        )
        self.assertEqual(
            open_url.call_args.args[0].full_url,
            "https://openlibrary.org/search.json?isbn=9780306406157",
        )

    def test_invalid_identifiers_do_not_call_metadata_service(self):
        with patch("metadata_lookup.urlopen") as open_url:
            for identifier_type, identifier in (
                ("doi", "not-a-doi"),
                ("isbn", "9780306406158"),
                ("other", "identifier"),
            ):
                with self.subTest(identifier_type=identifier_type):
                    with self.assertRaises(InvalidIdentifierError):
                        lookup_identifier(identifier_type, identifier)

        open_url.assert_not_called()

    def test_isbn_without_results_raises_not_found(self):
        with patch(
            "metadata_lookup.urlopen",
            return_value=BytesIO(b'{"docs": []}'),
        ):
            with self.assertRaises(MetadataNotFoundError):
                lookup_identifier("isbn", "9780306406157")

    def test_service_timeout_raises_service_error(self):
        with patch(
            "metadata_lookup.urlopen",
            side_effect=TimeoutError,
        ):
            with self.assertRaises(MetadataServiceError):
                lookup_identifier("doi", "10.1234/example")

    def test_malformed_service_response_raises_service_error(self):
        with patch(
            "metadata_lookup.urlopen",
            return_value=BytesIO(b"[]"),
        ):
            with self.assertRaises(MetadataServiceError):
                lookup_identifier("doi", "10.1234/example")

    def test_publisher_url_returns_page_citation_metadata(self):
        html = b"""
            <meta name="citation_title" content="Article title">
            <meta name="citation_author" content="Ada Lovelace">
            <meta name="citation_author" content="Grace Hopper">
            <meta name="citation_publication_date" content="2024/03/01">
            <meta name="citation_journal_title" content="Research Journal">
        """
        opener = Mock()
        opener.open.return_value = HtmlResponse(html)
        with patch("metadata_lookup.build_opener", return_value=opener):
            result = lookup_identifier(
                "url", "https://scholar.google.com/scholar?cluster=456"
            )

        self.assertEqual(
            result,
            {
                "title": "Article title",
                "journal": "Research Journal",
                "author": "Ada Lovelace and Grace Hopper",
                "year": "2024",
            },
        )
        self.assertEqual(opener.open.call_args.kwargs["timeout"], 5)

    def test_google_scholar_url_returns_citation_metadata(self):
        with patch(
            "metadata_lookup._get_html",
            return_value=(
                '<meta name="citation_title" content="Scholar article">'
                '<meta name="citation_author" content="Ada Lovelace">'
            ),
        ):
            result = lookup_identifier(
                "url", "https://scholar.google.com/scholar?cluster=123"
            )

        self.assertEqual(
            result,
            {"title": "Scholar article", "author": "Ada Lovelace"},
        )

    def test_acm_url_uses_its_doi_for_crossref_metadata(self):
        with (
            patch(
                "metadata_lookup.lookup_identifier",
                return_value={"title": "Crossref title", "author": "Ada"},
            ) as crossref_lookup,
            patch("metadata_lookup._get_html") as get_page,
        ):
            result = lookup_url(
                "https://dl.acm.org/doi/10.1145/example"
            )

        crossref_lookup.assert_called_once_with("doi", "10.1145/example")
        get_page.assert_not_called()
        self.assertEqual(result, {"title": "Crossref title", "author": "Ada"})

    def test_google_scholar_page_uses_discovered_doi_for_crossref_metadata(self):
        with (
            patch(
                "metadata_lookup._get_html",
                return_value=(
                    '<meta name="citation_doi" content="10.1145/example">'
                    '<meta name="citation_title" content="Page title">'
                ),
            ),
            patch(
                "metadata_lookup.lookup_identifier",
                return_value={"title": "Crossref title", "author": "Ada"},
            ) as crossref_lookup,
        ):
            result = lookup_url(
                "https://scholar.google.com/scholar?cluster=123"
            )

        crossref_lookup.assert_called_once_with("doi", "10.1145/example")
        self.assertEqual(result, {"title": "Crossref title", "author": "Ada"})

    def test_google_scholar_link_resolves_doi_from_result_link(self):
        with (
            patch(
                "metadata_lookup._get_html",
                return_value=(
                    '<a href="/url?q=https%3A%2F%2Fdl.acm.org%2Fdoi%2F'
                    '10.1145%2Fexample&amp;sa=U">Article</a>'
                ),
            ),
            patch(
                "metadata_lookup.lookup_identifier",
                return_value={"title": "Crossref title"},
            ) as crossref_lookup,
        ):
            result = lookup_url(
                "https://scholar.google.com/scholar?cluster=123"
            )

        crossref_lookup.assert_called_once_with("doi", "10.1145/example")
        self.assertEqual(result, {"title": "Crossref title"})

    def test_url_lookup_rejects_untrusted_hosts_without_fetching(self):
        with patch("metadata_lookup.build_opener") as build_opener_mock:
            with self.assertRaises(InvalidIdentifierError):
                lookup_identifier("url", "http://127.0.0.1/admin")

        build_opener_mock.assert_not_called()

    def test_publisher_redirect_cannot_leave_supported_hosts(self):
        from metadata_lookup import _SupportedHostRedirectHandler
        from urllib.request import Request

        handler = _SupportedHostRedirectHandler()
        with self.assertRaises(InvalidIdentifierError):
            handler.redirect_request(
                Request("https://dl.acm.org/article"),
                None,
                302,
                "Found",
                {},
                "http://127.0.0.1/admin",
            )


class TestMetadataLookupRoute(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        flask_app.config["TESTING"] = True
        cls.client = flask_app.test_client()

    def test_lookup_route_returns_metadata(self):
        with patch(
            "app.lookup_identifier",
            return_value={"title": "Article title"},
        ):
            response = self.client.post(
                "/references/lookup",
                data={"identifier_type": "doi", "identifier": "10.1234/example"},
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json(), {"title": "Article title"})

    def test_lookup_route_accepts_publisher_urls(self):
        with patch(
            "app.lookup_identifier",
            return_value={"title": "Article title"},
        ) as lookup:
            response = self.client.post(
                "/references/lookup",
                data={
                    "identifier_type": "url",
                    "identifier": "https://dl.acm.org/doi/10.1145/example",
                },
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json(), {"title": "Article title"})
        lookup.assert_called_once_with(
            "url", "https://dl.acm.org/doi/10.1145/example"
        )

    def test_lookup_route_returns_specific_error_statuses(self):
        test_cases = (
            (InvalidIdentifierError("Virheellinen DOI-tunniste."), 400),
            (MetadataNotFoundError("Tietoja ei löytynyt."), 404),
            (MetadataServiceError("Haku epäonnistui."), 502),
        )
        for error, expected_status in test_cases:
            with self.subTest(expected_status=expected_status):
                with patch("app.lookup_identifier", side_effect=error):
                    response = self.client.post(
                        "/references/lookup",
                        data={
                            "identifier_type": "doi",
                            "identifier": "10.1234/example",
                        },
                    )

                self.assertEqual(response.status_code, expected_status)
                self.assertIn("error", response.get_json())
