"""The registry: every adapter the scraper knows about. Add a real source here."""
from .base import RawGmpRow, SourceAdapter
from .sample_adapters import SampleAAdapter, SampleBAdapter

ADAPTERS: list[SourceAdapter] = [
    SampleAAdapter(),
    SampleBAdapter(),
]

__all__ = ["ADAPTERS", "RawGmpRow", "SourceAdapter"]
