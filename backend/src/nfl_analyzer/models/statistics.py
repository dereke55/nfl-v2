from typing import TYPE_CHECKING, Optional

from sqlalchemy import ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from nfl_analyzer.core.database import Base
from nfl_analyzer.models.base import AuditMixin, IdentifiableMixin, TimestampMixin

if TYPE_CHECKING:
    from nfl_analyzer.models.game import Game
    from nfl_analyzer.models.player import Player
    from nfl_analyzer.models.team import Team


class TeamStatistics(Base, IdentifiableMixin, TimestampMixin, AuditMixin):
    """Team statistics model for season aggregates."""

    __tablename__ = "team_statistics"
    __table_args__ = (UniqueConstraint("team_id", "season", "stat_type", name="uq_team_stats"),)

    # Foreign keys
    team_id: Mapped[int] = mapped_column(ForeignKey("teams.id"), nullable=False)
    season: Mapped[int] = mapped_column(nullable=False, index=True)
    stat_type: Mapped[str] = mapped_column(
        String(20),
        default="REGULAR",
        comment="REGULAR, PLAYOFF, TOTAL",
    )

    # Record
    games_played: Mapped[int] = mapped_column(default=0)
    wins: Mapped[int] = mapped_column(default=0)
    losses: Mapped[int] = mapped_column(default=0)
    ties: Mapped[int] = mapped_column(default=0)
    win_pct: Mapped[Optional[float]] = mapped_column(nullable=True)

    # Offensive statistics
    points_for: Mapped[int] = mapped_column(default=0)
    total_yards: Mapped[int] = mapped_column(default=0)
    passing_yards: Mapped[int] = mapped_column(default=0)
    rushing_yards: Mapped[int] = mapped_column(default=0)
    turnovers: Mapped[int] = mapped_column(default=0)
    passing_tds: Mapped[int] = mapped_column(default=0)
    rushing_tds: Mapped[int] = mapped_column(default=0)
    first_downs: Mapped[int] = mapped_column(default=0)
    third_down_pct: Mapped[Optional[float]] = mapped_column(nullable=True)
    fourth_down_pct: Mapped[Optional[float]] = mapped_column(nullable=True)
    red_zone_pct: Mapped[Optional[float]] = mapped_column(nullable=True)
    time_of_possession_seconds: Mapped[Optional[int]] = mapped_column(nullable=True)

    # Defensive statistics
    points_against: Mapped[int] = mapped_column(default=0)
    yards_allowed: Mapped[int] = mapped_column(default=0)
    passing_yards_allowed: Mapped[int] = mapped_column(default=0)
    rushing_yards_allowed: Mapped[int] = mapped_column(default=0)
    takeaways: Mapped[int] = mapped_column(default=0)
    sacks: Mapped[int] = mapped_column(default=0)
    interceptions: Mapped[int] = mapped_column(default=0)
    fumbles_recovered: Mapped[int] = mapped_column(default=0)
    safeties: Mapped[int] = mapped_column(default=0)
    defensive_tds: Mapped[int] = mapped_column(default=0)

    # Special teams
    field_goal_pct: Mapped[Optional[float]] = mapped_column(nullable=True)
    punt_return_avg: Mapped[Optional[float]] = mapped_column(nullable=True)
    kick_return_avg: Mapped[Optional[float]] = mapped_column(nullable=True)
    net_punting_avg: Mapped[Optional[float]] = mapped_column(nullable=True)

    # Penalties
    penalties: Mapped[int] = mapped_column(default=0)
    penalty_yards: Mapped[int] = mapped_column(default=0)

    # Relationships
    team: Mapped["Team"] = relationship("Team", lazy="selectin")

    def __repr__(self) -> str:
        return (
            f"<TeamStatistics(team='{self.team.code}', season={self.season}, "
            f"record='{self.wins}-{self.losses}-{self.ties}')>"
        )


