from datetime import date

from django.utils import timezone

from ipos.models import Ipo


class IpoStatusService:
    """Status comes from our own dates, not from what a GMP site says."""

    @staticmethod
    def status_for(ipo: Ipo, today: date) -> str:
        if ipo.listing_date and ipo.listing_date <= today:
            return Ipo.Status.LISTED
        if ipo.close_date and ipo.close_date < today:
            return Ipo.Status.CLOSED
        if ipo.open_date and ipo.open_date <= today:
            return Ipo.Status.OPEN
        return Ipo.Status.UPCOMING

    @classmethod
    def refresh_all(cls, today: date | None = None) -> int:
        today = today or timezone.localdate()  # India date, because TIME_ZONE is Asia/Kolkata
        changed = []
        for ipo in Ipo.objects.exclude(status=Ipo.Status.LISTED):
            new_status = cls.status_for(ipo, today)
            if new_status != ipo.status:
                ipo.status = new_status
                changed.append(ipo)
        Ipo.objects.bulk_update(changed, ["status"])
        return len(changed)
