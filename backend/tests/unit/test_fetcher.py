"""
Unit tests for the fetcher module
"""

import pytest
import asyncio
import aiohttp
from unittest.mock import Mock, patch, AsyncMock, MagicMock
from datetime import datetime, timedelta
from pathlib import Path
import tempfile
import json
import gzip

from src.nfl_analyzer.fetcher import (
    Fetcher, FetcherConfig, CacheManager,
    FetchRequest, FetchResponse, FetchResult, FetchStatus,
    UserAgentRotator, HTTPMethod
)
from src.nfl_analyzer.fetcher.middleware import (
    RateLimitMiddleware, RetryMiddleware, HeadersMiddleware,
    DelayMiddleware, CookieMiddleware
)


class TestFetcherConfig:
    """Test FetcherConfig class"""
    
    def test_default_config(self):
        """Test default configuration values"""
        config = FetcherConfig()
        
        assert config.cache_enabled is True
        assert config.cache_dir == "./cache"
        assert config.cache_ttl_hours == 24
        assert config.timeout_seconds == 30
        assert config.max_retries == 3
        assert config.requests_per_second == 2.0
    
    def test_from_env(self, monkeypatch):
        """Test loading config from environment"""
        monkeypatch.setenv("FETCHER_CACHE_DIR", "/tmp/test_cache")
        monkeypatch.setenv("FETCHER_CACHE_TTL_HOURS", "48")
        monkeypatch.setenv("FETCHER_REQUESTS_PER_SECOND", "5.0")
        
        config = FetcherConfig.from_env()
        
        assert config.cache_dir == "/tmp/test_cache"
        assert config.cache_ttl_hours == 48
        assert config.requests_per_second == 5.0
    
    def test_for_domain(self):
        """Test domain-specific configuration"""
        config = FetcherConfig()
        domain_config = config.for_domain("example.com")
        
        # Currently returns self, but can be extended
        assert domain_config == config


class TestUserAgentRotator:
    """Test UserAgentRotator class"""
    
    def test_get_random(self):
        """Test getting random user agent"""
        rotator = UserAgentRotator()
        
        agent1 = rotator.get_random()
        agent2 = rotator.get_random()
        
        assert isinstance(agent1, str)
        assert len(agent1) > 0
        assert "Mozilla" in agent1
    
    def test_get_for_domain_consistency(self):
        """Test consistent user agent for domain"""
        rotator = UserAgentRotator()
        
        domain = "example.com"
        agent1 = rotator.get_for_domain(domain)
        agent2 = rotator.get_for_domain(domain)
        
        # Should return same agent for same domain
        assert agent1 == agent2
    
    def test_rotate_for_domain(self):
        """Test rotating user agent for domain"""
        rotator = UserAgentRotator()
        
        domain = "example.com"
        agent1 = rotator.get_for_domain(domain)
        agent2 = rotator.rotate_for_domain(domain)
        
        # Should return different agent after rotation
        assert agent1 != agent2
    
    def test_get_browser_specific(self):
        """Test getting browser-specific user agents"""
        rotator = UserAgentRotator()
        
        chrome = rotator.get_chrome()
        assert "Chrome" in chrome
        
        firefox = rotator.get_firefox()
        assert "Firefox" in firefox
        
        safari = rotator.get_safari()
        assert "Safari" in safari
    
    def test_clear_domain_cache(self):
        """Test clearing domain cache"""
        rotator = UserAgentRotator()
        
        domain = "example.com"
        agent1 = rotator.get_for_domain(domain)
        
        rotator.clear_domain_cache(domain)
        
        # After clearing, might get different agent
        agent2 = rotator.get_for_domain(domain)
        # Can't guarantee different due to hash-based selection
        assert isinstance(agent2, str)


