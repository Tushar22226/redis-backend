import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI

from src.cache.redis import redis_client
from src.features.health.router import router as health_router
from src.features.items.router import router as items_router

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("main")

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Initialize the Redis connection pool
    logger.info("Starting up FastAPI application...")
    redis_client.init_pool()
    
    # Verify Redis connectivity
    is_connected = await redis_client.ping()
    if is_connected:
        logger.info("Successfully connected to Redis server.")
    else:
        logger.warning(
            "Redis connection verification failed on startup. "
            "Application will continue running, but caching operations will fail or degrade gracefully."
        )
        
    yield
    
    # Shutdown: Close the Redis connection pool
    logger.info("Shutting down FastAPI application...")
    await redis_client.close()

app = FastAPI(
    title="FastAPI Redis Caching API",
    description="Production-ready FastAPI setup with asynchronous Redis caching.",
    version="1.0.0",
    lifespan=lifespan
)

# Include API routers
app.include_router(health_router)
app.include_router(items_router)
