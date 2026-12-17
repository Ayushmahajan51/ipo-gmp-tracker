from datetime import datetime
from zoneinfo import ZoneInfo
from unittest import mock

from django.core.cache import cache
from django.test import TestCase
from rest_framework.test import APIClient

from ingestion.adapters.sample_adapters import SampleAAdapter, SampleBAdapter
from ingestion.services import ScrapeService
from ipos.services import GmpSummaryService, IpoStatusService

LIST_URL = "/api/v1/ipos/"


class ApiTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        ScrapeService.run(SampleAAdapter())
        ScrapeService.run(SampleBAdapter())
        IpoStatusService.refresh_all(now=datetime(2026, 12, 17, 12, 0, tzinfo=ZoneInfo("Asia/Kolkata")))
        GmpSummaryService.recompute_all()

    def setUp(self):
        cache.clear()  # responses are cached; tests must not see each other's
        self.client = APIClient()

    def test_health(self):
        self.assertEqual(self.client.get("/api/v1/health/").json(), {"status": "ok"})

    def test_list_shape_and_summary(self):
        body = self.client.get(LIST_URL).json()
        self.assertEqual(body["count"], 5)
        self.assertEqual(set(body), {"count", "next", "previous", "results"})
        textiles = next(i for i in body["results"] if i["slug"] == "demo-textiles")
        self.assertEqual(textiles["summary"]["consensus_gmp"], "23.50")
        self.assertEqual(textiles["min_investment"], "14994.00")  # 119 x 126
        self.assertNotIn("sources", textiles)  # detail-only include

    def test_list_runs_two_queries(self):
        with self.assertNumQueries(2):  # COUNT + one page query with the summary JOINed
            self.client.get(LIST_URL)

    def test_filters(self):
        open_slugs = {i["slug"] for i in self.client.get(LIST_URL, {"status": "open"}).json()["results"]}
        self.assertEqual(open_slugs, {"demo-textiles", "example-foods"})
        both = self.client.get(LIST_URL, {"status": "open,upcoming"}).json()["count"]
        self.assertEqual(both, 3)
        sme = self.client.get(LIST_URL, {"board": "sme"}).json()["results"]
        self.assertEqual([i["slug"] for i in sme], ["example-foods"])
        self.assertEqual(self.client.get(LIST_URL, {"search": "solar"}).json()["count"], 1)

    def test_bad_filter_values_are_400(self):
        self.assertEqual(self.client.get(LIST_URL, {"status": "nope"}).status_code, 400)
        self.assertEqual(self.client.get(LIST_URL, {"board": "nope"}).status_code, 400)

    def test_sort_by_gain_desc_and_unknown_sort_ignored(self):
        results = self.client.get(LIST_URL, {"order_by": "est_gain_pct", "sort_order": "desc"}).json()["results"]
        self.assertEqual(results[0]["slug"], "demo-textiles")       # 18.65%
        self.assertEqual(results[-1]["slug"], "test-logistics")     # -1.90%
        default = self.client.get(LIST_URL, {"order_by": "price_band_high"}).json()["results"]
        self.assertEqual(default[0]["slug"], "sample-solar-energy")  # fell back to newest open_date

    def test_single_includes_each_source(self):
        body = self.client.get(LIST_URL, {"single": "true", "slug": "demo-textiles"}).json()
        self.assertEqual({s["source"]: s["gmp"] for s in body["sources"]}, {"sample_a": "22.00", "sample_b": "25.00"})
        self.assertEqual(self.client.get(LIST_URL, {"single": "true", "slug": "nope"}).status_code, 404)
        self.assertEqual(self.client.get(LIST_URL, {"single": "true"}).status_code, 400)

    def test_history(self):
        body = self.client.get("/api/v1/ipos/demo-textiles/gmp-history/", {"days": "500"}).json()
        self.assertEqual(body["days"], 90)  # clamped
        self.assertEqual({s["source"] for s in body["series"]}, {"sample_a", "sample_b"})
        self.assertEqual(self.client.get("/api/v1/ipos/nope/gmp-history/").status_code, 404)
        self.assertEqual(self.client.get("/api/v1/ipos/demo-textiles/gmp-history/", {"days": "x"}).status_code, 400)

    def test_sources(self):
        body = self.client.get("/api/v1/sources/").json()
        self.assertEqual({s["code"]: s["last_run_status"] for s in body}, {"sample_a": "ok", "sample_b": "partial"})

    def test_api_is_read_only(self):
        self.assertEqual(self.client.post(LIST_URL, {}).status_code, 405)

    def test_list_response_is_cached(self):
        self.client.get(LIST_URL)
        with mock.patch("ipos.views.ipos_list_api_view.IpoTransformer") as transformer:
            self.client.get(LIST_URL)
        transformer.assert_not_called()
