from django.db import models

from .ipo import Ipo


class IpoGmpSummary(models.Model):
    """Precomputed combined GMP for one IPO, rebuilt after every scrape.

    The list API reads this one row per IPO instead of aggregating snapshots per request.
    """

    ipo = models.OneToOneField(Ipo, on_delete=models.CASCADE, primary_key=True, related_name="summary")
    consensus_gmp = models.DecimalField(max_digits=10, decimal_places=2, null=True)   # median across sources
    min_gmp = models.DecimalField(max_digits=10, decimal_places=2, null=True)
    max_gmp = models.DecimalField(max_digits=10, decimal_places=2, null=True)
    source_count = models.PositiveIntegerField(default=0)
    est_listing_price = models.DecimalField(max_digits=10, decimal_places=2, null=True)
    est_gain_pct = models.DecimalField(max_digits=7, decimal_places=2, null=True)
    is_stale = models.BooleanField(default=False)          # True when no source updated recently
    last_scraped_at = models.DateTimeField(null=True)      # newest snapshot used
    source_updated_at = models.DateTimeField(null=True)    # newest "updated at" a source reported
    computed_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.ipo}: {self.consensus_gmp}"
