from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from arq.connections import ArqRedis
from app.core.logging import bind_trace_id
from app.backend.api.deps import get_db, get_redis
from app.backend.services.message_service import MessageService
from app.schemas.message import IncomingMessage, MessageAccepted
from app.core.logging import get_logger

router = APIRouter()
logger = get_logger(__name__)


@router.post("/messages", response_model=MessageAccepted)
async def receive_message(
    body: IncomingMessage,
    db: AsyncSession = Depends(get_db),
    redis: ArqRedis = Depends(get_redis),
) -> MessageAccepted:
    trace_id = bind_trace_id(body.trace_id)
    logger.info(
        "message_received",
        trace_id=trace_id,
        platform=body.platform,
        telegram_user_id=body.telegram_user_id,
        telegram_chat_id=body.telegram_chat_id,
    )

    service = MessageService(db)
    session_id, task_id, trace_id = await service.accept(
        telegram_user_id=body.telegram_user_id,
        telegram_chat_id=body.telegram_chat_id,
        text=body.text,
        platform=body.platform,
        trace_id=trace_id,
    )
    await db.commit()

    await redis.enqueue_job("process_message_job", str(task_id))
    logger.info(
        "task_enqueued",
        trace_id=trace_id,
        task_id=str(task_id),
        session_id=str(session_id),
    )

    return MessageAccepted(session_id=session_id, task_id=task_id, trace_id=trace_id)
