
from datetime import datetime

from sqlalchemy import (
    Integer,
    String,
    Text,
    DateTime,
    ForeignKey,
    CheckConstraint,
    Index,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class ResearchConversation(Base):

    __tablename__ = "research_conversations"

    __table_args__ = (
        Index(
            "ix_research_conversations_user_updated",
            "user_id",
            "updated_at"
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True
    )

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    # Research article information
    article_title: Mapped[str] = mapped_column(
        String(1000),
        nullable=False
    )

    article_abstract: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )

    source: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True
    )

    pmid: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True
    )

    doi: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True
    )

    journal: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True
    )

    publication_year: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True
    )

    article_url: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=func.now(),
        nullable=False
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )

    # Relationships
    owner: Mapped["User"] = relationship(
        back_populates="research_conversations"
    )

    messages: Mapped[list["ResearchMessage"]] = relationship(
        back_populates="conversation",
        cascade="all, delete-orphan",
        order_by="ResearchMessage.created_at"
    )


class ResearchMessage(Base):

    __tablename__ = "research_messages"

    __table_args__ = (
        CheckConstraint(
            "role IN ('user', 'assistant')",
            name="ck_research_message_role"
        ),
        Index(
            "ix_research_messages_conversation_created",
            "conversation_id",
            "created_at"
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True
    )

    conversation_id: Mapped[int] = mapped_column(
        ForeignKey(
            "research_conversations.id",
            ondelete="CASCADE"
        ),
        nullable=False,
        index=True
    )

    role: Mapped[str] = mapped_column(
        String(20),
        nullable=False
    )

    content: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=func.now(),
        nullable=False
    )

    # Relationship
    conversation: Mapped["ResearchConversation"] = relationship(
        back_populates="messages"
    )
