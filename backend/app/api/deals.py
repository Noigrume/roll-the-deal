import math
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.deal import Deal
from app.schemas.deal import DealFilters, DealListResponse, DealResponse

router = APIRouter(prefix="/deals", tags=["deals"])


@router.get("/stores", response_model=list[str])
async def list_stores(db: AsyncSession = Depends(get_db)) -> list[str]:
    result = await db.execute(select(Deal.store).distinct().order_by(Deal.store))
    return list(result.scalars().all())


@router.get("/filters")
async def list_filter_values(db: AsyncSession = Depends(get_db)) -> dict:
    stores = await db.execute(select(Deal.store).distinct().order_by(Deal.store))
    languages = await db.execute(
        select(Deal.language).distinct().order_by(Deal.language)
    )
    universes = await db.execute(
        select(Deal.universe_type).distinct().order_by(Deal.universe_type)
    )
    return {
        "stores": list(stores.scalars().all()),
        "languages": list(languages.scalars().all()),
        "universe_types": list(universes.scalars().all()),
    }


@router.get("/{deal_id}", response_model=DealResponse)
async def get_deal(
    deal_id: uuid.UUID, db: AsyncSession = Depends(get_db)
) -> DealResponse:
    result = await db.execute(select(Deal).where(Deal.id == deal_id))
    deal = result.scalar_one_or_none()
    if not deal:
        raise HTTPException(status_code=404, detail="Deal not found")
    return deal


@router.get("", response_model=DealListResponse)
async def list_deals(
    store: str | None = Query(None),
    language: str | None = Query(None),
    universe_type: str | None = Query(None),
    condition: str | None = Query(None),
    available: bool | None = Query(True),
    min_price: float | None = Query(None, ge=0),
    max_price: float | None = Query(None, ge=0),
    sort_by: str = Query("created_at"),
    sort_order: str = Query("desc"),
    search: str | None = Query(None, max_length=200),
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
) -> DealListResponse:
    filters = DealFilters(
        store=store,
        language=language,
        universe_type=universe_type,
        condition=condition,
        available=available,
        min_price=min_price,
        max_price=max_price,
        sort_by=sort_by,
        sort_order=sort_order,
        search=search,
        page=page,
        per_page=per_page,
    )

    query = select(Deal)
    count_query = select(func.count(Deal.id))

    if filters.store:
        query = query.where(Deal.store == filters.store)
        count_query = count_query.where(Deal.store == filters.store)
    if filters.language:
        query = query.where(Deal.language == filters.language)
        count_query = count_query.where(Deal.language == filters.language)
    if filters.universe_type:
        query = query.where(Deal.universe_type == filters.universe_type)
        count_query = count_query.where(Deal.universe_type == filters.universe_type)
    if filters.condition:
        query = query.where(Deal.condition == filters.condition)
        count_query = count_query.where(Deal.condition == filters.condition)
    if filters.available is not None:
        query = query.where(Deal.available == filters.available)
        count_query = count_query.where(Deal.available == filters.available)
    if filters.min_price is not None:
        query = query.where(Deal.deal_price >= filters.min_price)
        count_query = count_query.where(Deal.deal_price >= filters.min_price)
    if filters.max_price is not None:
        query = query.where(Deal.deal_price <= filters.max_price)
        count_query = count_query.where(Deal.deal_price <= filters.max_price)
    if filters.search:
        search_term = f"%{filters.search}%"
        query = query.where(Deal.title.ilike(search_term))
        count_query = count_query.where(Deal.title.ilike(search_term))

    sort_column = getattr(Deal, filters.sort_by, Deal.created_at)
    if filters.sort_order == "asc":
        query = query.order_by(sort_column.asc())
    else:
        query = query.order_by(sort_column.desc())

    total_result = await db.execute(count_query)
    total = total_result.scalar_one()

    offset = (filters.page - 1) * filters.per_page
    query = query.offset(offset).limit(filters.per_page)

    result = await db.execute(query)
    items = list(result.scalars().all())

    pages = math.ceil(total / filters.per_page) if total > 0 else 1

    return DealListResponse(
        items=items, total=total, page=filters.page, pages=pages
    )
