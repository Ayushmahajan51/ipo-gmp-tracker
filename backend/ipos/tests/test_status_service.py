from datetime import date

from django.test import SimpleTestCase

from ipos.models import Ipo
from ipos.services import IpoStatusService


class StatusTests(SimpleTestCase):
    def ipo(self):
        return Ipo(open_date=date(2026, 12, 15), close_date=date(2026, 12, 17), listing_date=date(2026, 12, 22))

    def test_status_follows_the_dates(self):
        cases = {
            date(2026, 12, 14): "upcoming",
            date(2026, 12, 15): "open",
            date(2026, 12, 17): "open",       # close day is still open
            date(2026, 12, 18): "closed",
            date(2026, 12, 22): "listed",
        }
        for today, expected in cases.items():
            with self.subTest(today=today):
                self.assertEqual(IpoStatusService.status_for(self.ipo(), today), expected)

    def test_no_dates_means_upcoming(self):
        self.assertEqual(IpoStatusService.status_for(Ipo(), date(2026, 12, 17)), "upcoming")
