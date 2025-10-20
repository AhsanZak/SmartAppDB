"""
Advanced Caching System
Improves performance significantly
"""
from typing import Optional, Any
import hashlib
import json
from datetime import datetime, timedelta
from app.core.logger import logger


class CacheManager:
    """
    In-memory cache with TTL support.
    For production, use Redis.
    """
    
    def __init__(self):
        self._cache: dict = {}
        self._ttl: dict = {}
    
    def _generate_key(self, prefix: str, data: Any) -> str:
        """Generate cache key from data."""
        data_str = json.dumps(data, sort_keys=True)
        hash_obj = hashlib.md5(data_str.encode())
        return f"{prefix}:{hash_obj.hexdigest()}"
    
    def get(self, key: str) -> Optional[Any]:
        """Get value from cache."""
        # Check if key exists and not expired
        if key in self._cache:
            if key in self._ttl:
                if datetime.now() > self._ttl[key]:
                    # Expired, remove
                    del self._cache[key]
                    del self._ttl[key]
                    logger.debug(f"Cache expired: {key}")
                    return None
            
            logger.debug(f"Cache hit: {key}")
            return self._cache[key]
        
        logger.debug(f"Cache miss: {key}")
        return None
    
    def set(
        self,
        key: str,
        value: Any,
        ttl_seconds: int = 3600
    ) -> None:
        """Set value in cache with TTL."""
        self._cache[key] = value
        
        if ttl_seconds > 0:
            self._ttl[key] = datetime.now() + timedelta(seconds=ttl_seconds)
        
        logger.debug(f"Cache set: {key} (TTL: {ttl_seconds}s)")
    
    def delete(self, key: str) -> None:
        """Delete value from cache."""
        if key in self._cache:
            del self._cache[key]
        if key in self._ttl:
            del self._ttl[key]
        logger.debug(f"Cache deleted: {key}")
    
    def clear_prefix(self, prefix: str) -> None:
        """Clear all cache entries with given prefix."""
        keys_to_delete = [k for k in self._cache.keys() if k.startswith(prefix)]
        for key in keys_to_delete:
            self.delete(key)
        logger.info(f"Cleared {len(keys_to_delete)} cache entries with prefix: {prefix}")
    
    def clear_all(self) -> None:
        """Clear entire cache."""
        count = len(self._cache)
        self._cache.clear()
        self._ttl.clear()
        logger.info(f"Cleared all cache ({count} entries)")
    
    def get_stats(self) -> dict:
        """Get cache statistics."""
        active_count = len(self._cache)
        expired_count = sum(
            1 for key in self._ttl 
            if datetime.now() > self._ttl[key]
        )
        
        return {
            "total_entries": active_count,
            "expired_entries": expired_count,
            "active_entries": active_count - expired_count,
        }


# Global instance
cache_manager = CacheManager()

