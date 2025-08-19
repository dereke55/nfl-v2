import pytest
from datetime import datetime, timezone
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from nfl_analyzer.models.base import Base
from nfl_analyzer.models.team import Team, Stadium
from nfl_analyzer.models.player import Player
from nfl_analyzer.models.game import Game
from nfl_analyzer.models.statistics import TeamStatistics, PlayerStatistics, GameStatistics


@pytest.fixture
def db_session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    yield session
    session.close()


class TestTeamModel:
    def test_create_team(self, db_session):
        team = Team(
            name="Kansas City Chiefs",
            code="KC",
            city="Kansas City",
            state="MO",
            conference="AFC",
            division="West",
            established=1960
        )
        db_session.add(team)
        db_session.commit()
        
        assert team.id is not None
        assert team.name == "Kansas City Chiefs"
        assert team.code == "KC"
        assert team.conference == "AFC"
        assert team.division == "West"
    
    def test_team_relationships(self, db_session):
        stadium = Stadium(
            name="Arrowhead Stadium",
            city="Kansas City",
            state="MO",
            capacity=76416
        )
        team = Team(
            name="Kansas City Chiefs",
            code="KC",
            stadium=stadium
        )
        db_session.add(team)
        db_session.commit()
        
        assert team.stadium.name == "Arrowhead Stadium"
        assert team.stadium.capacity == 76416
    
    def test_team_unique_constraint(self, db_session):
        team1 = Team(name="Team A", code="TA")
        team2 = Team(name="Team B", code="TA")  # Same code
        
        db_session.add(team1)
        db_session.commit()
        
        db_session.add(team2)
        with pytest.raises(Exception):  # IntegrityError
            db_session.commit()


class TestPlayerModel:
    def test_create_player(self, db_session):
        team = Team(name="Kansas City Chiefs", code="KC")
        player = Player(
            name="Patrick Mahomes",
            position="QB",
            jersey_number=15,
            team=team,
            height=74,  # inches
            weight=230,  # pounds
            birth_date=datetime(1995, 9, 17)
        )
        db_session.add(player)
        db_session.commit()
        
        assert player.id is not None
        assert player.name == "Patrick Mahomes"
        assert player.position == "QB"
        assert player.jersey_number == 15
        assert player.team.name == "Kansas City Chiefs"
    
    def test_player_age_calculation(self, db_session):
        player = Player(
            name="Test Player",
            birth_date=datetime(2000, 1, 1)
        )
        db_session.add(player)
        db_session.commit()
        
        expected_age = (datetime.now() - datetime(2000, 1, 1)).days // 365
        assert abs(player.age - expected_age) <= 1  # Allow for minor calculation differences


class TestGameModel:
    def test_create_game(self, db_session):
        home_team = Team(name="Kansas City Chiefs", code="KC")
        away_team = Team(name="Buffalo Bills", code="BUF")
        stadium = Stadium(name="Arrowhead Stadium")
        
        game = Game(
            season=2024,
            week=6,
            game_type="regular",
            home_team=home_team,
            away_team=away_team,
            stadium=stadium,
            home_score=24,
            away_score=20,
            game_date=datetime(2024, 10, 16, 20, 20, tzinfo=timezone.utc)
        )
        db_session.add(game)
        db_session.commit()
        
        assert game.id is not None
        assert game.home_team.name == "Kansas City Chiefs"
        assert game.away_team.name == "Buffalo Bills"
        assert game.home_score == 24
        assert game.away_score == 20
        assert game.game_type == "regular"
    
    def test_game_unique_constraint(self, db_session):
        home_team = Team(name="Team A", code="TA")
        away_team = Team(name="Team B", code="TB")
        
        game1 = Game(
            season=2024,
            week=1,
            home_team=home_team,
            away_team=away_team
        )
        game2 = Game(
            season=2024,
            week=1,
            home_team=home_team,
            away_team=away_team
        )
        
        db_session.add(game1)
        db_session.commit()
        
        db_session.add(game2)
        with pytest.raises(Exception):  # IntegrityError
            db_session.commit()


class TestStatisticsModels:
    def test_team_statistics(self, db_session):
        team = Team(name="Kansas City Chiefs", code="KC")
        stats = TeamStatistics(
            team=team,
            season=2024,
            wins=11,
            losses=1,
            ties=0,
            points_for=350,
            points_against=200,
            yards_for=4500,
            yards_against=3200
        )
        db_session.add(stats)
        db_session.commit()
        
        assert stats.id is not None
        assert stats.wins == 11
        assert stats.losses == 1
        assert stats.points_for == 350
        assert stats.win_percentage == pytest.approx(11/12, 0.01)
    
    def test_player_statistics(self, db_session):
        player = Player(name="Patrick Mahomes")
        stats = PlayerStatistics(
            player=player,
            season=2024,
            games_played=12,
            passing_yards=3500,
            passing_touchdowns=28,
            passing_interceptions=5,
            passing_completions=250,
            passing_attempts=380
        )
        db_session.add(stats)
        db_session.commit()
        
        assert stats.id is not None
        assert stats.passing_yards == 3500
        assert stats.passing_touchdowns == 28
        assert stats.completion_percentage == pytest.approx(250/380, 0.01)
    
    def test_game_statistics(self, db_session):
        home_team = Team(name="Kansas City Chiefs", code="KC")
        away_team = Team(name="Buffalo Bills", code="BUF")
        game = Game(
            season=2024,
            week=6,
            home_team=home_team,
            away_team=away_team
        )
        
        home_stats = GameStatistics(
            game=game,
            team=home_team,
            is_home=True,
            points=24,
            total_yards=380,
            passing_yards=250,
            rushing_yards=130,
            turnovers=1,
            time_of_possession="31:45"
        )
        
        away_stats = GameStatistics(
            game=game,
            team=away_team,
            is_home=False,
            points=20,
            total_yards=350,
            passing_yards=280,
            rushing_yards=70,
            turnovers=2,
            time_of_possession="28:15"
        )
        
        db_session.add_all([home_stats, away_stats])
        db_session.commit()
        
        assert home_stats.points == 24
        assert home_stats.total_yards == 380
        assert away_stats.points == 20
        assert away_stats.turnovers == 2