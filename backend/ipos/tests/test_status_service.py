from datetime import date, datetime
from decimal import Decimal
from zoneinfo import ZoneInfo

from django.test import SimpleTestCase

from ipos.models import Ipo
from ipos.services import IpoStatusService

IST = ZoneInfo("Asia/Kolkata")


def at(day, hour=12, minute=0):
    return datetime(2026, 12, day, hour, minute, tzinfo=IST)


class StatusTests(SimpleTestCase):
    def ipo(self, **overrides):
        fields = dict(open_date=date(2026, 12, 15), close_date=date(2026, 12, 17),
                      listing_date=date(2026, 12, 22), price_band_high=Decimal("126"))
        fields.update(overrides)
        return Ipo(**fields)

    def test_status_follows_the_dates(self):
        cases = {
            at(14): "upcoming",
            at(15): "open",
            at(17, 16, 59): "open",     # close day, before bidding ends
            at(17, 17, 0): "closed",    # 5:00 PM IST on the close day
            at(18): "closed",
            at(22): "listed",
        }
        for now, expected in cases.items():
            with self.subTest(now=now):
                self.assertEqual(IpoStatusService.status_for(self.ipo(), now), expected)

    def test_not_open_without_a_price_band(self):
        self.assertEqual(IpoStatusService.status_for(self.ipo(price_band_high=None), at(16)), "upcoming")

    def test_no_dates_means_upcoming(self):
        self.assertEqual(IpoStatusService.status_for(Ipo(), at(17)), "upcoming")
