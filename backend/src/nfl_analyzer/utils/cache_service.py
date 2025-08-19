"""Cache service for storing and retrieving fetched content."""

import hashlib
import json
import os
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional, Dict, Any, Tuple
import aiofiles
import logging

logger = logging.getLogger(__name__)


class CacheService:
    """Service for caching fetched content to disk."""
    
    def __init__(self, cache_dir: str = "./cache/fetch", cache_ttl: int = 3600):
        """
        Initialize the cache service.
        
        Args:
            cache_dir: Directory to store cache files
            cache_ttl: Time to live for cache entries in seconds (default 1 hour)
        """
        self.cache_dir = Path(cache_dir)
        self.cache_ttl = cache_ttl
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        
        # Create subdirectories for organization
        (self.cache_dir / "content").mkdir(exist_ok=True)
        (self.cache_dir / "metadata").mkdir(exist_ok=True)
        
    def _get_cache_key(self, url: str, method: str = "basic", headers: Optional[Dict] = None) -> str:
        """
        Generate a cache key for a URL.
        
        Args:
            url: The URL to cache
            method: Fetch method used (basic or advanced)
            headers: Optional headers that might affect the response
            
        Returns:
            A hash-based cache key
        """
        # Create a unique key based on URL, method, and relevant headers
        key_parts = [url, method]
        
        # Add relevant headers that might affect the response
        if headers:
            relevant_headers = ["User-Agent", "Accept-Language", "Cookie"]
            for header in relevant_headers:
                if header in headers:
                    key_parts.append(f"{header}:{headers[header]}")
                    
        key_string = "|".join(key_parts)
        return hashlib.sha256(key_string.encode()).hexdigest()
        
    def _get_cache_paths(self, cache_key: str) -> Tuple[Path, Path]:
        """Get the paths for content and metadata files."""
        content_path = self.cache_dir / "content" / f"{cache_key}.html"
        metadata_path = self.cache_dir / "metadata" / f"{cache_key}.json"
        return content_path, metadata_path
        
    async def get(self, url: str, method: str = "basic", 
                  headers: Optional[Dict] = None) -> Optional[Tuple[str, Dict[str, Any]]]:
        """
        Get cached content if available and not expired.
        
        Args:
            url: The URL to look up
            method: Fetch method used
            headers: Optional headers
            
        Returns:
            Tuple of (content, metadata) if cached and valid, None otherwise
        """
        cache_key = self._get_cache_key(url, method, headers)
        content_path, metadata_path = self._get_cache_paths(cache_key)
        
        # Check if cache files exist
        if not content_path.exists() or not metadata_path.exists():
            logger.debug(f"Cache miss for {url} (files not found)")
            return None
            
        try:
            # Read metadata
            async with aiofiles.open(metadata_path, 'r') as f:
                metadata = json.loads(await f.read())
                
            # Check if cache is expired
            cached_time = datetime.fromisoformat(metadata['timestamp'])
            if datetime.now() - cached_time > timedelta(seconds=self.cache_ttl):
                logger.debug(f"Cache expired for {url}")
                # Clean up expired cache
                content_path.unlink(missing_ok=True)
                metadata_path.unlink(missing_ok=True)
                return None
                
            # Read content
            async with aiofiles.open(content_path, 'r', encoding='utf-8') as f:
                content = await f.read()
                
            logger.info(f"Cache hit for {url} (method: {method})")
            return content, metadata
            
        except Exception as e:
            logger.error(f"Error reading cache for {url}: {e}")
            # Clean up corrupt cache
            content_path.unlink(missing_ok=True)
            metadata_path.unlink(missing_ok=True)
            return None
            
    async def set(self, url: str, content: str, method: str = "basic",
                  headers: Optional[Dict] = None, status_code: int = 200,
                  response_headers: Optional[Dict] = None):
        """
        Store content in cache.
        
        Args:
            url: The URL that was fetched
            content: The fetched content
            method: Fetch method used
            headers: Request headers used
            status_code: HTTP status code
            response_headers: Response headers received
        """
        cache_key = self._get_cache_key(url, method, headers)
        content_path, metadata_path = self._get_cache_paths(cache_key)
        
        # Prepare metadata
        metadata = {
            'url': url,
            'method': method,
            'timestamp': datetime.now().isoformat(),
            'status_code': status_code,
            'content_length': len(content),
            'response_headers': response_headers or {},
            'cache_key': cache_key
        }
        
        try:
            # Write content
            async with aiofiles.open(content_path, 'w', encoding='utf-8') as f:
                await f.write(content)
                
            # Write metadata
            async with aiofiles.open(metadata_path, 'w') as f:
                await f.write(json.dumps(metadata, indent=2))
                
            logger.info(f"Cached {url} (method: {method}, size: {len(content)} bytes)")
            
        except Exception as e:
            logger.error(f"Error caching {url}: {e}")
            # Clean up partial writes
            content_path.unlink(missing_ok=True)
            metadata_path.unlink(missing_ok=True)
            
    async def clear(self, older_than: Optional[int] = None):
        """
        Clear cache entries.
        
        Args:
            older_than: Clear entries older than this many seconds (None = clear all)
        """
        cleared = 0
        
        for metadata_file in (self.cache_dir / "metadata").glob("*.json"):
            try:
                if older_than is not None:
                    # Check age
                    with open(metadata_file, 'r') as f:
                        metadata = json.load(f)
                    cached_time = datetime.fromisoformat(metadata['timestamp'])
                    if datetime.now() - cached_time < timedelta(seconds=older_than):
                        continue
                        
                # Remove files
                cache_key = metadata_file.stem
                content_file = self.cache_dir / "content" / f"{cache_key}.html"
                
                metadata_file.unlink(missing_ok=True)
                content_file.unlink(missing_ok=True)
                cleared += 1
                
            except Exception as e:
                logger.error(f"Error clearing cache file {metadata_file}: {e}")
                
        logger.info(f"Cleared {cleared} cache entries")
        return cleared
        
    def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        content_files = list((self.cache_dir / "content").glob("*.html"))
        metadata_files = list((self.cache_dir / "metadata").glob("*.json"))
        
        total_size = sum(f.stat().st_size for f in content_files)
        
        # Count expired entries
        expired = 0
        for metadata_file in metadata_files:
            try:
                with open(metadata_file, 'r') as f:
                    metadata = json.load(f)
                cached_time = datetime.fromisoformat(metadata['timestamp'])
                if datetime.now() - cached_time > timedelta(seconds=self.cache_ttl):
                    expired += 1
            except:
                pass
                
        return {
            'total_entries': len(content_files),
            'expired_entries': expired,
            'valid_entries': len(content_files) - expired,
            'total_size_bytes': total_size,
            'total_size_mb': round(total_size / (1024 * 1024), 2),
            'cache_dir': str(self.cache_dir),
            'cache_ttl_seconds': self.cache_ttl
        }


# Global cache instance
_cache_instance: Optional[CacheService] = None


def get_cache_service(cache_dir: str = "./cache/fetch", cache_ttl: int = 3600) -> CacheService:
    """Get or create the global cache service instance."""
    global _cache_instance
    if _cache_instance is None:
        _cache_instance = CacheService(cache_dir, cache_ttl)
    return _cache_instance