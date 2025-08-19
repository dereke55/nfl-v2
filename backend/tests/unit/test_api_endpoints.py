import pytest
from fastapi.testclient import TestClient
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime
from nfl_analyzer.api.main import app


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def mock_db_session():
    with patch('nfl_analyzer.api.endpoints.teams.get_db') as mock_get_db:
        mock_session = AsyncMock()
        mock_get_db.return_value = mock_session
        yield mock_session


class TestTeamsEndpoint:
    def test_get_teams(self, client, mock_db_session):
        mock_teams = [
            {"id": 1, "name": "Kansas City Chiefs", "code": "KC"},
            {"id": 2, "name": "Buffalo Bills", "code": "BUF"}
        ]
        
        mock_db_session.execute.return_value.scalars.return_value.all.return_value = mock_teams
        
        response = client.get("/api/v1/teams")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 2
        assert data[0]["name"] == "Kansas City Chiefs"
    
    def test_get_team_by_code(self, client, mock_db_session):
        mock_team = {"id": 1, "name": "Kansas City Chiefs", "code": "KC"}
        mock_db_session.execute.return_value.scalar_one_or_none.return_value = mock_team
        
        response = client.get("/api/v1/teams/KC")
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "Kansas City Chiefs"
    
    def test_get_nonexistent_team(self, client, mock_db_session):
        mock_db_session.execute.return_value.scalar_one_or_none.return_value = None
        
        response = client.get("/api/v1/teams/XXX")
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()
    
    def test_create_team(self, client, mock_db_session):
        new_team = {
            "name": "New Team",
            "code": "NT",
            "city": "New City",
            "state": "NC",
            "conference": "AFC",
            "division": "North"
        }
        
        mock_db_session.add.return_value = None
        mock_db_session.commit.return_value = None
        mock_db_session.refresh.return_value = None
        
        response = client.post("/api/v1/teams", json=new_team)
        assert response.status_code == 201
        assert mock_db_session.add.called
        assert mock_db_session.commit.called


class TestPlayersEndpoint:
    def test_get_players(self, client, mock_db_session):
        mock_players = [
            {"id": 1, "name": "Patrick Mahomes", "position": "QB", "team_id": 1},
            {"id": 2, "name": "Travis Kelce", "position": "TE", "team_id": 1}
        ]
        
        mock_db_session.execute.return_value.scalars.return_value.all.return_value = mock_players
        
        response = client.get("/api/v1/players")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 2
        assert data[0]["name"] == "Patrick Mahomes"
    
    def test_get_players_by_team(self, client, mock_db_session):
        mock_players = [
            {"id": 1, "name": "Patrick Mahomes", "position": "QB", "team_id": 1}
        ]
        
        mock_db_session.execute.return_value.scalars.return_value.all.return_value = mock_players
        
        response = client.get("/api/v1/players?team_code=KC")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
    
    def test_get_player_by_id(self, client, mock_db_session):
        mock_player = {"id": 1, "name": "Patrick Mahomes", "position": "QB"}
        mock_db_session.get.return_value = mock_player
        
        response = client.get("/api/v1/players/1")
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "Patrick Mahomes"


class TestGamesEndpoint:
    def test_get_games(self, client, mock_db_session):
        mock_games = [
            {
                "id": 1,
                "season": 2024,
                "week": 6,
                "home_team_id": 1,
                "away_team_id": 2,
                "home_score": 24,
                "away_score": 20
            }
        ]
        
        mock_db_session.execute.return_value.scalars.return_value.all.return_value = mock_games
        
        response = client.get("/api/v1/games?season=2024&week=6")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]["home_score"] == 24
    
    def test_get_game_by_id(self, client, mock_db_session):
        mock_game = {
            "id": 1,
            "season": 2024,
            "week": 6,
            "home_score": 24,
            "away_score": 20
        }
        mock_db_session.get.return_value = mock_game
        
        response = client.get("/api/v1/games/1")
        assert response.status_code == 200
        data = response.json()
        assert data["home_score"] == 24


class TestStatsEndpoint:
    def test_get_team_stats(self, client, mock_db_session):
        mock_stats = {
            "team_id": 1,
            "season": 2024,
            "wins": 11,
            "losses": 1,
            "points_for": 350,
            "points_against": 200
        }
        
        mock_db_session.execute.return_value.scalar_one_or_none.return_value = mock_stats
        
        response = client.get("/api/v1/stats/teams/KC?season=2024")
        assert response.status_code == 200
        data = response.json()
        assert data["wins"] == 11
        assert data["points_for"] == 350
    
    def test_get_player_stats(self, client, mock_db_session):
        mock_stats = {
            "player_id": 1,
            "season": 2024,
            "passing_yards": 3500,
            "passing_touchdowns": 28,
            "games_played": 12
        }
        
        mock_db_session.execute.return_value.scalar_one_or_none.return_value = mock_stats
        
        response = client.get("/api/v1/stats/players/1?season=2024")
        assert response.status_code == 200
        data = response.json()
        assert data["passing_yards"] == 3500


class TestAnalysisEndpoint:
    def test_matchup_analysis(self, client, mock_db_session):
        with patch('nfl_analyzer.api.endpoints.analysis.analyze_matchup') as mock_analyze:
            mock_analyze.return_value = {
                "team1": "KC",
                "team2": "BUF",
                "prediction": {
                    "winner": "KC",
                    "confidence": 0.65,
                    "predicted_score": {"KC": 27, "BUF": 24}
                }
            }
            
            response = client.get("/api/v1/analysis/matchup?team1=KC&team2=BUF")
            assert response.status_code == 200
            data = response.json()
            assert data["prediction"]["winner"] == "KC"
            assert data["prediction"]["confidence"] == 0.65
    
    def test_season_projections(self, client, mock_db_session):
        with patch('nfl_analyzer.api.endpoints.analysis.project_season') as mock_project:
            mock_project.return_value = {
                "team": "KC",
                "projected_wins": 14,
                "projected_losses": 3,
                "playoff_probability": 0.95
            }
            
            response = client.get("/api/v1/analysis/projections/KC")
            assert response.status_code == 200
            data = response.json()
            assert data["projected_wins"] == 14


class TestFetcherEndpoint:
    def test_fetch_data(self, client):
        with patch('nfl_analyzer.api.endpoints.fetcher.fetch_from_source') as mock_fetch:
            mock_fetch.return_value = {
                "source": "nfl_com",
                "data_type": "teams",
                "count": 32,
                "status": "success"
            }
            
            response = client.post("/api/v1/fetcher/fetch", json={
                "source": "nfl_com",
                "data_type": "teams",
                "season": 2024
            })
            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "success"
            assert data["count"] == 32
    
    def test_sync_all_sources(self, client):
        with patch('nfl_analyzer.api.endpoints.fetcher.sync_all_sources') as mock_sync:
            mock_sync.return_value = {
                "sources_synced": ["nfl_com", "espn", "pfr"],
                "total_records": 1500,
                "status": "success"
            }
            
            response = client.post("/api/v1/fetcher/sync")
            assert response.status_code == 200
            data = response.json()
            assert len(data["sources_synced"]) == 3


class TestHealthEndpoint:
    def test_health_check(self, client):
        response = client.get("/api/v1/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "version" in data
        assert "timestamp" in data
    
    def test_readiness_check(self, client, mock_db_session):
        mock_db_session.execute.return_value = MagicMock()
        
        response = client.get("/api/v1/ready")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ready"
        assert data["database"] == "connected"