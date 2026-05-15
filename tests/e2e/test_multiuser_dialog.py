"""
E2E-тест: два пользователя одновременно ведут диалог.
Контекст пользователей не должен пересекаться.
"""
import pytest
import pytest_asyncio
from unittest.mock import AsyncMock
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import (
    create_async_engine, async_sessionmaker, AsyncSession
)
from app.db.base import Base
from app.db import session as sm, message as mm, task as tm  # noqa
from app.backend.main import app
from app.backend.api.deps import get_db, get_redis

TEST_DB_URL = "sqlite+aiosqlite:///:memory:"


@pytest_asyncio.fixture(scope="function")
async def test_db():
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


@pytest_asyncio.fixture(scope="function")
async def client(test_db):
    mock_redis = AsyncMock()
    mock_redis.enqueue_job = AsyncMock()

    async def override_db():
        yield test_db

    async def override_redis():
        yield mock_redis

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_redis] = override_redis

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as c:
        yield c

    app.dependency_overrides.clear()


def _msg(user_id: int, chat_id: int, msg_id: int, text: str) -> dict:
    return {
        "telegram_user_id": user_id,
        "telegram_chat_id": chat_id,
        "telegram_message_id": msg_id,
        "text": text,
    }


@pytest.mark.asyncio
async def test_two_users_get_independent_sessions(client):
    r1 = await client.post("/api/v1/messages", json=_msg(1, 101, 1, "Hi u1"))
    r2 = await client.post("/api/v1/messages", json=_msg(2, 102, 2, "Hi u2"))
    assert r1.status_code == 200
    assert r2.status_code == 200
    assert r1.json()["session_id"] != r2.json()["session_id"]


@pytest.mark.asyncio
async def test_mode_change_does_not_affect_other_user(client):
    await client.post("/api/v1/messages", json=_msg(1, 101, 1, "Hi"))
    await client.post("/api/v1/messages", json=_msg(2, 102, 2, "Hi"))

    await client.post(
        "/api/v1/sessions/mode",
        json={"telegram_user_id": 1, "telegram_chat_id": 101, "mode": "copywriter"},
    )

    status1 = await client.get(
        "/api/v1/sessions/status?telegram_user_id=1&telegram_chat_id=101"
    )
    status2 = await client.get(
        "/api/v1/sessions/status?telegram_user_id=2&telegram_chat_id=102"
    )

    assert status1.json()["mode"] == "copywriter"
    assert status2.json()["mode"] == "chat"


@pytest.mark.asyncio
async def test_reset_only_affects_own_session(client):
    await client.post("/api/v1/messages", json=_msg(1, 101, 1, "Hi"))
    await client.post("/api/v1/messages", json=_msg(2, 102, 2, "Hi"))

    status2_before = await client.get(
        "/api/v1/sessions/status?telegram_user_id=2&telegram_chat_id=102"
    )
    session2_id_before = status2_before.json()["session_id"]

    await client.post(
        "/api/v1/sessions/reset",
        json={"telegram_user_id": 1, "telegram_chat_id": 101},
    )

    status2_after = await client.get(
        "/api/v1/sessions/status?telegram_user_id=2&telegram_chat_id=102"
    )
    session2_id_after = status2_after.json()["session_id"]

    assert session2_id_before == session2_id_after


@pytest.mark.asyncio
async def test_new_session_replaces_old_one(client):
    r1 = await client.post("/api/v1/messages", json=_msg(1, 101, 1, "msg1"))
    old_session_id = r1.json()["session_id"]

    await client.post(
        "/api/v1/sessions/new",
        json={"telegram_user_id": 1, "telegram_chat_id": 101},
    )

    r2 = await client.post("/api/v1/messages", json=_msg(1, 101, 2, "msg2"))
    new_session_id = r2.json()["session_id"]

    assert old_session_id != new_session_id