class TestCacheManager:
    """Test CacheManager class"""
    
    @pytest.fixture
    def cache_manager(self):
        """Create cache manager with temp directory"""
        with tempfile.TemporaryDirectory() as tmpdir:
            yield CacheManager(cache_dir=tmpdir, ttl_hours=1)
    
    def test_cache_path_generation(self, cache_manager):
        """Test cache path generation"""
        url = "https://example.com/test/path?param=value"
        content_path, metadata_path = cache_manager._get_cache_path(url)
        
        assert "example.com" in str(content_path)
        assert content_path.suffix in (".gz", ".bin")
        assert metadata_path.suffix == ".json"
    
    def test_set_and_get(self, cache_manager):
        """Test storing and retrieving from cache"""
        url = "https://example.com/test"
        response = FetchResponse(
            url=url,
            status_code=200,
            headers={"Content-Type": "text/html"},
            content=b"Test content",
            text="Test content",
            elapsed_ms=100
        )
        
        # Store in cache
        cache_path = cache_manager.set(url, response)
        assert cache_path is not None
        
        # Retrieve from cache
        cached = cache_manager.get(url)
        assert cached is not None
        assert cached.response.status_code == 200
        assert cached.response.content == b"Test content"
        assert cached.response.from_cache is True
    
    def test_cache_expiry(self, cache_manager):
        """Test cache expiration"""
        url = "https://example.com/test"
        response = FetchResponse(
            url=url,
            status_code=200,
            headers={},
            content=b"Test",
            text="Test",
            elapsed_ms=50
        )
        
        # Store with very short TTL
        cache_manager.set(url, response, ttl_hours=0)
        
        # Should be expired immediately
        cached = cache_manager.get(url)
        assert cached is None
    
    def test_invalidate(self, cache_manager):
        """Test cache invalidation"""
        url = "https://example.com/test"
        response = FetchResponse(
            url=url,
            status_code=200,
            headers={},
            content=b"Test",
            text="Test",
            elapsed_ms=50
        )
        
        # Store and then invalidate
        cache_manager.set(url, response)
        removed = cache_manager.invalidate(url)
        assert removed is True
        
        # Should not be in cache
        cached = cache_manager.get(url)
        assert cached is None
    
    def test_cleanup(self, cache_manager):
        """Test cache cleanup"""
        # Add multiple entries
        for i in range(5):
            url = f"https://example.com/test{i}"
            response = FetchResponse(
                url=url,
                status_code=200,
                headers={},
                content=f"Test {i}".encode(),
                text=f"Test {i}",
                elapsed_ms=50
            )
            cache_manager.set(url, response, ttl_hours=0 if i < 3 else 24)
        
        # Cleanup expired entries
        removed = cache_manager.cleanup()
        assert removed >= 3  # At least the 3 expired entries
    
    def test_get_stats(self, cache_manager):
        """Test getting cache statistics"""
        # Add some entries
        for i in range(3):
            url = f"https://example.com/test{i}"
            response = FetchResponse(
                url=url,
                status_code=200,
                headers={},
                content=f"Test content {i}".encode(),
                text=f"Test content {i}",
                elapsed_ms=50
            )
            cache_manager.set(url, response)
        
        stats = cache_manager.get_stats()
        
        assert stats["total_entries"] == 3
        assert stats["active_entries"] == 3
        assert stats["expired_entries"] == 0
        assert "example.com" in stats["domains"]


class TestMiddleware:
    """Test middleware classes"""
    
    @pytest.mark.asyncio
    async def test_rate_limit_middleware(self):
        """Test rate limiting middleware"""
        middleware = RateLimitMiddleware(requests_per_second=10, burst_size=2)
        
        request = FetchRequest(url="https://example.com/test")
        
        # First few requests should go through quickly
        start = asyncio.get_event_loop().time()
        for _ in range(2):
            await middleware.process_request(request)
        
        # Next request should be delayed
        await middleware.process_request(request)
        elapsed = asyncio.get_event_loop().time() - start
        
        # Should have some delay
        assert elapsed > 0.05  # At least some delay
    
    @pytest.mark.asyncio
    async def test_retry_middleware(self):
        """Test retry middleware"""
        middleware = RetryMiddleware(max_retries=3, backoff_factor=0.1)
        
        request = FetchRequest(url="https://example.com/test")
        error = Exception("Test error")
        
        # First error should return None (allow retry)
        result = await middleware.handle_error(request, error)
        assert result is None
        
        # Should track retry count
        assert middleware._retry_counts.get("GET:https://example.com/test") == 1
    
    @pytest.mark.asyncio
    async def test_headers_middleware(self):
        """Test headers middleware"""
        middleware = HeadersMiddleware()
        
        request = FetchRequest(url="https://example.com/test")
        processed = await middleware.process_request(request)
        
        # Should add default headers
        assert "Accept" in processed.headers
        assert "Accept-Language" in processed.headers
        assert "DNT" in processed.headers
    
    @pytest.mark.asyncio
    async def test_cookie_middleware(self):
        """Test cookie middleware"""
        middleware = CookieMiddleware()
        
        # Process response with Set-Cookie
        response = FetchResponse(
            url="https://example.com/test",
            status_code=200,
            headers={"Set-Cookie": "session=abc123; Path=/"},
            content=b"",
            text="",
            elapsed_ms=50
        )
        
        await middleware.process_response(response)
        
        # Process request to same domain
        request = FetchRequest(url="https://example.com/other")
        processed = await middleware.process_request(request)
        
        # Should add cookie header
        assert "Cookie" in processed.headers
        assert "session=abc123" in processed.headers["Cookie"]


