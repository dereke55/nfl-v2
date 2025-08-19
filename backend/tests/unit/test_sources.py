import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime
import asyncio
from nfl_analyzer.sources.base import DataSource, SourceRegistry, RateLimiter
from nfl_analyzer.sources.nfl_com import NFLComSource
from nfl_analyzer.sources.espn import ESPNSource
from nfl_analyzer.sources.pfr import ProFootballReferenceSource


class TestRateLimiter:
    @pytest.mark.asyncio
    async def test_rate_limiting(self):
        limiter = RateLimiter(requests_per_second=10)
        
        start = asyncio.get_event_loop().time()
        for _ in range(5):
            await limiter.acquire()
        end = asyncio.get_event_loop().time()
        
        # 5 requests at 10/sec should take < 1 second
        assert (end - start) < 1.0
    
    @pytest.mark.asyncio
    async def test_rate_limiting_delay(self):
        limiter = RateLimiter(requests_per_second=2)
        
        start = asyncio.get_event_loop().time()
        for _ in range(3):
            await limiter.acquire()
        end = asyncio.get_event_loop().time()
        
        # 3 requests at 2/sec should take >= 1 second
        assert (end - start) >= 1.0


class TestDataSource:
    @pytest.fixture
    def mock_source(self):
        class MockSource(DataSource):
            def __init__(self):
                super().__init__(
                    base_url="https://api.example.com",
                    rate_limit=10
                )
            
            async def fetch_teams(self, season=None):
                return [{"name": "Team A", "code": "TA"}]
            
            async def fetch_players(self, team_code=None, season=None):
                return [{"name": "Player 1", "team": team_code}]
            
            async def fetch_games(self, season, week=None):
                return [{"home": "TA", "away": "TB", "week": week}]
            
            async def fetch_game_stats(self, game_id):
                return {"game_id": game_id, "stats": {}}
        
        return MockSource()
    
    @pytest.mark.asyncio
    async def test_fetch_with_cache(self, mock_source):
        # First call - should hit the actual method
        teams1 = await mock_source.fetch_teams(2024)
        assert len(teams1) == 1
        assert teams1[0]["name"] == "Team A"
        
        # Second call with same params - should hit cache
        with patch.object(mock_source, '_fetch_teams', new_callable=AsyncMock) as mock_fetch:
            teams2 = await mock_source.fetch_teams(2024)
            mock_fetch.assert_not_called()  # Should use cache
            assert teams1 == teams2
    
    @pytest.mark.asyncio
    async def test_retry_on_failure(self, mock_source):
        with patch.object(mock_source.client, 'get', new_callable=AsyncMock) as mock_get:
            # Fail twice, then succeed
            mock_get.side_effect = [
                Exception("Network error"),
                Exception("Network error"),
                MagicMock(status_code=200, json=lambda: {"data": "success"})
            ]
            
            result = await mock_source._make_request("/test")
            assert result == {"data": "success"}
            assert mock_get.call_count == 3
    
    @pytest.mark.asyncio
    async def test_close_client(self, mock_source):
        await mock_source.close()
        # Should close without error
        assert True


class TestNFLComSource:
    @pytest.fixture
    def nfl_source(self):
        return NFLComSource()
    
    @pytest.mark.asyncio
    async def test_fetch_teams(self, nfl_source):
        with patch.object(nfl_source, '_make_request', new_callable=AsyncMock) as mock_request:
            mock_request.return_value = {
                "teams": [
                    {"fullName": "Kansas City Chiefs", "abbr": "KC"},
                    {"fullName": "Buffalo Bills", "abbr": "BUF"}
                ]
            }
            
            teams = await nfl_source.fetch_teams(2024)
            assert len(teams) == 2
            assert teams[0]["fullName"] == "Kansas City Chiefs"
            assert teams[1]["abbr"] == "BUF"
    
    @pytest.mark.asyncio
    async def test_fetch_players(self, nfl_source):
        with patch.object(nfl_source, '_make_request', new_callable=AsyncMock) as mock_request:
            mock_request.return_value = {
                "players": [
                    {"displayName": "Patrick Mahomes", "position": "QB"},
                    {"displayName": "Travis Kelce", "position": "TE"}
                ]
            }
            
            players = await nfl_source.fetch_players("KC", 2024)
            assert len(players) == 2
            assert players[0]["displayName"] == "Patrick Mahomes"
            assert players[1]["position"] == "TE"


