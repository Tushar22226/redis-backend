import json
import logging
from typing import Any
import redis.asyncio as aioredis
from redis.exceptions import ConnectionError, RedisError, TimeoutError

from src.config.settings import settings

logger = logging.getLogger("redis_cache")

class RedisClient:
    def __init__(self):
        self.client: aioredis.Redis | None = None
        self._pool: aioredis.ConnectionPool | None = None

    def init_pool(self) -> None:
        """Initialize the Redis connection pool."""
        if self._pool is not None:
            return

        try:
            # Construct connection URL
            scheme = "rediss" if settings.REDIS_SSL else "redis"
            password_part = f":{settings.REDIS_PASSWORD}@" if settings.REDIS_PASSWORD else ""
            url = f"{scheme}://{password_part}{settings.REDIS_HOST}:{settings.REDIS_PORT}/{settings.REDIS_DB}"

            logger.info(f"Initializing Redis connection pool at {scheme}://{settings.REDIS_HOST}:{settings.REDIS_PORT}")
            
            # Use decode_responses=True to get string data from Redis instead of bytes
            self._pool = aioredis.ConnectionPool.from_url(
                url,
                decode_responses=True,
                max_connections=20,
                socket_timeout=5.0,  # Avoid hanging indefinitely on connection loss
                socket_connect_timeout=5.0,
            )
            self.client = aioredis.Redis(connection_pool=self._pool)
        except Exception as e:
            logger.error(f"Failed to create Redis connection pool: {e}", exc_info=True)
            self.client = None
            self._pool = None

    async def close(self) -> None:
        """Close the Redis connection pool."""
        if self._pool:
            try:
                await self._pool.disconnect()
                logger.info("Redis connection pool disconnected.")
            except Exception as e:
                logger.error(f"Error disconnecting Redis connection pool: {e}", exc_info=True)
            finally:
                self._pool = None
                self.client = None

    async def ping(self) -> bool:
        """Ping the Redis server to verify connectivity.
        
        Returns:
            True if healthy, False if down.
        """
        if self.client is None:
            return False
        try:
            return await self.client.ping()
        except (ConnectionError, TimeoutError, RedisError) as e:
            logger.error(f"Redis health check failed (ping failed): {e}")
            return False

# Global singleton client instance
redis_client = RedisClient()

async def get_cache(key: str) -> Any:
    """Retrieve value from cache.
    
    If the value was saved as a JSON object/list, it will be automatically loaded and returned.
    If Redis is down or key doesn't exist, returns None.
    """
    if redis_client.client is None:
        logger.warning(f"Redis client not initialized. Cannot retrieve key: {key}")
        return None
    try:
        data = await redis_client.client.get(key)
        if data is None:
            return None
        
        # Try to deserialize from JSON
        try:
            return json.loads(data)
        except (json.JSONDecodeError, TypeError):
            return data
    except (ConnectionError, TimeoutError) as e:
        logger.error(f"Redis connection error on get_cache for key '{key}': {e}")
        return None
    except RedisError as e:
        logger.error(f"Redis error on get_cache for key '{key}': {e}")
        return None

async def set_cache(key: str, value: Any, ttl: int | None = None) -> bool:
    """Store a value in cache with a TTL (in seconds).
    
    Non-string values are automatically serialized to JSON.
    If Redis is down, handles the error gracefully and returns False.
    """
    if redis_client.client is None:
        logger.warning(f"Redis client not initialized. Cannot set key: {key}")
        return False
    try:
        ttl = ttl if ttl is not None else settings.REDIS_CACHE_TTL
        
        # Serialize to JSON if it's not a string
        if not isinstance(value, str):
            serialized_value = json.dumps(value)
        else:
            serialized_value = value
            
        await redis_client.client.set(key, serialized_value, ex=ttl)
        return True
    except (ConnectionError, TimeoutError) as e:
        logger.error(f"Redis connection error on set_cache for key '{key}': {e}")
        return False
    except RedisError as e:
        logger.error(f"Redis error on set_cache for key '{key}': {e}")
        return False

async def delete_cache(key: str) -> bool:
    """Delete a key from cache.
    
    If Redis is down, handles the error gracefully and returns False.
    """
    if redis_client.client is None:
        logger.warning(f"Redis client not initialized. Cannot delete key: {key}")
        return False
    try:
        result = await redis_client.client.delete(key)
        return bool(result)
    except (ConnectionError, TimeoutError) as e:
        logger.error(f"Redis connection error on delete_cache for key '{key}': {e}")
        return False
    except RedisError as e:
        logger.error(f"Redis error on delete_cache for key '{key}': {e}")
        return False
