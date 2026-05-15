import re
from app.agents.base import BaseAgent
from app.agents.chat_agent import ChatAgent
from app.agents.copywriter_agent import CopywriterAgent
from app.agents.programmer_agent import ProgrammerAgent
from app.agents.economist_agent import EconomistAgent
from app.agents.providers.openai_provider import OpenAIProvider
from app.core.constants import (
    AGENT_CHAT, AGENT_COPYWRITER, AGENT_PROGRAMMER, AGENT_ECONOMIST, AGENT_AUTO
)
from app.core.logging import get_logger
from app.schemas.agent import AgentResponse

logger = get_logger(__name__)

# ---------------------------------------------------------------------------
# Keyword scoring table — каждое слово добавляет +1 к счёту агента
# ---------------------------------------------------------------------------
_KEYWORD_RULES: list[tuple[str, list[str]]] = [
    (AGENT_PROGRAMMER, [
        "код", "python", "javascript", "typescript", " js ", "sql",
        "алгоритм", "функци", "класс", "debug", "баг", "исключени",
        "exception", "docker", "def ", "class ", "import ", "async def",
        "await ", "программ", "скрипт", "code", "function", "bug",
        "script", "api endpoint", "http request", "rest api", "dockerfile",
        "база данных", "запрос к", "индекс",
    ]),
    (AGENT_ECONOMIST, [
        "экономик", "финанс", "деньг", "бюджет", "ценообразован",
        "прибыл", "убыток", "инвестиц", "фондов", "ввп", "инфляц",
        "налог", "рентабельност", "ликвидност", "акци", "облигац",
        "валют", "economics", "finance", "revenue", "profit", "budget",
        "market cap", "gdp", "inflation", "trading", "дивиденд",
        "кредит", "процентная ставк", "себестоимост",
    ]),
    (AGENT_COPYWRITER, [
        "слоган", "рекламн", "контент", "копирайт", "статья",
        "описани товар", "маркетинг", "брендинг", "пост для",
        "seo текст", "заголовок для", "текст для сайт",
        "текст объявлени", "slogan", "ad copy", "marketing text",
        "copywriting", "tagline", "product description", "brand voice",
        "призыв к действию", "целевая аудитори",
    ]),
]

_VALID_AGENTS = {AGENT_CHAT, AGENT_COPYWRITER, AGENT_PROGRAMMER, AGENT_ECONOMIST}

# ---------------------------------------------------------------------------
# LLM classifier — короткий системный промпт, max_tokens=5
# ---------------------------------------------------------------------------
_LLM_SYSTEM = (
    "You are a message routing classifier. "
    "Classify the user message into EXACTLY one category. "
    "Reply with ONLY that single word, nothing else.\n\n"
    "Categories:\n"
    "- programmer  — code, programming, bugs, scripts, algorithms, SQL, API, Docker\n"
    "- economist   — economics, finance, money, inflation, investments, GDP, taxes\n"
    "- copywriter  — marketing texts, slogans, advertising copy, brand content\n"
    "- chat        — general conversation, greetings, questions about anything else"
)


# ---------------------------------------------------------------------------
# Stage 1 helpers
# ---------------------------------------------------------------------------

def _score_keywords(text: str) -> dict[str, int]:
    lower = text.lower()
    scores: dict[str, int] = {
        AGENT_PROGRAMMER: 0,
        AGENT_ECONOMIST: 0,
        AGENT_COPYWRITER: 0,
    }
    for agent_name, keywords in _KEYWORD_RULES:
        for kw in keywords:
            if kw in lower:
                scores[agent_name] += 1
    return scores


def _confident_winner(scores: dict[str, int]) -> tuple[str, str] | None:
    """Возвращает (agent, reason) если есть явный победитель, иначе None."""
    ranked = sorted(scores.items(), key=lambda x: x[1], reverse=True)
    top_agent, top_score = ranked[0]
    second_score = ranked[1][1] if len(ranked) > 1 else 0

    if top_score == 0:
        return None  # нет совпадений — идём на LLM

    # Уверен если: ≥2 совпадений И отрыв от второго, или единственное совпадение
    if top_score >= 2 and top_score > second_score:
        return top_agent, f"keyword_score:{top_score}"
    if top_score == 1 and second_score == 0:
        return top_agent, "keyword_score:1"

    return None  # неоднозначно — идём на LLM


# ---------------------------------------------------------------------------
# Stage 2: LLM classifier
# ---------------------------------------------------------------------------

class LLMClassifier:
    def __init__(self, provider: OpenAIProvider | None = None) -> None:
        self._provider = provider or OpenAIProvider()

    async def classify(self, text: str) -> tuple[str, str]:
        """Возвращает (agent_name, route_reason). Никогда не бросает исключений."""
        try:
            result = await self._provider.complete(
                messages=[
                    {"role": "system", "content": _LLM_SYSTEM},
                    {"role": "user", "content": text[:500]},  # обрезаем длинные тексты
                ],
                temperature=0.0,
                max_tokens=5,
            )
            raw = result["content"].strip().lower()
            word = re.split(r"\W+", raw)[0]  # берём первое слово
            if word in _VALID_AGENTS:
                return word, f"llm:{word}"
        except Exception as exc:
            logger.warning("llm_classifier_error", error=str(exc))
        return AGENT_CHAT, "llm:fallback"


# ---------------------------------------------------------------------------
# Router
# ---------------------------------------------------------------------------

class AgentRouter:
    def __init__(
        self,
        classifier: LLMClassifier | None = None,
    ) -> None:
        self._agents: dict[str, BaseAgent] = {
            AGENT_CHAT: ChatAgent(),
            AGENT_COPYWRITER: CopywriterAgent(),
            AGENT_PROGRAMMER: ProgrammerAgent(),
            AGENT_ECONOMIST: EconomistAgent(),
        }
        self._classifier = classifier or LLMClassifier()

    def get_agent(self, mode: str) -> BaseAgent:
        return self._agents.get(mode) or self._agents[AGENT_CHAT]

    async def _resolve_mode(
        self,
        mode: str,
        message_text: str,
        session_context: dict,
    ) -> tuple[str, str]:
        """Возвращает (resolved_agent_name, route_reason)."""
        if mode != AGENT_AUTO:
            return mode, "explicit"

        # --- Stage 1: keyword scoring ---
        scores = _score_keywords(message_text)
        winner = _confident_winner(scores)
        if winner:
            return winner

        # --- Stage 2: LLM classifier ---
        llm_agent, llm_reason = await self._classifier.classify(message_text)

        # --- Stage 3: continuation override ---
        # Если LLM сказал "chat", но это короткий follow-up к специалисту —
        # оставляем специалиста
        if llm_agent == AGENT_CHAT:
            last_agent = session_context.get("last_agent")
            if last_agent and last_agent not in (AGENT_CHAT, AGENT_AUTO):
                if len(message_text.split()) <= 8:
                    return last_agent, f"continuation:{last_agent}"

        return llm_agent, llm_reason

    async def route(
        self,
        mode: str,
        message_text: str,
        session_context: dict,
        options: dict | None = None,
    ) -> AgentResponse:
        resolved_mode, route_reason = await self._resolve_mode(
            mode, message_text, session_context
        )
        logger.info(
            "agent_selected",
            mode=mode,
            resolved=resolved_mode,
            reason=route_reason,
        )
        agent = self.get_agent(resolved_mode)
        response = await agent.process(message_text, session_context, options)
        response.meta.route_reason = route_reason
        return response


router = AgentRouter()
