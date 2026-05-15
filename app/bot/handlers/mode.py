from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message
from app.bot import client as backend
from app.core.constants import AVAILABLE_AGENTS

router = Router()

MODE_LABELS = {
    "chat": "Диалоговый агент",
    "copywriter": "Агент-копирайтер",
    "programmer": "Агент-программист",
    "economist": "Агент-экономист",
    "auto": "Авто (умный выбор агента)",
}


async def _switch_mode(message: Message, mode: str) -> None:
    try:
        await backend.set_mode(
            telegram_user_id=message.from_user.id,
            telegram_chat_id=message.chat.id,
            mode=mode,
        )
        label = MODE_LABELS.get(mode, mode)
        await message.answer(f"Режим переключён: {label}")
    except Exception:
        await message.answer(
            "Не удалось переключить режим. Попробуйте ещё раз."
        )


# /mode_chat, /mode_copywriter, /mode_programmer, /mode_economist
@router.message(Command("mode_chat"))
async def cmd_mode_chat(message: Message) -> None:
    await _switch_mode(message, "chat")


@router.message(Command("mode_copywriter"))
async def cmd_mode_copywriter(message: Message) -> None:
    await _switch_mode(message, "copywriter")


@router.message(Command("mode_programmer"))
async def cmd_mode_programmer(message: Message) -> None:
    await _switch_mode(message, "programmer")


@router.message(Command("mode_economist"))
async def cmd_mode_economist(message: Message) -> None:
    await _switch_mode(message, "economist")


@router.message(Command("mode_auto"))
async def cmd_mode_auto(message: Message) -> None:
    await _switch_mode(message, "auto")


# /mode [название] — текстовая форма для обратной совместимости
@router.message(Command("mode"))
async def cmd_mode(message: Message) -> None:
    args = (message.text or "").split(maxsplit=1)
    if len(args) < 2:
        modes = " | ".join(f"/mode_{m}" for m in AVAILABLE_AGENTS)
        await message.answer(f"Выберите режим:\n{modes}")
        return

    mode = args[1].strip().split()[0].lower()
    if mode not in AVAILABLE_AGENTS:
        modes = " | ".join(f"/mode_{m}" for m in AVAILABLE_AGENTS)
        await message.answer(
            f"Неизвестный режим '{mode}'.\nДоступные:\n{modes}"
        )
        return

    await _switch_mode(message, mode)
