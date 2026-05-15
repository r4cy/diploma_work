"""
Тест устойчивости к сбоям: восстановление задач после перезапуска воркера
(метрика 5, раздел 2.6 ВКР).

Воркер при старте вызывает on_startup(), которая находит задачи в статусе
RUNNING со временем запуска старше 5 минут и переводит их в FAILED.
Тест проверяет эту механику без Docker — через SQLite in-memory и
прямые вызовы репозитория.
"""
import uuid
import pytest
import pytest_asyncio
from datetime import datetime, timedelta

from sqlalchemy.ext.asyncio import (
    create_async_engine, async_sessionmaker, AsyncSession,
)

from app.db.base import Base
from app.db import session as _sm, message as _mm, task as _tm  # noqa: F401
from app.db.session import Session
from app.db.task import Task
from app.backend.repositories.task_repository import TaskRepository
from app.core.constants import (
    AGENT_CHAT,
    SESSION_STATUS_ACTIVE,
    TASK_STATUS_QUEUED,
    TASK_STATUS_RUNNING,
    TASK_STATUS_DONE,
    TASK_STATUS_FAILED,
)

TEST_DB_URL = "sqlite+aiosqlite:///:memory:"


# ─────────────────────────── fixtures ───────────────────────────────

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


# ─────────────────────────── helpers ────────────────────────────────

async def _create_session(db: AsyncSession) -> Session:
    s = Session(
        telegram_user_id=int(uuid.uuid4().int % 10**9),
        telegram_chat_id=int(uuid.uuid4().int % 10**9),
        mode=AGENT_CHAT,
        status=SESSION_STATUS_ACTIVE,
    )
    db.add(s)
    await db.flush()
    return s


async def _create_running_task(
    db: AsyncSession,
    session_id: uuid.UUID,
    age_minutes: int = 10,
) -> Task:
    t = Task(
        session_id=session_id,
        agent_name=AGENT_CHAT,
        status=TASK_STATUS_RUNNING,
        request_text="тест",
        started_at=datetime.utcnow() - timedelta(minutes=age_minutes),
    )
    db.add(t)
    await db.flush()
    return t


async def _simulate_on_startup(db: AsyncSession, minutes: int = 5) -> int:
    """Повторяет логику worker.on_startup() в тестовой среде."""
    task_repo = TaskRepository(db)
    stuck = await task_repo.get_stuck_running(minutes=minutes)
    for task in stuck:
        await task_repo.mark_failed(task, "recovered: worker restarted")
    if stuck:
        await db.commit()
    return len(stuck)


# ─────────────────────────── тесты ──────────────────────────────────

@pytest.mark.asyncio
async def test_stuck_running_task_is_recovered(db: AsyncSession) -> None:
    """Задача в RUNNING-статусе старше порога переводится в FAILED."""
    sess = await _create_session(db)
    task = await _create_running_task(db, sess.id, age_minutes=10)

    recovered = await _simulate_on_startup(db, minutes=5)

    assert recovered == 1

    task_repo = TaskRepository(db)
    refreshed = await task_repo.get_by_id(task.id)
    assert refreshed is not None
    assert refreshed.status == TASK_STATUS_FAILED
    assert "recovered" in refreshed.error_message
    assert refreshed.finished_at is not None


@pytest.mark.asyncio
async def test_recent_running_task_is_not_recovered(db: AsyncSession) -> None:
    """Задача в RUNNING-статусе, запущенная недавно, не затрагивается."""
    sess = await _create_session(db)
    task = await _create_running_task(db, sess.id, age_minutes=2)

    recovered = await _simulate_on_startup(db, minutes=5)

    assert recovered == 0

    task_repo = TaskRepository(db)
    refreshed = await task_repo.get_by_id(task.id)
    assert refreshed.status == TASK_STATUS_RUNNING


@pytest.mark.asyncio
async def test_only_running_tasks_are_recovered(db: AsyncSession) -> None:
    """Задачи в других статусах (QUEUED, DONE) не затрагиваются."""
    sess = await _create_session(db)

    # QUEUED-задача без started_at
    queued = Task(
        session_id=sess.id,
        agent_name=AGENT_CHAT,
        status=TASK_STATUS_QUEUED,
        request_text="queued",
    )
    db.add(queued)

    # DONE-задача с давним started_at
    done = Task(
        session_id=sess.id,
        agent_name=AGENT_CHAT,
        status=TASK_STATUS_DONE,
        request_text="done",
        started_at=datetime.utcnow() - timedelta(minutes=20),
        finished_at=datetime.utcnow() - timedelta(minutes=15),
    )
    db.add(done)

    # Реально застрявшая RUNNING-задача
    stuck = await _create_running_task(db, sess.id, age_minutes=10)

    await db.flush()

    recovered = await _simulate_on_startup(db, minutes=5)

    assert recovered == 1

    task_repo = TaskRepository(db)
    assert (await task_repo.get_by_id(queued.id)).status == TASK_STATUS_QUEUED
    assert (await task_repo.get_by_id(done.id)).status == TASK_STATUS_DONE
    assert (await task_repo.get_by_id(stuck.id)).status == TASK_STATUS_FAILED


@pytest.mark.asyncio
async def test_multiple_stuck_tasks_all_recovered(db: AsyncSession) -> None:
    """Все застрявшие задачи (N=5) переводятся в FAILED за один вызов."""
    sess = await _create_session(db)
    tasks = [
        await _create_running_task(db, sess.id, age_minutes=10 + i)
        for i in range(5)
    ]

    recovered = await _simulate_on_startup(db, minutes=5)

    assert recovered == 5

    task_repo = TaskRepository(db)
    for t in tasks:
        refreshed = await task_repo.get_by_id(t.id)
        assert refreshed.status == TASK_STATUS_FAILED
        assert "recovered: worker restarted" == refreshed.error_message


@pytest.mark.asyncio
async def test_recovery_error_message_is_correct(db: AsyncSession) -> None:
    """Сообщение об ошибке содержит строку 'recovered: worker restarted'."""
    sess = await _create_session(db)
    task = await _create_running_task(db, sess.id, age_minutes=15)

    await _simulate_on_startup(db, minutes=5)

    task_repo = TaskRepository(db)
    refreshed = await task_repo.get_by_id(task.id)
    assert refreshed.error_message == "recovered: worker restarted"


@pytest.mark.asyncio
async def test_no_tasks_returns_zero(db: AsyncSession) -> None:
    """При отсутствии застрявших задач on_startup возвращает 0."""
    recovered = await _simulate_on_startup(db, minutes=5)
    assert recovered == 0
