import asyncio
import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional, Type

import httpx
from bs4 import BeautifulSoup
from pydantic import BaseModel, Field
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from nfl_analyzer.core.config import settings
from nfl_analyzer.core.logging import LoggerMixin, get_logger

logger = get_logger(__name__)


class SourceType(str, Enum):
    """Data source type enumeration."""

    NFL_COM = "nfl_com"
    ESPN = "espn"
    PFR = "pfr"
    CUSTOM = "custom"


class DataType(str, Enum):
    """Type of data being fetched."""

    TEAMS = "teams"
    PLAYERS = "players"
    GAMES = "games"
    SCHEDULES = "schedules"
    STATISTICS = "statistics"
    INJURIES = "injuries"
    WEATHER = "weather"
    ODDS = "odds"


@dataclass
class SourceConfig:
    """Configuration for a data source."""

    source_type: SourceType
    base_url: str
    api_key: Optional[str] = None
    rate_limit: float = 10.0  # requests per second
    timeout: int = 30  # seconds
    retry_attempts: int = 3
    retry_delay: float = 1.0
    headers: Dict[str, str] = field(default_factory=dict)
    use_cache: bool = True
    cache_ttl: int = 3600  # seconds

    def __post_init__(self):
        """Set default headers if not provided."""
        if "User-Agent" not in self.headers:
            self.headers["User-Agent"] = settings.scraping.user_agent


class SourceResult(BaseModel):
    """Result from a data source operation."""

    source: SourceType
    data_type: DataType
    data: Any
    raw_data: Optional[Any] = None
    timestamp: datetime = Field(default_factory=datetime.now)
    success: bool = True
    error: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)


class RateLimiter:
    """Simple rate limiter for API calls."""

    def __init__(self, rate: float):
        """Initialize rate limiter.

        Args:
            rate: Maximum requests per second
        """
        self.rate = rate
        self.min_interval = 1.0 / rate if rate > 0 else 0
        self.last_call = 0.0
        self._lock = asyncio.Lock()

    async def acquire(self):
        """Wait if necessary to respect rate limit."""
        async with self._lock:
            current = asyncio.get_event_loop().time()
            time_since_last = current - self.last_call
            if time_since_last < self.min_interval:
                await asyncio.sleep(self.min_interval - time_since_last)
            self.last_call = asyncio.get_event_loop().time()


