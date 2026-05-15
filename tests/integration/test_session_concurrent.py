"""
Тест корректности управления контекстом при параллельной нагрузке
(метрика 3, раздел 2.6 ВКР).

Проверяет, что одновременные запросы от N различных пользователей
получают независимые изолированные сессии и не влияют друг на друга.
"""
import asyncio

import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from unittest.mock import AsyncMock
from sqlalchemy.pool import StaticPool
from sqlalchemy.ext.asyncio import (
    create_async_engine, async_sessionmaker, AsyncSession,
)

from app.db.base import Base
from app.db import session as _sm, message as _mm, task as _tm  # noqa: F401
from app.backend.main import app
from app.backend.api.deps import get_db, get_redis

# StaticPool гарантирует, что все сессии используют одно соединение
# и видят одну и ту же in-memory базу данных — необходимо для concurrent тестов.
TEST_DB_URL = "sqlite+aiosqlite:///:memory:"


# ─────────────────────────── fixtures ───────────────────────────────

@pytest_asyncio.fixture(scope="function")
async def db_engine():
    engine = create_async_engine(
        TEST_DB_URL,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()


@pytest_asyncio.fixture(scope="function")
async def client(db_engine):
    """Каждый запрос получает собственную сессию (concurrent-safe)."""
    mock_redis = AsyncMock()
    mock_redis.enqueue_job = AsyncMock()

    factory = async_sessionmaker(
        db_engine, class_=AsyncSession, expire_on_commit=False
    )

    async def override_db():
        async with factory() as s:
            async with s.begin():
                yield s  # транзакция коммитится при завершении запроса

    async def override_redis():
        yield mock_redis

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_redis] = override_redis

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as c:
        yield c

    app.dependency_overrides.clear()


# ─────────────────────────── helpers ────────────────────────────────

def _msg_payload(user_id: int, msg_id: int, text: str = "привет") -> dict:
    return {
        "telegram_user_id": user_id,
        "telegram_chat_id": user_id,
        "telegram_message_id": msg_id,
        "text": text,
    }


# ─────────────────────────── тесты ──────────────────────────────────

@pytest.mark.asyncio
async def test_ten_concurrent_users_get_unique_sessions(client) -> None:
    """10 одновременных пользователей получают 10 различных session_id."""
    N = 10
    uid_base = 10_000

    async def send(uid: int) -> str:
        r = await client.post("/api/v1/messages", json=_msg_payload(uid, uid))
        assert r.status_code == 200, f"uid={uid}: {r.text}"
        return r.json()["session_id"]

    session_ids = await asyncio.gather(*[send(uid_base + i) for i in range(N)])

    assert len(session_ids) == N
    assert len(set(session_ids)) == N, (
        f"Ожидалось {N} уникальных session_id, "
        f"фактически уникальных: {len(set(session_ids))}"
    )


@pytest.mark.asyncio
async def test_concurrent_requests_all_succeed(client) -> None:
    """Все параллельные запросы от 20 пользователей завершаются успешно."""
    N = 20
    uid_base = 20_000

    async def send(uid: int) -> int:
        r = await client.post("/api/v1/messages", json=_msg_payload(uid, uid))
        return r.status_code

    status_codes = await asyncio.gather(*[send(uid_base + i) for i in range(N)])

    assert all(sc == 200 for sc in status_codes), (
        f"Некоторые запросы завершились с ошибкой: "
        f"{[sc for sc in status_codes if sc != 200]}"
    )


@pytest.mark.asyncio
async def test_mode_isolation_under_concurrent_load(client) -> None:
    """Параллельное переключение режимов не влияет на чужие сессии."""
    uid_a, uid_b, uid_c = 30_001, 30_002, 30_003

    # Создаём сессии
    for uid in (uid_a, uid_b, uid_c):
        r = await client.post("/api/v1/messages", json=_msg_payload(uid, uid))
        assert r.status_code == 200

    # Одновременно меняем режимы A и B
    async def set_mode(uid: int, mode: str) -> dict:
        r = await client.post("/api/v1/sessions/mode", json={
            "telegram_user_id": uid,
            "telegram_chat_id": uid,
            "mode": mode,
        })
        assert r.status_code == 200
        return r.json()

    await asyncio.gather(
        set_mode(uid_a, "copywriter"),
        set_mode(uid_b, "programmer"),
    )

    # Проверяем, что C остался нетронутым (chat — default)
    r_c = await client.get(
        "/api/v1/sessions/status",
        params={"telegram_user_id": uid_c, "telegram_chat_id": uid_c},
    )
    assert r_c.json()["mode"] == "chat"

    # Проверяем, что A и B в своих режимах
    r_a = await client.get(
        "/api/v1/sessions/status",
        params={"telegram_user_id": uid_a, "telegram_chat_id": uid_a},
    )
    r_b = await client.get(
        "/api/v1/sessions/status",
        params={"telegram_user_id": uid_b, "telegram_chat_id": uid_b},
    )
    assert r_a.json()["mode"] == "copywriter"
    assert r_b.json()["mode"] == "programmer"


@pytest.mark.asyncio
async def test_concurrent_resets_do_not_cross_contaminate(client) -> None:
    """Параллельный сброс сессий разных пользователей не влияет на чужие."""
    uids = list(range(40_001, 40_006))

    # Создаём сессии
    sid_map: dict[int, str] = {}
    for uid in uids:
        r = await client.post("/api/v1/messages", json=_msg_payload(uid, uid))
        assert r.status_code == 200
        sid_map[uid] = r.json()["session_id"]

    # Сбрасываем только первые 2 пользователя параллельно
    async def reset(uid: int) -> None:
        r = await client.post("/api/v1/sessions/reset", json={
            "telegram_user_id": uid,
            "telegram_chat_id": uid,
        })
        assert r.status_code == 200

    await asyncio.gather(reset(uids[0]), reset(uids[1]))

    # Остальные 3 пользователя должны сохранить свои сессии
    for uid in uids[2:]:
        r = await client.get(
            "/api/v1/sessions/status",
            params={"telegram_user_id": uid, "telegram_chat_id": uid},
        )
        data = r.json()
        assert data["status"] != "no_active_session", (
            f"Сессия пользователя {uid} была сброшена при сбросе другого пользователя"
        )
        assert data["session_id"] == sid_map[uid], (
            f"session_id пользователя {uid} изменился после чужого сброса"
        )


@pytest.mark.asyncio
async def test_sequential_messages_same_user_same_session(client) -> None:
    """Последовательные сообщения одного пользователя используют одну сессию."""
    uid = 50_001

    r1 = await client.post("/api/v1/messages", json=_msg_payload(uid, 1, "первое"))
    r2 = await client.post("/api/v1/messages", json=_msg_payload(uid, 2, "второе"))
    r3 = await client.post("/api/v1/messages", json=_msg_payload(uid, 3, "третье"))

    assert r1.status_code == r2.status_code == r3.status_code == 200

    sid1 = r1.json()["session_id"]
    sid2 = r2.json()["session_id"]
    sid3 = r3.json()["session_id"]

    assert sid1 == sid2 == sid3, (
        f"Сессии разошлись: {sid1}, {sid2}, {sid3}"
    )
