from datetime import datetime

from pydantic import BaseModel, Field

from backend.guardrails.input_validation import MAX_MESSAGE_LENGTH


class ChatMessageRequest(BaseModel):
    message: str = Field(min_length=1, max_length=MAX_MESSAGE_LENGTH)
    conversation_id: str | None = None
    prediction_id: str | None = None


class ChatMessageResponse(BaseModel):
    conversation_id: str
    message_id: str
    role: str = "assistant"
    message: str
    created_at: datetime


class ChatMessage(BaseModel):
    message_id: str
    role: str
    message: str
    created_at: datetime


class ConversationHistory(BaseModel):
    conversation_id: str
    messages: list[ChatMessage]


class ConversationDetail(BaseModel):
    conversation_id: str
    created_at: datetime
    messages: list[ChatMessage] = []
    predictions: list[dict] = []


class ConversationDeleted(BaseModel):
    conversation_id: str
    deleted: bool = True
