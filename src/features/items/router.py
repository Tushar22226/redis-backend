import asyncio
from fastapi import APIRouter, HTTPException, status
from src.cache.redis import get_cache, set_cache, delete_cache

router = APIRouter(prefix="/items", tags=["items"])

@router.get("/{item_id}", status_code=status.HTTP_200_OK)
async def get_item(item_id: str):
    """Retrieve an item. Caches the result to speed up subsequent requests.
    
    If cached, returns instantly. Otherwise, performs a simulated database lookup
    (taking 1.5 seconds) and caches the result for future queries.
    """
    cache_key = f"item:{item_id}"
    
    # Try fetching from cache
    cached_item = await get_cache(cache_key)
    if cached_item is not None:
        return {
            "source": "cache",
            "data": cached_item
        }
    
    # Simulate a slow database call
    await asyncio.sleep(1.5)
    
    # Mock database object
    item_data = {
        "item_id": item_id,
        "name": f"Mock Item {item_id}",
        "description": "This is a mocked item stored in the database.",
        "price": 99.99
    }
    
    # Save result to cache (TTL: 60 seconds)
    await set_cache(cache_key, item_data, ttl=60)
    
    return {
        "source": "database",
        "data": item_data
    }

@router.delete("/{item_id}", status_code=status.HTTP_200_OK)
async def delete_item(item_id: str):
    """Delete an item and invalidate its cache."""
    cache_key = f"item:{item_id}"
    
    # Invalidate cache
    await delete_cache(cache_key)
    
    return {
        "message": f"Item {item_id} deleted and cache invalidated."
    }
