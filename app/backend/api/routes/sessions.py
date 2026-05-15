from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.backend.api.deps import get_db
from app.backend.services.session_service import SessionService
from app.schemas.session import (
    SessionRead, SessionModeUpdate, SessionResetRequest
)
from app.core.constants import PLATFORM_TELEGRAM
from app.core.logging import get_logger

router = APIRouter()
logger = get_logger(__name__)

MODE_LABELS = {
    "chat": "Диалоговый агент",
    "copywriter": "Агент-копирайтер",
    "programmer": "Агент-программист",
    "economist": "Агент-экономист",
}


@router.post("/sessions/reset", response_model=SessionRead)
async def reset_session(
    body: SessionResetRequest,
    db: AsyncSession = Depends(get_db),
) -> SessionRead:
    service = SessionService(db)
    session = await service.reset(
        body.telegram_user_id, body.telegram_chat_id, body.platform
    )
    logger.info("session_reset", session_id=str(session.id))
    return SessionRead.model_validate(session)


@router.post("/sessions/new", response_model=SessionRead)
async def new_session(
    body: SessionResetRequest,
    db: AsyncSession = Depends(get_db),
) -> SessionRead:
    service = SessionService(db)
    session = await service.new_session(
        body.telegram_user_id, body.telegram_chat_id, body.platform
    )
    logger.info("session_created", session_id=str(session.id))
    return SessionRead.model_validate(session)


@router.post("/sessions/mode", response_model=SessionRead)
async def set_mode(
    body: SessionModeUpdate,
    db: AsyncSession = Depends(get_db),
) -> SessionRead:
    service = SessionService(db)
    try:
        session = await service.set_mode(
            body.telegram_user_id,
            body.telegram_chat_id,
            body.mode,
            body.platform,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    logger.info(
        "mode_changed", session_id=str(session.id), mode=body.mode
    )
    return SessionRead.model_validate(session)


@router.get("/sessions/status")
async def get_status(
    telegram_user_id: int,
    telegram_chat_id: int,
    platform: str = PLATFORM_TELEGRAM,
    db: AsyncSession = Depends(get_db),
) -> dict:
    service = SessionService(db)
    session = await service.get_status(
        telegram_user_id, telegram_chat_id, platform
    )
    if session is None:
        return {"status": "no_active_session"}
    return {
        "session_id": str(session.id),
        "platform": session.platform,
        "mode": session.mode,
        "mode_label": MODE_LABELS.get(session.mode, session.mode),
        "status": session.status,
        "last_agent": session.last_agent,
        "last_activity_at": (
            session.last_activity_at.isoformat()
            if session.last_activity_at else None
        ),
    }
