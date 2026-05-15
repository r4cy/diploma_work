import uuid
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
from app.backend.repositories.task_repository import TaskRepository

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


@pytest.mark.asyncio
async def test_health_check(client):
    response = await client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


@pytest.mark.asyncio
async def test_post_message_creates_task(client):
    response = await client.post(
        "/api/v1/messages",
        json={
            "telegram_user_id": 1,
            "telegram_chat_id": 100,
            "telegram_message_id": 42,
            "text": "Hello, AI!",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "accepted"
    assert "task_id" in data
    assert "session_id" in data
    assert "trace_id" in data


@pytest.mark.asyncio
async def test_post_message_persists_trace_id(client, test_db):
    response = await client.post(
        "/api/v1/messages",
        json={
            "telegram_user_id": 7,
            "telegram_chat_id": 700,
            "telegram_message_id": 99,
            "text": "Trace me",
            "trace_id": "trace-api-test",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["trace_id"] == "trace-api-test"

    task_repo = TaskRepository(test_db)
    task = await task_repo.get_by_id(uuid.UUID(data["task_id"]))
    assert task is not None
    assert task.trace_id == "trace-api-test"


@pytest.mark.asyncio
async def test_session_status_no_session(client):
    response = await client.get(
        "/api/v1/sessions/status?telegram_user_id=999&telegram_chat_id=999"
    )
    assert response.status_code == 200
    assert response.json()["status"] == "no_active_session"


@pytest.mark.asyncio
async def test_session_mode_change(client):
    await client.post(
        "/api/v1/messages",
        json={
            "telegram_user_id": 1, "telegram_chat_id": 100,
            "telegram_message_id": 1, "text": "Hi",
        },
    )
    response = await client.post(
        "/api/v1/sessions/mode",
        json={
            "telegram_user_id": 1,
            "telegram_chat_id": 100,
            "mode": "copywriter",
        },
    )
    assert response.status_code == 200
    assert response.json()["mode"] == "copywriter"


@pytest.mark.asyncio
async def test_session_mode_invalid(client):
    response = await client.post(
        "/api/v1/sessions/mode",
        json={
            "telegram_user_id": 1,
            "telegram_chat_id": 100,
            "mode": "invalid_mode",
        },
    )
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_session_reset(client):
    await client.post(
        "/api/v1/messages",
        json={
            "telegram_user_id": 1, "telegram_chat_id": 100,
            "telegram_message_id": 1, "text": "Hi",
        },
    )
    response = await client.post(
        "/api/v1/sessions/reset",
        json={"telegram_user_id": 1, "telegram_chat_id": 100},
    )
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_task_not_found(client):
    response = await client.get(f"/api/v1/tasks/{uuid.uuid4()}")
    assert response.status_code == 404
