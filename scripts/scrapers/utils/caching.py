"""
Caching utilities for scraping results
"""
import json
import pickle
from pathlib import Path
from typing import Any, Optional
import hashlib
from datetime import datetime, timedelta


class FileCache:
    """File-based cache for scraping results"""
    
    def __init__(self, cache_dir: str, ttl: int = 3600):
        self.cache_dir = Path(cache_dir)
        self.ttl = ttl
        self.cache_dir.mkdir(parents=True, exist_ok=True)
    
    def _get_file_path(self, key: str) -> Path:
        """Get file path for cache key"""
        return self.cache_dir / f"{key}.json"
    
    def get(self, key: str) -> Optional[Any]:
        """Get cached value"""
        file_path = self._get_file_path(key)
        
        if not file_path.exists():
            return None
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # Check TTL
            cached_time = datetime.fromisoformat(data['timestamp'])
            if datetime.now() - cached_time > timedelta(seconds=self.ttl):
                file_path.unlink()  # Remove expired cache
                return None
            
            return data['value']
        except (json.JSONDecodeError, KeyError, ValueError):
            # Remove corrupted cache files
            file_path.unlink()
            return None
    
    def set(self, key: str, value: Any) -> None:
        """Set cached value"""
        file_path = self._get_file_path(key)
        
        cache_data = {
            'value': value,
            'timestamp': datetime.now().isoformat(),
            'key': key
        }
        
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(cache_data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"Failed to write cache: {e}")


class MemoryCache:
    """In-memory cache for temporary storage"""
    
    def __init__(self, ttl: int = 3600):
        self.ttl = ttl
        self._cache = {}
    
    def get(self, key: str) -> Optional[Any]:
        """Get cached value from memory"""
        if key not in self._cache:
            return None
        
        data, timestamp = self._cache[key]
        if datetime.now() - timestamp > timedelta(seconds=self.ttl):
            del self._cache[key]
            return None
        
        return data
    
    def set(self, key: str, value: Any) -> None:
        """Set cached value in memory"""
        self._cache[key] = (value, datetime.now())


class Cache:
    """Generic cache interface supporting multiple backends"""
    
    def __init__(self, backend: str = "file", cache_dir: str = "./cache", ttl: int = 3600):
        """
        Initialize cache with specified backend
        
        Args:
            backend: Cache backend ("file", "memory", "redis")
            cache_dir: Directory for file cache
            ttl: Time-to-live in seconds
        """
        self.backend_type = backend
        self.ttl = ttl
        
        if backend == "file":
            self._backend = FileCache(cache_dir, ttl)
        elif backend == "memory":
            self._backend = MemoryCache(ttl)
        else:
            # Default to memory cache
            self._backend = MemoryCache(ttl)
    
    def get(self, key: str) -> Optional[Any]:
        """Get value from cache"""
        return self._backend.get(key)
    
    def set(self, key: str, value: Any, ttl: Optional[int] = None) -> None:
        """Set value in cache"""
        # Note: Individual TTL not supported by all backends
        self._backend.set(key, value)
    
    def exists(self, key: str) -> bool:
        """Check if key exists in cache"""
        return self.get(key) is not None