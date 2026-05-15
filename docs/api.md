# Backend API Reference

Base URL: `http://localhost:8000/api/v1`

## Endpoints

### POST /messages
Прием нового сообщения от Telegram-бота.

**Request:**
```json
{
  "telegram_user_id": 123,
  "telegram_chat_id": 456,
  "telegram_message_id": 789,
  "text": "Напиши короткий рекламный текст"
}
```

**Response:**
```json
{
  "session_id": "uuid",
  "status": "accepted",
  "task_id": "uuid"
}
```

---

### GET /tasks/{task_id}
Получение статуса задачи обработки.

**Response:**
```json
{
  "id": "uuid",
  "session_id": "uuid",
  "agent_name": "chat",
  "status": "done",
  "request_text": "...",
  "response_text": "...",
  "error_message": null,
  "created_at": "...",
  "started_at": "...",
  "finished_at": "..."
}
```

Статусы задачи: `queued`, `running`, `done`, `failed`

---

### POST /sessions/reset
Сброс контекста и создание новой сессии.

**Request:**
```json
{ "telegram_user_id": 123, "telegram_chat_id": 456 }
```

---

### POST /sessions/new
Создание новой сессии (аналогично reset).

---

### POST /sessions/mode
Смена режима работы.

**Request:**
```json
{
  "telegram_user_id": 123,
  "telegram_chat_id": 456,
  "mode": "copywriter"
}
```

Допустимые значения mode: `chat`, `copywriter`

---

### GET /sessions/status
Получение статуса активной сессии.

**Query params:** `telegram_user_id`, `telegram_chat_id`

---

### GET /health
Проверка доступности backend.

**Response:** `{ "status": "ok" }`
