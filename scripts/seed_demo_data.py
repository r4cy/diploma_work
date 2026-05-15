"""Seed demo sessions and messages for demonstration purposes."""
import asyncio
import uuid
from datetime import datetime, timezone
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from app.core.config import settings
from app.db.session import Session
from app.db.message import Message


async def seed() -> None:
    engine = create_async_engine(settings.database_url)
    factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with factory() as db:
        async with db.begin():
            for user_id, chat_id, mode in [
                (100001, 100001, "chat"),
                (100002, 100002, "copywriter"),
            ]:
                session = Session(
                    telegram_user_id=user_id,
                    telegram_chat_id=chat_id,
                    mode=mode,
                    status="active",
                )
                db.add(session)
                await db.flush()

                db.add(Message(
                    session_id=session.id,
                    role="user",
                    text="Привет! Расскажи о себе.",
                    source="telegram",
                ))
                db.add(Message(
                    session_id=session.id,
                    role="assistant",
                    text="Привет! Я AI-ассистент. Чем могу помочь?",
                    source="agent",
                ))

    await engine.dispose()
    print("Demo data seeded successfully.")


if __name__ == "__main__":
    asyncio.run(seed())
