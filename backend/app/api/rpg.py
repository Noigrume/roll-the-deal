import logging
import uuid

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query
from rapidfuzz import fuzz
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import async_session as async_session_factory, get_db
from app.models.deal import Deal
from app.models.game_store_reference import GameStoreReference
from app.models.rpg_game import RpgGame
from app.models.subscription import Subscription
from app.schemas.rpg import RpgSearchResult, SubscriptionCreate, SubscriptionResponse
from app.scrapers.philibert import PhilibertScraper
from app.services.deal_service import DealService
from app.services.matcher import MATCH_THRESHOLD
from app.services.notification import NotificationService
from app.services.rpggeek import get_rpg_details, search_rpg

logger = logging.getLogger(__name__)

router = APIRouter(tags=["rpg"])


@router.get("/rpg/search", response_model=list[RpgSearchResult])
async def rpg_search(q: str = Query(..., min_length=2)) -> list[RpgSearchResult]:
    """Proxy RPGGeek search, returns JSON."""
    results = await search_rpg(q)
    return results


async def _targeted_scrape(game: RpgGame, email: str) -> None:
    """Search Philibert for the game and notify if a deal is found."""
    async with PhilibertScraper() as scraper:
        results = await scraper.search_product(game.name)

    if not results:
        return

    # Find matching product via fuzzy match
    for raw in results:
        score = fuzz.token_sort_ratio(raw["title"], game.name)
        if game.original_name:
            score = max(score, fuzz.token_sort_ratio(raw["title"], game.original_name))
        if score < MATCH_THRESHOLD:
            continue

        # Upsert the deal and create store reference
        deal_service = DealService()
        normalizer = deal_service.normalizer
        deal = normalizer.normalize("philibert", raw)
        if not deal:
            continue

        async with async_session_factory() as db:
            # Upsert deal
            await deal_service._upsert_deals([deal], db)

            # Create store reference if missing
            existing = await db.execute(
                select(GameStoreReference).where(
                    GameStoreReference.game_id == game.id,
                    GameStoreReference.store == "philibert",
                )
            )
            if not existing.scalar_one_or_none():
                db.add(GameStoreReference(
                    game_id=game.id,
                    store="philibert",
                    store_url=raw["url"],
                    store_product_name=raw["title"],
                ))

            await db.commit()

            # Notify subscriber
            # Fetch the deal from DB to get a proper Deal object
            deal_result = await db.execute(
                select(Deal).where(Deal.url == raw["url"])
            )
            db_deal = deal_result.scalar_one_or_none()
            if db_deal:
                notifier = NotificationService()
                try:
                    await notifier.send_subscription_alert(email, db_deal, game.name)
                except Exception:
                    logger.exception("Failed to notify %s after targeted scrape", email)

        break


@router.post("/subscriptions", response_model=SubscriptionResponse, status_code=201)
async def create_subscription(
    body: SubscriptionCreate,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
) -> SubscriptionResponse:
    # Get or create RpgGame, hydrating from RPGGeek API
    result = await db.execute(
        select(RpgGame).where(RpgGame.rpggeek_id == body.rpggeek_id)
    )
    game = result.scalar_one_or_none()
    if not game:
        details = await get_rpg_details(body.rpggeek_id)
        if not details:
            raise HTTPException(status_code=404, detail="Game not found on RPGGeek")
        game = RpgGame(
            rpggeek_id=details["rpggeek_id"],
            name=details["name"],
            original_name=details.get("original_name"),
            description=details.get("description"),
            language=details.get("language"),
            genre=details.get("genre"),
            image_url=details.get("image_url"),
            year_published=details.get("year_published"),
        )
        db.add(game)
        await db.flush()

    # Check for existing subscription
    existing = await db.execute(
        select(Subscription).where(
            Subscription.email == body.email,
            Subscription.game_id == game.id,
        )
    )
    sub = existing.scalar_one_or_none()
    if sub:
        if not sub.active:
            sub.active = True
            await db.flush()
            await db.refresh(sub)
        return SubscriptionResponse(
            id=sub.id,
            email=sub.email,
            game_id=game.id,
            game_name=game.name,
            rpggeek_id=game.rpggeek_id,
            active=sub.active,
            created_at=sub.created_at,
        )

    sub = Subscription(email=body.email, game_id=game.id)
    db.add(sub)
    await db.flush()
    await db.refresh(sub)

    # Check for existing matching deals
    deals_result = await db.execute(
        select(Deal).where(Deal.available.is_(True))
    )
    existing_deals = deals_result.scalars().all()
    found_match = False
    for deal in existing_deals:
        score = fuzz.token_sort_ratio(deal.title, game.name)
        if game.original_name:
            score = max(score, fuzz.token_sort_ratio(deal.title, game.original_name))
        if score >= MATCH_THRESHOLD:
            found_match = True
            notifier = NotificationService()
            try:
                await notifier.send_subscription_alert(body.email, deal, game.name)
            except Exception:
                logger.exception("Failed to notify %s for existing deal", body.email)
            break

    # If no existing deal matches, trigger targeted scrape in background
    if not found_match:
        background_tasks.add_task(_targeted_scrape, game, body.email)

    return SubscriptionResponse(
        id=sub.id,
        email=sub.email,
        game_id=game.id,
        game_name=game.name,
        rpggeek_id=game.rpggeek_id,
        active=sub.active,
        created_at=sub.created_at,
    )


@router.get("/subscriptions", response_model=list[SubscriptionResponse])
async def list_subscriptions(
    email: str = Query(...), db: AsyncSession = Depends(get_db)
) -> list[SubscriptionResponse]:
    result = await db.execute(
        select(Subscription)
        .where(Subscription.email == email, Subscription.active.is_(True))
        .order_by(Subscription.created_at.desc())
    )
    subs = result.scalars().all()
    responses = []
    for sub in subs:
        game = await db.get(RpgGame, sub.game_id)
        responses.append(
            SubscriptionResponse(
                id=sub.id,
                email=sub.email,
                game_id=sub.game_id,
                game_name=game.name,
                rpggeek_id=game.rpggeek_id,
                active=sub.active,
                created_at=sub.created_at,
            )
        )
    return responses


@router.delete("/subscriptions/{sub_id}", response_model=SubscriptionResponse)
async def delete_subscription(
    sub_id: uuid.UUID, db: AsyncSession = Depends(get_db)
) -> SubscriptionResponse:
    result = await db.execute(
        select(Subscription).where(Subscription.id == sub_id)
    )
    sub = result.scalar_one_or_none()
    if not sub:
        raise HTTPException(status_code=404, detail="Subscription not found")
    sub.active = False
    await db.flush()
    game = await db.get(RpgGame, sub.game_id)
    return SubscriptionResponse(
        id=sub.id,
        email=sub.email,
        game_id=sub.game_id,
        game_name=game.name,
        rpggeek_id=game.rpggeek_id,
        active=sub.active,
        created_at=sub.created_at,
    )
