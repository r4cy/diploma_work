from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message
from app.bot import client as backend

router = Router()

MODE_LABELS = {
    "chat": "Диалоговый агент",
    "copywriter": "Агент-копирайтер",
    "programmer": "Агент-программист",
    "economist": "Агент-экономист",
    "auto": "Авто (умный выбор)",
}


@router.message(Command("status"))
async def cmd_status(message: Message) -> None:
    try:
        data = await backend.get_status(
            telegram_user_id=message.from_user.id,
            telegram_chat_id=message.chat.id,
        )
        if data.get("status") == "no_active_session":
            await message.answer(
                "Активной сессии нет. Отправьте любое сообщение, "
                "чтобы начать."
            )
            return

        mode = data.get("mode", "—")
        label = MODE_LABELS.get(mode, mode)
        session_id = str(data.get("session_id", "—"))
        last_agent = data.get("last_agent") or None
        last_agent_label = MODE_LABELS.get(last_agent, last_agent) if last_agent else "—"

        lines = [
            f"<b>Режим:</b> {label}",
            f"<b>Последний агент:</b> {last_agent_label}",
            f"<b>ID сессии:</b> <code>{session_id[:8]}…</code>",
        ]
        await message.answer("\n".join(lines))
    except Exception:
        await message.answer(
            "Не удалось получить статус. Попробуйте ещё раз."
        )


@router.message(Command("ping"))
async def cmd_ping(message: Message) -> None:
    try:
        client = backend.get_backend_client()
        response = await client.get("/api/v1/health")
        if response.status_code == 200:
            await message.answer("Pong! Сервис доступен.")
        else:
            await message.answer(
                "Сервис отвечает, но вернул неожиданный статус."
            )
    except Exception:
        await message.answer("Сервис недоступен.")
