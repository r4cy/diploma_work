from openai import AsyncOpenAI
from tenacity import retry, stop_after_attempt, wait_exponential
from app.agents.providers.base_provider import BaseProvider
from app.core.config import settings
from app.core.exceptions import ProviderError


class OpenAIProvider(BaseProvider):
    def __init__(self) -> None:
        self._client = AsyncOpenAI(
            api_key=settings.openai_api_key,
            base_url=settings.openai_base_url or None,
        )
        self._default_model = settings.openai_model

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(min=1, max=10))
    async def complete(
        self,
        messages: list[dict],
        model: str | None = None,
        temperature: float = 0.7,
        max_tokens: int = 1024,
    ) -> dict:
        target_model = model or self._default_model
        try:
            response = await self._client.chat.completions.create(
                model=target_model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
            )
        except Exception as exc:
            raise ProviderError(str(exc)) from exc

        choice = response.choices[0]
        usage = response.usage
        return {
            "content": choice.message.content or "",
            "model": target_model,
            "tokens_in": usage.prompt_tokens if usage else 0,
            "tokens_out": usage.completion_tokens if usage else 0,
        }
