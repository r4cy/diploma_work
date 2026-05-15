import uuid
from contextlib import asynccontextmanager
from urllib.parse import urlparse
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from arq import create_pool
from arq.connections import RedisSettings
from structlog.contextvars import bind_contextvars, clear_contextvars
from app.backend.api.routes import health, messages, sessions, tasks
from app.core.config import settings
from app.core.logging import configure_logging, get_logger
from app.core.exceptions import AppError

configure_logging()
logger = get_logger(__name__)


def _parse_redis(url: str) -> RedisSettings:
    p = urlparse(url)
    db = int(p.path.lstrip("/") or 0)
    return RedisSettings(
        host=p.hostname or "localhost", port=p.port or 6379, database=db
    )


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.redis = await create_pool(_parse_redis(settings.redis_url))
    logger.info("backend_starting")
    yield
    logger.info("backend_stopping")
    await app.state.redis.aclose()


app = FastAPI(
    title="Telegram AI Bot Backend",
    version="0.1.0",
    lifespan=lifespan,
)


@app.middleware("http")
async def trace_id_middleware(request: Request, call_next):
    trace_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
    clear_contextvars()
    bind_contextvars(trace_id=trace_id)
    response = await call_next(request)
    response.headers["X-Request-ID"] = trace_id
    return response


@app.exception_handler(AppError)
async def app_error_handler(request: Request, exc: AppError) -> JSONResponse:
    return JSONResponse(
        status_code=400,
        content={"error": exc.code, "message": exc.message},
    )


@app.exception_handler(Exception)
async def generic_error_handler(
    request: Request, exc: Exception
) -> JSONResponse:
    logger.error("unhandled_error", error=str(exc), exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "error": "internal_error", "message": "Internal server error"
        },
    )


PREFIX = "/api/v1"
app.include_router(health.router, prefix=PREFIX, tags=["health"])
app.include_router(messages.router, prefix=PREFIX, tags=["messages"])
app.include_router(sessions.router, prefix=PREFIX, tags=["sessions"])
app.include_router(tasks.router, prefix=PREFIX, tags=["tasks"])
