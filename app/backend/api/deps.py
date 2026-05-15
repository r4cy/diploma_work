from typing import AsyncGenerator
from fastapi import Request
from sqlalchemy.ext.asyncio import AsyncSession
from arq.connections import ArqRedis
from app.db.engine import AsyncSessionFactory


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionFactory() as session:
        async with session.begin():
            yield session


async def get_redis(request: Request) -> ArqRedis:
    """Return the shared arq pool stored in app.state at startup."""
    return request.app.state.redis
