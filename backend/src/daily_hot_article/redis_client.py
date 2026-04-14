"""Redis client for session storage"""
import os
from typing import cast

import redis.asyncio as redis


class RedisClient:
    """Redis async client for session storage.

    Manages connection pool lifecycle.
    """

    _client: redis.Redis | None = None

    def __init__(self, redis_url: str | None = None):
        """Initialize Redis client.

        Args:
            redis_url: Redis connection URL (env: REDIS_URL)
                       Default: redis://localhost:6379/0
        """
        self.redis_url = redis_url or os.environ.get("REDIS_URL", "redis://localhost:6379/0")
        self._pool: redis.ConnectionPool | None = None

    async def connect(self) -> None:
        """Connect to Redis and create connection pool."""
        if self._pool is None:
            self._pool = redis.ConnectionPool.from_url(
                self.redis_url,
                decode_responses=True,
            )
            self._client = redis.Redis(connection_pool=self._pool)

    async def close(self) -> None:
        """Close Redis connection pool."""
        if self._pool is not None:
            await self._client.close()  # type: ignore[union-attr]
            await self._pool.disconnect()
            self._pool = None
            self._client = None

    @property
    def client(self) -> redis.Redis:
        """Get the Redis client.

        Returns:
            Redis client instance

        Raises:
            RuntimeError: If not connected yet
        """
        if self._client is None:
            raise RuntimeError("Redis client not connected. Call connect() first.")
        return self._client

    async def get(self, key: str) -> str | None:
        """Get value by key."""
        result = await self.client.get(key)
        return cast(str, result) if result else None

    async def set(
        self,
        key: str,
        value: str,
        ex: int | None = None,
    ) -> bool:
        """Set key-value pair with optional expiration."""
        result = await self.client.set(key, value, ex=ex)
        return bool(result)

    async def delete(self, *keys: str) -> int:
        """Delete one or more keys."""
        result = await self.client.delete(*keys)
        return int(result)

    async def exists(self, *keys: str) -> int:
        """Check if keys exist."""
        result = await self.client.exists(*keys)
        return int(result)

    async def expire(self, key: str, seconds: int) -> bool:
        """Set expiration on a key."""
        result = await self.client.expire(key, seconds)
        return bool(result)

    async def ttl(self, key: str) -> int:
        """Get remaining time to live for a key."""
        result = await self.client.ttl(key)
        return int(result)


# Global Redis client instance
_redis_client: RedisClient | None = None


async def get_redis_client() -> RedisClient:
    """Get global Redis client instance.

    Returns:
        RedisClient instance
    """
    global _redis_client
    if _redis_client is None:
        _redis_client = RedisClient()
        await _redis_client.connect()
    return _redis_client


async def close_redis() -> None:
    """Close global Redis connection."""
    global _redis_client
    if _redis_client is not None:
        await _redis_client.close()
        _redis_client = None