class TestFetcher:
    """Test main Fetcher class"""
    
    @pytest.fixture
    def fetcher(self):
        """Create fetcher with temp cache directory"""
        with tempfile.TemporaryDirectory() as tmpdir:
            config = FetcherConfig(cache_dir=tmpdir, cache_ttl_hours=1)
            yield Fetcher(config)
    
    @pytest.mark.asyncio
    async def test_fetch_success(self, fetcher):
        """Test successful fetch"""
        with patch("aiohttp.ClientSession") as mock_session_class:
            # Mock response
            mock_response = AsyncMock()
            mock_response.status = 200
            mock_response.headers = {"Content-Type": "text/html"}
            mock_response.read = AsyncMock(return_value=b"Test content")
            mock_response.charset = "utf-8"
            mock_response.url = "https://example.com/test"
            
            # Mock session
            mock_session = AsyncMock()
            mock_session.closed = False
            mock_session.request = AsyncMock(return_value=mock_response)
            mock_session.__aenter__ = AsyncMock(return_value=mock_response)
            mock_session.__aexit__ = AsyncMock()
            mock_session_class.return_value = mock_session
            
            # Set session
            fetcher._session = mock_session
            
            # Fetch URL
            result = await fetcher.fetch("https://example.com/test")
            
            assert result.success is True
            assert result.response is not None
            assert result.response.status_code == 200
            assert result.response.content == b"Test content"
    
    @pytest.mark.asyncio
    async def test_fetch_with_cache(self, fetcher):
        """Test fetching with cache"""
        url = "https://example.com/test"
        
        # Manually add to cache
        response = FetchResponse(
            url=url,
            status_code=200,
            headers={"Content-Type": "text/html"},
            content=b"Cached content",
            text="Cached content",
            elapsed_ms=100
        )
        fetcher.cache_manager.set(url, response)
        
        # Fetch should return cached version
        result = await fetcher.fetch(url)
        
        assert result.success is True
        assert result.status == FetchStatus.CACHED
        assert result.response.from_cache is True
        assert result.response.content == b"Cached content"
    
    @pytest.mark.asyncio
    async def test_fetch_force_refresh(self, fetcher):
        """Test force refresh bypasses cache"""
        url = "https://example.com/test"
        
        # Add to cache
        cached_response = FetchResponse(
            url=url,
            status_code=200,
            headers={},
            content=b"Cached",
            text="Cached",
            elapsed_ms=50
        )
        fetcher.cache_manager.set(url, cached_response)
        
        with patch("aiohttp.ClientSession") as mock_session_class:
            # Mock fresh response
            mock_response = AsyncMock()
            mock_response.status = 200
            mock_response.headers = {}
            mock_response.read = AsyncMock(return_value=b"Fresh content")
            mock_response.charset = "utf-8"
            mock_response.url = url
            
            mock_session = AsyncMock()
            mock_session.closed = False
            mock_session.request = AsyncMock(return_value=mock_response)
            mock_session.__aenter__ = AsyncMock(return_value=mock_response)
            mock_session.__aexit__ = AsyncMock()
            mock_session_class.return_value = mock_session
            
            fetcher._session = mock_session
            
            # Fetch with force_refresh
            result = await fetcher.fetch(url, force_refresh=True)
            
            assert result.success is True
            assert result.response.content == b"Fresh content"
            assert result.response.from_cache is False
    
    @pytest.mark.asyncio
    async def test_bulk_fetch(self, fetcher):
        """Test bulk fetching"""
        urls = [
            "https://example.com/test1",
            "https://example.com/test2",
            "https://example.com/test3"
        ]
        
        with patch.object(fetcher, "fetch") as mock_fetch:
            # Mock individual fetches
            mock_fetch.side_effect = [
                FetchResult(
                    request=FetchRequest(url=url),
                    response=FetchResponse(
                        url=url,
                        status_code=200,
                        headers={},
                        content=f"Content {i}".encode(),
                        text=f"Content {i}",
                        elapsed_ms=50
                    ),
                    status=FetchStatus.SUCCESS
                )
                for i, url in enumerate(urls)
            ]
            
            results = await fetcher.bulk_fetch(urls, max_concurrent=2)
            
            assert len(results) == 3
            assert all(r.success for r in results)
            assert mock_fetch.call_count == 3
    
    @pytest.mark.asyncio
    async def test_fetch_error_handling(self, fetcher):
        """Test error handling during fetch"""
        with patch("aiohttp.ClientSession") as mock_session_class:
            mock_session = AsyncMock()
            mock_session.closed = False
            mock_session.request = AsyncMock(side_effect=aiohttp.ClientError("Connection error"))
            mock_session_class.return_value = mock_session
            
            fetcher._session = mock_session
            
            result = await fetcher.fetch("https://example.com/test")
            
            assert result.success is False
            assert result.status == FetchStatus.FAILED
            assert "Client error" in result.error
    
    @pytest.mark.asyncio
    async def test_get_stats(self, fetcher):
        """Test getting fetcher statistics"""
        # Simulate some fetches
        fetcher.stats.total_fetches = 10
        fetcher.stats.successful_fetches = 8
        fetcher.stats.failed_fetches = 2
        fetcher.stats.cached_hits = 3
        
        stats = await fetcher.get_stats()
        
        assert stats.total_fetches == 10
        assert stats.success_rate == 0.8
        assert stats.cache_hit_rate == 0.3
    
    @pytest.mark.asyncio
    async def test_context_manager(self):
        """Test fetcher as async context manager"""
        config = FetcherConfig()
        
        async with Fetcher(config) as fetcher:
            assert fetcher is not None
            assert fetcher._session is None or not fetcher._session.closed
        
        # Session should be closed after context exit
        if fetcher._session:
            assert fetcher._session.closed


