
from datetime import date, datetime

from sqlalchemy import (
    String,
    Date,
    DateTime,
    ForeignKey,
    UniqueConstraint,
    func
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class Patient(Base):

    __tablename__ = "patients"

    __table_args__ = (
        UniqueConstraint(
            "owner_id",
            "patient_code",
            name="uq_patient_owner_code"
        ),
    )

    id: Mapped[int] = mapped_column(
        primary_key=True,
        index=True
    )

    patient_code: Mapped[str] = mapped_column(
        String(50),
        nullable=False
    )

    full_name: Mapped[str] = mapped_column(
        String(150),
        nullable=False
    )

    date_of_birth: Mapped[date | None] = mapped_column(
        Date,
        nullable=True
    )

    sex: Mapped[str | None] = mapped_column(
        String(30),
        nullable=True
    )

    owner_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=func.now(),
        nullable=False
    )

    # Relationships
    owner: Mapped["User"] = relationship(
        back_populates="patients"
    )

    documents: Mapped[list["Document"]] = relationship(
        back_populates="patient"
    )
