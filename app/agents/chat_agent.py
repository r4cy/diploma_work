from app.agents.base import BaseAgent
from app.agents.providers.openai_provider import OpenAIProvider
from app.schemas.agent import AgentResponse, AgentMeta
from app.core.constants import AGENT_CHAT

SYSTEM_PROMPT = (
    "You are a helpful AI assistant. Respond in the same language the user writes in. "
    "Be concise, friendly, and informative."
)


class ChatAgent(BaseAgent):
    name = AGENT_CHAT

    def __init__(self, provider: OpenAIProvider | None = None) -> None:
        self._provider = provider or OpenAIProvider()

    async def process(
        self,
        message_text: str,
        session_context: dict,
        options: dict | None = None,
    ) -> AgentResponse:
        history = self._build_history(session_context)
        messages = [{"role": "system", "content": SYSTEM_PROMPT}] + history
        messages.append({"role": "user", "content": message_text})

        result = await self._provider.complete(messages)
        return AgentResponse(
            agent=self.name,
            reply_text=result["content"],
            meta=AgentMeta(
                model=result["model"],
                tokens_in=result["tokens_in"],
                tokens_out=result["tokens_out"],
            ),
        )
