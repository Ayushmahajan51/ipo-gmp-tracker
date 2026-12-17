import logging
import traceback
from dataclasses import dataclass

from django.db import transaction
from django.utils import timezone

from ingestion.adapters import RawGmpRow, SourceAdapter
from ingestion.models import ScrapeRun, UnmatchedName
from ipos.models import GmpSnapshot, Ipo, IpoAlias, Source

from .matcher import IpoMatcher
from .normalize import display_name, to_slug

logger = logging.getLogger("ingestion")

# Details a source may fill in when we don't know them yet. We never overwrite a known
# value, so one sloppy source can't corrupt dates another source already gave us.
FILLABLE_FIELDS = (
    "price_band_low", "price_band_high", "lot_size", "issue_size_cr",
    "open_date", "close_date", "allotment_date", "listing_date", "listing_price",
)


@dataclass
class ScrapeResult:
    source_code: str
    status: str
    rows_found: int = 0
    rows_matched: int = 0
    error: str = ""


class ScrapeService:
    @staticmethod
    def get_source(adapter: SourceAdapter) -> Source:
        source, _ = Source.objects.get_or_create(
            code=adapter.code,
            defaults={
                "name": adapter.name,
                "base_url": adapter.url if adapter.url.startswith("http") else "",
                "can_create_ipos": adapter.can_create_ipos,
            },
        )
        return source

    @classmethod
    def run(cls, adapter: SourceAdapter) -> ScrapeResult:
        """Fetch + parse + save one source. Never raises: one broken site must not stop the others."""
        source = cls.get_source(adapter)
        if not source.is_active:
            return ScrapeResult(adapter.code, "skipped")

        run = ScrapeRun.objects.create(source=source)
        try:
            rows = adapter.parse(adapter.fetch())
            run.rows_found = len(rows)
            if not rows:
                # A page that suddenly has 0 rows almost always means the site's layout changed.
                raise ValueError("parsed 0 rows - the page layout may have changed")

            with transaction.atomic():  # a source's rows are saved together or not at all
                run.rows_matched = sum(1 for row in rows if cls.save_row(source, row))

            run.status = ScrapeRun.Status.OK if run.rows_matched == run.rows_found else ScrapeRun.Status.PARTIAL
            source.last_success_at = timezone.now()
            source.save(update_fields=["last_success_at"])
        except Exception as exc:
            logger.exception("scrape failed for %s", adapter.code)
            run.status = ScrapeRun.Status.FAILED
            run.error_text = "".join(traceback.format_exception_only(type(exc), exc))[:2000]

        run.finished_at = timezone.now()
        run.save()
        return ScrapeResult(adapter.code, run.status, run.rows_found, run.rows_matched, run.error_text)

    @classmethod
    def save_row(cls, source: Source, row: RawGmpRow) -> bool:
        """Returns True if the row was linked to an IPO and saved."""
        ipo = IpoMatcher.match(source, row.raw_name)

        if ipo is None and source.can_create_ipos:
            ipo = cls.create_ipo(source, row)

        if ipo is None:
            # Unknown name from a secondary source -> review queue in the admin.
            UnmatchedName.objects.update_or_create(source=source, raw_name=row.raw_name, defaults={})
            return False

        cls.fill_missing_details(ipo, row)
        if row.gmp is not None:
            GmpSnapshot.objects.create(
                ipo=ipo, source=source, gmp=row.gmp, source_updated_at=row.source_updated_at,
            )
        return True

    @staticmethod
    def create_ipo(source: Source, row: RawGmpRow) -> Ipo:
        ipo = Ipo.objects.create(
            name=display_name(row.raw_name),
            slug=to_slug(row.raw_name),
            board=row.board or Ipo.Board.MAINBOARD,
            **{field: getattr(row, field) for field in FILLABLE_FIELDS},
        )
        IpoAlias.objects.create(source=source, ipo=ipo, raw_name=row.raw_name)
        return ipo

    @staticmethod
    def fill_missing_details(ipo: Ipo, row: RawGmpRow) -> None:
        changed = [
            field for field in FILLABLE_FIELDS
            if getattr(ipo, field) is None and getattr(row, field) is not None
        ]
        for field in changed:
            setattr(ipo, field, getattr(row, field))
        if changed:
            ipo.save(update_fields=[*changed, "updated_at"])
