# Схема базы данных

## Таблица `sessions`

| Поле | Тип | Описание |
|---|---|---|
| `id` | UUID | Первичный ключ |
| `telegram_user_id` | BIGINT | ID пользователя Telegram |
| `telegram_chat_id` | BIGINT | ID чата Telegram |
| `mode` | VARCHAR(50) | Активный режим: `chat`, `copywriter` |
| `status` | VARCHAR(50) | Статус: `active`, `closed`, `error` |
| `summary_context` | TEXT | Сжатый контекст (опционально) |
| `last_agent` | VARCHAR(100) | Последний использованный агент |
| `created_at` | TIMESTAMP | Дата создания |
| `updated_at` | TIMESTAMP | Дата обновления |
| `last_activity_at` | TIMESTAMP | Последняя активность |

Индекс: `(telegram_user_id, telegram_chat_id)`

## Таблица `messages`

| Поле | Тип | Описание |
|---|---|---|
| `id` | UUID | Первичный ключ |
| `session_id` | UUID | FK → sessions.id |
| `role` | VARCHAR(20) | `user`, `assistant`, `system` |
| `text` | TEXT | Текст сообщения |
| `source` | VARCHAR(50) | `telegram`, `backend`, `agent` |
| `created_at` | TIMESTAMP | Дата создания |

Индекс: `(session_id)`

## Таблица `tasks`

| Поле | Тип | Описание |
|---|---|---|
| `id` | UUID | Первичный ключ |
| `session_id` | UUID | FK → sessions.id |
| `agent_name` | VARCHAR(100) | Имя агента |
| `status` | VARCHAR(50) | `queued`, `running`, `done`, `failed` |
| `request_text` | TEXT | Запрос пользователя |
| `response_text` | TEXT | Ответ агента |
| `error_message` | TEXT | Текст ошибки |
| `created_at` | TIMESTAMP | Создание |
| `started_at` | TIMESTAMP | Начало обработки |
| `finished_at` | TIMESTAMP | Завершение |
