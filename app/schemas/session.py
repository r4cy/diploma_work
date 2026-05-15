import uuid
from datetime import datetime
from pydantic import BaseModel
from app.core.constants import PLATFORM_TELEGRAM


class SessionCreate(BaseModel):
    platform: str = PLATFORM_TELEGRAM
    telegram_user_id: int
    telegram_chat_id: int
    mode: str = "chat"


class SessionRead(BaseModel):
    id: uuid.UUID
    platform: str
    telegram_user_id: int
    telegram_chat_id: int
    mode: str
    status: str
    last_agent: str | None
    created_at: datetime
    updated_at: datetime
    last_activity_at: datetime

    model_config = {"from_attributes": True}


class SessionModeUpdate(BaseModel):
    platform: str = PLATFORM_TELEGRAM
    telegram_user_id: int
    telegram_chat_id: int
    mode: str


class SessionResetRequest(BaseModel):
    platform: str = PLATFORM_TELEGRAM
    telegram_user_id: int
    telegram_chat_id: int


class SessionStatusRequest(BaseModel):
    platform: str = PLATFORM_TELEGRAM
    telegram_user_id: int
    telegram_chat_id: int
