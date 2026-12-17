from django.db import models


class Ipo(models.Model):
    class Board(models.TextChoices):
        MAINBOARD = "mainboard"
        SME = "sme"

    class Status(models.TextChoices):
        UPCOMING = "upcoming"
        OPEN = "open"
        CLOSED = "closed"
        LISTED = "listed"

    name = models.CharField(max_length=200)
    slug = models.SlugField(max_length=200, unique=True)   # normalized name, used in URLs and matching
    board = models.CharField(max_length=20, choices=Board.choices, default=Board.MAINBOARD)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.UPCOMING, db_index=True)

    price_band_low = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    price_band_high = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    lot_size = models.PositiveIntegerField(null=True, blank=True)
    issue_size_cr = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)

    open_date = models.DateField(null=True, blank=True)
    close_date = models.DateField(null=True, blank=True)
    allotment_date = models.DateField(null=True, blank=True)
    listing_date = models.DateField(null=True, blank=True)
    listing_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name