class DataSource(ABC, LoggerMixin):
    """Abstract base class for all data sources."""

    def __init__(self, config: SourceConfig):
        """Initialize data source.

        Args:
            config: Source configuration
        """
        self.config = config
        self.rate_limiter = RateLimiter(config.rate_limit)
        self._client: Optional[httpx.AsyncClient] = None
        self._cache: Dict[str, Any] = {}

    @property
    def client(self) -> httpx.AsyncClient:
        """Get or create HTTP client."""
        if self._client is None:
            self._client = httpx.AsyncClient(
                headers=self.config.headers,
                timeout=self.config.timeout,
                follow_redirects=True,
            )
        return self._client

    async def close(self):
        """Close the HTTP client."""
        if self._client:
            await self._client.aclose()
            self._client = None

    async def __aenter__(self):
        """Context manager entry."""
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        await self.close()

    @retry(
        retry=retry_if_exception_type((httpx.HTTPError, httpx.TimeoutException)),
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
    )
    async def fetch_url(self, url: str, **kwargs) -> httpx.Response:
        """Fetch a URL with rate limiting and retries.

        Args:
            url: URL to fetch
            **kwargs: Additional arguments for httpx.get

        Returns:
            HTTP response
        """
        await self.rate_limiter.acquire()
        self.logger.debug(f"Fetching URL: {url}")

        try:
            response = await self.client.get(url, **kwargs)
            response.raise_for_status()
            return response
        except httpx.HTTPError as e:
            self.logger.error(f"HTTP error fetching {url}: {e}")
            raise
        except Exception as e:
            self.logger.error(f"Unexpected error fetching {url}: {e}")
            raise

    async def fetch_json(self, url: str, **kwargs) -> Dict[str, Any]:
        """Fetch JSON data from a URL.

        Args:
            url: URL to fetch
            **kwargs: Additional arguments for fetch_url

        Returns:
            Parsed JSON data
        """
        response = await self.fetch_url(url, **kwargs)
        return response.json()

    async def fetch_html(self, url: str, **kwargs) -> BeautifulSoup:
        """Fetch and parse HTML from a URL.

        Args:
            url: URL to fetch
            **kwargs: Additional arguments for fetch_url

        Returns:
            Parsed HTML as BeautifulSoup object
        """
        response = await self.fetch_url(url, **kwargs)
        return BeautifulSoup(response.text, "html.parser")

    def get_cache_key(self, data_type: DataType, **kwargs) -> str:
        """Generate cache key for a request.

        Args:
            data_type: Type of data
            **kwargs: Additional parameters

        Returns:
            Cache key string
        """
        params = "_".join(f"{k}={v}" for k, v in sorted(kwargs.items()))
        return f"{self.config.source_type}_{data_type}_{params}"

    def get_from_cache(self, cache_key: str) -> Optional[Any]:
        """Get data from cache if available and not expired.

        Args:
            cache_key: Cache key

        Returns:
            Cached data or None
        """
        if not self.config.use_cache:
            return None

        if cache_key in self._cache:
            entry = self._cache[cache_key]
            age = (datetime.now() - entry["timestamp"]).total_seconds()
            if age < self.config.cache_ttl:
                self.logger.debug(f"Cache hit for {cache_key}")
                return entry["data"]
            else:
                del self._cache[cache_key]
        return None

    def set_cache(self, cache_key: str, data: Any):
        """Store data in cache.

        Args:
            cache_key: Cache key
            data: Data to cache
        """
        if self.config.use_cache:
            self._cache[cache_key] = {
                "data": data,
                "timestamp": datetime.now(),
            }
            self.logger.debug(f"Cached data for {cache_key}")

    @abstractmethod
    async def fetch_teams(self) -> SourceResult:
        """Fetch team data."""
        pass

    @abstractmethod
    async def fetch_players(self, team_id: Optional[str] = None) -> SourceResult:
        """Fetch player data."""
        pass

    @abstractmethod
    async def fetch_schedule(
        self, season: int, week: Optional[int] = None
    ) -> SourceResult:
        """Fetch schedule data."""
        pass

    @abstractmethod
    async def fetch_game(
        self, game_id: str, include_stats: bool = True
    ) -> SourceResult:
        """Fetch game data."""
        pass

    @abstractmethod
    async def fetch_team_stats(
        self, team_id: str, season: int, week: Optional[int] = None
    ) -> SourceResult:
        """Fetch team statistics."""
        pass

    @abstractmethod
    async def fetch_player_stats(
        self, player_id: str, season: int, week: Optional[int] = None
    ) -> SourceResult:
        """Fetch player statistics."""
        pass

    async def fetch_injuries(self, team_id: Optional[str] = None) -> SourceResult:
        """Fetch injury data.

        Args:
            team_id: Optional team ID to filter injuries

        Returns:
            Source result with injury data
        """
        return SourceResult(
            source=self.config.source_type,
            data_type=DataType.INJURIES,
            data=[],
            success=False,
            error="Injury data not implemented for this source",
        )

    async def fetch_weather(self, game_id: str) -> SourceResult:
        """Fetch weather data for a game.

        Args:
            game_id: Game ID

        Returns:
            Source result with weather data
        """
        return SourceResult(
            source=self.config.source_type,
            data_type=DataType.WEATHER,
            data={},
            success=False,
            error="Weather data not implemented for this source",
        )

    async def fetch_odds(self, game_id: str) -> SourceResult:
        """Fetch betting odds for a game.

        Args:
            game_id: Game ID

        Returns:
            Source result with odds data
        """
        return SourceResult(
            source=self.config.source_type,
            data_type=DataType.ODDS,
            data={},
            success=False,
            error="Odds data not implemented for this source",
        )

    async def validate_connection(self) -> bool:
        """Validate that the data source is accessible.

        Returns:
            True if source is accessible
        """
        try:
            response = await self.fetch_url(self.config.base_url)
            return response.status_code == 200
        except Exception as e:
            self.logger.error(f"Failed to validate connection: {e}")
            return False


class SourceRegistry:
    """Registry for data sources."""

    _sources: Dict[SourceType, Type[DataSource]] = {}

    @classmethod
    def register(cls, source_type: SourceType, source_class: Type[DataSource]):
        """Register a data source class.

        Args:
            source_type: Source type identifier
            source_class: Source class
        """
        cls._sources[source_type] = source_class
        logger.info(f"Registered source: {source_type}")

    @classmethod
    def get(cls, source_type: SourceType) -> Optional[Type[DataSource]]:
        """Get a registered source class.

        Args:
            source_type: Source type identifier

        Returns:
            Source class or None
        """
        return cls._sources.get(source_type)

    @classmethod
    def create(cls, config: SourceConfig) -> DataSource:
        """Create a source instance.

        Args:
            config: Source configuration

        Returns:
            Source instance

        Raises:
            ValueError: If source type not registered
        """
        source_class = cls.get(config.source_type)
        if not source_class:
            raise ValueError(f"Unknown source type: {config.source_type}")
        return source_class(config)

    @classmethod
    def list_sources(cls) -> List[SourceType]:
        """List all registered source types.

        Returns:
            List of source types
        """
        return list(cls._sources.keys())