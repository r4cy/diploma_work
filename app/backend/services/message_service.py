import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from app.backend.repositories.message_repository import MessageRepository
from app.backend.repositories.session_repository import SessionRepository
from app.backend.repositories.task_repository import TaskRepository
from app.backend.services.session_service import SessionService
from app.core.constants import MESSAGE_ROLE_USER, PLATFORM_TELEGRAM


class MessageService:
    def __init__(self, db: AsyncSession) -> None:
        self._db = db
        self._message_repo = MessageRepository(db)
        self._session_repo = SessionRepository(db)
        self._task_repo = TaskRepository(db)
        self._session_service = SessionService(db)

    async def accept(
        self,
        telegram_user_id: int,
        telegram_chat_id: int,
        text: str,
        platform: str = PLATFORM_TELEGRAM,
        trace_id: str | None = None,
    ) -> tuple[uuid.UUID, uuid.UUID, str]:
        trace_id = trace_id or str(uuid.uuid4())
        session = await self._session_service.get_or_create(
            telegram_user_id, telegram_chat_id, platform
        )
        await self._session_repo.update_last_activity(session)

        source = platform  # source tag matches platform name
        await self._message_repo.save(
            session_id=session.id,
            role=MESSAGE_ROLE_USER,
            text=text,
            source=source,
        )

        task = await self._task_repo.create(
            session_id=session.id,
            agent_name=session.mode,
            request_text=text,
            trace_id=trace_id,
        )

        return session.id, task.id, trace_id
