from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

router = Router()

HELP_TEXT = (
    "Список команд:\n\n"
    "/start — начало работы\n"
    "/help — эта справка\n\n"
    "Режимы агентов:\n"
    "/mode_chat — диалоговый агент\n"
    "/mode_copywriter — агент-копирайтер\n"
    "/mode_programmer — агент-программист\n"
    "/mode_economist — агент-экономист\n"
    "/mode_auto — умный выбор агента по теме сообщения\n\n"
    "Управление сессией:\n"
    "/new — начать новую сессию\n"
    "/reset — очистить контекст текущей сессии\n"
    "/status — показать текущий режим и агента\n"
    "/ping — проверка доступности сервиса\n"
)


@router.message(Command("help"))
async def cmd_help(message: Message) -> None:
    await message.answer(HELP_TEXT)
