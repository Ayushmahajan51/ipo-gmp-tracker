from django.db import models

from ipos.models import Source


class ScrapeRun(models.Model):
    """One attempt to read one source. Your first stop when data looks wrong."""

    class Status(models.TextChoices):
        RUNNING = "running"
        OK = "ok"
        PARTIAL = "partial"   # worked, but some names couldn't be matched
        FAILED = "failed"

    source = models.ForeignKey(Source, on_delete=models.CASCADE, related_name="runs")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.RUNNING)
    started_at = models.DateTimeField(auto_now_add=True)
    finished_at = models.DateTimeField(null=True, blank=True)
    rows_found = models.PositiveIntegerField(default=0)
    rows_matched = models.PositiveIntegerField(default=0)
    error_text = models.TextField(blank=True)

    class Meta:
        ordering = ["-started_at"]

    def __str__(self):
        return f"{self.source.code} {self.started_at:%Y-%m-%d %H:%M} {self.status}"
