#!/usr/bin/env python3
"""Test script for cache functionality with both basic and advanced fetch methods."""

import asyncio
import sys
import time
sys.path.insert(0, '/home/derek/dev/personal/nfl-v2/nfl_framework/src')

from nfl_analyzer.utils.advanced_fetch import advanced_fetch, basic_fetch
from nfl_analyzer.utils.cache_service import get_cache_service


async def test_cache_with_advanced_fetch():
    """Test caching with advanced fetch method."""
    url = "https://www.pro-football-reference.com/years/2024/games.htm"
    cache = get_cache_service()
    
    print("\n" + "="*60)
    print("Testing ADVANCED Fetch with Cache")
    print("="*60)
    
    # Clear cache first
    await cache.clear()
    print("✓ Cache cleared")
    
    # First fetch - should miss cache
    print(f"\n1. First fetch of {url}")
    start = time.time()
    content1 = await advanced_fetch(url, use_cache=True)
    elapsed1 = time.time() - start
    print(f"   ✓ Fetched {len(content1)} bytes in {elapsed1:.2f} seconds")
    
    # Check cache stats
    stats = cache.get_stats()
    print(f"   Cache: {stats['total_entries']} entries, {stats['total_size_mb']} MB")
    
    # Second fetch - should hit cache
    print(f"\n2. Second fetch of {url} (should use cache)")
    start = time.time()
    content2 = await advanced_fetch(url, use_cache=True)
    elapsed2 = time.time() - start
    print(f"   ✓ Fetched {len(content2)} bytes in {elapsed2:.2f} seconds")
    
    # Verify content is the same
    if content1 == content2:
        print("   ✓ Content matches (cache working correctly)")
    else:
        print("   ✗ Content mismatch!")
        
    # Check speed improvement
    if elapsed2 < elapsed1:
        speedup = elapsed1 / elapsed2
        print(f"   ✓ Cache speedup: {speedup:.1f}x faster")
    
    # Third fetch with force refresh
    print(f"\n3. Third fetch with force_refresh=True")
    start = time.time()
    content3 = await advanced_fetch(url, use_cache=True, force_refresh=True)
    elapsed3 = time.time() - start
    print(f"   ✓ Fetched {len(content3)} bytes in {elapsed3:.2f} seconds (fresh fetch)")


async def test_cache_with_basic_fetch():
    """Test caching with basic fetch method."""
    # Use a simpler URL that works with basic fetch
    url = "https://httpbin.org/html"
    cache = get_cache_service()
    
    print("\n" + "="*60)
    print("Testing BASIC Fetch with Cache")
    print("="*60)
    
    # Clear cache first
    await cache.clear()
    print("✓ Cache cleared")
    
    # First fetch - should miss cache
    print(f"\n1. First fetch of {url}")
    start = time.time()
    content1 = await basic_fetch(url, use_cache=True)
    elapsed1 = time.time() - start
    print(f"   ✓ Fetched {len(content1)} bytes in {elapsed1:.2f} seconds")
    
    # Second fetch - should hit cache
    print(f"\n2. Second fetch of {url} (should use cache)")
    start = time.time()
    content2 = await basic_fetch(url, use_cache=True)
    elapsed2 = time.time() - start
    print(f"   ✓ Fetched {len(content2)} bytes in {elapsed2:.2f} seconds")
    
    # Verify content is the same
    if content1 == content2:
        print("   ✓ Content matches (cache working correctly)")
    else:
        print("   ✗ Content mismatch!")
        
    # Check speed improvement
    if elapsed2 < elapsed1:
        speedup = elapsed1 / elapsed2
        print(f"   ✓ Cache speedup: {speedup:.1f}x faster")


async def test_cache_stats():
    """Test cache statistics."""
    cache = get_cache_service()
    
    print("\n" + "="*60)
    print("Cache Statistics")
    print("="*60)
    
    stats = cache.get_stats()
    print(f"Total entries: {stats['total_entries']}")
    print(f"Valid entries: {stats['valid_entries']}")
    print(f"Expired entries: {stats['expired_entries']}")
    print(f"Total size: {stats['total_size_mb']} MB")
    print(f"Cache TTL: {stats['cache_ttl_seconds']} seconds")
    print(f"Cache directory: {stats['cache_dir']}")


async def main():
    """Main test runner."""
    print("Testing Cache Functionality")
    print("="*60)
    
    # Test with advanced fetch
    await test_cache_with_advanced_fetch()
    
    # Test with basic fetch
    await test_cache_with_basic_fetch()
    
    # Show final cache stats
    await test_cache_stats()
    
    print("\n" + "="*60)
    print("All tests complete!")


if __name__ == "__main__":
    asyncio.run(main())