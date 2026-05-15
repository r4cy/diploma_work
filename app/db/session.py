import uuid
from datetime import datetime
from sqlalchemy import BigInteger, String, Text, Index
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from app.db.base import Base, utcnow
from app.core.constants import (
    SESSION_STATUS_ACTIVE, AGENT_CHAT, PLATFORM_TELEGRAM
)


class Session(Base):
    __tablename__ = "sessions"

    id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    platform: Mapped[str] = mapped_column(
        String(50), nullable=False, default=PLATFORM_TELEGRAM
    )
    telegram_user_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    telegram_chat_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    mode: Mapped[str] = mapped_column(
        String(50), nullable=False, default=AGENT_CHAT
    )
    status: Mapped[str] = mapped_column(
        String(50), nullable=False, default=SESSION_STATUS_ACTIVE
    )
    summary_context: Mapped[str | None] = mapped_column(Text, nullable=True)
    last_agent: Mapped[str | None] = mapped_column(
        String(100), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        default=utcnow, onupdate=utcnow
    )
    last_activity_at: Mapped[datetime] = mapped_column(default=utcnow)

    __table_args__ = (
        Index(
            "idx_sessions_platform_user_chat",
            "platform", "telegram_user_id", "telegram_chat_id",
        ),
    )
