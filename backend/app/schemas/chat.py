
from pydantic import BaseModel, Field


class ChatRequest(BaseModel):

    question: str = Field(
        ...,
        min_length=2,
        max_length=2000
    )

    conversation_id: int = Field(
        ...,
        gt=0
    )
