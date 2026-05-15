from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_env: str = "dev"
    app_debug: bool = False
    app_host: str = "0.0.0.0"
    app_port: int = 8000

    bot_token: str = ""
    bot_webhook_url: str = ""
    backend_url: str = "http://backend:8000"

    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/telegram_ai_bot"
    redis_url: str = "redis://localhost:6379/0"

    openai_api_key: str = ""
    openai_model: str = "gpt-4.1-mini"
    openai_base_url: str = ""  # для Groq: https://api.groq.com/openai/v1

    bot_proxy: str = ""  # прокси для бота, напр: socks5://127.0.0.1:1080

    default_agent: str = "chat"
    default_mode: str = "chat"
    max_context_messages: int = 12

    log_level: str = "INFO"


settings = Settings()
