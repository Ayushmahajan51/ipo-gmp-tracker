"""Two DEMO sources that read local HTML files instead of real websites.

They exist so the whole pipeline (parse -> match -> save -> summary -> API -> UI) can be
built and tested before any real site is chosen. The companies and numbers are made up.
They only run when ENABLE_DEMO_SOURCES=1.
"""
from pathlib import Path

from bs4 import BeautifulSoup

from .base import RawGmpRow, SourceAdapter, parse_date, parse_datetime_ist, parse_int, parse_money, parse_price_band

FIXTURES = Path(__file__).resolve().parent.parent / "fixtures"


class SampleAAdapter(SourceAdapter):
    """A detailed source: one table with dates, band, lot and GMP. Allowed to create IPOs."""

    code = "sample_a"
    name = "Sample source A (demo data)"
    url = "file://fixtures/sample_a.html"
    can_create_ipos = True
    is_demo = True

    def fetch(self) -> str:
        return (FIXTURES / "sample_a.html").read_text(encoding="utf-8")

    def parse(self, html: str) -> list[RawGmpRow]:
        soup = BeautifulSoup(html, "html.parser")
        rows = []
        for tr in soup.select("table#gmp-table tbody tr"):
            cells = [td.get_text(" ", strip=True) for td in tr.find_all("td")]
            if len(cells) < 9:
                continue  # skip ad rows / malformed rows instead of crashing
            name, board, band, gmp, lot, opens, closes, listing, updated = cells[:9]
            low, high = parse_price_band(band)
            rows.append(RawGmpRow(
                raw_name=name,
                gmp=parse_money(gmp),
                board="sme" if board.strip().upper() == "SME" else "mainboard",
                price_band_low=low,
                price_band_high=high,
                lot_size=parse_int(lot),
                open_date=parse_date(opens),
                close_date=parse_date(closes),
                listing_date=parse_date(listing),
                source_updated_at=parse_datetime_ist(updated),
            ))
        return rows


class SampleBAdapter(SourceAdapter):
    """A minimal source: names spelled differently, GMP only. Can't create IPOs."""

    code = "sample_b"
    name = "Sample source B (demo data)"
    url = "file://fixtures/sample_b.html"
    is_demo = True

    def fetch(self) -> str:
        return (FIXTURES / "sample_b.html").read_text(encoding="utf-8")

    def parse(self, html: str) -> list[RawGmpRow]:
        soup = BeautifulSoup(html, "html.parser")
        rows = []
        for card in soup.select("div.ipo-card"):
            name = card.select_one(".company")
            gmp = card.select_one(".gmp")
            updated = card.select_one(".updated")
            if not name:
                continue
            rows.append(RawGmpRow(
                raw_name=name.get_text(strip=True),
                gmp=parse_money(gmp.get_text(strip=True) if gmp else None),
                source_updated_at=parse_datetime_ist(updated.get_text(strip=True) if updated else None),
            ))
        return rows
