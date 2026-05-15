import asyncio
import uuid
from app.db.engine import AsyncSessionFactory
from app.backend.repositories.task_repository import TaskRepository
from app.backend.repositories.session_repository import SessionRepository
from app.backend.repositories.message_repository import MessageRepository
from app.backend.services.session_service import SessionService
from app.backend.services.routing_service import route_with_fallback
from app.core.constants import MESSAGE_ROLE_ASSISTANT, MESSAGE_SOURCE_AGENT
from app.core.logging import get_logger, bind_trace_id

logger = get_logger(__name__)


async def process_message_job(ctx: dict, task_id: str) -> str:
    task_uuid = uuid.UUID(task_id)

    async with AsyncSessionFactory() as db:
        task_repo = TaskRepository(db)
        session_repo = SessionRepository(db)
        message_repo = MessageRepository(db)
        session_service = SessionService(db)

        # Guard against race: HTTP handler may not have committed yet
        task = await task_repo.get_by_id(task_uuid)
        if task is None:
            await asyncio.sleep(0.5)
            task = await task_repo.get_by_id(task_uuid)
        if task is None:
            trace_id = bind_trace_id()
            logger.error("job_task_not_found", task_id=task_id)
            return "error: task not found"

        trace_id = bind_trace_id(task.trace_id)
        logger.info("job_started", task_id=task_id, trace_id=trace_id)

        await task_repo.mark_running(task)
        await db.commit()

        session = await session_repo.get_by_id(task.session_id)
        if session is None:
            await task_repo.mark_failed(task, "session not found")
            await db.commit()
            return "error: session not found"

        session_context = await session_service.get_context(session.id)
        session_context["last_agent"] = session.last_agent

        try:
            agent_response = await route_with_fallback(
                session_id=session.id,
                mode=session.mode,
                message_text=task.request_text,
                session_context=session_context,
            )
        except Exception as exc:
            logger.error("job_agent_error", task_id=task_id, error=str(exc))
            await task_repo.mark_failed(task, str(exc))
            await session_repo.update_last_activity(session)
            await db.commit()
            return "error"

        reply_text = agent_response.reply_text
        actual_agent = agent_response.agent

        await task_repo.mark_done(task, reply_text)
        await message_repo.save(
            session_id=session.id,
            role=MESSAGE_ROLE_ASSISTANT,
            text=reply_text,
            source=MESSAGE_SOURCE_AGENT,
        )
        await session_repo.update_last_activity(session)
        await session_repo.update_last_agent(session, actual_agent)
        await db.commit()

        logger.info(
            "job_completed",
            task_id=task_id,
            agent=actual_agent,
            fallback_used=agent_response.meta.fallback_used,
            route_reason=agent_response.meta.route_reason,
        )
        return reply_text