class PlayerStatistics(Base, IdentifiableMixin, TimestampMixin, AuditMixin):
    """Player statistics model."""

    __tablename__ = "player_statistics"
    __table_args__ = (
        UniqueConstraint("player_id", "season", "week", "stat_type", name="uq_player_stats"),
    )

    # Foreign keys
    player_id: Mapped[int] = mapped_column(ForeignKey("players.id"), nullable=False)
    game_id: Mapped[Optional[int]] = mapped_column(ForeignKey("games.id"), nullable=True)
    season: Mapped[int] = mapped_column(nullable=False, index=True)
    week: Mapped[Optional[int]] = mapped_column(nullable=True, index=True)
    stat_type: Mapped[str] = mapped_column(
        String(20),
        default="GAME",
        comment="GAME, SEASON, CAREER",
    )

    # Passing statistics
    pass_attempts: Mapped[int] = mapped_column(default=0)
    pass_completions: Mapped[int] = mapped_column(default=0)
    passing_yards: Mapped[int] = mapped_column(default=0)
    passing_tds: Mapped[int] = mapped_column(default=0)
    interceptions_thrown: Mapped[int] = mapped_column(default=0)
    times_sacked: Mapped[int] = mapped_column(default=0)
    sack_yards_lost: Mapped[int] = mapped_column(default=0)
    passer_rating: Mapped[Optional[float]] = mapped_column(nullable=True)
    qbr: Mapped[Optional[float]] = mapped_column(nullable=True)

    # Rushing statistics
    rush_attempts: Mapped[int] = mapped_column(default=0)
    rushing_yards: Mapped[int] = mapped_column(default=0)
    rushing_tds: Mapped[int] = mapped_column(default=0)
    rushing_long: Mapped[int] = mapped_column(default=0)
    rushing_first_downs: Mapped[int] = mapped_column(default=0)
    fumbles: Mapped[int] = mapped_column(default=0)
    fumbles_lost: Mapped[int] = mapped_column(default=0)

    # Receiving statistics
    targets: Mapped[int] = mapped_column(default=0)
    receptions: Mapped[int] = mapped_column(default=0)
    receiving_yards: Mapped[int] = mapped_column(default=0)
    receiving_tds: Mapped[int] = mapped_column(default=0)
    receiving_long: Mapped[int] = mapped_column(default=0)
    receiving_first_downs: Mapped[int] = mapped_column(default=0)
    yards_after_catch: Mapped[int] = mapped_column(default=0)
    drops: Mapped[int] = mapped_column(default=0)

    # Defensive statistics
    tackles_total: Mapped[int] = mapped_column(default=0)
    tackles_solo: Mapped[int] = mapped_column(default=0)
    tackles_assist: Mapped[int] = mapped_column(default=0)
    sacks: Mapped[float] = mapped_column(default=0.0)
    tackles_for_loss: Mapped[float] = mapped_column(default=0.0)
    interceptions: Mapped[int] = mapped_column(default=0)
    interception_yards: Mapped[int] = mapped_column(default=0)
    interception_tds: Mapped[int] = mapped_column(default=0)
    passes_defended: Mapped[int] = mapped_column(default=0)
    forced_fumbles: Mapped[int] = mapped_column(default=0)
    fumbles_recovered: Mapped[int] = mapped_column(default=0)
    fumble_return_yards: Mapped[int] = mapped_column(default=0)
    fumble_return_tds: Mapped[int] = mapped_column(default=0)
    safeties: Mapped[int] = mapped_column(default=0)

    # Kicking statistics
    field_goals_made: Mapped[int] = mapped_column(default=0)
    field_goals_attempted: Mapped[int] = mapped_column(default=0)
    field_goals_longest: Mapped[int] = mapped_column(default=0)
    extra_points_made: Mapped[int] = mapped_column(default=0)
    extra_points_attempted: Mapped[int] = mapped_column(default=0)
    points_scored: Mapped[int] = mapped_column(default=0)

    # Punting statistics
    punts: Mapped[int] = mapped_column(default=0)
    punt_yards: Mapped[int] = mapped_column(default=0)
    punt_longest: Mapped[int] = mapped_column(default=0)
    punts_inside_20: Mapped[int] = mapped_column(default=0)
    punt_touchbacks: Mapped[int] = mapped_column(default=0)

    # Return statistics
    kick_returns: Mapped[int] = mapped_column(default=0)
    kick_return_yards: Mapped[int] = mapped_column(default=0)
    kick_return_tds: Mapped[int] = mapped_column(default=0)
    punt_returns: Mapped[int] = mapped_column(default=0)
    punt_return_yards: Mapped[int] = mapped_column(default=0)
    punt_return_tds: Mapped[int] = mapped_column(default=0)

    # Fantasy points
    fantasy_points_standard: Mapped[Optional[float]] = mapped_column(nullable=True)
    fantasy_points_ppr: Mapped[Optional[float]] = mapped_column(nullable=True)
    fantasy_points_half_ppr: Mapped[Optional[float]] = mapped_column(nullable=True)

    # Snap counts
    offensive_snaps: Mapped[Optional[int]] = mapped_column(nullable=True)
    defensive_snaps: Mapped[Optional[int]] = mapped_column(nullable=True)
    special_teams_snaps: Mapped[Optional[int]] = mapped_column(nullable=True)
    snap_pct: Mapped[Optional[float]] = mapped_column(nullable=True)

    # Relationships
    player: Mapped["Player"] = relationship(
        "Player",
        back_populates="statistics",
        lazy="selectin",
    )
    game: Mapped[Optional["Game"]] = relationship("Game", lazy="selectin")

    def __repr__(self) -> str:
        return (
            f"<PlayerStatistics(player='{self.player.name}', "
            f"season={self.season}, week={self.week})>"
        )


