import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import (
    create_async_engine, async_sessionmaker, AsyncSession
)
from app.db.base import Base
from app.db import session as sm, message as mm, task as tm  # noqa
from app.backend.services.message_service import MessageService
from app.backend.repositories.task_repository import TaskRepository
from app.backend.repositories.message_repository import MessageRepository
from app.core.constants import (
    TASK_STATUS_QUEUED, TASK_STATUS_DONE, MESSAGE_ROLE_USER
)

TEST_DB_URL = "sqlite+aiosqlite:///:memory:"


@pytest_asyncio.fixture(scope="function")
async def db():
    engine = create_async_engine(TEST_DB_URL)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(
        engine, class_=AsyncSession, expire_on_commit=False
    )
    async with factory() as s:
        yield s
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()


@pytest.mark.asyncio
async def test_message_accept_creates_session_and_task(db):
    service = MessageService(db)
    session_id, task_id, trace_id = await service.accept(
        telegram_user_id=1,
        telegram_chat_id=100,
        text="Test message",
        trace_id="trace-test-message-flow",
    )
    assert session_id is not None
    assert task_id is not None
    assert trace_id == "trace-test-message-flow"

    task_repo = TaskRepository(db)
    task = await task_repo.get_by_id(task_id)
    assert task is not None
    assert task.status == TASK_STATUS_QUEUED
    assert task.request_text == "Test message"
    assert task.trace_id == "trace-test-message-flow"


@pytest.mark.asyncio
async def test_message_saves_to_history(db):
    service = MessageService(db)
    session_id, _, _ = await service.accept(
        telegram_user_id=2,
        telegram_chat_id=200,
        text="Hello history",
    )
    msg_repo = MessageRepository(db)
    history = await msg_repo.get_history(session_id)
    assert len(history) == 1
    assert history[0].role == MESSAGE_ROLE_USER
    assert history[0].text == "Hello history"


@pytest.mark.asyncio
async def test_task_lifecycle(db):
    service = MessageService(db)
    _, task_id, _ = await service.accept(1, 100, "Test")

    task_repo = TaskRepository(db)
    task = await task_repo.get_by_id(task_id)

    await task_repo.mark_running(task)
    assert task.status == "running"
    assert task.started_at is not None

    await task_repo.mark_done(task, "AI response")
    assert task.status == TASK_STATUS_DONE
    assert task.response_text == "AI response"
    assert task.finished_at is not None
