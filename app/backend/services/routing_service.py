import uuid
from app.agents.router import router as agent_router
from app.core.constants import AGENT_CHAT
from app.core.logging import get_logger
from app.schemas.agent import AgentResponse

logger = get_logger(__name__)


async def route_and_process(
    session_id: uuid.UUID,
    mode: str,
    message_text: str,
    session_context: dict,
) -> AgentResponse:
    logger.info("routing_request", session_id=str(session_id), mode=mode)
    response = await agent_router.route(
        mode=mode,
        message_text=message_text,
        session_context=session_context,
    )
    logger.info(
        "routing_done",
        session_id=str(session_id),
        agent=response.agent,
        route_reason=response.meta.route_reason,
        fallback_used=response.meta.fallback_used,
        tokens_in=response.meta.tokens_in,
        tokens_out=response.meta.tokens_out,
    )
    return response


async def route_with_fallback(
    session_id: uuid.UUID,
    mode: str,
    message_text: str,
    session_context: dict,
) -> AgentResponse:
    """Route message; on specialist failure, retry with chat agent."""
    try:
        return await route_and_process(session_id, mode, message_text, session_context)
    except Exception as exc:
        if mode == AGENT_CHAT:
            raise
        logger.warning(
            "routing_fallback",
            session_id=str(session_id),
            failed_mode=mode,
            error=str(exc),
        )
        response = await route_and_process(
            session_id, AGENT_CHAT, message_text, session_context
        )
        response.meta.fallback_used = True
        return response
