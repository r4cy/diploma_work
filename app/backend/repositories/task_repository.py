import uuid
from datetime import datetime, timedelta
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.task import Task
from app.core.constants import TASK_STATUS_QUEUED, TASK_STATUS_RUNNING, TASK_STATUS_DONE, TASK_STATUS_FAILED


class TaskRepository:
    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def create(
        self,
        session_id: uuid.UUID,
        agent_name: str,
        request_text: str,
        trace_id: str | None = None,
    ) -> Task:
        task = Task(
            session_id=session_id,
            agent_name=agent_name,
            status=TASK_STATUS_QUEUED,
            request_text=request_text,
            trace_id=trace_id,
        )
        self._db.add(task)
        await self._db.flush()
        return task

    async def get_by_id(self, task_id: uuid.UUID) -> Task | None:
        result = await self._db.execute(select(Task).where(Task.id == task_id))
        return result.scalar_one_or_none()

    async def mark_running(self, task: Task) -> None:
        task.status = TASK_STATUS_RUNNING
        task.started_at = datetime.utcnow()
        await self._db.flush()

    async def mark_done(self, task: Task, response_text: str) -> None:
        task.status = TASK_STATUS_DONE
        task.response_text = response_text
        task.finished_at = datetime.utcnow()
        await self._db.flush()

    async def mark_failed(self, task: Task, error_message: str) -> None:
        task.status = TASK_STATUS_FAILED
        task.error_message = error_message
        task.finished_at = datetime.utcnow()
        await self._db.flush()

    async def get_stuck_running(self, minutes: int = 5) -> list[Task]:
        cutoff = datetime.utcnow() - timedelta(minutes=minutes)
        result = await self._db.execute(
            select(Task).where(
                Task.status == TASK_STATUS_RUNNING,
                Task.started_at < cutoff,
            )
        )
        return list(result.scalars().all())
