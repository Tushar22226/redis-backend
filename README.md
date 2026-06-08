# FastAPI Redis Caching Integration

This project contains a production-grade integration of Redis caching into a FastAPI application. It features a dedicated configuration system using `pydantic-settings`, a non-blocking asynchronous Redis client (`redis.asyncio`), robust error-handling/logging to ensure APIs stay healthy when Redis goes down, startup validation checks, and automatic serialization helpers.

## Features
- **Centralized Configuration**: All Redis configuration variables are read from environment variables or a `.env` file using Pydantic Settings.
- **Async Redis**: Reuses a single client connection pool with `redis.asyncio` for non-blocking I/O.
- **Graceful Failovers**: Catches connection errors and logs them, allowing the API to run smoothly without caching even if the Redis server goes down.
- **Startup Connection Validation**: Pings the Redis server on application startup and logs an alert if it is unreachable.
- **Health Checks**: A dedicated `/health/redis` endpoint checks connection status dynamically (useful for container orchestrators like Kubernetes).
- **Auto-Serialization**: Caching helpers handle dictionaries, lists, and other JSON-serializable types automatically.

---

## Directory Structure
```
/home/tushar/redis-backend/
├── src/
│   ├── config/
│   │   ├── settings.py       # Configuration settings schema
│   ├── cache/
│   │   ├── redis.py          # Asynchronous Redis client & cache wrappers
│   ├── features/
│   │   ├── health/
│   │   │   └── router.py     # Health-check endpoints (/health, /health/redis)
│   │   └── items/
│   │       └── router.py     # Example API endpoint showing caching in action
│   └── main.py               # FastAPI application with lifespan management
├── .env.example              # Sample environment configuration file
├── requirements.txt          # Python dependencies
└── README.md                 # Project documentation
```

---

## Prerequisites & Installation

### 1. Install Dependencies
Set up a virtual environment and install dependencies:
```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 2. Configuration Setup
Copy the environment template:
```bash
cp .env.example .env
```
Open `.env` and fill in your Redis connection properties.

### Configuration Properties
| Environment Variable | Default Value | Description |
|---|---|---|
| `REDIS_HOST` | `localhost` | Redis server hostname / IP address |
| `REDIS_PORT` | `6379` | Redis server port |
| `REDIS_PASSWORD` | *(None)* | Password for authentication (leave blank if none) |
| `REDIS_DB` | `0` | Redis database index to use |
| `REDIS_SSL` | `false` | Enable/disable SSL/TLS for secure connections |
| `REDIS_CACHE_TTL` | `300` | Default cache expiration time in seconds |

---

## Running the Application Locally

### 1. Run Redis
You can run a local Redis instance using Docker:
```bash
docker run --name local-redis -p 6379:6379 -d redis
```

### 2. Start FastAPI Server
Start the development server:
```bash
uvicorn src.main:app --reload
```

The documentation UI will be available at `http://127.0.0.1:8000/docs`.

---

## Caching Helper Functions

Import and use these functions inside your routers or service files:

```python
from src.cache.redis import get_cache, set_cache, delete_cache

# 1. Store a value in cache
# If the value is a dictionary or list, it will be automatically serialized to JSON.
await set_cache(key="my-key", value={"name": "Antigravity", "role": "Assistant"}, ttl=300)

# 2. Retrieve a value from cache
# Automatically deserializes JSON back to dicts or lists.
cached_data = await get_cache("my-key")

# 3. Invalidate a cache key
await delete_cache("my-key")
```

---

## Health Checks & Example API Endpoints

- **Health Check Endpoint**: `GET /health`
  - Returns: `{"status": "healthy"}`
- **Redis Connection Status**: `GET /health/redis`
  - Returns: `{"status": "healthy", "redis": "connected"}` (or HTTP 503 if disconnected)
- **Get Item (Cached Example)**: `GET /items/{item_id}`
  - Simulates a slow database operation on the first request. Subsequent requests retrieve the item instantly from Redis cache.
  - Exposes `source: "database"` or `source: "cache"` in the JSON output.
- **Delete Item (Invalidation)**: `DELETE /items/{item_id}`
  - Invalidates the cache for that item.

---

## Production Deployment Considerations

### Secure Authentication
Ensure your Redis instance is password protected. Fill `REDIS_PASSWORD` in your production environment variables. Never hardcode credentials in your repository.

### Secure Transport (SSL/TLS)
If you are deploying to a managed Redis instance (e.g. AWS ElastiCache, Redis Enterprise, Upstash) that requires secure transport, set `REDIS_SSL=true`. The connection pool will automatically use the `rediss://` secure scheme.

### Connection Resilience
The client uses connection pools and defines socket timeouts (`socket_timeout=5.0`). If the Redis server shuts down or suffers a network partition, connections will time out rather than hanging the web server threads.

### Graceful Fallback
All caching operations are wrapped in safe `try/except` blocks. In the event of a cache outage, the system automatically falls back to raw database queries and logs connection warnings.
