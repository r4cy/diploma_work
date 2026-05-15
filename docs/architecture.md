# Архитектура системы

## Общая схема

```
Telegram User
    ↓
Telegram Bot (aiogram) — polling/webhook
    ↓ HTTP POST /api/v1/messages
Backend Service (FastAPI)
    ↓ enqueue_job
Redis Queue (arq)
    ↓
Worker (arq)
    ↓
AI Router
   ↙        ↘
Chat Agent   Copywriter Agent
    ↓
OpenAI Provider (gpt-4.1-mini)
    ↓
Response → Worker → DB → Bot polls /api/v1/tasks/{id} → Bot → User
```

## Компоненты

| Компонент | Технология | Назначение |
|---|---|---|
| Telegram Bot | aiogram 3.x | Прием/отправка сообщений, команды |
| Backend API | FastAPI + SQLAlchemy | Управление сессиями, очередь задач |
| Database | PostgreSQL | Хранение сессий, сообщений, задач |
| Queue | Redis + arq | Асинхронная обработка LLM-запросов |
| Worker | arq Worker | Выполнение задач в фоне |
| Chat Agent | OpenAI | Диалог общего назначения |
| Copywriter Agent | OpenAI | Генерация и переформулирование текстов |

## Поток обработки сообщения

1. Пользователь отправляет сообщение в Telegram
2. Bot передает сообщение в `POST /api/v1/messages`
3. Backend создает/находит сессию, сохраняет сообщение, создает Task
4. Task ставится в очередь Redis
5. Worker берет Task, определяет агента через Router
6. Агент вызывает LLM-провайдер
7. Worker сохраняет ответ в Task и Messages
8. Bot polling-ом ждет готовности Task
9. Bot отправляет ответ пользователю
