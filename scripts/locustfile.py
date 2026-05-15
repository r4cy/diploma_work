"""Locust load test scenarios for Telegram AI Bot backend."""
import random
from locust import HttpUser, task, between

_MESSAGES = [
    "Привет! Как дела?",
    "Что такое искусственный интеллект?",
    "напиши python функцию для сортировки списка",
    "объясни инфляцию простыми словами",
    "придумай слоган для нового смартфона",
    "как работает TCP/IP?",
    "что такое ВВП и как он считается?",
    "напиши рекламный текст для кофейни",
    "debug этот код: for i in range(10 print(i)",
    "какой прогноз по курсу рубля?",
]

_MODES = ["chat", "copywriter", "programmer", "economist", "auto"]


class BotUser(HttpUser):
    wait_time = between(1, 3)

    def on_start(self) -> None:
        self.user_id = random.randint(10000, 99999)
        self.chat_id = self.user_id

    @task(5)
    def send_message(self) -> None:
        self.client.post(
            "/api/v1/messages",
            json={
                "telegram_user_id": self.user_id,
                "telegram_chat_id": self.chat_id,
                "telegram_message_id": random.randint(1, 9999),
                "text": random.choice(_MESSAGES),
            },
            name="/api/v1/messages",
        )

    @task(2)
    def check_status(self) -> None:
        self.client.get(
            "/api/v1/sessions/status",
            params={
                "telegram_user_id": self.user_id,
                "telegram_chat_id": self.chat_id,
            },
            name="/api/v1/sessions/status",
        )

    @task(1)
    def switch_mode(self) -> None:
        self.client.post(
            "/api/v1/sessions/mode",
            json={
                "telegram_user_id": self.user_id,
                "telegram_chat_id": self.chat_id,
                "mode": random.choice(_MODES),
            },
            name="/api/v1/sessions/mode",
        )

    @task(1)
    def health_check(self) -> None:
        self.client.get("/api/v1/health", name="/api/v1/health")
