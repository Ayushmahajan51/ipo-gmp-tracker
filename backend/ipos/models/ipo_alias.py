from django.db import models

from .ipo import Ipo
from .source import Source


class IpoAlias(models.Model):
    """How one source spells one IPO, e.g. "XYZ Limited IPO" on source B -> Ipo "Xyz Ltd".

    Once a spelling is linked (automatically or by hand in the admin), matching it again is
    a single indexed lookup.
    """

    source = models.ForeignKey(Source, on_delete=models.CASCADE, related_name="aliases")
    ipo = models.ForeignKey(Ipo, on_delete=models.CASCADE, related_name="aliases")
    raw_name = models.CharField(max_length=255)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["source", "raw_name"], name="uniq_alias_per_source"),
        ]

    def __str__(self):
        return f"{self.source.code}: {self.raw_name} -> {self.ipo}"
