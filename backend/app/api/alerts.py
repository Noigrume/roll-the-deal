import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.alert import PriceAlert
from app.schemas.alert import AlertCreate, AlertResponse

router = APIRouter(prefix="/alerts", tags=["alerts"])


@router.post("", response_model=AlertResponse, status_code=201)
async def create_alert(
    alert: AlertCreate, db: AsyncSession = Depends(get_db)
) -> AlertResponse:
    db_alert = PriceAlert(
        email=alert.email,
        game_title=alert.game_title,
        price_threshold=alert.price_threshold,
        notify_any_promo=alert.notify_any_promo,
    )
    db.add(db_alert)
    await db.flush()
    await db.refresh(db_alert)
    return db_alert


@router.delete("/{alert_id}", response_model=AlertResponse)
async def deactivate_alert(
    alert_id: uuid.UUID, db: AsyncSession = Depends(get_db)
) -> AlertResponse:
    result = await db.execute(
        select(PriceAlert).where(PriceAlert.id == alert_id)
    )
    alert = result.scalar_one_or_none()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    alert.active = False
    await db.flush()
    await db.refresh(alert)
    return alert


@router.get("", response_model=list[AlertResponse])
async def list_alerts(
    email: str = Query(..., description="Email to filter alerts by"),
    db: AsyncSession = Depends(get_db),
) -> list[AlertResponse]:
    result = await db.execute(
        select(PriceAlert)
        .where(PriceAlert.email == email, PriceAlert.active.is_(True))
        .order_by(PriceAlert.created_at.desc())
    )
    return list(result.scalars().all())
