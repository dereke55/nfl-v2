import pytest
import asyncio
from typing import Generator, AsyncGenerator
from unittest.mock import MagicMock, AsyncMock
from sqlalchemy import create_engine
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from nfl_analyzer.models.base import Base
from nfl_analyzer.core.database import DatabaseManager


@pytest.fixture(scope="session")
def event_loop():
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
def sync_db_engine():
    """Create a synchronous in-memory SQLite database engine for testing."""
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    yield engine
    engine.dispose()


@pytest.fixture
def sync_db_session(sync_db_engine):
    """Create a synchronous database session for testing."""
    Session = sessionmaker(bind=sync_db_engine)
    session = Session()
    yield session
    session.rollback()
    session.close()


@pytest.fixture
async def async_db_engine():
    """Create an asynchronous in-memory SQLite database engine for testing."""
    engine = create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    await engine.dispose()


@pytest.fixture
async def async_db_session(async_db_engine) -> AsyncGenerator[AsyncSession, None]:
    """Create an asynchronous database session for testing."""
    async_session = sessionmaker(
        async_db_engine,
        class_=AsyncSession,
        expire_on_commit=False
    )
    async with async_session() as session:
        yield session
        await session.rollback()


@pytest.fixture
def mock_http_client():
    """Create a mock HTTP client for testing external API calls."""
    client = AsyncMock()
    client.get = AsyncMock()
    client.post = AsyncMock()
    client.put = AsyncMock()
    client.delete = AsyncMock()
    client.close = AsyncMock()
    return client


@pytest.fixture
def sample_team_data():
    """Provide sample team data for testing."""
    return {
        "id": 1,
        "name": "Kansas City Chiefs",
        "code": "KC",
        "city": "Kansas City",
        "state": "MO",
        "conference": "AFC",
        "division": "West",
        "established": 1960,
        "stadium_id": 1
    }


@pytest.fixture
def sample_player_data():
    """Provide sample player data for testing."""
    return {
        "id": 1,
        "name": "Patrick Mahomes",
        "position": "QB",
        "jersey_number": 15,
        "team_id": 1,
        "height": 74,
        "weight": 230,
        "birth_date": "1995-09-17",
        "college": "Texas Tech"
    }


@pytest.fixture
def sample_game_data():
    """Provide sample game data for testing."""
    return {
        "id": 1,
        "season": 2024,
        "week": 6,
        "game_type": "regular",
        "home_team_id": 1,
        "away_team_id": 2,
        "stadium_id": 1,
        "home_score": 24,
        "away_score": 20,
        "game_date": "2024-10-16T20:20:00Z",
        "attendance": 76416
    }


@pytest.fixture
def sample_stats_data():
    """Provide sample statistics data for testing."""
    return {
        "team_stats": {
            "team_id": 1,
            "season": 2024,
            "wins": 11,
            "losses": 1,
            "ties": 0,
            "points_for": 350,
            "points_against": 200,
            "yards_for": 4500,
            "yards_against": 3200
        },
        "player_stats": {
            "player_id": 1,
            "season": 2024,
            "games_played": 12,
            "passing_yards": 3500,
            "passing_touchdowns": 28,
            "passing_interceptions": 5,
            "passing_completions": 250,
            "passing_attempts": 380,
            "rushing_yards": 200,
            "rushing_touchdowns": 2
        },
        "game_stats": {
            "game_id": 1,
            "team_id": 1,
            "is_home": True,
            "points": 24,
            "total_yards": 380,
            "passing_yards": 250,
            "rushing_yards": 130,
            "turnovers": 1,
            "time_of_possession": "31:45"
        }
    }


@pytest.fixture
def mock_source_registry():
    """Create a mock source registry for testing."""
    registry = MagicMock()
    registry.get_source = MagicMock()
    registry.list_sources = MagicMock(return_value=["nfl_com", "espn", "pfr"])
    registry.register = MagicMock()
    registry.unregister = MagicMock()
    return registry


@pytest.fixture
def mock_mapper_registry():
    """Create a mock mapper registry for testing."""
    registry = MagicMock()
    registry.get_mapper = MagicMock()
    registry.list_mappers = MagicMock(return_value=[
        ("nfl_com", "team"),
        ("espn", "team"),
        ("pfr", "team")
    ])
    registry.register = MagicMock()
    return registry


@pytest.fixture
def mock_cache_service():
    """Create a mock cache service for testing."""
    cache = AsyncMock()
    cache.get = AsyncMock(return_value=None)
    cache.set = AsyncMock()
    cache.delete = AsyncMock()
    cache.clear = AsyncMock()
    cache.exists = AsyncMock(return_value=False)
    return cache


@pytest.fixture(autouse=True)
def reset_singletons():
    """Reset singleton instances between tests."""
    # Reset any singleton patterns used in the application
    from nfl_analyzer.sources.base import SourceRegistry
    from nfl_analyzer.mappers.base import MapperRegistry
    
    # Clear registry instances
    if hasattr(SourceRegistry, '_instance'):
        delattr(SourceRegistry, '_instance')
    if hasattr(MapperRegistry, '_instance'):
        delattr(MapperRegistry, '_instance')
    
    yield