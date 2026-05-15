import asyncio
from aiogram import Bot, Dispatcher
from aiogram.enums import ParseMode
from aiogram.client.default import DefaultBotProperties
from aiogram.client.session.aiohttp import AiohttpSession
from app.bot.handlers import start
from app.bot.handlers import help as help_handler
from app.bot.handlers import mode, reset, status, messages
from app.bot.client import close_backend_client
from app.core.config import settings
from app.core.logging import configure_logging, get_logger

configure_logging()
logger = get_logger(__name__)


def _make_session() -> AiohttpSession:
    proxy = settings.bot_proxy or None
    if proxy:
        logger.info("bot_using_proxy", proxy=proxy)
    return AiohttpSession(proxy=proxy)


async def main() -> None:
    bot = Bot(
        token=settings.bot_token,
        session=_make_session(),
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = Dispatcher()

    dp.include_router(start.router)
    dp.include_router(help_handler.router)
    dp.include_router(mode.router)
    dp.include_router(reset.router)
    dp.include_router(status.router)
    dp.include_router(messages.router)

    logger.info("bot_starting")
    try:
        await dp.start_polling(bot, allowed_updates=["message"])
    except asyncio.CancelledError:
        # нормальное завершение по Ctrl+C — не выводим трейс
        pass
    finally:
        logger.info("bot_stopping")
        await close_backend_client()
        await bot.session.close()
        logger.info("bot_stopped")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        # asyncio.run() пробрасывает KeyboardInterrupt после отмены задач —
        # ловим здесь чтобы не выводить traceback пользователю
        pass
