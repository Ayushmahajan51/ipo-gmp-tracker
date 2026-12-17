from django.db import models

from ipos.models import Ipo, Source


class UnmatchedName(models.Model):
    """A name a source used that we couldn't link to an IPO: the manual review queue.

    Fix it in the admin by choosing `resolved_ipo`; saving creates the IpoAlias,
    so the next scrape matches it automatically.
    """

    source = models.ForeignKey(Source, on_delete=models.CASCADE, related_name="unmatched_names")
    raw_name = models.CharField(max_length=255)
    first_seen_at = models.DateTimeField(auto_now_add=True)
    last_seen_at = models.DateTimeField(auto_now=True)
    resolved_ipo = models.ForeignKey(Ipo, on_delete=models.SET_NULL, null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["source", "raw_name"], name="uniq_unmatched_per_source"),
        ]

    def __str__(self):
        return f"{self.source.code}: {self.raw_name}"
