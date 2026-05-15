import uuid
import httpx
from app.core.config import settings
from app.core.constants import PLATFORM_TELEGRAM
from app.core.logging import get_logger

logger = get_logger(__name__)

_client: httpx.AsyncClient | None = None


def get_backend_client() -> httpx.AsyncClient:
    global _client
    if _client is None or _client.is_closed:
        _client = httpx.AsyncClient(
            base_url=settings.backend_url, timeout=30.0
        )
    return _client


async def close_backend_client() -> None:
    global _client
    if _client and not _client.is_closed:
        await _client.aclose()


async def post_message(
    telegram_user_id: int,
    telegram_chat_id: int,
    telegram_message_id: int,
    text: str,
    platform: str = PLATFORM_TELEGRAM,
    trace_id: str | None = None,
) -> dict:
    client = get_backend_client()
    trace_id = trace_id or f"bot-{uuid.uuid4()}"
    response = await client.post(
        "/api/v1/messages",
        json={
            "platform": platform,
            "telegram_user_id": telegram_user_id,
            "telegram_chat_id": telegram_chat_id,
            "telegram_message_id": telegram_message_id,
            "text": text,
            "trace_id": trace_id,
        },
    )
    response.raise_for_status()
    return response.json()


async def reset_session(
    telegram_user_id: int,
    telegram_chat_id: int,
    platform: str = PLATFORM_TELEGRAM,
) -> dict:
    client = get_backend_client()
    response = await client.post(
        "/api/v1/sessions/reset",
        json={
            "platform": platform,
            "telegram_user_id": telegram_user_id,
            "telegram_chat_id": telegram_chat_id,
        },
    )
    response.raise_for_status()
    return response.json()


async def new_session(
    telegram_user_id: int,
    telegram_chat_id: int,
    platform: str = PLATFORM_TELEGRAM,
) -> dict:
    client = get_backend_client()
    response = await client.post(
        "/api/v1/sessions/new",
        json={
            "platform": platform,
            "telegram_user_id": telegram_user_id,
            "telegram_chat_id": telegram_chat_id,
        },
    )
    response.raise_for_status()
    return response.json()


async def set_mode(
    telegram_user_id: int,
    telegram_chat_id: int,
    mode: str,
    platform: str = PLATFORM_TELEGRAM,
) -> dict:
    client = get_backend_client()
    response = await client.post(
        "/api/v1/sessions/mode",
        json={
            "platform": platform,
            "telegram_user_id": telegram_user_id,
            "telegram_chat_id": telegram_chat_id,
            "mode": mode,
        },
    )
    response.raise_for_status()
    return response.json()


async def get_status(
    telegram_user_id: int,
    telegram_chat_id: int,
    platform: str = PLATFORM_TELEGRAM,
) -> dict:
    client = get_backend_client()
    response = await client.get(
        "/api/v1/sessions/status",
        params={
            "platform": platform,
            "telegram_user_id": telegram_user_id,
            "telegram_chat_id": telegram_chat_id,
        },
    )
    response.raise_for_status()
    return response.json()


async def poll_task(task_id: str) -> dict:
    client = get_backend_client()
    response = await client.get(f"/api/v1/tasks/{task_id}")
    response.raise_for_status()
    return response.json()
