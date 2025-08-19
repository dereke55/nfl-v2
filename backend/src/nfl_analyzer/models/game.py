from datetime import datetime
from enum import Enum
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import DateTime, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from nfl_analyzer.core.database import Base
from nfl_analyzer.models.base import AuditMixin, IdentifiableMixin, TimestampMixin

if TYPE_CHECKING:
    from nfl_analyzer.models.stadium import Stadium
    from nfl_analyzer.models.statistics import GameStatistics
    from nfl_analyzer.models.team import Team


class GameStatus(str, Enum):
    """Game status enumeration."""

    SCHEDULED = "SCHEDULED"
    IN_PROGRESS = "IN_PROGRESS"
    HALFTIME = "HALFTIME"
    FINAL = "FINAL"
    FINAL_OT = "FINAL_OT"
    POSTPONED = "POSTPONED"
    CANCELED = "CANCELED"
    SUSPENDED = "SUSPENDED"


class GameType(str, Enum):
    """Game type enumeration."""

    PRESEASON = "PRESEASON"
    REGULAR = "REGULAR"
    WILDCARD = "WILDCARD"
    DIVISIONAL = "DIVISIONAL"
    CONFERENCE = "CONFERENCE"
    SUPER_BOWL = "SUPER_BOWL"
    PRO_BOWL = "PRO_BOWL"


class Game(Base, IdentifiableMixin, TimestampMixin, AuditMixin):
    """Game model."""

    __tablename__ = "games"
    __table_args__ = (
        UniqueConstraint(
            "season", "week", "home_team_id", "away_team_id", name="uq_game_matchup"
        ),
    )

    # Teams
    home_team_id: Mapped[int] = mapped_column(
        ForeignKey("teams.id"),
        nullable=False,
    )
    away_team_id: Mapped[int] = mapped_column(
        ForeignKey("teams.id"),
        nullable=False,
    )

    # Schedule information
    season: Mapped[int] = mapped_column(nullable=False, index=True)
    week: Mapped[int] = mapped_column(nullable=False, index=True)
    game_type: Mapped[GameType] = mapped_column(String(20), default=GameType.REGULAR)
    game_date: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        index=True,
    )

    # Stadium
    stadium_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("stadiums.id"),
        nullable=True,
    )

    # Game status and scores
    status: Mapped[GameStatus] = mapped_column(
        String(20),
        default=GameStatus.SCHEDULED,
    )
    home_score: Mapped[Optional[int]] = mapped_column(nullable=True)
    away_score: Mapped[Optional[int]] = mapped_column(nullable=True)
    home_score_q1: Mapped[Optional[int]] = mapped_column(nullable=True)
    home_score_q2: Mapped[Optional[int]] = mapped_column(nullable=True)
    home_score_q3: Mapped[Optional[int]] = mapped_column(nullable=True)
    home_score_q4: Mapped[Optional[int]] = mapped_column(nullable=True)
    home_score_ot: Mapped[Optional[int]] = mapped_column(nullable=True)
    away_score_q1: Mapped[Optional[int]] = mapped_column(nullable=True)
    away_score_q2: Mapped[Optional[int]] = mapped_column(nullable=True)
    away_score_q3: Mapped[Optional[int]] = mapped_column(nullable=True)
    away_score_q4: Mapped[Optional[int]] = mapped_column(nullable=True)
    away_score_ot: Mapped[Optional[int]] = mapped_column(nullable=True)

    # Environmental conditions
    temperature_f: Mapped[Optional[int]] = mapped_column(nullable=True)
    wind_mph: Mapped[Optional[int]] = mapped_column(nullable=True)
    humidity_pct: Mapped[Optional[int]] = mapped_column(nullable=True)
    weather_condition: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    playing_surface: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    roof_status: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)

    # Betting information
    spread: Mapped[Optional[float]] = mapped_column(nullable=True)
    over_under: Mapped[Optional[float]] = mapped_column(nullable=True)
    home_moneyline: Mapped[Optional[int]] = mapped_column(nullable=True)
    away_moneyline: Mapped[Optional[int]] = mapped_column(nullable=True)

    # External identifiers
    nfl_game_id: Mapped[Optional[str]] = mapped_column(String(50), nullable=True, unique=True)
    espn_game_id: Mapped[Optional[str]] = mapped_column(String(50), nullable=True, unique=True)
    pfr_game_id: Mapped[Optional[str]] = mapped_column(String(50), nullable=True, unique=True)

    # Additional metadata
    attendance: Mapped[Optional[int]] = mapped_column(nullable=True)
    game_duration_minutes: Mapped[Optional[int]] = mapped_column(nullable=True)
    referee: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)

    # Relationships
    home_team: Mapped["Team"] = relationship(
        "Team",
        foreign_keys=[home_team_id],
        back_populates="home_games",
        lazy="selectin",
    )
    away_team: Mapped["Team"] = relationship(
        "Team",
        foreign_keys=[away_team_id],
        back_populates="away_games",
        lazy="selectin",
    )
    stadium: Mapped[Optional["Stadium"]] = relationship(
        "Stadium",
        back_populates="games",
        lazy="selectin",
    )
    statistics: Mapped[List["GameStatistics"]] = relationship(
        "GameStatistics",
        back_populates="game",
        lazy="dynamic",
    )

    @property
    def is_completed(self) -> bool:
        """Check if the game is completed."""
        return self.status in [GameStatus.FINAL, GameStatus.FINAL_OT]

    @property
    def is_playoff(self) -> bool:
        """Check if this is a playoff game."""
        return self.game_type in [
            GameType.WILDCARD,
            GameType.DIVISIONAL,
            GameType.CONFERENCE,
            GameType.SUPER_BOWL,
        ]

    @property
    def is_divisional(self) -> bool:
        """Check if this is a divisional game."""
        return self.home_team.division == self.away_team.division

    @property
    def winner(self) -> Optional["Team"]:
        """Get the winning team."""
        if self.is_completed and self.home_score is not None and self.away_score is not None:
            if self.home_score > self.away_score:
                return self.home_team
            elif self.away_score > self.home_score:
                return self.away_team
        return None

    @property
    def loser(self) -> Optional["Team"]:
        """Get the losing team."""
        if self.is_completed and self.home_score is not None and self.away_score is not None:
            if self.home_score < self.away_score:
                return self.home_team
            elif self.away_score < self.home_score:
                return self.away_team
        return None

    @property
    def total_score(self) -> Optional[int]:
        """Get the total score of the game."""
        if self.home_score is not None and self.away_score is not None:
            return self.home_score + self.away_score
        return None

    @property
    def score_differential(self) -> Optional[int]:
        """Get the score differential (absolute value)."""
        if self.home_score is not None and self.away_score is not None:
            return abs(self.home_score - self.away_score)
        return None

    def get_team_score(self, team_id: int) -> Optional[int]:
        """Get the score for a specific team."""
        if team_id == self.home_team_id:
            return self.home_score
        elif team_id == self.away_team_id:
            return self.away_score
        return None

    def __repr__(self) -> str:
        return (
            f"<Game(season={self.season}, week={self.week}, "
            f"{self.away_team.code} @ {self.home_team.code}, "
            f"status='{self.status}')>"
        )