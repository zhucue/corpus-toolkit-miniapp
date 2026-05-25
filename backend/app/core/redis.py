from typing import cast

from redis import asyncio as redis_asyncio
from redis.exceptions import RedisError

from app.core.config import settings


class RedisClientProtocol:
    async def ping(self) -> object: ...
    async def close(self) -> None: ...


async def ping_redis() -> bool:
    client = cast(
        "RedisClientProtocol",
        redis_asyncio.from_url(settings.redis_url, socket_connect_timeout=0.2),  # type: ignore[reportUnknownMemberType]
    )
    try:
        response = await client.ping()
        return bool(response)
    except (OSError, RedisError, TimeoutError):
        return False
    finally:
        await client.close()
