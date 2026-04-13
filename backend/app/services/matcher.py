import logging
from datetime import datetime, timedelta, timezone

from rapidfuzz import fuzz
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.deal import Deal
from app.models.game_store_reference import GameStoreReference
from app.models.rpg_game import RpgGame
from app.models.subscription import Subscription
from app.services.notification import NotificationService

logger = logging.getLogger(__name__)

MATCH_THRESHOLD = 80


async def match_and_notify(db: AsyncSession) -> int:
    """Match available deals against subscribed games and notify subscribers."""
    notification_service = NotificationService()

    # Load all games with their store references
    games_result = await db.execute(
        select(RpgGame).order_by(RpgGame.name)
    )
    games = games_result.scalars().all()
    if not games:
        return 0

    refs_result = await db.execute(select(GameStoreReference))
    refs = refs_result.scalars().all()

    # Build lookup: store -> list of (store_product_name, game)
    store_refs: dict[str, list[tuple[str, RpgGame]]] = {}
    for ref in refs:
        game = next((g for g in games if g.id == ref.game_id), None)
        if game and ref.store_product_name:
            store_refs.setdefault(ref.store, []).append(
                (ref.store_product_name, game)
            )

    # Load available deals
    deals_result = await db.execute(
        select(Deal).where(Deal.available.is_(True))
    )
    deals = deals_result.scalars().all()

    cutoff = datetime.now(timezone.utc) - timedelta(hours=24)
    notifications_sent = 0

    for deal in deals:
        matched_game = _find_match(deal, games, store_refs)
        if not matched_game:
            continue

        # Link deal to matched game
        if deal.game_id != matched_game.id:
            deal.game_id = matched_game.id

        # Auto-create store reference if missing
        existing_ref = next(
            (r for r in refs if r.game_id == matched_game.id and r.store == deal.store),
            None,
        )
        if not existing_ref:
            new_ref = GameStoreReference(
                game_id=matched_game.id,
                store=deal.store,
                store_url=deal.url,
                store_product_name=deal.title,
            )
            db.add(new_ref)
            refs.append(new_ref)

        # Notify subscribers
        sub_result = await db.execute(
            select(Subscription).where(
                Subscription.game_id == matched_game.id,
                Subscription.active.is_(True),
                (
                    (Subscription.last_notified_at.is_(None))
                    | (Subscription.last_notified_at < cutoff)
                ),
            )
        )
        subs = sub_result.scalars().all()

        for sub in subs:
            try:
                await notification_service.send_subscription_alert(
                    sub.email, deal, matched_game.name
                )
                notifications_sent += 1
            except Exception:
                logger.exception(
                    "Failed to notify %s for game '%s'",
                    sub.email,
                    matched_game.name,
                )
            await db.execute(
                update(Subscription)
                .where(Subscription.id == sub.id)
                .values(last_notified_at=datetime.now(timezone.utc))
            )

    await db.commit()
    logger.info("Matcher sent %d notifications", notifications_sent)
    return notifications_sent


def _find_match(
    deal: Deal,
    games: list[RpgGame],
    store_refs: dict[str, list[tuple[str, RpgGame]]],
) -> RpgGame | None:
    """Try to fuzzy-match a deal title to a tracked game."""
    title = deal.title

    # 1. Check store references for this store first
    for product_name, game in store_refs.get(deal.store, []):
        if fuzz.token_sort_ratio(title, product_name) >= MATCH_THRESHOLD:
            return game

    # 2. Fallback: match against game names
    best_score = 0
    best_game = None
    for game in games:
        score = fuzz.token_sort_ratio(title, game.name)
        if score > best_score:
            best_score = score
            best_game = game

    if best_score >= MATCH_THRESHOLD:
        return best_game

    return None
