from django.contrib import admin

from ingestion.models import ScrapeRun, UnmatchedName
from ipos.models import IpoAlias


@admin.register(ScrapeRun)
class ScrapeRunAdmin(admin.ModelAdmin):
    list_display = ("source", "status", "started_at", "finished_at", "rows_found", "rows_matched")
    list_filter = ("status", "source")
    readonly_fields = [field.name for field in ScrapeRun._meta.fields]


@admin.register(UnmatchedName)
class UnmatchedNameAdmin(admin.ModelAdmin):
    """The review queue. Pick the IPO a name belongs to and save: an alias is created,
    so the next scrape links that name automatically."""

    list_display = ("raw_name", "source", "resolved_ipo", "last_seen_at")
    list_filter = ("source", ("resolved_ipo", admin.EmptyFieldListFilter))
    autocomplete_fields = ("resolved_ipo",)
    readonly_fields = ("source", "raw_name", "first_seen_at", "last_seen_at")

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        if obj.resolved_ipo_id:
            IpoAlias.objects.update_or_create(
                source=obj.source, raw_name=obj.raw_name, defaults={"ipo": obj.resolved_ipo},
            )