class TestFetchModels:
    """Test fetch model classes"""
    
    def test_fetch_request(self):
        """Test FetchRequest model"""
        request = FetchRequest(
            url="https://example.com/test?param=value",
            method=HTTPMethod.POST,
            headers={"Custom": "Header"}
        )
        
        assert request.domain == "example.com"
        assert request.path == "/test"
        assert request.query_params == "param=value"
        assert request.method == HTTPMethod.POST
    
    def test_fetch_response(self):
        """Test FetchResponse model"""
        response = FetchResponse(
            url="https://example.com",
            status_code=200,
            headers={"Content-Type": "application/json"},
            content=b'{"test": true}',
            text='{"test": true}',
            elapsed_ms=150
        )
        
        assert response.content_type == "application/json"
        assert response.content_length == 14
        assert response.is_json() is True
        assert response.is_html() is False
        assert len(response.content_hash) == 64  # SHA-256 hash
    
    def test_fetch_result(self):
        """Test FetchResult model"""
        request = FetchRequest(url="https://example.com")
        result = FetchResult(request=request)
        
        assert result.status == FetchStatus.PENDING
        assert result.success is False
        assert result.failed is False
        
        # Update to success
        result.status = FetchStatus.SUCCESS
        result.response = FetchResponse(
            url="https://example.com",
            status_code=200,
            headers={},
            content=b"Success",
            text="Success",
            elapsed_ms=100
        )
        
        assert result.success is True
        assert result.content == b"Success"
        assert result.text == "Success"
    
    def test_fetch_history_record(self):
        """Test FetchHistoryRecord model"""
        request = FetchRequest(url="https://example.com/test")
        response = FetchResponse(
            url="https://example.com/test",
            status_code=200,
            headers={"Content-Type": "text/html"},
            content=b"Test",
            text="Test",
            elapsed_ms=100
        )
        result = FetchResult(
            request=request,
            response=response,
            status=FetchStatus.SUCCESS
        )
        
        record = FetchHistoryRecord.from_result(result)
        
        assert record.url == "https://example.com/test"
        assert record.domain == "example.com"
        assert record.status == "success"
        assert record.status_code == 200
        assert record.content_type == "text/html"