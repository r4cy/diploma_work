import uuid
from datetime import datetime
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.session import Session
from app.core.constants import (
    SESSION_STATUS_ACTIVE, SESSION_STATUS_CLOSED, PLATFORM_TELEGRAM
)


class SessionRepository:
    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def get_active(
        self,
        telegram_user_id: int,
        telegram_chat_id: int,
        platform: str = PLATFORM_TELEGRAM,
    ) -> Session | None:
        result = await self._db.execute(
            select(Session).where(
                Session.platform == platform,
                Session.telegram_user_id == telegram_user_id,
                Session.telegram_chat_id == telegram_chat_id,
                Session.status == SESSION_STATUS_ACTIVE,
            )
        )
        return result.scalar_one_or_none()

    async def get_by_id(self, session_id: uuid.UUID) -> Session | None:
        result = await self._db.execute(
            select(Session).where(Session.id == session_id)
        )
        return result.scalar_one_or_none()

    async def create(
        self,
        telegram_user_id: int,
        telegram_chat_id: int,
        mode: str,
        platform: str = PLATFORM_TELEGRAM,
    ) -> Session:
        session = Session(
            platform=platform,
            telegram_user_id=telegram_user_id,
            telegram_chat_id=telegram_chat_id,
            mode=mode,
            status=SESSION_STATUS_ACTIVE,
        )
        self._db.add(session)
        await self._db.flush()
        return session

    async def update_mode(self, session: Session, mode: str) -> Session:
        session.mode = mode
        session.updated_at = datetime.utcnow()
        await self._db.flush()
        return session

    async def update_last_activity(self, session: Session) -> None:
        session.last_activity_at = datetime.utcnow()
        session.updated_at = datetime.utcnow()
        await self._db.flush()

    async def update_last_agent(
        self, session: Session, agent_name: str
    ) -> None:
        session.last_agent = agent_name
        session.updated_at = datetime.utcnow()
        await self._db.flush()

    async def close(self, session: Session) -> None:
        session.status = SESSION_STATUS_CLOSED
        session.updated_at = datetime.utcnow()
        await self._db.flush()
