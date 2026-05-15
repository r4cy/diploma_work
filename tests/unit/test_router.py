import pytest
from unittest.mock import AsyncMock, MagicMock
from app.agents.router import (
    AgentRouter, LLMClassifier, _score_keywords, _confident_winner
)
from app.schemas.agent import AgentResponse, AgentMeta
from app.core.constants import (
    AGENT_CHAT, AGENT_COPYWRITER, AGENT_PROGRAMMER,
    AGENT_ECONOMIST, AGENT_AUTO,
)


def make_agent_response(agent_name: str) -> AgentResponse:
    return AgentResponse(
        agent=agent_name,
        reply_text="test reply",
        meta=AgentMeta(model="test-model", tokens_in=10, tokens_out=20),
    )


def make_router(llm_returns: str = AGENT_CHAT) -> AgentRouter:
    """Роутер с заглушкой LLM-классификатора."""
    mock_classifier = MagicMock(spec=LLMClassifier)
    mock_classifier.classify = AsyncMock(
        return_value=(llm_returns, f"llm:{llm_returns}")
    )
    return AgentRouter(classifier=mock_classifier)


# ---------------------------------------------------------------------------
# Stage 1: keyword scoring
# ---------------------------------------------------------------------------

def test_score_keywords_programmer():
    scores = _score_keywords("напиши python функцию сортировки")
    assert scores[AGENT_PROGRAMMER] >= 2
    assert scores[AGENT_PROGRAMMER] > scores[AGENT_ECONOMIST]
    assert scores[AGENT_PROGRAMMER] > scores[AGENT_COPYWRITER]


def test_score_keywords_economist():
    scores = _score_keywords("объясни инфляцию и ввп")
    assert scores[AGENT_ECONOMIST] >= 2
    assert scores[AGENT_ECONOMIST] > scores[AGENT_PROGRAMMER]


def test_score_keywords_copywriter():
    scores = _score_keywords("придумай слоган рекламн кампании")
    assert scores[AGENT_COPYWRITER] >= 2


def test_score_keywords_no_match():
    scores = _score_keywords("привет как дела расскажи о себе")
    assert all(v == 0 for v in scores.values())


def test_confident_winner_high_score():
    scores = {
        AGENT_PROGRAMMER: 3,
        AGENT_ECONOMIST: 0,
        AGENT_COPYWRITER: 0,
    }
    result = _confident_winner(scores)
    assert result is not None
    agent, reason = result
    assert agent == AGENT_PROGRAMMER
    assert "keyword_score" in reason


def test_confident_winner_single_keyword():
    scores = {
        AGENT_PROGRAMMER: 1,
        AGENT_ECONOMIST: 0,
        AGENT_COPYWRITER: 0,
    }
    result = _confident_winner(scores)
    assert result is not None
    assert result[0] == AGENT_PROGRAMMER


def test_confident_winner_tie_returns_none():
    scores = {
        AGENT_PROGRAMMER: 1,
        AGENT_ECONOMIST: 1,
        AGENT_COPYWRITER: 0,
    }
    assert _confident_winner(scores) is None


def test_confident_winner_zero_returns_none():
    scores = {
        AGENT_PROGRAMMER: 0,
        AGENT_ECONOMIST: 0,
        AGENT_COPYWRITER: 0,
    }
    assert _confident_winner(scores) is None


# ---------------------------------------------------------------------------
# Explicit mode (не auto)
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_router_explicit_chat():
    router = make_router()
    resp = make_agent_response(AGENT_CHAT)
    with MagicMock() as _:
        router._agents[AGENT_CHAT].process = AsyncMock(return_value=resp)
        result = await router.route(
            AGENT_CHAT, "Hello", {"messages": []}
        )
    assert result.agent == AGENT_CHAT
    assert result.meta.route_reason == "explicit"


@pytest.mark.asyncio
async def test_router_explicit_copywriter():
    router = make_router()
    resp = make_agent_response(AGENT_COPYWRITER)
    router._agents[AGENT_COPYWRITER].process = AsyncMock(return_value=resp)
    result = await router.route(
        AGENT_COPYWRITER, "Write a slogan", {"messages": []}
    )
    assert result.agent == AGENT_COPYWRITER
    assert result.meta.route_reason == "explicit"


@pytest.mark.asyncio
async def test_router_explicit_programmer():
    router = make_router()
    resp = make_agent_response(AGENT_PROGRAMMER)
    router._agents[AGENT_PROGRAMMER].process = AsyncMock(return_value=resp)
    result = await router.route(
        AGENT_PROGRAMMER, "Fix this bug", {"messages": []}
    )
    assert result.agent == AGENT_PROGRAMMER
    assert result.meta.route_reason == "explicit"


@pytest.mark.asyncio
async def test_router_explicit_economist():
    router = make_router()
    resp = make_agent_response(AGENT_ECONOMIST)
    router._agents[AGENT_ECONOMIST].process = AsyncMock(return_value=resp)
    result = await router.route(
        AGENT_ECONOMIST, "Explain GDP", {"messages": []}
    )
    assert result.agent == AGENT_ECONOMIST
    assert result.meta.route_reason == "explicit"


