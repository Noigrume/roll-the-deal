import logging

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.deal import Deal
from app.models.raw_scrape import RawScrape
from app.scrapers.base import ScrapedDeal
from app.services.normalizer import DealNormalizer

logger = logging.getLogger(__name__)


class DealService:
    def __init__(self):
        self.normalizer = DealNormalizer()

    async def store_raw_data(
        self, store: str, raw_data: list[dict], db: AsyncSession
    ) -> int:
        """Insert raw scraped data into raw_scrapes table."""
        if not raw_data:
            return 0

        for item in raw_data:
            db.add(RawScrape(store=store, raw_data=item))

        await db.commit()
        logger.info("Stored %d raw items for store %s", len(raw_data), store)
        return len(raw_data)

    async def process_raw_scrapes(self, db: AsyncSession) -> int:
        """Normalize unprocessed raw scrapes and upsert into deals."""
        result = await db.execute(
            select(RawScrape).where(RawScrape.processed.is_(False))
        )
        raw_scrapes = result.scalars().all()

        if not raw_scrapes:
            return 0

        deals: list[ScrapedDeal] = []
        for raw in raw_scrapes:
            deal = self.normalizer.normalize(raw.store, raw.raw_data)
            if deal:
                deals.append(deal)
            raw.processed = True

        await db.flush()

        upserted = await self._upsert_deals(deals, db)
        await db.commit()
        logger.info(
            "Processed %d raw scrapes, upserted %d deals",
            len(raw_scrapes),
            upserted,
        )
        return upserted

    async def _upsert_deals(
        self, deals: list[ScrapedDeal], db: AsyncSession
    ) -> int:
        """Upsert deals by URL. Returns number of upserted deals."""
        if not deals:
            return 0

        upserted = 0
        for deal in deals:
            stmt = pg_insert(Deal).values(
                title=deal.title,
                description=deal.description,
                original_price=deal.original_price,
                deal_price=deal.deal_price,
                discount_percent=deal.discount_percent,
                url=deal.url,
                image_url=deal.image_url,
                store=deal.store,
                language=deal.language,
                universe_type=deal.universe_type,
                condition=deal.condition,
                available=deal.available,
            )
            stmt = stmt.on_conflict_do_update(
                index_elements=[Deal.url],
                set_={
                    "title": stmt.excluded.title,
                    "description": stmt.excluded.description,
                    "original_price": stmt.excluded.original_price,
                    "deal_price": stmt.excluded.deal_price,
                    "discount_percent": stmt.excluded.discount_percent,
                    "image_url": stmt.excluded.image_url,
                    "language": stmt.excluded.language,
                    "universe_type": stmt.excluded.universe_type,
                    "condition": stmt.excluded.condition,
                    "available": stmt.excluded.available,
                },
            )
            await db.execute(stmt)
            upserted += 1

        return upserted
