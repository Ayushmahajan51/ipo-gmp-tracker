from datetime import timedelta
from decimal import Decimal
from unittest import mock

from django.test import TestCase
from django.utils import timezone

from ingestion.adapters.base import RawGmpRow, SourceAdapter
from ingestion.adapters.sample_adapters import SampleAAdapter, SampleBAdapter
from ingestion.models import ScrapeRun, UnmatchedName
from ingestion.services import ScrapeService
from ipos.models import GmpSnapshot, Ipo, IpoAlias, IpoGmpSummary, Source
from ipos.services import GmpSummaryService


class BrokenAdapter(SourceAdapter):
    code = "broken"
    name = "Broken"

    def fetch(self):
        return "<html>the layout changed</html>"

    def parse(self, html):
        return []


class ScrapeServiceTests(TestCase):
    def test_primary_source_creates_ipos_and_aliases(self):
        result = ScrapeService.run(SampleAAdapter())
        self.assertEqual((result.status, result.rows_found, result.rows_matched), ("ok", 5, 5))
        self.assertEqual(Ipo.objects.count(), 5)
        self.assertEqual(IpoAlias.objects.count(), 5)
        ipo = Ipo.objects.get(slug="demo-textiles")
        self.assertEqual(ipo.price_band_high, Decimal("126"))
        self.assertEqual(ipo.board, "mainboard")

    def test_secondary_source_matches_other_spellings_and_queues_unknown_names(self):
        ScrapeService.run(SampleAAdapter())
        result = ScrapeService.run(SampleBAdapter())
        self.assertEqual((result.status, result.rows_matched), ("partial", 4))
        self.assertEqual(Ipo.objects.count(), 5)  # B may not create IPOs
        self.assertTrue(UnmatchedName.objects.filter(raw_name="Unknown Ventures Ltd").exists())
        self.assertEqual(GmpSnapshot.objects.filter(source__code="sample_b").count(), 4)

    def test_known_alias_is_used_on_the_next_run(self):
        ScrapeService.run(SampleAAdapter())
        ScrapeService.run(SampleBAdapter())
        with mock.patch("ingestion.services.matcher.to_slug") as to_slug:
            ScrapeService.run(SampleBAdapter())
        # every matched name was found by alias; only the unknown one needed slug matching
        self.assertEqual(to_slug.call_count, 1)

    def test_zero_rows_marks_the_run_failed_without_raising(self):
        result = ScrapeService.run(BrokenAdapter())
        self.assertEqual(result.status, "failed")
        self.assertIn("0 rows", result.error)
        self.assertEqual(ScrapeRun.objects.get().status, "failed")

    def test_an_exception_while_saving_rolls_back_that_source(self):
        with mock.patch.object(ScrapeService, "fill_missing_details", side_effect=RuntimeError("boom")):
            result = ScrapeService.run(SampleAAdapter())
        self.assertEqual(result.status, "failed")
        self.assertEqual(GmpSnapshot.objects.count(), 0)  # nothing half-saved
        self.assertEqual(Ipo.objects.count(), 0)

    def test_known_details_are_never_overwritten(self):
        ScrapeService.run(SampleAAdapter())
        source = ScrapeService.get_source(SampleAAdapter())
        ScrapeService.save_row(source, RawGmpRow(raw_name="Demo Textiles Ltd IPO", gmp=Decimal("1"),
                                                 price_band_high=Decimal("999")))
        self.assertEqual(Ipo.objects.get(slug="demo-textiles").price_band_high, Decimal("126"))


class SummaryServiceTests(TestCase):
    def setUp(self):
        ScrapeService.run(SampleAAdapter())
        ScrapeService.run(SampleBAdapter())
        GmpSummaryService.recompute_all()

    def test_consensus_is_the_median_and_estimates_use_the_upper_band(self):
        summary = IpoGmpSummary.objects.get(ipo__slug="demo-textiles")  # GMP 22 and 25, band high 126
        self.assertEqual(summary.consensus_gmp, Decimal("23.50"))
        self.assertEqual((summary.min_gmp, summary.max_gmp), (Decimal("22"), Decimal("25")))
        self.assertEqual(summary.source_count, 2)
        self.assertEqual(summary.est_listing_price, Decimal("149.50"))
        self.assertEqual(summary.est_gain_pct, Decimal("18.65"))
        self.assertFalse(summary.is_stale)

    def test_latest_reading_per_source_wins(self):
        ipo = Ipo.objects.get(slug="demo-textiles")
        source = ScrapeService.get_source(SampleAAdapter())
        GmpSnapshot.objects.create(ipo=ipo, source=source, gmp=Decimal("30"))
        GmpSummaryService.recompute_all()
        self.assertEqual(IpoGmpSummary.objects.get(ipo=ipo).consensus_gmp, Decimal("27.50"))  # 30 and 25

    def test_old_readings_are_used_but_flagged_stale(self):
        GmpSnapshot.objects.update(scraped_at=timezone.now() - timedelta(hours=7))
        GmpSummaryService.recompute_all()
        summary = IpoGmpSummary.objects.get(ipo__slug="demo-textiles")
        self.assertTrue(summary.is_stale)
        self.assertEqual(summary.consensus_gmp, Decimal("23.50"))

    def test_inactive_sources_are_ignored(self):
        Source.objects.filter(code="sample_b").update(is_active=False)
        GmpSummaryService.recompute_all()
        summary = IpoGmpSummary.objects.get(ipo__slug="demo-textiles")
        self.assertEqual((summary.consensus_gmp, summary.source_count), (Decimal("22.00"), 1))
