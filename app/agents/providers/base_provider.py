from abc import ABC, abstractmethod


class BaseProvider(ABC):
    @abstractmethod
    async def complete(
        self,
        messages: list[dict],
        model: str | None = None,
        temperature: float = 0.7,
        max_tokens: int = 1024,
    ) -> dict:
        """
        Returns dict: {"content": str, "model": str, "tokens_in": int, "tokens_out": int}
        """
        ...
