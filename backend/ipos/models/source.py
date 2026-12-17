from django.db import models


class Source(models.Model):
    """A website we read GMP from. One row per source adapter (matched by `code`)."""

    code = models.SlugField(max_length=50, unique=True)       # e.g. "sample_a"; equals adapter.code
    name = models.CharField(max_length=100)
    base_url = models.URLField(blank=True)
    is_active = models.BooleanField(default=True)              # switch a source off from the admin
    # A primary source may create new IPO rows; others can only attach GMP to known IPOs,
    # and names they use that we can't match go to the review queue (UnmatchedName).
    can_create_ipos = models.BooleanField(default=False)
    last_success_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return self.name
