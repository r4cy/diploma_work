from arq.connections import RedisSettings
from app.backend.worker.jobs import process_message_job
from app.core.config import settings
from app.core.logging import configure_logging, get_logger

configure_logging()
logger = get_logger(__name__)


def _parse_redis_settings(url: str) -> RedisSettings:
    from urllib.parse import urlparse
    parsed = urlparse(url)
    db = int(parsed.path.lstrip("/") or 0)
    return RedisSettings(host=parsed.hostname or "localhost", port=parsed.port or 6379, database=db)


async def on_startup(ctx: dict) -> None:
    """Recover tasks left in 'running' state from a previous worker crash."""
    from app.db.engine import AsyncSessionFactory
    from app.backend.repositories.task_repository import TaskRepository

    async with AsyncSessionFactory() as db:
        task_repo = TaskRepository(db)
        stuck = await task_repo.get_stuck_running(minutes=5)
        for task in stuck:
            await task_repo.mark_failed(task, "recovered: worker restarted")
        if stuck:
            await db.commit()
        logger.info("worker_startup_recovery", recovered=len(stuck))


class WorkerSettings:
    """arq worker settings — запуск: arq app.backend.worker.worker.WorkerSettings"""
    functions = [process_message_job]
    on_startup = on_startup
    redis_settings = _parse_redis_settings(settings.redis_url)
    max_jobs = 10
    job_timeout = 120


if __name__ == "__main__":
    import subprocess, sys
    logger.info("worker_starting")
    subprocess.run(
        [sys.executable, "-m", "arq", "app.backend.worker.worker.WorkerSettings"],
        check=True,
    )
