from fastapi import APIRouter, HTTPException, status
from src.cache.redis import redis_client

router = APIRouter(prefix="/health", tags=["health"])

@router.get("", status_code=status.HTTP_200_OK)
async def health_check():
    """Simple API health check endpoint."""
    return {"status": "healthy"}

@router.get("/redis", status_code=status.HTTP_200_OK)
async def health_redis():
    """Redis health check endpoint.
    
    Verifies that the Redis client is alive and connected.
    If Redis is unreachable, returns 503 Service Unavailable.
    """
    is_connected = await redis_client.ping()
    if not is_connected:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"status": "unhealthy", "redis": "disconnected"}
        )
    return {"status": "healthy", "redis": "connected"}
