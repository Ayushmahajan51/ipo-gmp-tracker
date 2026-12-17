"""IPO Guru's official API (https://www.ipoguru.in/ipo-gmp-details-developer-api).

Used under their API terms: a key per project, and a visible "Data by IPO Guru" link
wherever the data is shown (see the frontend footer). One request per scrape:
GET /api/v2/ipos returns every IPO from the last 3 months with dates, price band,
lot size and the current GMP block.

Plans: Free = 10 requests/day, 1/minute. Basic (₹99/mo) = 250/day. The daily quota
resets at midnight IST. The key goes in IPOGURU_API_KEY - server side only, never in
the React app or in git.
"""
import json
import logging
import os
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

import httpx

from .base import USER_AGENT, RawGmpRow, SourceAdapter, parse_money

logger = logging.getLogger("ingestion")

BASE_URL = "https://www.ipoguru.in/api/v2"


class IpoGuruApiError(Exception):
    pass


def to_decimal(value) -> Decimal | None:
    """API numbers (148, 155.5) or numeric strings ("708.02") -> Decimal; null -> None."""
    if value is None or value == "":
        return None
    try:
        return Decimal(str(value).replace(",", ""))
    except InvalidOperation:
        return None


def to_date(value) -> date | None:
    try:
        return date.fromisoformat(value) if value else None
    except ValueError:
        return None


def to_datetime(value) -> datetime | None:
    """'2026-09-22T07:06:09.000000Z' (UTC) -> aware datetime."""
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")) if value else None
    except ValueError:
        return None


class IpoGuruAdapter(SourceAdapter):
    code = "ipoguru"
    name = "IPO Guru"
    url = "https://www.ipoguru.in/"            # shown as the source link (attribution)
    can_create_ipos = True                     # structured, complete data: our primary source
    required_env = ("IPOGURU_API_KEY",)

    endpoint = f"{BASE_URL}/ipos"

    def fetch(self) -> str:
        response = httpx.get(
            self.endpoint,
            params={"months": 3},              # the API's default window, stated explicitly
            headers={
                "X-API-KEY": os.environ["IPOGURU_API_KEY"],   # header, not query string: keeps it out of logs
                "Accept": "application/json",
                "User-Agent": USER_AGENT,
            },
            timeout=self.timeout_s,
        )
        remaining = response.headers.get("X-RateLimit-Remaining")
        if remaining is not None:
            logger.info("ipoguru: plan=%s requests left today=%s", response.headers.get("X-Plan"), remaining)

        if response.status_code != 200:
            raise IpoGuruApiError(self.describe_error(response))
        return response.text

    @staticmethod
    def describe_error(response: httpx.Response) -> str:
        try:
            body = response.json()
        except ValueError:
            body = {}
        code = body.get("error", "")
        message = body.get("message", response.reason_phrase)
        hints = {
            401: "check the IPOGURU_API_KEY secret",
            402: "this data needs a higher plan",
            429: f"rate limit hit (Retry-After={response.headers.get('Retry-After')}); "
                 "daily quota resets at midnight IST - scrape less often or upgrade",
        }
        hint = hints.get(response.status_code, "")
        return f"HTTP {response.status_code} {code}: {message}" + (f" - {hint}" if hint else "")

    def parse(self, payload: str) -> list[RawGmpRow]:
        body = json.loads(payload)
        if not body.get("success"):
            raise IpoGuruApiError(f"{body.get('error')}: {body.get('message')}")

        rows = []
        for item in body.get("data", []):
            gmp = item.get("gmp") or {}
            rows.append(RawGmpRow(
                raw_name=item.get("display_name") or item["name"],
                # "0" is a real reading (GMP nil); null means unknown -> no snapshot
                gmp=parse_money(gmp.get("price")) if gmp.get("price") is not None else None,
                board="sme" if (item.get("type") or "").lower() == "sme" else "mainboard",
                price_band_low=to_decimal(item.get("price_min")),
                price_band_high=to_decimal(item.get("price_max")),
                lot_size=item.get("lot_size"),
                issue_size_cr=to_decimal(item.get("issue_size")),
                open_date=to_date(item.get("open_date")),
                close_date=to_date(item.get("close_date")),
                allotment_date=to_date(item.get("allotment_date")),
                listing_date=to_date(item.get("listing_date")),
                listing_price=to_decimal(item.get("listing_price")),
                source_updated_at=to_datetime(gmp.get("updated_at")),
            ))
        return rows
