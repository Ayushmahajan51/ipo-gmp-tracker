from ipos.models import Ipo, IpoAlias, Source

from .normalize import to_slug


class IpoMatcher:
    """Find which Ipo a source's raw name refers to.

    1. Known alias for this source  -> exact, one indexed lookup
    2. Same normalized slug         -> link it and remember the alias
    3. Otherwise                    -> None (caller decides: create or send to review)
    Fuzzy matching (rapidfuzz) comes in phase 2, when real sources disagree more.
    """

    @staticmethod
    def match(source: Source, raw_name: str) -> Ipo | None:
        alias = IpoAlias.objects.select_related("ipo").filter(source=source, raw_name=raw_name).first()
        if alias:
            return alias.ipo

        slug = to_slug(raw_name)
        if not slug:
            return None
        ipo = Ipo.objects.filter(slug=slug).first()
        if ipo:
            IpoAlias.objects.get_or_create(source=source, raw_name=raw_name, defaults={"ipo": ipo})
        return ipo
