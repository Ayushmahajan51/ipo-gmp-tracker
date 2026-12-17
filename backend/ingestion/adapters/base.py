"""Base class every source adapter extends, plus shared parsing helpers.

An adapter knows ONE website: how to download its page (fetch) and how to turn the
HTML into RawGmpRow objects (parse). Everything after that (matching, saving,
summaries) is shared and lives in ingestion/services/.
"""
import os
import re
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

import httpx
from django.utils import timezone

USER_AGENT = "ipo-gmp-tracker/0.1 (personal, low-frequency; contact via repo)"


@dataclass
class RawGmpRow:
    """One row as a source shows it, before we know which Ipo it belongs to."""

    raw_name: str
    gmp: Decimal | None = None
    board: str | None = None                  # "mainboard" | "sme"
    price_band_low: Decimal | None = None
    price_band_high: Decimal | None = None
    lot_size: int | None = None
    issue_size_cr: Decimal | None = None
    open_date: date | None = None
    close_date: date | None = None
    allotment_date: date | None = None
    listing_date: date | None = None
    listing_price: Decimal | None = None
    source_updated_at: datetime | None = None


class SourceAdapter(ABC):
    code: str = ""                # unique id, also Source.code
    name: str = ""
    url: str = ""
    can_create_ipos: bool = False
    is_demo: bool = False         # demo adapters only run when ENABLE_DEMO_SOURCES=1
    required_env: tuple[str, ...] = ()   # e.g. an API key; the adapter is skipped until they're set
    timeout_s: float = 20.0

    def is_configured(self) -> bool:
        return all(os.environ.get(name) for name in self.required_env)

    def fetch(self) -> str:
        """Download the page. One polite GET; retries are the scheduler's job."""
        response = httpx.get(
            self.url,
            headers={"User-Agent": USER_AGENT, "Accept": "text/html"},
            timeout=self.timeout_s,
            follow_redirects=True,
        )
        response.raise_for_status()
        return response.text

    @abstractmethod
    def parse(self, html: str) -> list[RawGmpRow]:
        """Turn the page into rows. Must not touch the database."""


# ---------- parsing helpers shared by adapters ----------

_NUMBER = re.compile(r"-?\d[\d,]*(?:\.\d+)?")


def parse_money(text: str | None) -> Decimal | None:
    """'₹1,234.50' -> 1234.50, '-₹5' / '₹-5' -> -5, '' / '-' / 'N/A' -> None."""
    if not text:
        return None
    cleaned = text.replace("₹", "").replace("Rs.", "").replace("Rs", "").strip()
    negative = cleaned.startswith("-")
    match = _NUMBER.search(cleaned)
    if not match:
        return None
    try:
        value = Decimal(match.group().replace(",", ""))
    except InvalidOperation:
        return None
    if negative and value > 0:
        value = -value
    return value


def parse_price_band(text: str | None) -> tuple[Decimal | None, Decimal | None]:
    """'₹120-126' / '₹120 to ₹126' -> (120, 126); '₹500' -> (500, 500)."""
    if not text:
        return None, None
    numbers = [Decimal(n.replace(",", "")) for n in re.findall(r"\d[\d,]*(?:\.\d+)?", text)]
    if not numbers:
        return None, None
    return numbers[0], numbers[-1]


def parse_int(text: str | None) -> int | None:
    value = parse_money(text)
    return int(value) if value is not None else None


_DATE_FORMATS = ("%d-%b-%Y", "%d %b %Y", "%b %d, %Y", "%Y-%m-%d", "%d/%m/%Y")


def parse_date(text: str | None) -> date | None:
    if not text:
        return None
    text = text.strip()
    for fmt in _DATE_FORMATS:
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    return None


def parse_datetime_ist(text: str | None, fmt: str = "%d-%b-%Y %H:%M") -> datetime | None:
    """A site's 'last updated' text, read as India time."""
    if not text:
        return None
    try:
        naive = datetime.strptime(text.strip(), fmt)
    except ValueError:
        return None
    return timezone.make_aware(naive, timezone.get_default_timezone())
