from datetime import datetime, time

from django.utils import timezone

from ipos.models import Ipo

# Bidding ends at 5:00 PM IST on the close date (same rule IPO Guru uses).
BIDDING_ENDS_AT = time(17, 0)


class IpoStatusService:
    """Status comes from our own dates, not from what a GMP site says."""

    @staticmethod
    def status_for(ipo: Ipo, now: datetime) -> str:
        """`now` must be in India time (timezone.localtime())."""
        today = now.date()
        if ipo.listing_date and ipo.listing_date <= today:
            return Ipo.Status.LISTED
        if ipo.close_date and (
            ipo.close_date < today or (ipo.close_date == today and now.time() >= BIDDING_ENDS_AT)
        ):
            return Ipo.Status.CLOSED
        # Without a price band you can't bid, so an IPO isn't "open" yet even after its open date.
        if ipo.open_date and ipo.open_date <= today and ipo.price_band_high:
            return Ipo.Status.OPEN
        return Ipo.Status.UPCOMING

    @classmethod
    def refresh_all(cls, now: datetime | None = None) -> int:
        now = timezone.localtime(now) if now else timezone.localtime()  # India time (TIME_ZONE)
        changed = []
        for ipo in Ipo.objects.exclude(status=Ipo.Status.LISTED):
            new_status = cls.status_for(ipo, now)
            if new_status != ipo.status:
                ipo.status = new_status
                changed.append(ipo)
        Ipo.objects.bulk_update(changed, ["status"])
        return len(changed)
