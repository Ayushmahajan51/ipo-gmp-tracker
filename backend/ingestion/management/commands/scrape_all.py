"""Run every source once, then refresh statuses and summaries.

    python manage.py scrape_all                    # all sources
    python manage.py scrape_all --source sample_a  # one source

GitHub Actions runs this on a schedule. It exits with an error if any source failed,
so GitHub emails you about the failed run.
"""
import os

from django.core.management.base import BaseCommand, CommandError

from ingestion.adapters import ADAPTERS
from ingestion.services import ScrapeService
from ipos.services import GmpSummaryService, IpoStatusService


class Command(BaseCommand):
    help = "Scrape GMP from every source, then update IPO statuses and summaries"

    def add_arguments(self, parser):
        parser.add_argument("--source", action="append", help="only run this adapter code (repeatable)")

    def handle(self, *args, **options):
        demo_enabled = os.environ.get("ENABLE_DEMO_SOURCES") == "1"
        adapters = [a for a in ADAPTERS if demo_enabled or not a.is_demo]
        if options["source"]:
            adapters = [a for a in adapters if a.code in options["source"]]
        for adapter in [a for a in adapters if not a.is_configured()]:
            # e.g. no API key yet: skip with a warning instead of failing the whole run
            missing = ", ".join(name for name in adapter.required_env if not os.environ.get(name))
            self.stdout.write(self.style.WARNING(f"{adapter.code:<12} skipped   ({missing} not set)"))
        adapters = [a for a in adapters if a.is_configured()]
        if not adapters:
            self.stdout.write(self.style.WARNING(
                "No sources to run. Set IPOGURU_API_KEY, or ENABLE_DEMO_SOURCES=1 for demo data."
            ))

        results = [ScrapeService.run(adapter) for adapter in adapters]
        for r in results:
            style = self.style.SUCCESS if r.status in ("ok", "partial") else self.style.ERROR
            line = f"{r.source_code:<12} {r.status:<8} found={r.rows_found} matched={r.rows_matched}"
            self.stdout.write(style(line + (f"  error={r.error.strip()}" if r.error else "")))

        changed = IpoStatusService.refresh_all()
        summarized = GmpSummaryService.recompute_all()
        self.stdout.write(f"statuses changed: {changed}, IPOs with GMP: {summarized}")

        failed = [r.source_code for r in results if r.status == "failed"]
        if failed:
            raise CommandError(f"sources failed: {', '.join(failed)}")
