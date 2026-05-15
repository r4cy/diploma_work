import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import (
    create_async_engine, async_sessionmaker, AsyncSession
)
from app.db.base import Base
from app.db import session as session_model, message as message_model  # noqa
from app.db import task as task_model  # noqa
from app.backend.services.session_service import SessionService
from app.core.constants import (
    SESSION_STATUS_ACTIVE, AGENT_CHAT, AGENT_COPYWRITER
)

TEST_DB_URL = "sqlite+aiosqlite:///:memory:"


@pytest_asyncio.fixture(scope="function")
async def db():
    engine = create_async_engine(TEST_DB_URL, echo=False)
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
async def test_get_or_create_creates_new_session(db):
    service = SessionService(db)
    session = await service.get_or_create(
        telegram_user_id=100, telegram_chat_id=200
    )
    assert session is not None
    assert session.telegram_user_id == 100
    assert session.status == SESSION_STATUS_ACTIVE
    assert session.mode == AGENT_CHAT


@pytest.mark.asyncio
async def test_get_or_create_returns_existing_session(db):
    service = SessionService(db)
    session1 = await service.get_or_create(
        telegram_user_id=100, telegram_chat_id=200
    )
    session2 = await service.get_or_create(
        telegram_user_id=100, telegram_chat_id=200
    )
    assert session1.id == session2.id


@pytest.mark.asyncio
async def test_set_mode_changes_mode(db):
    service = SessionService(db)
    await service.get_or_create(telegram_user_id=100, telegram_chat_id=200)
    session = await service.set_mode(100, 200, AGENT_COPYWRITER)
    assert session.mode == AGENT_COPYWRITER


@pytest.mark.asyncio
async def test_set_mode_raises_for_unknown_mode(db):
    service = SessionService(db)
    await service.get_or_create(telegram_user_id=100, telegram_chat_id=200)
    with pytest.raises(ValueError):
        await service.set_mode(100, 200, "unknown_mode")


@pytest.mark.asyncio
async def test_reset_creates_new_session(db):
    service = SessionService(db)
    old = await service.get_or_create(100, 200)
    new = await service.reset(100, 200)
    assert old.id != new.id
    assert new.status == SESSION_STATUS_ACTIVE


@pytest.mark.asyncio
async def test_get_status_returns_none_when_no_session(db):
    service = SessionService(db)
    result = await service.get_status(999, 999)
    assert result is None
