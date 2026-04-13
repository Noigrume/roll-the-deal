import uuid
from datetime import datetime

from pydantic import BaseModel, EmailStr


class RpgSearchResult(BaseModel):
    rpggeek_id: int
    name: str
    year_published: int | None = None
    image_url: str | None = None


class SubscriptionCreate(BaseModel):
    email: EmailStr
    rpggeek_id: int
    name: str


class SubscriptionResponse(BaseModel):
    id: uuid.UUID
    email: str
    game_id: uuid.UUID
    game_name: str
    rpggeek_id: int
    active: bool
    created_at: datetime

    model_config = {"from_attributes": True}
