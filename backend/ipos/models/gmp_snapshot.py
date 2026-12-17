from django.db import models
from django.utils import timezone

from .ipo import Ipo
from .source import Source


class GmpSnapshot(models.Model):
    """One GMP reading: source S said IPO X had GMP G at time T.

    Append-only: every scrape inserts new rows and never updates old ones,
    which is what makes the history chart possible.
    """

    ipo = models.ForeignKey(Ipo, on_delete=models.CASCADE, related_name="snapshots")
    source = models.ForeignKey(Source, on_delete=models.CASCADE, related_name="snapshots")
    gmp = models.DecimalField(max_digits=10, decimal_places=2)            # rupees per share; can be negative
    source_updated_at = models.DateTimeField(null=True, blank=True)       # when the site says it updated
    scraped_at = models.DateTimeField(default=timezone.now)

    class Meta:
        indexes = [
            # "latest GMP per source for this IPO" and the history chart both walk this index
            models.Index(fields=["ipo", "source", "-scraped_at"], name="snap_ipo_source_time"),
        ]

    def __str__(self):
        return f"{self.ipo} @ {self.source.code}: {self.gmp}"
