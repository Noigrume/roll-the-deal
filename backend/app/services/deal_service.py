import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy import select, update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.alert import PriceAlert
from app.models.deal import Deal
from app.models.raw_scrape import RawScrape
from app.scrapers.base import ScrapedDeal
from app.services.normalizer import DealNormalizer
from app.services.notification import NotificationService

logger = logging.getLogger(__name__)


class DealService:
    def __init__(self):
        self.notification_service = NotificationService()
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

    async def check_alerts(self, db: AsyncSession) -> int:
        """Check active alerts against current deals. Returns notification count."""
        cutoff = datetime.now(timezone.utc) - timedelta(hours=24)

        alert_stmt = select(PriceAlert).where(
            PriceAlert.active.is_(True),
            (
                (PriceAlert.last_notified_at.is_(None))
                | (PriceAlert.last_notified_at < cutoff)
            ),
        )
        result = await db.execute(alert_stmt)
        alerts = result.scalars().all()

        if not alerts:
            return 0

        notifications_sent = 0

        for alert in alerts:
            deal_stmt = select(Deal).where(
                Deal.available.is_(True),
                Deal.title.ilike(f"%{alert.game_title}%"),
            )

            if alert.price_threshold is not None and not alert.notify_any_promo:
                deal_stmt = deal_stmt.where(
                    Deal.deal_price <= alert.price_threshold
                )

            deal_result = await db.execute(deal_stmt)
            matching_deals = deal_result.scalars().all()

            if not matching_deals:
                continue

            for deal in matching_deals:
                try:
                    await self.notification_service.send_deal_alert(
                        alert.email, deal, alert
                    )
                    notifications_sent += 1
                except Exception:
                    logger.exception(
                        "Failed to notify %s for deal '%s'",
                        alert.email,
                        deal.title,
                    )

            await db.execute(
                update(PriceAlert)
                .where(PriceAlert.id == alert.id)
                .values(last_notified_at=datetime.now(timezone.utc))
            )

        await db.commit()
        logger.info("Sent %d alert notifications", notifications_sent)
        return notifications_sent
