
from datetime import datetime

from sqlalchemy import (
    Integer,
    String,
    Float,
    Text,
    DateTime,
    ForeignKey,
    func
)

from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base


class ClinicalMention(Base):

    __tablename__ = "clinical_mentions"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True
    )

    document_id: Mapped[int] = mapped_column(
        ForeignKey("documents.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    document_page_id: Mapped[int] = mapped_column(
        ForeignKey("document_pages.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    entity_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False
    )

    entity_text: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    context: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )

    extraction_method: Mapped[str] = mapped_column(
        String(50),
        default="rule_based",
        nullable=False
    )

    confidence: Mapped[float] = mapped_column(
        Float,
        default=0.0,
        nullable=False
    )

    review_status: Mapped[str] = mapped_column(
        String(30),
        default="pending",
        nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=func.now(),
        nullable=False
    )
    reviewed_by: Mapped[int | None] = mapped_column(
    ForeignKey("users.id", ondelete="SET NULL"),
    nullable=True
)

    reviewed_at: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True
)

    reviewer_comment: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
)