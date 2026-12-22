
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.document import Document
from app.models.chat_conversation import ChatConversation
from app.models.chat_message import ChatMessage

from app.schemas.chat import ChatRequest
from app.rag.generator import generate_document_answer

# Keep these imports identical to your existing working routes.
from app.database.connection import get_db
from app.dependencies.auth import get_current_user
from app.services.research.research_chat_service import (
    answer_research_question
)
from typing import Any
from pydantic import BaseModel, Field
# from groq import RateLimitError
from app.core.llm import LLMProvidersUnavailable


router = APIRouter(
    prefix="/api/documents",
    tags=["Document Chat"]
)
import logging

logger = logging.getLogger(__name__)

@router.post("/{document_id}/chat")
def chat_with_document(
    document_id: int,
    request: ChatRequest,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # 1. Verify document ownership
    document = db.scalar(
        select(Document).where(
            Document.id == document_id,
            Document.owner_id == current_user.id
        )
    )

    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Document not found."
        )

    # 2. Verify conversation ownership and document association
    conversation = db.scalar(
        select(ChatConversation).where(
            ChatConversation.id == request.conversation_id,
            ChatConversation.user_id == current_user.id,
            ChatConversation.document_id == document_id
        )
    )

    if conversation is None:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found."
        )

    try:
        # Automatically title a new conversation
        if conversation.title == "New conversation":
            conversation.title = request.question.strip()[:60]

        if len(request.question.strip()) > 60:
            conversation.title += "..."
        # 3. Save user message
        user_message = ChatMessage(
            conversation_id=conversation.id,
            role="user",
            content=request.question
        )

        db.add(user_message)
        db.flush()

        # 4. Generate RAG answer
        result = generate_document_answer(
            question=request.question,
            document_id=document_id
        )

        # 5. Save assistant response and sources
        assistant_message = ChatMessage(
            conversation_id=conversation.id,
            role="assistant",
            content=result["answer"],
            sources=result.get("sources", [])
        )

        db.add(assistant_message)

        # 6. Update conversation timestamp
        conversation.updated_at = datetime.now(timezone.utc).replace(
            tzinfo=None
        )

        db.commit()

        return {
            "conversation_id": conversation.id,
            "user_message_id": user_message.id,
            "assistant_message_id": assistant_message.id,
            "answer": result["answer"],
            "sources": result.get("sources", [])
        }
    except LLMProvidersUnavailable as e:
        db.rollback()

        logger.error(
                "Both LLM providers unavailable for document_id=%s",
                document_id
        )

        raise HTTPException(
            status_code=503,
            detail=(
                "AI services are temporarily unavailable. "
                "Please try again later."
            )
        ) from e

    except Exception as e:
        db.rollback()

        logger.exception(
            "Document chat failed for document_id=%s",
            document_id
        )

        raise HTTPException(
            status_code=500,
            detail="Unable to process and save chat message."
        ) from e