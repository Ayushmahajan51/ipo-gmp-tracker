from django.contrib import admin

from ipos.models import GmpSnapshot, Ipo, IpoAlias, IpoGmpSummary, Source


@admin.register(Ipo)
class IpoAdmin(admin.ModelAdmin):
    list_display = ("name", "board", "status", "price_band_high", "open_date", "close_date", "listing_date")
    list_filter = ("status", "board")
    search_fields = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Source)
class SourceAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "is_active", "can_create_ipos", "last_success_at")
    list_editable = ("is_active",)


@admin.register(IpoAlias)
class IpoAliasAdmin(admin.ModelAdmin):
    list_display = ("raw_name", "source", "ipo")
    list_filter = ("source",)
    search_fields = ("raw_name", "ipo__name")
    autocomplete_fields = ("ipo",)


@admin.register(GmpSnapshot)
class GmpSnapshotAdmin(admin.ModelAdmin):
    list_display = ("ipo", "source", "gmp", "source_updated_at", "scraped_at")
    list_filter = ("source",)
    search_fields = ("ipo__name",)
    date_hierarchy = "scraped_at"


@admin.register(IpoGmpSummary)
class IpoGmpSummaryAdmin(admin.ModelAdmin):
    list_display = ("ipo", "consensus_gmp", "min_gmp", "max_gmp", "source_count", "est_gain_pct", "is_stale")
