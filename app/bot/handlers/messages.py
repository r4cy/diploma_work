import asyncio
from aiogram import Router, F
from aiogram.types import Message
from app.bot import client as backend
from app.core.logging import get_logger

router = Router()
logger = get_logger(__name__)

POLL_INTERVAL = 0.5
POLL_MAX_ATTEMPTS = 120  # итого до 60 секунд ожидания
ERROR_TEXT = "Не удалось обработать запрос. Попробуйте ещё раз."


@router.message(F.text)
async def handle_text_message(message: Message) -> None:
    user_id = message.from_user.id
    chat_id = message.chat.id
    msg_id = message.message_id

    logger.info("bot_message_received", user_id=user_id, chat_id=chat_id)

    try:
        data = await backend.post_message(
            telegram_user_id=user_id,
            telegram_chat_id=chat_id,
            telegram_message_id=msg_id,
            text=message.text,
        )
    except asyncio.CancelledError:
        raise
    except Exception as exc:
        logger.error("bot_backend_error", error=str(exc))
        await message.answer(ERROR_TEXT)
        return

    task_id = data.get("task_id")
    if not task_id:
        await message.answer(ERROR_TEXT)
        return

    reply_text = await _wait_for_result(task_id)
    if reply_text:
        await message.answer(reply_text)
    else:
        await message.answer(ERROR_TEXT)


async def _wait_for_result(task_id: str) -> str | None:
    for _ in range(POLL_MAX_ATTEMPTS):
        try:
            await asyncio.sleep(POLL_INTERVAL)
        except asyncio.CancelledError:
            # бот завершается — прерываем опрос без шума
            return None
        try:
            task_data = await backend.poll_task(task_id)
            status = task_data.get("status")
            if status == "done":
                return task_data.get("response_text")
            if status == "failed":
                return None
        except asyncio.CancelledError:
            return None
        except Exception:
            pass
    return None