class GameStatistics(Base, IdentifiableMixin, TimestampMixin, AuditMixin):
    """Game-level team statistics."""

    __tablename__ = "game_statistics"
    __table_args__ = (UniqueConstraint("game_id", "team_id", name="uq_game_team_stats"),)

    # Foreign keys
    game_id: Mapped[int] = mapped_column(ForeignKey("games.id"), nullable=False)
    team_id: Mapped[int] = mapped_column(ForeignKey("teams.id"), nullable=False)

    # Scoring
    points: Mapped[int] = mapped_column(default=0)
    points_q1: Mapped[int] = mapped_column(default=0)
    points_q2: Mapped[int] = mapped_column(default=0)
    points_q3: Mapped[int] = mapped_column(default=0)
    points_q4: Mapped[int] = mapped_column(default=0)
    points_ot: Mapped[int] = mapped_column(default=0)

    # First downs
    first_downs: Mapped[int] = mapped_column(default=0)
    first_downs_rushing: Mapped[int] = mapped_column(default=0)
    first_downs_passing: Mapped[int] = mapped_column(default=0)
    first_downs_penalty: Mapped[int] = mapped_column(default=0)

    # Third/Fourth down efficiency
    third_down_attempts: Mapped[int] = mapped_column(default=0)
    third_down_conversions: Mapped[int] = mapped_column(default=0)
    fourth_down_attempts: Mapped[int] = mapped_column(default=0)
    fourth_down_conversions: Mapped[int] = mapped_column(default=0)

    # Total offense
    total_yards: Mapped[int] = mapped_column(default=0)
    total_plays: Mapped[int] = mapped_column(default=0)
    yards_per_play: Mapped[Optional[float]] = mapped_column(nullable=True)

    # Passing
    pass_completions: Mapped[int] = mapped_column(default=0)
    pass_attempts: Mapped[int] = mapped_column(default=0)
    passing_yards: Mapped[int] = mapped_column(default=0)
    passing_tds: Mapped[int] = mapped_column(default=0)
    interceptions_thrown: Mapped[int] = mapped_column(default=0)
    times_sacked: Mapped[int] = mapped_column(default=0)
    sack_yards_lost: Mapped[int] = mapped_column(default=0)
    net_passing_yards: Mapped[int] = mapped_column(default=0)

    # Rushing
    rush_attempts: Mapped[int] = mapped_column(default=0)
    rushing_yards: Mapped[int] = mapped_column(default=0)
    rushing_tds: Mapped[int] = mapped_column(default=0)
    yards_per_rush: Mapped[Optional[float]] = mapped_column(nullable=True)

    # Turnovers
    turnovers: Mapped[int] = mapped_column(default=0)
    fumbles_lost: Mapped[int] = mapped_column(default=0)

    # Penalties
    penalties: Mapped[int] = mapped_column(default=0)
    penalty_yards: Mapped[int] = mapped_column(default=0)

    # Time of possession
    time_of_possession_seconds: Mapped[Optional[int]] = mapped_column(nullable=True)

    # Red zone
    red_zone_attempts: Mapped[int] = mapped_column(default=0)
    red_zone_conversions: Mapped[int] = mapped_column(default=0)

    # Returns
    kick_returns: Mapped[int] = mapped_column(default=0)
    kick_return_yards: Mapped[int] = mapped_column(default=0)
    punt_returns: Mapped[int] = mapped_column(default=0)
    punt_return_yards: Mapped[int] = mapped_column(default=0)

    # Kicking
    field_goals_made: Mapped[int] = mapped_column(default=0)
    field_goals_attempted: Mapped[int] = mapped_column(default=0)
    extra_points_made: Mapped[int] = mapped_column(default=0)
    extra_points_attempted: Mapped[int] = mapped_column(default=0)

    # Punting
    punts: Mapped[int] = mapped_column(default=0)
    punt_yards: Mapped[int] = mapped_column(default=0)
    punts_inside_20: Mapped[int] = mapped_column(default=0)

    # Relationships
    game: Mapped["Game"] = relationship(
        "Game",
        back_populates="statistics",
        lazy="selectin",
    )
    team: Mapped["Team"] = relationship("Team", lazy="selectin")

    @property
    def third_down_pct(self) -> Optional[float]:
        """Calculate third down conversion percentage."""
        if self.third_down_attempts > 0:
            return self.third_down_conversions / self.third_down_attempts
        return None

    @property
    def fourth_down_pct(self) -> Optional[float]:
        """Calculate fourth down conversion percentage."""
        if self.fourth_down_attempts > 0:
            return self.fourth_down_conversions / self.fourth_down_attempts
        return None

    @property
    def red_zone_pct(self) -> Optional[float]:
        """Calculate red zone conversion percentage."""
        if self.red_zone_attempts > 0:
            return self.red_zone_conversions / self.red_zone_attempts
        return None

    @property
    def completion_pct(self) -> Optional[float]:
        """Calculate pass completion percentage."""
        if self.pass_attempts > 0:
            return self.pass_completions / self.pass_attempts
        return None

    def __repr__(self) -> str:
        return (
            f"<GameStatistics(game_id={self.game_id}, team='{self.team.code}', "
            f"points={self.points}, yards={self.total_yards})>"
        )