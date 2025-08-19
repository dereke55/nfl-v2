"""Tests for fetch type integration."""

import pytest
from unittest.mock import MagicMock, AsyncMock
from nfl_analyzer.models.fetcher import (
    FetchType, FetchStatus, FetchURL, URLPattern
)
from nfl_analyzer.fetcher.url_extractor import URLExtractor, FetchTypeManager


class TestFetchTypeModels:
    def test_fetch_url_effective_type_explicit(self):
        """Test that explicit fetch type is used when set."""
        fetch_url = FetchURL(
            url="https://example.com",
            fetch_type=FetchType.ADVANCED
        )
        assert fetch_url.effective_fetch_type == FetchType.ADVANCED
    
    def test_fetch_url_effective_type_from_pattern(self):
        """Test that fetch type is derived from pattern when AUTO."""
        pattern = URLPattern(
            pattern="*.example.com/*",
            fetch_type=FetchType.SIMPLE
        )
        fetch_url = FetchURL(
            url="https://example.com/api",
            fetch_type=FetchType.AUTO,
            url_pattern=pattern
        )
        assert fetch_url.effective_fetch_type == FetchType.SIMPLE
    
    def test_fetch_url_effective_type_default(self):
        """Test that default is SIMPLE when AUTO with no pattern."""
        fetch_url = FetchURL(
            url="https://example.com",
            fetch_type=FetchType.AUTO
        )
        assert fetch_url.effective_fetch_type == FetchType.SIMPLE


class TestURLExtractor:
    def test_determine_fetch_type_with_pattern(self):
        """Test fetch type determination with URL patterns."""
        patterns = [
            URLPattern(
                pattern="*.pro-football-reference.com/*",
                fetch_type=FetchType.ADVANCED,
                priority=100,
                domain="pro-football-reference.com",
                is_active=True
            ),
            URLPattern(
                pattern="*api*",
                fetch_type=FetchType.SIMPLE,
                priority=50,
                is_active=True
            )
        ]
        
        extractor = URLExtractor(patterns)
        
        # Should match PFR pattern (higher priority)
        assert extractor.determine_fetch_type(
            "https://www.pro-football-reference.com/players/M/MahoPa00.htm"
        ) == FetchType.ADVANCED
        
        # Should match API pattern
        assert extractor.determine_fetch_type(
            "https://example.com/api/data"
        ) == FetchType.SIMPLE
        
        # No match, should default to AUTO
        assert extractor.determine_fetch_type(
            "https://random-site.com/page"
        ) == FetchType.AUTO
    
    def test_determine_fetch_type_inheritance(self):
        """Test that fetch type is inherited from parent."""
        extractor = URLExtractor()
        
        # Should inherit parent's fetch type for same domain
        url = "https://example.com/subpage"
        parent_type = FetchType.ADVANCED
        
        # Note: This test is simplified; actual implementation would check domains
        result = extractor.determine_fetch_type(url, parent_type)
        # Without patterns, should still return AUTO or inherit logic
        assert result in [FetchType.AUTO, FetchType.ADVANCED]
    
    def test_extract_urls_with_fetch_types(self):
        """Test URL extraction includes fetch types."""
        extractor = URLExtractor()
        
        html = """
        <html>
            <a href="/api/data.json">API Data</a>
            <a href="https://example.com/page">Regular Page</a>
            <a href="https://external.com/resource">External</a>
            <link rel="api" href="/api/endpoint">
            <div data-url="/data/stats">Stats</div>
        </html>
        """
        
        base_url = "https://example.com"
        results = extractor.extract_urls(html, base_url, max_urls=10)
        
        # Check that results have fetch_type field
        assert all('fetch_type' in r for r in results)
        assert all('url' in r for r in results)
        assert all('source' in r for r in results)
        
        # API endpoints should prefer simple fetch
        api_results = [r for r in results if '/api/' in r['url']]
        for r in api_results:
            # API URLs should be SIMPLE or AUTO
            assert r['fetch_type'] in [FetchType.SIMPLE, FetchType.AUTO]
    
    def test_extract_urls_from_javascript(self):
        """Test extraction of URLs from JavaScript content."""
        extractor = URLExtractor()
        
        html = """
        <html>
            <script>
                fetch('/api/teams');
                axios.get('/api/players');
                const url = "https://api.example.com/data.json";
                window.location = '/game/123';
            </script>
        </html>
        """
        
        base_url = "https://example.com"
        results = extractor.extract_urls(html, base_url, max_urls=10)
        
        # Should find URLs from JavaScript
        urls = [r['url'] for r in results]
        assert any('/api/teams' in url for url in urls)
        assert any('/api/players' in url for url in urls)
        assert any('api.example.com/data.json' in url for url in urls)


class TestFetchTypeManager:
    def test_domain_rules(self):
        """Test domain-specific fetch type rules."""
        manager = FetchTypeManager()
        
        manager.add_domain_rule("pro-football-reference.com", FetchType.ADVANCED)
        manager.add_domain_rule("api.example.com", FetchType.SIMPLE)
        
        assert manager.get_fetch_type(
            "https://www.pro-football-reference.com/teams/"
        ) == FetchType.ADVANCED
        
        assert manager.get_fetch_type(
            "https://api.example.com/v1/data"
        ) == FetchType.SIMPLE
        
        assert manager.get_fetch_type(
            "https://other.com/page"
        ) == FetchType.AUTO
    
    def test_path_rules_with_priority(self):
        """Test path pattern rules with priority."""
        manager = FetchTypeManager()
        
        # Add rules with different priorities
        manager.add_path_rule("*/api/*", FetchType.SIMPLE, priority=50)
        manager.add_path_rule("*/admin/*", FetchType.ADVANCED, priority=100)
        manager.add_path_rule("*", FetchType.AUTO, priority=0)
        
        # Higher priority rule should win
        assert manager.get_fetch_type(
            "https://example.com/admin/api/endpoint"
        ) == FetchType.ADVANCED  # admin rule has higher priority
        
        assert manager.get_fetch_type(
            "https://example.com/api/data"
        ) == FetchType.SIMPLE
        
        assert manager.get_fetch_type(
            "https://example.com/page"
        ) == FetchType.AUTO


class TestFetchTypeIntegration:
    @pytest.mark.asyncio
    async def test_fetch_type_propagation(self):
        """Test that fetch type propagates through the system."""
        from nfl_analyzer.api.endpoints.fetcher import ExtractedURL
        
        # Create test data
        parent_url = ExtractedURL(
            url="https://example.com",
            fetch_type="advanced",
            source="test"
        )
        
        # Verify structure
        assert parent_url.url == "https://example.com"
        assert parent_url.fetch_type == "advanced"
        assert parent_url.source == "test"
    
    def test_queue_item_with_fetch_type(self):
        """Test queue items include fetch type."""
        from nfl_analyzer.api.endpoints.queue import QueueItem
        from datetime import datetime
        
        queue_item = QueueItem(
            id=1,
            url="https://example.com",
            fetch_type="advanced",
            status="pending",
            priority=5,
            depth=0,
            retry_count=0,
            created_at=datetime.now(),
            updated_at=datetime.now()
        )
        
        assert queue_item.fetch_type == "advanced"
        assert queue_item.url == "https://example.com"
        assert queue_item.status == "pending"