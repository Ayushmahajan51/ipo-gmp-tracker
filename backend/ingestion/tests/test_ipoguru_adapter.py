import os
from datetime import date, datetime, timezone
from decimal import Decimal
from io import StringIO
from pathlib import Path
from unittest import mock

import httpx
from django.core.management import call_command
from django.test import SimpleTestCase, TestCase

from ingestion.adapters.ipoguru_adapter import IpoGuruAdapter, IpoGuruApiError
from ingestion.services import ScrapeService
from ipos.models import GmpSnapshot, Ipo

FIXTURE = (Path(__file__).resolve().parent.parent / "fixtures" / "ipoguru_ipos.json").read_text()
ENDPOINT = "https://www.ipoguru.in/api/v2/ipos"


def fake_response(status=200, body=FIXTURE, headers=None):
    return httpx.Response(status, text=body, headers=headers or {}, request=httpx.Request("GET", ENDPOINT))


class ParseTests(SimpleTestCase):
    def setUp(self):
        self.rows = {r.raw_name: r for r in IpoGuruAdapter().parse(FIXTURE)}

    def test_every_ipo_becomes_a_row(self):
        self.assertEqual(len(self.rows), 5)

    def test_full_row(self):
        row = self.rows["Fixture Granite"]
        self.assertEqual(row.gmp, Decimal("7.5"))
        self.assertEqual((row.price_band_low, row.price_band_high), (Decimal("140"), Decimal("148")))
        self.assertEqual((row.lot_size, row.issue_size_cr), (101, Decimal("708.02")))
        self.assertEqual((row.open_date, row.close_date, row.listing_date),
                         (date(2026, 12, 16), date(2026, 12, 18), date(2026, 12, 23)))
        self.assertEqual(row.board, "mainboard")
        self.assertEqual(row.source_updated_at, datetime(2026, 12, 17, 7, 6, 9, tzinfo=timezone.utc))

    def test_zero_gmp_is_a_reading_but_null_is_not(self):
        self.assertEqual(self.rows["Fixture Agro"].gmp, Decimal("0"))
        self.assertIsNone(self.rows["Fixture Logistics"].gmp)

    def test_sme_negative_gmp_commas_and_listing_price(self):
        self.assertEqual(self.rows["Fixture Agro"].board, "sme")
        self.assertEqual(self.rows["Fixture Air Services"].gmp, Decimal("-4.5"))
        self.assertEqual(self.rows["Fixture Logistics"].issue_size_cr, Decimal("1200.00"))
        self.assertEqual(self.rows["Fixture Air Services"].listing_price, Decimal("124"))

    def test_ipo_without_dates_yet(self):
        row = self.rows["Fixture PreRHP"]
        self.assertIsNone(row.open_date)
        self.assertIsNone(row.price_band_high)
        self.assertEqual(row.gmp, Decimal("45"))

    def test_unsuccessful_envelope_raises(self):
        with self.assertRaises(IpoGuruApiError):
            IpoGuruAdapter().parse('{"success": false, "error": "v1_retired", "message": "use v2"}')


@mock.patch.dict(os.environ, {"IPOGURU_API_KEY": "test-key"})
class FetchTests(SimpleTestCase):
    @mock.patch("ingestion.adapters.ipoguru_adapter.httpx.get", return_value=fake_response())
    def test_key_goes_in_the_header_not_the_url(self, get):
        IpoGuruAdapter().fetch()
        _, kwargs = get.call_args
        self.assertEqual(kwargs["headers"]["X-API-KEY"], "test-key")
        self.assertNotIn("api_key", kwargs["params"])
        self.assertEqual(get.call_args.args[0], ENDPOINT)

    def test_errors_explain_themselves(self):
        cases = {
            401: ('{"success":false,"error":"invalid_key","message":"Bad key"}', {}, "IPOGURU_API_KEY"),
            429: ('{"success":false,"error":"rate_limited","message":"Slow down"}', {"Retry-After": "40"}, "Retry-After=40"),
            500: ("<html>oops</html>", {}, "HTTP 500"),
        }
        for status, (body, headers, expected) in cases.items():
            with self.subTest(status=status), \
                 mock.patch("ingestion.adapters.ipoguru_adapter.httpx.get",
                            return_value=fake_response(status, body, headers)):
                with self.assertRaisesMessage(IpoGuruApiError, expected):
                    IpoGuruAdapter().fetch()


class ConfigTests(SimpleTestCase):
    def test_not_configured_without_a_key(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertFalse(IpoGuruAdapter().is_configured())
        with mock.patch.dict(os.environ, {"IPOGURU_API_KEY": "k"}):
            self.assertTrue(IpoGuruAdapter().is_configured())


class PipelineTests(TestCase):
    @mock.patch.dict(os.environ, {"IPOGURU_API_KEY": "test-key"})
    @mock.patch("ingestion.adapters.ipoguru_adapter.httpx.get", return_value=fake_response())
    def test_end_to_end_save(self, _get):
        result = ScrapeService.run(IpoGuruAdapter())
        self.assertEqual((result.status, result.rows_found, result.rows_matched), ("ok", 5, 5))
        self.assertEqual(Ipo.objects.count(), 5)
        self.assertEqual(GmpSnapshot.objects.count(), 4)  # the null-GMP IPO gets no snapshot
        granite = Ipo.objects.get(slug="fixture-granite")
        self.assertEqual((granite.board, granite.lot_size, granite.price_band_high), ("mainboard", 101, Decimal("148")))
        self.assertEqual(Ipo.objects.get(slug="fixture-air-services").listing_price, Decimal("124"))

    def test_scrape_all_skips_ipoguru_without_a_key(self):
        out = StringIO()
        with mock.patch.dict(os.environ, {"ENABLE_DEMO_SOURCES": "0"}), \
             mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("IPOGURU_API_KEY", None)
            call_command("scrape_all", stdout=out)
        self.assertIn("ipoguru      skipped   (IPOGURU_API_KEY not set)", out.getvalue())
