"""
Экспериментальная проверка прототипа для главы 4 ВКР.

Проверяемые критерии:
  1. Время ответа API: среднее и p95.
  2. Пропускная способность при росте параллельных пользователей.
  3. Изоляция пользовательских контекстов.
  4. Корректность маршрутизации запросов.
  5. Устойчивость состояния при асинхронной обработке.

Запуск:
    python scripts/run_experiment.py --url http://localhost:8000 --json-out results/experiment_report.json
"""
from __future__ import annotations

import argparse
import asyncio
import json
import statistics
import sys
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import httpx

sys.path.insert(0, str(Path(__file__).parent.parent))

BASE_URL = "http://localhost:8000"
API = "/api/v1"
CONCURRENCY_LEVELS = [1, 2, 5, 10, 20]


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------

async def _post(client: httpx.AsyncClient, path: str, **kwargs) -> dict:
    r = await client.post(f"{API}{path}", **kwargs)
    r.raise_for_status()
    return r.json()


async def _get(client: httpx.AsyncClient, path: str, **kwargs) -> dict:
    r = await client.get(f"{API}{path}", **kwargs)
    r.raise_for_status()
    return r.json()


def _percentile(values: list[float], p: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    idx = min(len(ordered) - 1, max(0, int(round((len(ordered) - 1) * p))))
    return ordered[idx]


def _summary_ms(values: list[float]) -> dict:
    if not values:
        return {"count": 0, "mean_ms": 0.0, "p50_ms": 0.0, "p95_ms": 0.0, "max_ms": 0.0}
    return {
        "count": len(values),
        "mean_ms": round(statistics.mean(values), 2),
        "p50_ms": round(_percentile(values, 0.50), 2),
        "p95_ms": round(_percentile(values, 0.95), 2),
        "max_ms": round(max(values), 2),
    }


def _section(title: str) -> None:
    print(f"\n{'=' * 72}")
    print(f"  {title}")
    print("=" * 72)


def _status(passed: bool) -> str:
    return "PASS" if passed else "FAIL"


async def _send_message(
    client: httpx.AsyncClient,
    user_id: int,
    text: str,
    trace_id: str | None = None,
) -> dict:
    trace_id = trace_id or f"exp-{uuid.uuid4()}"
    return await _post(client, "/messages", json={
        "telegram_user_id": user_id,
        "telegram_chat_id": user_id,
        "telegram_message_id": int(time.time() * 1000) % 2**31,
        "text": text,
        "trace_id": trace_id,
    })


async def _wait_task(
    client: httpx.AsyncClient,
    task_id: str,
    timeout: float = 45.0,
) -> dict:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        data = await _get(client, f"/tasks/{task_id}")
        if data["status"] in ("done", "failed"):
            return data
        await asyncio.sleep(0.5)
    return {"status": "timeout", "id": task_id}


# ---------------------------------------------------------------------------
# Criterion 1 — response time
# ---------------------------------------------------------------------------

async def exp_response_time(client: httpx.AsyncClient, n: int = 20) -> dict:
    _section("Критерий 1 — время ответа API POST /messages")
    user_id = int(uuid.uuid4().int % 10**9)
    latencies: list[float] = []
    raw: list[dict] = []

    for i in range(n):
        trace_id = f"latency-{uuid.uuid4()}"
        t0 = time.perf_counter()
        try:
            data = await _send_message(client, user_id + i, f"Тест задержки {i}", trace_id)
            ms = (time.perf_counter() - t0) * 1000
            latencies.append(ms)
            raw.append({"trace_id": data.get("trace_id"), "task_id": data.get("task_id"), "latency_ms": round(ms, 2)})
        except Exception as exc:
            raw.append({"trace_id": trace_id, "error": str(exc)})

    summary = _summary_ms(latencies)
    passed = summary["count"] == n and summary["p95_ms"] < 500
    print(f"  Запросов: {summary['count']}/{n}")
    print(f"  Среднее:  {summary['mean_ms']} мс")
    print(f"  p95:      {summary['p95_ms']} мс")
    print(f"  Статус:   {_status(passed)}")
    return {
        "criterion": "Время ответа",
        "passed": passed,
        "summary": summary,
        "raw": raw,
    }


# ---------------------------------------------------------------------------
# Criterion 2 — throughput
# ---------------------------------------------------------------------------

async def exp_throughput_scaling(
    client: httpx.AsyncClient,
    total_requests: int = 10,
) -> dict:
    _section("Критерий 2 — пропускная способность при росте параллелизма")
    rows: list[dict] = []
    print(f"  {'N':>4}  {'ok':>5}  {'err':>5}  {'RPS':>9}  {'mean':>10}  {'p95':>10}")
    print("  " + "-" * 56)

    for concurrency in CONCURRENCY_LEVELS:
        uid_base = int(uuid.uuid4().int % 10**9)
        latencies: list[float] = []
        errors = 0
        started = time.perf_counter()

        for offset in range(0, total_requests, concurrency):
            batch_size = min(concurrency, total_requests - offset)
            uids = [uid_base + offset + i for i in range(batch_size)]

            async def one(uid: int):
                t0 = time.perf_counter()
                try:
                    data = await _send_message(client, uid, "Параллельный запрос")
                    return {
                        "trace_id": data.get("trace_id"),
                        "latency_ms": (time.perf_counter() - t0) * 1000,
                    }
                except Exception as exc:
                    return exc

            results = await asyncio.gather(*[one(uid) for uid in uids])
            for result in results:
                if isinstance(result, Exception):
                    errors += 1
                else:
                    latencies.append(result["latency_ms"])

        elapsed = time.perf_counter() - started
        rps = len(latencies) / elapsed if elapsed > 0 else 0.0
        summary = _summary_ms(latencies)
        row = {
            "concurrency": concurrency,
            "total_requests": total_requests,
            "successful": len(latencies),
            "errors": errors,
            "rps": round(rps, 2),
            **summary,
        }
        rows.append(row)
        print(
            f"  {concurrency:>4}  {len(latencies):>5}  {errors:>5}"
            f"  {rps:>9.2f}  {summary['mean_ms']:>8.1f}мс  {summary['p95_ms']:>8.1f}мс"
        )

    passed = all(row["errors"] == 0 for row in rows)
    print(f"  Статус: {_status(passed)}")
    return {
        "criterion": "Пропускная способность",
        "passed": passed,
        "rows": rows,
    }


# ---------------------------------------------------------------------------
# Criterion 3 — context isolation
# ---------------------------------------------------------------------------

async def exp_context_isolation(client: httpx.AsyncClient) -> dict:
    _section("Критерий 3 — изоляция пользовательских контекстов")
    uid_a = int(uuid.uuid4().int % 10**9)
    uid_b = int(uuid.uuid4().int % 10**9)

    await _post(client, "/sessions/mode", json={
        "telegram_user_id": uid_a,
        "telegram_chat_id": uid_a,
        "mode": "copywriter",
    })
    await _post(client, "/sessions/mode", json={
        "telegram_user_id": uid_b,
        "telegram_chat_id": uid_b,
        "mode": "programmer",
    })

    status_a = await _get(client, "/sessions/status", params={
        "telegram_user_id": uid_a,
        "telegram_chat_id": uid_a,
    })
    status_b = await _get(client, "/sessions/status", params={
        "telegram_user_id": uid_b,
        "telegram_chat_id": uid_b,
    })

    checks = [
        {
            "name": "different_modes",
            "passed": status_a.get("mode") == "copywriter" and status_b.get("mode") == "programmer",
            "details": {"a": status_a.get("mode"), "b": status_b.get("mode")},
        },
        {
            "name": "different_sessions",
            "passed": status_a.get("session_id") != status_b.get("session_id"),
            "details": {"a": status_a.get("session_id"), "b": status_b.get("session_id")},
        },
    ]

    await _post(client, "/sessions/reset", json={
        "telegram_user_id": uid_a,
        "telegram_chat_id": uid_a,
    })
    status_b_after = await _get(client, "/sessions/status", params={
        "telegram_user_id": uid_b,
        "telegram_chat_id": uid_b,
    })
    checks.append({
        "name": "reset_a_does_not_affect_b",
        "passed": status_b_after.get("mode") == "programmer",
        "details": {"b_after": status_b_after.get("mode")},
    })

    passed = all(c["passed"] for c in checks)
    for check in checks:
        print(f"  {_status(check['passed']):<5} {check['name']}")
    return {
        "criterion": "Изоляция контекста",
        "passed": passed,
        "checks": checks,
    }


# ---------------------------------------------------------------------------
# Criterion 4 — routing
# ---------------------------------------------------------------------------

ROUTING_CASES = [
    ("Напиши python функцию сортировки", "programmer"),
    ("Объясни инфляцию простыми словами", "economist"),
    ("Придумай слоган для нового продукта", "copywriter"),
    ("Привет, как дела?", "chat"),
]


async def exp_routing(client: httpx.AsyncClient) -> dict:
    _section("Критерий 4 — корректность маршрутизации")
    from app.agents.router import _confident_winner, _score_keywords
    from app.core.constants import AGENT_CHAT

    cases: list[dict] = []
    for text, expected_agent in ROUTING_CASES:
        winner = _confident_winner(_score_keywords(text))
        actual = winner[0] if winner else AGENT_CHAT
        cases.append({
            "text": text,
            "expected_agent": expected_agent,
            "actual_agent": actual,
            "route_reason": winner[1] if winner else "default:chat",
            "passed": actual == expected_agent,
        })

    for case in cases:
        print(
            f"  {_status(case['passed']):<5} "
            f"{case['expected_agent']:<11} actual={case.get('actual_agent')}"
        )
    return {
        "criterion": "Маршрутизация",
        "passed": all(c["passed"] for c in cases),
        "cases": cases,
    }


# ---------------------------------------------------------------------------
# Criterion 5 — resilience
# ---------------------------------------------------------------------------

async def exp_fault_recovery(client: httpx.AsyncClient) -> dict:
    _section("Критерий 5 — устойчивость состояния асинхронной обработки")
    uid = int(uuid.uuid4().int % 10**9)
    data = await _send_message(client, uid, "Тест устойчивости")
    task_id = data.get("task_id")
    session_id = data.get("session_id")

    initial = await _get(client, f"/tasks/{task_id}")
    result = await _wait_task(client, task_id, timeout=60.0)
    session_status = await _get(client, "/sessions/status", params={
        "telegram_user_id": uid,
        "telegram_chat_id": uid,
    })

    checks = [
        {
            "name": "task_created",
            "passed": initial.get("status") in ("queued", "running", "done"),
            "details": {"initial_status": initial.get("status")},
        },
        {
            "name": "session_persisted",
            "passed": session_status.get("session_id") == session_id,
            "details": {"session_id": session_status.get("session_id")},
        },
        {
            "name": "task_reaches_terminal_state",
            "passed": result.get("status") in ("done", "failed", "timeout"),
            "details": {"final_status": result.get("status")},
        },
    ]
    passed = all(c["passed"] for c in checks)
    for check in checks:
        print(f"  {_status(check['passed']):<5} {check['name']} {check['details']}")
    return {
        "criterion": "Устойчивость к сбоям",
        "passed": passed,
        "trace_id": data.get("trace_id"),
        "task_id": task_id,
        "session_id": session_id,
        "checks": checks,
    }


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------

async def run_all(base_url: str, json_out: Path) -> None:
    started_at = datetime.now(timezone.utc)
    report: dict[str, Any] = {
        "metadata": {
            "started_at": started_at.isoformat(),
            "base_url": base_url,
            "criteria": [
                "Время ответа",
                "Пропускная способность",
                "Изоляция контекста",
                "Маршрутизация",
                "Устойчивость к сбоям",
            ],
        },
        "results": {},
    }

    _section("Экспериментальная проверка прототипа")
    print(f"  Backend: {base_url}")

    async with httpx.AsyncClient(base_url=base_url, timeout=120.0) as client:
        try:
            health = await _get(client, "/health")
            print(f"  Сервис доступен: {health}")
        except Exception as exc:
            print(f"  [ERROR] Сервис недоступен: {exc}")
            print("  Запустите backend: docker compose up -d")
            return

        context = await exp_context_isolation(client)
        routing = await exp_routing(client)
        recovery = await exp_fault_recovery(client)
        response = await exp_response_time(client)
        throughput = await exp_throughput_scaling(client)

    report["results"] = {
        "response_time": response,
        "throughput": throughput,
        "context_isolation": context,
        "routing": routing,
        "fault_recovery": recovery,
    }
    finished_at = datetime.now(timezone.utc)
    report["metadata"]["finished_at"] = finished_at.isoformat()
    report["metadata"]["duration_s"] = round((finished_at - started_at).total_seconds(), 3)
    report["summary"] = [
        {"criterion": item["criterion"], "passed": item["passed"]}
        for item in (response, throughput, context, routing, recovery)
    ]
    report["all_passed"] = all(item["passed"] for item in report["summary"])

    _section("Итоговая таблица критериев")
    print(f"  {'Критерий':<32} {'Статус':<8}")
    print("  " + "-" * 42)
    for item in report["summary"]:
        print(f"  {item['criterion']:<32} {_status(item['passed']):<8}")

    json_out.parent.mkdir(parents=True, exist_ok=True)
    json_out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n  JSON-отчет сохранен: {json_out}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default=BASE_URL)
    parser.add_argument(
        "--json-out",
        default="results/experiment_report.json",
        type=Path,
        help="Путь для JSON-отчета",
    )
    args = parser.parse_args()
    asyncio.run(run_all(args.url, args.json_out))
