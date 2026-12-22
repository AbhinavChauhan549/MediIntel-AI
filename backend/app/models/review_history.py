
from datetime import datetime

from sqlalchemy import (
    Integer,
    String,
    Text,
    DateTime,
    ForeignKey,
    JSON,
    func
)

from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base


class ReviewHistory(Base):

    __tablename__ = "review_history"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True
    )

    entity_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False
    )

    entity_id: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        index=True
    )

    action: Mapped[str] = mapped_column(
        String(30),
        nullable=False
    )

    previous_data: Mapped[dict | None] = mapped_column(
        JSON,
        nullable=True
    )

    updated_data: Mapped[dict | None] = mapped_column(
        JSON,
        nullable=True
    )

    reviewer_comment: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    reviewer_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"),
        nullable=False
    )

    reviewed_at: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=func.now(),
        nullable=False
    )
