import uuid
from datetime import datetime

from pydantic import BaseModel, EmailStr


class AlertCreate(BaseModel):
    email: EmailStr
    game_title: str
    price_threshold: float | None = None
    notify_any_promo: bool = True


class AlertResponse(BaseModel):
    id: uuid.UUID
    email: str
    game_title: str
    price_threshold: float | None
    notify_any_promo: bool
    active: bool
    created_at: datetime
    last_notified_at: datetime | None

    model_config = {"from_attributes": True}


class AlertDeactivate(BaseModel):
    id: uuid.UUID
    active: bool = False
