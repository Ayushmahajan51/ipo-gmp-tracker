from datetime import date
from decimal import Decimal

from django.test import SimpleTestCase

from ingestion.adapters.base import parse_date, parse_money, parse_price_band
from ingestion.adapters.sample_adapters import SampleAAdapter, SampleBAdapter
from ingestion.services.normalize import display_name, normalize_key, to_slug


class ParseHelpersTests(SimpleTestCase):
    def test_parse_money(self):
        cases = {
            "₹22": Decimal("22"), "-₹5": Decimal("-5"), "₹-5": Decimal("-5"),
            "Rs 1,234.50": Decimal("1234.50"), "": None, "-": None, "N/A": None, None: None,
        }
        for text, expected in cases.items():
            with self.subTest(text=text):
                self.assertEqual(parse_money(text), expected)

    def test_parse_price_band(self):
        self.assertEqual(parse_price_band("₹120-126"), (Decimal("120"), Decimal("126")))
        self.assertEqual(parse_price_band("₹300 to ₹315"), (Decimal("300"), Decimal("315")))
        self.assertEqual(parse_price_band("₹500"), (Decimal("500"), Decimal("500")))
        self.assertEqual(parse_price_band(""), (None, None))

    def test_parse_date(self):
        self.assertEqual(parse_date("15-Dec-2026"), date(2026, 12, 15))
        self.assertEqual(parse_date("Dec 15, 2026"), date(2026, 12, 15))
        self.assertIsNone(parse_date("soon"))


class NormalizeTests(SimpleTestCase):
    def test_spellings_of_one_company_share_a_slug(self):
        spellings = ["Demo Textiles Ltd IPO", "Demo Textiles Limited", "DEMO TEXTILES LTD. (SME)"]
        self.assertEqual({to_slug(s) for s in spellings}, {"demo-textiles"})

    def test_normalize_key_handles_ampersand(self):
        self.assertEqual(normalize_key("A & B Foods Ltd"), "a and b foods")

    def test_display_name_drops_ipo_and_sme(self):
        self.assertEqual(display_name("Example Foods SME IPO"), "Example Foods")
        self.assertEqual(display_name("Demo Textiles Ltd IPO"), "Demo Textiles Ltd")


class SampleAdapterTests(SimpleTestCase):
    def test_sample_a_parses_every_row_and_skips_the_ad_row(self):
        adapter = SampleAAdapter()
        rows = adapter.parse(adapter.fetch())
        self.assertEqual(len(rows), 5)
        first = rows[0]
        self.assertEqual(first.raw_name, "Demo Textiles Ltd IPO")
        self.assertEqual(first.gmp, Decimal("22"))
        self.assertEqual((first.price_band_low, first.price_band_high), (Decimal("120"), Decimal("126")))
        self.assertEqual(first.open_date, date(2026, 12, 15))
        self.assertEqual(rows[2].board, "sme")
        self.assertEqual(rows[3].gmp, Decimal("-5"))
        self.assertEqual(rows[2].lot_size, 1600)

    def test_sample_b_parses_cards(self):
        adapter = SampleBAdapter()
        rows = adapter.parse(adapter.fetch())
        self.assertEqual([r.raw_name for r in rows][:2], ["Demo Textiles Limited", "Sample Solar Energy Ltd."])
        self.assertEqual(rows[3].gmp, Decimal("-3"))
