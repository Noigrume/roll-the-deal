import asyncio
import logging

from app.database import async_session
from app.scrapers.registry import registry
from app.services.deal_service import DealService
from app.services.matcher import match_and_notify
from app.tasks.celery_app import celery_app

logger = logging.getLogger(__name__)


async def _scrape_all() -> dict[str, int]:
    """Run all scrapers, store raw data, normalize, and match subscriptions."""
    deal_service = DealService()
    results: dict[str, int] = {}

    # Step 1: Scrape and store raw data
    for scraper in registry.get_all_scrapers():
        try:
            async with scraper:
                raw_items = await scraper.scrape_deals()
                async with async_session() as db:
                    await deal_service.store_raw_data(
                        scraper.store_name, raw_items, db
                    )
                results[scraper.store_name] = len(raw_items)
                logger.info(
                    "Scraper %s returned %d raw items",
                    scraper.store_name,
                    len(raw_items),
                )
        except Exception:
            logger.exception("Scraper %s failed", scraper.store_name)
            results[scraper.store_name] = -1

    # Step 2: Normalize raw scrapes into deals
    async with async_session() as db:
        try:
            upserted = await deal_service.process_raw_scrapes(db)
            results["_normalized"] = upserted
        except Exception:
            logger.exception("Failed to process raw scrapes")

    # Step 3: Match deals against subscriptions and notify
    async with async_session() as db:
        try:
            notified = await match_and_notify(db)
            results["_subscriptions"] = notified
        except Exception:
            logger.exception("Failed to match subscriptions")

    return results


@celery_app.task(name="app.tasks.scraping.scrape_all_stores")
def scrape_all_stores() -> dict[str, int]:
    """Celery task that runs all scrapers synchronously via asyncio."""
    logger.info("Starting scrape_all_stores task")
    try:
        loop = asyncio.new_event_loop()
        try:
            results = loop.run_until_complete(_scrape_all())
        finally:
            loop.close()
        logger.info("scrape_all_stores completed: %s", results)
        return results
    except Exception:
        logger.exception("scrape_all_stores task failed")
        raise
