"""Turn the many spellings of one company into one comparable key.

"Demo Textiles Ltd IPO", "Demo Textiles Limited", "DEMO TEXTILES LTD. (SME)"
all become  key "demo textiles"  ->  slug "demo-textiles".
"""
import re

from django.utils.text import slugify

# Words that differ between sites but don't identify the company.
_NOISE_WORDS = {"ipo", "sme", "ltd", "limited", "pvt", "private", "the", "nse", "bse", "emerge"}


def normalize_key(raw_name: str) -> str:
    text = raw_name.lower().replace("&", " and ")
    text = re.sub(r"[^a-z0-9 ]+", " ", text)          # drop punctuation: "ltd." "(sme)"
    words = [word for word in text.split() if word not in _NOISE_WORDS]
    return " ".join(words)


def to_slug(raw_name: str) -> str:
    return slugify(normalize_key(raw_name))


def display_name(raw_name: str) -> str:
    """'Example Foods SME IPO' -> 'Example Foods' ; keeps 'Ltd' for readability."""
    text = re.sub(r"\(?\bSME\b\)?", " ", raw_name, flags=re.IGNORECASE)
    text = re.sub(r"\bIPO\b", " ", text, flags=re.IGNORECASE)
    return " ".join(text.split()).strip(" -")
