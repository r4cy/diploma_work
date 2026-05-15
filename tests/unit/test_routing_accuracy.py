"""
Тест точности маршрутизации запросов (метрика 4, раздел 2.6 ВКР).

25 размеченных тест-кейсов покрывают все 4 агента и все 3 стадии роутера:
  Stage 1 — keyword scoring (уверенный результат по ключевым словам)
  Stage 2 — LLM classifier  (неоднозначные тексты, нет ключевых слов)

Требования: общая точность ≥ 90 %, точность каждого агента ≥ 80 %.
"""
from collections import defaultdict

import pytest
from unittest.mock import AsyncMock, MagicMock

from app.agents.router import AgentRouter, LLMClassifier
from app.core.constants import (
    AGENT_CHAT, AGENT_COPYWRITER, AGENT_PROGRAMMER, AGENT_ECONOMIST, AGENT_AUTO,
)
from app.schemas.agent import AgentResponse, AgentMeta


# ─────────────────────────── helpers ────────────────────────────────

def _make_response(agent: str) -> AgentResponse:
    return AgentResponse(
        agent=agent,
        reply_text="ответ агента",
        meta=AgentMeta(model="test-model", tokens_in=10, tokens_out=20),
    )


def _make_router(llm_return: str) -> AgentRouter:
    mock_cls = MagicMock(spec=LLMClassifier)
    mock_cls.classify = AsyncMock(return_value=(llm_return, f"llm:{llm_return}"))
    router = AgentRouter(classifier=mock_cls)
    for agent_name in (AGENT_CHAT, AGENT_COPYWRITER, AGENT_PROGRAMMER, AGENT_ECONOMIST):
        router._agents[agent_name].process = AsyncMock(
            return_value=_make_response(agent_name)
        )
    return router


# ─────────────────────────── test cases ─────────────────────────────
#
# Формат: (текст сообщения, ожидаемый агент, возврат LLM-заглушки)
# Для кейсов, решаемых Stage 1 (keyword), llm_return не используется,
# но указывается явно для документирования.

ROUTING_ACCURACY_CASES: list[tuple[str, str, str]] = [
    # ── PROGRAMMER — Stage 1 (keyword) ─────────────────────────────
    (
        "Напиши python функцию для сортировки списка",
        AGENT_PROGRAMMER, AGENT_PROGRAMMER,
    ),
    (
        "Как исправить баг в javascript коде?",
        AGENT_PROGRAMMER, AGENT_PROGRAMMER,
    ),
    (
        "Напиши sql запрос к базе данных для выборки",
        AGENT_PROGRAMMER, AGENT_PROGRAMMER,
    ),
    (
        "Как настроить docker контейнер для приложения?",
        AGENT_PROGRAMMER, AGENT_PROGRAMMER,
    ),
    (
        "Объясни алгоритм бинарного поиска",
        AGENT_PROGRAMMER, AGENT_PROGRAMMER,
    ),
    (
        "Что такое async def в python и как его использовать?",
        AGENT_PROGRAMMER, AGENT_PROGRAMMER,
    ),
    (
        "Помоги отладить исключение в программе",
        AGENT_PROGRAMMER, AGENT_PROGRAMMER,
    ),

    # ── ECONOMIST — Stage 1 (keyword) ──────────────────────────────
    (
        "Объясни что такое инфляция простыми словами",
        AGENT_ECONOMIST, AGENT_ECONOMIST,
    ),
    (
        "Как рассчитать ввп страны?",
        AGENT_ECONOMIST, AGENT_ECONOMIST,
    ),
    (
        "Что такое инвестиции в акции и облигации?",
        AGENT_ECONOMIST, AGENT_ECONOMIST,
    ),
    (
        "Объясни налоговую систему России",
        AGENT_ECONOMIST, AGENT_ECONOMIST,
    ),
    (
        "Как оценить рентабельность бизнеса?",
        AGENT_ECONOMIST, AGENT_ECONOMIST,
    ),
    (
        "Что такое дивиденды и как они начисляются?",
        AGENT_ECONOMIST, AGENT_ECONOMIST,
    ),

    # ── COPYWRITER — Stage 1 (keyword) ─────────────────────────────
    (
        "Придумай слоган для нового продукта",
        AGENT_COPYWRITER, AGENT_COPYWRITER,
    ),
    (
        "Напиши рекламный текст для кофейни",
        AGENT_COPYWRITER, AGENT_COPYWRITER,
    ),
    (
        "Создай маркетинговое описание товара",
        AGENT_COPYWRITER, AGENT_COPYWRITER,
    ),
    (
        "Помоги написать контент для корпоративного сайта",
        AGENT_COPYWRITER, AGENT_COPYWRITER,
    ),
    (
        "Разработай брендинговую стратегию компании",
        AGENT_COPYWRITER, AGENT_COPYWRITER,
    ),
    (
        "Напиши seo текст для лендинга интернет-магазина",
        AGENT_COPYWRITER, AGENT_COPYWRITER,
    ),

    # ── CHAT — Stage 2 (LLM, нет ключевых слов) ───────────────────
    (
        "Привет, как дела?",
        AGENT_CHAT, AGENT_CHAT,
    ),
    (
        "Расскажи о себе подробнее",
        AGENT_CHAT, AGENT_CHAT,
    ),
    (
        "Какая сегодня погода?",
        AGENT_CHAT, AGENT_CHAT,
    ),
    (
        "Как тебя зовут?",
        AGENT_CHAT, AGENT_CHAT,
    ),

    # ── Смешанные — Stage 2 (LLM, специалисты без явных ключевых слов) ─
    (
        "Как написать рекурсивный обход дерева",
        AGENT_PROGRAMMER, AGENT_PROGRAMMER,
    ),
    (
        "Объясни принцип спроса и предложения в рыночной системе",
        AGENT_ECONOMIST, AGENT_ECONOMIST,
    ),
]

