import uuid
from datetime import datetime
from pydantic import BaseModel
from app.core.constants import PLATFORM_TELEGRAM


class IncomingMessage(BaseModel):
    platform: str = PLATFORM_TELEGRAM
    telegram_user_id: int
    telegram_chat_id: int
    telegram_message_id: int
    text: str
    timestamp: datetime | None = None
    trace_id: str | None = None


class MessageAccepted(BaseModel):
    session_id: uuid.UUID
    status: str = "accepted"
    task_id: uuid.UUID
    trace_id: str


class MessageRead(BaseModel):
    id: uuid.UUID
    session_id: uuid.UUID
    role: str
    text: str
    source: str
    created_at: datetime

    model_config = {"from_attributes": True}
