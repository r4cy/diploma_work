import uuid
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.message import Message


class MessageRepository:
    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def save(self, session_id: uuid.UUID, role: str, text: str, source: str) -> Message:
        message = Message(session_id=session_id, role=role, text=text, source=source)
        self._db.add(message)
        await self._db.flush()
        return message

    async def get_history(self, session_id: uuid.UUID, limit: int = 20) -> list[Message]:
        result = await self._db.execute(
            select(Message)
            .where(Message.session_id == session_id)
            .order_by(Message.created_at.desc())
            .limit(limit)
        )
        messages = result.scalars().all()
        return list(reversed(messages))

    async def delete_by_session(self, session_id: uuid.UUID) -> None:
        from sqlalchemy import delete
        await self._db.execute(delete(Message).where(Message.session_id == session_id))
        await self._db.flush()
