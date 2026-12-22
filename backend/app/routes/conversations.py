
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.document import Document
from app.models.chat_conversation import ChatConversation
from app.models.chat_message import ChatMessage

from app.schemas.conversation import (
    ConversationCreate,
    ConversationResponse,
    ChatMessageResponse
)

# IMPORTANT: Use the same imports as your existing working routes.
from app.database.connection import get_db
from app.dependencies.auth import get_current_user


router = APIRouter(
    tags=["Chat Conversations"]
)


# 1. Create a conversation for a document
@router.post(
    "/api/documents/{document_id}/conversations",
    response_model=ConversationResponse
)
def create_conversation(
    document_id: int,
    request: ConversationCreate,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db)
):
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

    conversation = ChatConversation(
        user_id=current_user.id,
        document_id=document_id,
        title=request.title.strip() or "New conversation"
    )

    db.add(conversation)
    db.commit()
    db.refresh(conversation)

    return conversation


# 2. List conversations belonging to a document
@router.get(
    "/api/documents/{document_id}/conversations",
    response_model=list[ConversationResponse]
)
def get_document_conversations(
    document_id: int,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db)
):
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

    conversations = db.scalars(
        select(ChatConversation)
        .where(
            ChatConversation.document_id == document_id,
            ChatConversation.user_id == current_user.id
        )
        .order_by(ChatConversation.updated_at.desc())
    ).all()

    return conversations


# 3. Retrieve messages from a conversation
@router.get(
    "/api/conversations/{conversation_id}/messages",
    response_model=list[ChatMessageResponse]
)
def get_conversation_messages(
    conversation_id: int,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db)
):
    conversation = db.scalar(
        select(ChatConversation).where(
            ChatConversation.id == conversation_id,
            ChatConversation.user_id == current_user.id
        )
    )

    if conversation is None:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found."
        )

    messages = db.scalars(
        select(ChatMessage)
        .where(
            ChatMessage.conversation_id == conversation_id
        )
        .order_by(ChatMessage.created_at.asc(), ChatMessage.id.asc())
    ).all()

    return messages
