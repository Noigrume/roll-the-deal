import uuid

from sqlalchemy import ForeignKey, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class GameStoreReference(Base):
    __tablename__ = "game_store_references"
    __table_args__ = (
        UniqueConstraint("game_id", "store", name="uq_game_store"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    game_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("rpg_games.id"), nullable=False
    )
    store: Mapped[str] = mapped_column(String(100), nullable=False)
    store_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    store_product_name: Mapped[str | None] = mapped_column(
        String(500), nullable=True
    )

    game: Mapped["RpgGame"] = relationship(back_populates="store_references")
