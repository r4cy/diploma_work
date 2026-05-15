"""
VK Messenger adapter — stub implementation.

Shows how to connect a second platform without touching the backend or
agent layers. Replace the stub methods with real VK Bot API calls:
  pip install vkbottle
  https://vkbottle.rtfd.io/
"""
from app.bot.adapters.base import BaseMessengerAdapter
from app.core.constants import PLATFORM_VK
from app.core.logging import get_logger

logger = get_logger(__name__)


class VKAdapter(BaseMessengerAdapter):
    platform_name = PLATFORM_VK

    async def start(self) -> None:
        # TODO: initialise vkbottle.Bot(token=settings.vk_token)
        # and register message handler that calls backend.post_message(
        #   platform=PLATFORM_VK, user_id=..., chat_id=..., text=...
        # )
        logger.info("vk_adapter_start_stub")

    async def send_message(self, chat_id: int, text: str) -> None:
        # TODO: await bot.api.messages.send(peer_id=chat_id, message=text)
        logger.info("vk_adapter_send_stub", chat_id=chat_id)

    async def stop(self) -> None:
        logger.info("vk_adapter_stop_stub")