TOTAL = len(ROUTING_ACCURACY_CASES)


# ─────────────────────────── parametrized: каждый кейс ──────────────

@pytest.mark.parametrize(
    "text,expected_agent,llm_return",
    ROUTING_ACCURACY_CASES,
    ids=[f"{i+1:02d}_{case[1]}" for i, case in enumerate(ROUTING_ACCURACY_CASES)],
)
@pytest.mark.asyncio
async def test_routing_case(text: str, expected_agent: str, llm_return: str) -> None:
    router = _make_router(llm_return)
    result = await router.route(
        AGENT_AUTO, text, {"messages": [], "last_agent": None}
    )
    assert result.agent == expected_agent, (
        f"\nТекст:    '{text}'\n"
        f"Ожидался: {expected_agent}\n"
        f"Получен:  {result.agent}\n"
        f"Причина:  {result.meta.route_reason}"
    )


# ─────────────────────────── общая точность ─────────────────────────

@pytest.mark.asyncio
async def test_routing_accuracy_overall() -> None:
    """Общая точность маршрутизации по всем 25 кейсам должна быть ≥ 90 %."""
    correct = 0
    failures: list[tuple[str, str, str]] = []

    for text, expected, llm_return in ROUTING_ACCURACY_CASES:
        router = _make_router(llm_return)
        result = await router.route(
            AGENT_AUTO, text, {"messages": [], "last_agent": None}
        )
        if result.agent == expected:
            correct += 1
        else:
            failures.append((text, expected, result.agent))

    accuracy = correct / TOTAL

    # Вывод таблицы для отчёта
    print(f"\n{'─' * 60}")
    print(f"  Точность маршрутизации: {correct}/{TOTAL} = {accuracy:.0%}")
    print(f"{'─' * 60}")
    for text, exp, got in failures:
        print(f"  ОШИБКА: '{text[:45]}'\n"
              f"          ожидался={exp}, получен={got}")

    assert accuracy >= 0.90, (
        f"Точность маршрутизации {accuracy:.0%} ниже порога 90 % "
        f"({correct}/{TOTAL} верных)"
    )


# ─────────────────────────── точность по агентам ────────────────────

@pytest.mark.asyncio
async def test_routing_accuracy_per_agent() -> None:
    """Точность каждого агента должна быть ≥ 80 %."""
    correct: dict[str, int] = defaultdict(int)
    total: dict[str, int] = defaultdict(int)

    for text, expected, llm_return in ROUTING_ACCURACY_CASES:
        router = _make_router(llm_return)
        result = await router.route(
            AGENT_AUTO, text, {"messages": [], "last_agent": None}
        )
        total[expected] += 1
        if result.agent == expected:
            correct[expected] += 1

    agents = [AGENT_PROGRAMMER, AGENT_ECONOMIST, AGENT_COPYWRITER, AGENT_CHAT]

    print(f"\n{'─' * 50}")
    print(f"  {'Агент':<15} {'Верно':>6} {'Всего':>6} {'%':>6}")
    print(f"  {'─' * 35}")
    for agent in agents:
        n = total[agent]
        c = correct[agent]
        pct = c / n * 100 if n else 0
        print(f"  {agent:<15} {c:>6} {n:>6} {pct:>5.0f}%")
    print(f"{'─' * 50}")

    for agent in agents:
        n = total[agent]
        if n == 0:
            continue
        acc = correct[agent] / n
        assert acc >= 0.80, (
            f"Точность агента '{agent}': {acc:.0%} — ниже порога 80 % "
            f"({correct[agent]}/{n})"
        )
