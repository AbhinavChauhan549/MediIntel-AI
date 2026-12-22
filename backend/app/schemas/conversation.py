
from datetime import datetime
from pydantic import BaseModel, ConfigDict


class ConversationCreate(BaseModel):
    title: str = "New conversation"


class ConversationResponse(BaseModel):
    id: int
    document_id: int
    title: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ChatMessageResponse(BaseModel):
    id: int
    conversation_id: int
    role: str
    content: str
    sources: list | None = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
