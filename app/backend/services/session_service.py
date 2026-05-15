from sqlalchemy.ext.asyncio import AsyncSession
from app.backend.repositories.session_repository import SessionRepository
from app.backend.repositories.message_repository import MessageRepository
from app.core.config import settings
from app.core.constants import AVAILABLE_AGENTS, PLATFORM_TELEGRAM
from app.db.session import Session


class SessionService:
    def __init__(self, db: AsyncSession) -> None:
        self._session_repo = SessionRepository(db)
        self._message_repo = MessageRepository(db)

    async def get_or_create(
        self,
        telegram_user_id: int,
        telegram_chat_id: int,
        platform: str = PLATFORM_TELEGRAM,
    ) -> Session:
        session = await self._session_repo.get_active(
            telegram_user_id, telegram_chat_id, platform
        )
        if session is None:
            session = await self._session_repo.create(
                telegram_user_id=telegram_user_id,
                telegram_chat_id=telegram_chat_id,
                mode=settings.default_mode,
                platform=platform,
            )
        return session

    async def reset(
        self,
        telegram_user_id: int,
        telegram_chat_id: int,
        platform: str = PLATFORM_TELEGRAM,
    ) -> Session:
        old = await self._session_repo.get_active(
            telegram_user_id, telegram_chat_id, platform
        )
        if old is not None:
            await self._message_repo.delete_by_session(old.id)
            await self._session_repo.close(old)
        return await self._session_repo.create(
            telegram_user_id=telegram_user_id,
            telegram_chat_id=telegram_chat_id,
            mode=settings.default_mode,
            platform=platform,
        )

    async def new_session(
        self,
        telegram_user_id: int,
        telegram_chat_id: int,
        platform: str = PLATFORM_TELEGRAM,
    ) -> Session:
        return await self.reset(telegram_user_id, telegram_chat_id, platform)

    async def set_mode(
        self,
        telegram_user_id: int,
        telegram_chat_id: int,
        mode: str,
        platform: str = PLATFORM_TELEGRAM,
    ) -> Session:
        if mode not in AVAILABLE_AGENTS:
            raise ValueError(
                f"Unknown mode: {mode}. Available: {AVAILABLE_AGENTS}"
            )
        session = await self.get_or_create(
            telegram_user_id, telegram_chat_id, platform
        )
        return await self._session_repo.update_mode(session, mode)

    async def get_status(
        self,
        telegram_user_id: int,
        telegram_chat_id: int,
        platform: str = PLATFORM_TELEGRAM,
    ) -> Session | None:
        return await self._session_repo.get_active(
            telegram_user_id, telegram_chat_id, platform
        )

    async def get_context(
        self, session_id, limit: int | None = None
    ) -> dict:
        max_msgs = limit or settings.max_context_messages
        messages = await self._message_repo.get_history(
            session_id, limit=max_msgs
        )
        return {
            "messages": [
                {"role": m.role, "text": m.text, "source": m.source}
                for m in messages
            ]
        }
