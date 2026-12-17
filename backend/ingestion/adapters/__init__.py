"""The registry: every adapter the scraper knows about. Add a new source here."""
from .base import RawGmpRow, SourceAdapter
from .ipoguru_adapter import IpoGuruAdapter
from .sample_adapters import SampleAAdapter, SampleBAdapter

ADAPTERS: list[SourceAdapter] = [
    IpoGuruAdapter(),       # real: official API, needs IPOGURU_API_KEY
    SampleAAdapter(),       # demo: only with ENABLE_DEMO_SOURCES=1
    SampleBAdapter(),       # demo
]

__all__ = ["ADAPTERS", "RawGmpRow", "SourceAdapter"]