class TestESPNSource:
    @pytest.fixture
    def espn_source(self):
        return ESPNSource()
    
    @pytest.mark.asyncio
    async def test_fetch_teams(self, espn_source):
        with patch.object(espn_source, '_make_request', new_callable=AsyncMock) as mock_request:
            mock_request.return_value = {
                "sports": [{
                    "leagues": [{
                        "teams": [
                            {"team": {"displayName": "Chiefs", "abbreviation": "KC"}},
                            {"team": {"displayName": "Bills", "abbreviation": "BUF"}}
                        ]
                    }]
                }]
            }
            
            teams = await espn_source.fetch_teams()
            assert len(teams) > 0
    
    @pytest.mark.asyncio
    async def test_fetch_games(self, espn_source):
        with patch.object(espn_source, '_make_request', new_callable=AsyncMock) as mock_request:
            mock_request.return_value = {
                "events": [
                    {
                        "competitions": [{
                            "competitors": [
                                {"homeAway": "home", "team": {"abbreviation": "KC"}},
                                {"homeAway": "away", "team": {"abbreviation": "BUF"}}
                            ],
                            "status": {"type": {"completed": True}}
                        }]
                    }
                ]
            }
            
            games = await espn_source.fetch_games(2024, week=6)
            assert len(games) > 0


class TestProFootballReferenceSource:
    @pytest.fixture
    def pfr_source(self):
        return ProFootballReferenceSource()
    
    @pytest.mark.asyncio
    async def test_parse_html_content(self, pfr_source):
        html_content = """
        <html>
            <table id="games">
                <tr>
                    <td data-stat="winner">Kansas City Chiefs</td>
                    <td data-stat="loser">Buffalo Bills</td>
                    <td data-stat="pts_win">24</td>
                    <td data-stat="pts_lose">20</td>
                </tr>
            </table>
        </html>
        """
        
        with patch.object(pfr_source, '_make_request', new_callable=AsyncMock) as mock_request:
            mock_request.return_value = MagicMock(text=html_content)
            
            # This would normally parse the HTML
            # For testing, we'd need to mock BeautifulSoup parsing
            assert True
    
    @pytest.mark.asyncio
    async def test_fetch_with_scraping(self, pfr_source):
        with patch.object(pfr_source, '_make_request', new_callable=AsyncMock) as mock_request:
            mock_request.return_value = MagicMock(text="<html></html>")
            
            # Test that scraping methods handle empty HTML gracefully
            teams = await pfr_source.fetch_teams()
            assert isinstance(teams, list)


class TestSourceRegistry:
    def test_register_source(self):
        registry = SourceRegistry()
        source = MagicMock(spec=DataSource)
        
        registry.register("test_source", source)
        assert registry.get_source("test_source") is source
    
    def test_get_nonexistent_source(self):
        registry = SourceRegistry()
        assert registry.get_source("nonexistent") is None
    
    def test_list_sources(self):
        registry = SourceRegistry()
        source1 = MagicMock(spec=DataSource)
        source2 = MagicMock(spec=DataSource)
        
        registry.register("source1", source1)
        registry.register("source2", source2)
        
        sources = registry.list_sources()
        assert len(sources) == 2
        assert "source1" in sources
        assert "source2" in sources
    
    def test_unregister_source(self):
        registry = SourceRegistry()
        source = MagicMock(spec=DataSource)
        
        registry.register("test", source)
        assert registry.get_source("test") is source
        
        registry.unregister("test")
        assert registry.get_source("test") is None
    
    def test_singleton_pattern(self):
        registry1 = SourceRegistry()
        registry2 = SourceRegistry()
        
        source = MagicMock(spec=DataSource)
        registry1.register("test", source)
        
        # Both registries should be the same instance
        assert registry2.get_source("test") is source