import pytest
from sqlalchemy.ext.asyncio import (
    create_async_engine,
    async_sessionmaker,
    AsyncSession,
)
from sqlalchemy.pool import StaticPool

from app.backend.services.message_service import MessageService
from app.backend.repositories.task_repository import TaskRepository
from app.backend.worker import jobs
from app.core.constants import AGENT_CHAT, TASK_STATUS_DONE
from app.db.base import Base
from app.db import session as _sm, message as _mm, task as _tm  # noqa: F401
from app.schemas.agent import AgentMeta, AgentResponse


@pytest.mark.asyncio
async def test_worker_binds_saved_trace_id(monkeypatch):
    engine = create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with factory() as db:
        service = MessageService(db)
        _, task_id, trace_id = await service.accept(
            telegram_user_id=11,
            telegram_chat_id=110,
            text="worker trace",
            trace_id="trace-worker-test",
        )
        await db.commit()

    bound_trace_ids: list[str | None] = []

    def fake_bind_trace_id(trace_id_arg=None):
        bound_trace_ids.append(trace_id_arg)
        return trace_id_arg or "generated-trace"

    async def fake_route_with_fallback(**kwargs):
        return AgentResponse(
            agent=AGENT_CHAT,
            reply_text="ok",
            meta=AgentMeta(model="test"),
        )

    monkeypatch.setattr(jobs, "AsyncSessionFactory", factory)
    monkeypatch.setattr(jobs, "bind_trace_id", fake_bind_trace_id)
    monkeypatch.setattr(jobs, "route_with_fallback", fake_route_with_fallback)

    result = await jobs.process_message_job({}, str(task_id))

    assert result == "ok"
    assert "trace-worker-test" in bound_trace_ids

    async with factory() as db:
        task_repo = TaskRepository(db)
        task = await task_repo.get_by_id(task_id)
        assert task is not None
        assert task.trace_id == trace_id
        assert task.status == TASK_STATUS_DONE

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()
