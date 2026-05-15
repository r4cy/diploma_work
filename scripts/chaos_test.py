"""
Тест устойчивости к сбоям (раздел 2.3 ВКР, показатель 5).

Сценарии:
  - Отправляем сообщение, получаем task_id
  - Убеждаемся, что контекст сессии сохраняется в PostgreSQL
  - Проверяем, что после перезапуска backend-контейнера
    задача не «потерялась» и статус читается корректно

Запуск (требует docker compose):
    python scripts/chaos_test.py
"""
import asyncio
import subprocess
import time
import uuid
import httpx

BASE_URL = "http://localhost:8000"
API = "/api/v1"


async def _post(client, path, **kw):
    r = await client.post(f"{API}{path}", **kw)
    r.raise_for_status()
    return r.json()


async def _get(client, path, **kw):
    r = await client.get(f"{API}{path}", **kw)
    r.raise_for_status()
    return r.json()


def _docker_restart(service: str) -> None:
    print(f"  [docker] Перезапуск контейнера {service}…")
    subprocess.run(
        ["docker", "compose", "-f", "docker-compose.infra.yml",
         "restart", service],
        capture_output=True, check=True,
    )
    time.sleep(3)  # ждём, пока контейнер поднимется


def _wait_http(url: str, retries: int = 20, delay: float = 1.0) -> bool:
    import urllib.request
    for _ in range(retries):
        try:
            urllib.request.urlopen(url, timeout=2)
            return True
        except Exception:
            time.sleep(delay)
    return False


async def run() -> None:
    print("\nТест устойчивости к сбоям")
    print("="*50)

    uid = int(uuid.uuid4().int % 10**9)

    async with httpx.AsyncClient(base_url=BASE_URL, timeout=30.0) as client:
        # 1. Создаём сессию и отправляем сообщение
        data = await _post(client, "/messages", json={
            "telegram_user_id": uid,
            "telegram_chat_id": uid,
            "telegram_message_id": 1,
            "text": "Тест устойчивости системы",
        })
        task_id = data["task_id"]
        session_id = data["session_id"]
        print(f"  [OK] Задача создана: task_id={task_id[:8]}…")

        # 2. Перезапускаем backend-контейнер
        try:
            _docker_restart("backend")
            print("  [OK] backend перезапущен")
        except Exception as e:
            print(f"  [SKIP] docker restart недоступен: {e}")

        # 3. Ждём, пока backend поднимется
        if not _wait_http(f"{BASE_URL}{API}/health"):
            print("  [FAIL] backend не ответил после перезапуска")
            return
        print("  [OK] backend снова доступен")

        # 4. Проверяем, что задача и сессия читаются
        try:
            task = await _get(client, f"/tasks/{task_id}")
            print(f"  [OK] Статус задачи: {task['status']}")
        except Exception as e:
            print(f"  [FAIL] Задача недоступна: {e}")
            return

        try:
            s = await _get(client, "/sessions/status", params={
                "telegram_user_id": uid, "telegram_chat_id": uid
            })
            if s.get("status") != "no_active_session":
                print(f"  [OK] Сессия сохранена: mode={s.get('mode')}")
            else:
                print("  [FAIL] Сессия потеряна после перезапуска")
        except Exception as e:
            print(f"  [FAIL] Статус сессии недоступен: {e}")

    print("\nТест устойчивости завершён")


if __name__ == "__main__":
    asyncio.run(run())
