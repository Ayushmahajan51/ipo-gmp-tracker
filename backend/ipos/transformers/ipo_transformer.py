from config.transformer import Transformer
from ipos.models import GmpSnapshot, Ipo


def money(value):
    return str(value) if value is not None else None  # Decimal -> "126.00": no float rounding in JSON


class IpoTransformer(Transformer):
    def transform(self, ipo):
        if isinstance(ipo, Ipo):
            min_investment = (
                ipo.lot_size * ipo.price_band_high if ipo.lot_size and ipo.price_band_high else None
            )
            self.transformed_data = {
                "id": ipo.id,
                "name": ipo.name,
                "slug": ipo.slug,
                "board": ipo.board,
                "status": ipo.status,
                "price_band_low": money(ipo.price_band_low),
                "price_band_high": money(ipo.price_band_high),
                "lot_size": ipo.lot_size,
                "min_investment": money(min_investment),
                "issue_size_cr": money(ipo.issue_size_cr),
                "open_date": ipo.open_date,
                "close_date": ipo.close_date,
                "allotment_date": ipo.allotment_date,
                "listing_date": ipo.listing_date,
                "listing_price": money(ipo.listing_price),
            }
        return self.transformed_data

    def include_summary(self):
        summary = getattr(self.item, "summary", None)  # OneToOne: missing until the first scrape
        if summary is None:
            return None
        return {
            "consensus_gmp": money(summary.consensus_gmp),
            "min_gmp": money(summary.min_gmp),
            "max_gmp": money(summary.max_gmp),
            "source_count": summary.source_count,
            "est_listing_price": money(summary.est_listing_price),
            "est_gain_pct": money(summary.est_gain_pct),
            "is_stale": summary.is_stale,
            "last_scraped_at": summary.last_scraped_at,
            "source_updated_at": summary.source_updated_at,
        }

    def include_sources(self):
        """Latest GMP from each active source. Detail view only (one extra query)."""
        latest = (
            GmpSnapshot.objects
            .filter(ipo=self.item, source__is_active=True)
            .select_related("source")
            .order_by("source_id", "-scraped_at")
            .distinct("source_id")
        )
        return [
            {
                "source": snapshot.source.code,
                "source_name": snapshot.source.name,
                "source_url": snapshot.source.base_url or None,
                "gmp": money(snapshot.gmp),
                "source_updated_at": snapshot.source_updated_at,
                "scraped_at": snapshot.scraped_at,
            }
            for snapshot in latest
        ]
