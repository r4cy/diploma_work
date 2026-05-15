from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class AdapterMessage:
    """Platform-agnostic incoming message."""
    platform: str
    user_id: int
    chat_id: int
    message_id: int
    text: str


class BaseMessengerAdapter(ABC):
    """
    Abstract transport adapter.

    To add a new messenger (VK, MaxMessenger, WhatsApp, etc.) implement
    this interface and pass platform_name to all backend API calls.
    The backend and agent layers require zero changes.
    """

    platform_name: str

    @abstractmethod
    async def start(self) -> None:
        """Start polling or webhook listener."""
        ...

    @abstractmethod
    async def send_message(self, chat_id: int, text: str) -> None:
        """Send a text reply to the given chat."""
        ...

    @abstractmethod
    async def stop(self) -> None:
        """Gracefully shut down the adapter."""
        ...
