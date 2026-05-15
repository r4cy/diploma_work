from aiogram import Router
from aiogram.filters import CommandStart
from aiogram.types import Message

router = Router()

WELCOME_TEXT = (
    "Привет! Я AI-ассистент с поддержкой нескольких режимов работы.\n\n"
    "Доступные агенты:\n"
    "/mode_chat — диалоговый агент (общие вопросы)\n"
    "/mode_copywriter — копирайтер (тексты, слоганы, рерайт)\n"
    "/mode_programmer — программист (код, отладка, архитектура)\n"
    "/mode_economist — экономист (финансы, анализ, расчёты)\n"
    "/mode_auto — умный выбор агента по теме сообщения\n\n"
    "Управление сессией:\n"
    "/new — новая сессия\n"
    "/reset — очистить контекст\n"
    "/status — текущий режим\n"
    "/ping — проверка связи\n"
    "/help — справка\n\n"
    "Просто напишите сообщение, чтобы начать!"
)


@router.message(CommandStart())
async def cmd_start(message: Message) -> None:
    await message.answer(WELCOME_TEXT)
