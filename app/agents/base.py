from abc import ABC, abstractmethod
from app.schemas.agent import AgentResponse


class BaseAgent(ABC):
    name: str

    @abstractmethod
    async def process(
        self,
        message_text: str,
        session_context: dict,
        options: dict | None = None,
    ) -> AgentResponse:
        ...

    def _build_history(self, session_context: dict) -> list[dict]:
        messages = session_context.get("messages", [])
        return [{"role": m["role"], "content": m["text"]} for m in messages]
