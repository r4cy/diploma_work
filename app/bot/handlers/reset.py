from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message
from app.bot import client as backend

router = Router()


@router.message(Command("reset"))
async def cmd_reset(message: Message) -> None:
    try:
        await backend.reset_session(
            telegram_user_id=message.from_user.id,
            telegram_chat_id=message.chat.id,
        )
        await message.answer("Контекст очищен. Начинаем сначала!")
    except Exception:
        await message.answer("Не удалось сбросить контекст. Попробуйте ещё раз.")


@router.message(Command("new"))
async def cmd_new(message: Message) -> None:
    try:
        await backend.new_session(
            telegram_user_id=message.from_user.id,
            telegram_chat_id=message.chat.id,
        )
        await message.answer("Новая сессия создана!")
    except Exception:
        await message.answer("Не удалось создать новую сессию. Попробуйте ещё раз.")
