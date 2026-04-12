import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class DealBase(BaseModel):
    title: str
    description: str | None = None
    original_price: float
    deal_price: float
    discount_percent: int
    url: str
    image_url: str | None = None
    store: str
    language: str
    universe_type: str
    condition: str = "new"
    available: bool = True


class DealResponse(DealBase):
    id: uuid.UUID
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class DealListResponse(BaseModel):
    items: list[DealResponse]
    total: int
    page: int
    pages: int


class DealFilters(BaseModel):
    store: str | None = None
    language: str | None = None
    universe_type: str | None = None
    condition: str | None = None
    available: bool | None = True
    min_price: float | None = None
    max_price: float | None = None
    sort_by: Literal["deal_price", "discount_percent", "created_at", "title"] = "created_at"
    sort_order: Literal["asc", "desc"] = "desc"
    search: str | None = Field(None, max_length=200)
    page: int = Field(1, ge=1)
    per_page: int = Field(20, ge=1, le=100)
