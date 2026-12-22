
from datetime import datetime, date

from sqlalchemy import (
    Float,
    String,
    Integer,
    DateTime,
    Date,
    ForeignKey,
    func
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class Document(Base):

    __tablename__ = "documents"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        index=True
    )

    original_filename: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    stored_path: Mapped[str] = mapped_column(
        String(500),
        nullable=False
    )

    mime_type: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    file_size: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(30),
        default="uploaded",
        nullable=False
    )

    owner_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    patient_id: Mapped[int | None] = mapped_column(
        ForeignKey("patients.id", ondelete="SET NULL"),
        nullable=True,
        index=True
    )

    # Clinical report information
    report_date: Mapped[date | None] = mapped_column(
        Date,
        nullable=True,
        index=True
    )

    condition_name: Mapped[str | None] = mapped_column(
        String(150),
        nullable=True,
        index=True
    )

    # Clinical extraction tracking
    clinical_extraction_status: Mapped[str] = mapped_column(
        String(20),
        default="pending",
        nullable=False
    )

    uploaded_at: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=func.now(),
        nullable=False
    )

    # Document classification
    document_type: Mapped[str] = mapped_column(
        String(50),
        default="pending",
        nullable=False
    )

    classification_confidence: Mapped[float | None] = mapped_column(
        Float,
        nullable=True
    )

    classification_method: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True
    )

    # Relationships
    owner: Mapped["User"] = relationship(
        back_populates="documents"
    )

    patient: Mapped["Patient | None"] = relationship(
        back_populates="documents"
    )

    pages: Mapped[list["DocumentPage"]] = relationship(
        back_populates="document",
        cascade="all, delete-orphan"
    )
