import pytest
import os
from unittest.mock import patch, MagicMock, AsyncMock
from nfl_analyzer.core.config import Settings, DatabaseSettings, APISettings
from nfl_analyzer.core.database import DatabaseManager
from nfl_analyzer.core.logging import setup_logging, get_logger


class TestConfig:
    def test_default_settings(self):
        settings = Settings()
        assert settings.app_name == "NFL Analyzer"
        assert settings.debug is False
        assert settings.environment == "development"
    
    def test_database_settings(self):
        db_settings = DatabaseSettings()
        assert "sqlite" in db_settings.url
        assert db_settings.echo is False
        assert db_settings.pool_size == 5
    
    def test_api_settings(self):
        api_settings = APISettings()
        assert api_settings.host == "0.0.0.0"
        assert api_settings.port == 8000
        assert api_settings.workers == 1
        assert api_settings.cors_origins == ["http://localhost:3000", "http://localhost:5173"]
    
    @patch.dict(os.environ, {"DEBUG": "true", "ENVIRONMENT": "production"})
    def test_settings_from_env(self):
        settings = Settings()
        assert settings.debug is True
        assert settings.environment == "production"


class TestDatabaseManager:
    @pytest.fixture
    def db_manager(self):
        return DatabaseManager("sqlite+aiosqlite:///:memory:")
    
    @pytest.mark.asyncio
    async def test_create_tables(self, db_manager):
        await db_manager.create_tables()
        # Tables should be created without error
        assert True
    
    @pytest.mark.asyncio
    async def test_get_session(self, db_manager):
        async with db_manager.get_session() as session:
            assert session is not None
            # Session should be usable
            result = await session.execute("SELECT 1")
            assert result is not None
    
    @pytest.mark.asyncio
    async def test_close(self, db_manager):
        await db_manager.close()
        # Should close without error
        assert True


class TestLogging:
    def test_setup_logging(self, tmp_path):
        log_file = tmp_path / "test.log"
        setup_logging(
            level="DEBUG",
            log_file=str(log_file),
            json_format=False
        )
        
        logger = get_logger("test")
        logger.info("Test message")
        
        assert log_file.exists()
        with open(log_file) as f:
            content = f.read()
            assert "Test message" in content
    
    def test_get_logger(self):
        logger1 = get_logger("test1")
        logger2 = get_logger("test2")
        logger3 = get_logger("test1")
        
        assert logger1.name == "nfl_analyzer.test1"
        assert logger2.name == "nfl_analyzer.test2"
        assert logger1 is logger3  # Same logger instance
    
    def test_json_logging(self, tmp_path):
        log_file = tmp_path / "test_json.log"
        setup_logging(
            level="INFO",
            log_file=str(log_file),
            json_format=True
        )
        
        logger = get_logger("json_test")
        logger.info("JSON test", extra={"key": "value"})
        
        assert log_file.exists()
        with open(log_file) as f:
            content = f.read()
            assert "JSON test" in content
            # JSON format should include timestamp and level
            assert "timestamp" in content or "time" in content


class TestDatabaseConnection:
    @pytest.mark.asyncio
    async def test_connection_pool(self):
        db = DatabaseManager("sqlite+aiosqlite:///:memory:", pool_size=2)
        
        sessions = []
        async with db.get_session() as session1:
            sessions.append(session1)
            async with db.get_session() as session2:
                sessions.append(session2)
                
                # Both sessions should be valid
                for session in sessions:
                    result = await session.execute("SELECT 1")
                    assert result is not None
        
        await db.close()
    
    @pytest.mark.asyncio
    async def test_transaction_rollback(self):
        db = DatabaseManager("sqlite+aiosqlite:///:memory:")
        await db.create_tables()
        
        from nfl_analyzer.models.team import Team
        
        async with db.get_session() as session:
            team = Team(name="Test Team", code="TT")
            session.add(team)
            await session.commit()
            
            # Verify team exists
            result = await session.execute("SELECT COUNT(*) FROM teams")
            count = result.scalar()
            assert count == 1
        
        # Test rollback
        try:
            async with db.get_session() as session:
                team2 = Team(name="Test Team 2", code="TT")  # Duplicate code
                session.add(team2)
                raise Exception("Simulated error")
        except Exception:
            pass
        
        # Verify rollback worked
        async with db.get_session() as session:
            result = await session.execute("SELECT COUNT(*) FROM teams")
            count = result.scalar()
            assert count == 1  # Only original team exists
        
        await db.close()