@pytest.mark.asyncio
async def test_router_fallback_unknown_mode():
    router = make_router()
    resp = make_agent_response(AGENT_CHAT)
    router._agents[AGENT_CHAT].process = AsyncMock(return_value=resp)
    result = await router.route("nonexistent", "Hello", {"messages": []})
    assert result.agent == AGENT_CHAT


# ---------------------------------------------------------------------------
# Auto — Stage 1: confident keyword (LLM не вызывается)
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_auto_keyword_confident_programmer():
    router = make_router(llm_returns=AGENT_CHAT)
    resp = make_agent_response(AGENT_PROGRAMMER)
    router._agents[AGENT_PROGRAMMER].process = AsyncMock(return_value=resp)
    result = await router.route(
        AGENT_AUTO,
        "напиши python функцию для сортировки",
        {"messages": [], "last_agent": None},
    )
    assert result.agent == AGENT_PROGRAMMER
    assert "keyword_score" in result.meta.route_reason
    router._classifier.classify.assert_not_called()


@pytest.mark.asyncio
async def test_auto_keyword_confident_economist():
    router = make_router(llm_returns=AGENT_CHAT)
    resp = make_agent_response(AGENT_ECONOMIST)
    router._agents[AGENT_ECONOMIST].process = AsyncMock(return_value=resp)
    result = await router.route(
        AGENT_AUTO,
        "объясни инфляцию и ввп простыми словами",
        {"messages": [], "last_agent": None},
    )
    assert result.agent == AGENT_ECONOMIST
    assert "keyword_score" in result.meta.route_reason
    router._classifier.classify.assert_not_called()


# ---------------------------------------------------------------------------
# Auto — Stage 2: LLM classifier
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_auto_llm_routes_to_programmer():
    router = make_router(llm_returns=AGENT_PROGRAMMER)
    resp = make_agent_response(AGENT_PROGRAMMER)
    router._agents[AGENT_PROGRAMMER].process = AsyncMock(return_value=resp)
    result = await router.route(
        AGENT_AUTO,
        "как написать рекурсивный обход дерева",
        {"messages": [], "last_agent": None},
    )
    assert result.agent == AGENT_PROGRAMMER
    assert result.meta.route_reason.startswith("llm:")
    router._classifier.classify.assert_called_once()


@pytest.mark.asyncio
async def test_auto_llm_routes_to_chat_generic():
    router = make_router(llm_returns=AGENT_CHAT)
    resp = make_agent_response(AGENT_CHAT)
    router._agents[AGENT_CHAT].process = AsyncMock(return_value=resp)
    result = await router.route(
        AGENT_AUTO,
        "привет расскажи о себе подробнее пожалуйста",
        {"messages": [], "last_agent": None},
    )
    assert result.agent == AGENT_CHAT
    assert result.meta.route_reason.startswith("llm:")


# ---------------------------------------------------------------------------
# Auto — Stage 3: continuation detection
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_auto_continuation_short_followup():
    """LLM→chat, короткое сообщение + last_agent=programmer → continuation."""
    router = make_router(llm_returns=AGENT_CHAT)
    resp = make_agent_response(AGENT_PROGRAMMER)
    router._agents[AGENT_PROGRAMMER].process = AsyncMock(return_value=resp)
    result = await router.route(
        AGENT_AUTO,
        "а как это исправить",
        {"messages": [], "last_agent": AGENT_PROGRAMMER},
    )
    assert result.agent == AGENT_PROGRAMMER
    assert "continuation" in result.meta.route_reason


@pytest.mark.asyncio
async def test_auto_continuation_long_message_no_override():
    """Длинное сообщение → continuation не срабатывает."""
    router = make_router(llm_returns=AGENT_CHAT)
    resp = make_agent_response(AGENT_CHAT)
    router._agents[AGENT_CHAT].process = AsyncMock(return_value=resp)
    result = await router.route(
        AGENT_AUTO,
        "расскажи мне пожалуйста очень подробно что такое "
        "машинное обучение и нейросети",
        {"messages": [], "last_agent": AGENT_PROGRAMMER},
    )
    assert result.agent == AGENT_CHAT
    assert result.meta.route_reason.startswith("llm:")


@pytest.mark.asyncio
async def test_auto_no_continuation_when_last_agent_chat():
    """last_agent=chat → continuation не активируется."""
    router = make_router(llm_returns=AGENT_CHAT)
    resp = make_agent_response(AGENT_CHAT)
    router._agents[AGENT_CHAT].process = AsyncMock(return_value=resp)
    result = await router.route(
        AGENT_AUTO,
        "ок понял",
        {"messages": [], "last_agent": AGENT_CHAT},
    )
    assert result.agent == AGENT_CHAT


# ---------------------------------------------------------------------------
# get_agent
# ---------------------------------------------------------------------------

def test_get_agent_returns_chat_for_unknown():
    router = make_router()
    assert router.get_agent("totally_unknown").name == AGENT_CHAT


def test_get_agent_returns_correct_agents():
    router = make_router()
    assert router.get_agent(AGENT_CHAT).name == AGENT_CHAT
    assert router.get_agent(AGENT_COPYWRITER).name == AGENT_COPYWRITER
    assert router.get_agent(AGENT_PROGRAMMER).name == AGENT_PROGRAMMER
    assert router.get_agent(AGENT_ECONOMIST).name == AGENT_ECONOMIST
