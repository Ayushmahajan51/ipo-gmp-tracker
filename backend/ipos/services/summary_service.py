from collections import defaultdict
from datetime import timedelta
from decimal import ROUND_HALF_UP, Decimal
from statistics import median

from django.utils import timezone

from ipos.models import GmpSnapshot, Ipo, IpoGmpSummary

FRESH_HOURS = 6       # a source's value older than this doesn't count as current
CENTS = Decimal("0.01")


class GmpSummaryService:
    @staticmethod
    def latest_per_source():
        """{ipo_id: [latest snapshot from each active source]} in ONE query.

        Postgres DISTINCT ON keeps the first row of each (ipo, source) group, and the
        ORDER BY puts the newest first, so we get exactly the latest reading per source.
        """
        snapshots = (
            GmpSnapshot.objects
            .filter(source__is_active=True)
            .order_by("ipo_id", "source_id", "-scraped_at")
            .distinct("ipo_id", "source_id")
        )
        grouped = defaultdict(list)
        for snapshot in snapshots:
            grouped[snapshot.ipo_id].append(snapshot)
        return grouped

    @classmethod
    def recompute_all(cls) -> int:
        now = timezone.now()
        cutoff = now - timedelta(hours=FRESH_HOURS)
        latest = cls.latest_per_source()

        for ipo in Ipo.objects.all():
            readings = latest.get(ipo.id, [])
            fresh = [s for s in readings if s.scraped_at >= cutoff]
            used = fresh or readings           # nothing fresh -> show the last known values, flagged stale
            values = [s.gmp for s in used]

            consensus = Decimal(median(values)).quantize(CENTS, ROUND_HALF_UP) if values else None
            high = ipo.price_band_high
            IpoGmpSummary.objects.update_or_create(
                ipo=ipo,
                defaults={
                    # median, not mean: one wild source can't drag the consensus
                    "consensus_gmp": consensus,
                    "min_gmp": min(values) if values else None,
                    "max_gmp": max(values) if values else None,
                    "source_count": len(values),
                    "est_listing_price": high + consensus if (high and consensus is not None) else None,
                    "est_gain_pct": (consensus / high * 100).quantize(CENTS, ROUND_HALF_UP)
                    if (high and consensus is not None) else None,
                    "is_stale": bool(values) and not fresh,
                    "last_scraped_at": max((s.scraped_at for s in used), default=None),
                    "source_updated_at": max(
                        (s.source_updated_at for s in used if s.source_updated_at), default=None
                    ),
                },
            )
        return len(latest)
