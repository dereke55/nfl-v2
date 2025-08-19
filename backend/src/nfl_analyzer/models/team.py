from enum import Enum
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from nfl_analyzer.core.database import Base
from nfl_analyzer.models.base import (
    AuditMixin,
    CodeMixin,
    IdentifiableMixin,
    NamedMixin,
    TimestampMixin,
)

if TYPE_CHECKING:
    from nfl_analyzer.models.game import Game
    from nfl_analyzer.models.player import Player


class Conference(str, Enum):
    """NFL Conference enumeration."""

    AFC = "AFC"
    NFC = "NFC"


class Division(str, Enum):
    """NFL Division enumeration."""

    AFC_EAST = "AFC_EAST"
    AFC_NORTH = "AFC_NORTH"
    AFC_SOUTH = "AFC_SOUTH"
    AFC_WEST = "AFC_WEST"
    NFC_EAST = "NFC_EAST"
    NFC_NORTH = "NFC_NORTH"
    NFC_SOUTH = "NFC_SOUTH"
    NFC_WEST = "NFC_WEST"


class Stadium(Base, IdentifiableMixin, NamedMixin, TimestampMixin, AuditMixin):
    """Stadium model."""

    __tablename__ = "stadiums"

    city: Mapped[str] = mapped_column(String(100))
    state: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    country: Mapped[str] = mapped_column(String(50), default="USA")
    capacity: Mapped[Optional[int]] = mapped_column(nullable=True)
    surface_type: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    roof_type: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    elevation_ft: Mapped[Optional[int]] = mapped_column(nullable=True)
    latitude: Mapped[Optional[float]] = mapped_column(nullable=True)
    longitude: Mapped[Optional[float]] = mapped_column(nullable=True)
    year_opened: Mapped[Optional[int]] = mapped_column(nullable=True)

    # Relationships
    teams: Mapped[List["Team"]] = relationship(
        "Team",
        back_populates="stadium",
        lazy="selectin",
    )
    games: Mapped[List["Game"]] = relationship(
        "Game",
        back_populates="stadium",
        lazy="dynamic",
    )

    def __repr__(self) -> str:
        return f"<Stadium(name='{self.name}', city='{self.city}')>"


class Team(Base, IdentifiableMixin, NamedMixin, CodeMixin, TimestampMixin, AuditMixin):
    """Team model."""

    __tablename__ = "teams"

    # Basic information
    city: Mapped[str] = mapped_column(String(100))
    mascot: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    conference: Mapped[Conference] = mapped_column(String(3))
    division: Mapped[Division] = mapped_column(String(20))

    # Stadium
    stadium_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("stadiums.id"),
        nullable=True,
    )

    # Additional information
    established_year: Mapped[Optional[int]] = mapped_column(nullable=True)
    head_coach: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    general_manager: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    owner: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    website: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    primary_color: Mapped[Optional[str]] = mapped_column(String(7), nullable=True)
    secondary_color: Mapped[Optional[str]] = mapped_column(String(7), nullable=True)

    # Alternative codes/names for mapping
    alt_codes: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
        comment="Comma-separated alternative codes",
    )
    alt_names: Mapped[Optional[str]] = mapped_column(
        String(500),
        nullable=True,
        comment="Comma-separated alternative names",
    )

    # Relationships
    stadium: Mapped[Optional[Stadium]] = relationship(
        "Stadium",
        back_populates="teams",
        lazy="selectin",
    )
    players: Mapped[List["Player"]] = relationship(
        "Player",
        back_populates="team",
        lazy="dynamic",
    )
    home_games: Mapped[List["Game"]] = relationship(
        "Game",
        foreign_keys="Game.home_team_id",
        back_populates="home_team",
        lazy="dynamic",
    )
    away_games: Mapped[List["Game"]] = relationship(
        "Game",
        foreign_keys="Game.away_team_id",
        back_populates="away_team",
        lazy="dynamic",
    )

    @property
    def full_name(self) -> str:
        """Get the full team name."""
        return f"{self.city} {self.name}"

    @property
    def alternative_codes(self) -> List[str]:
        """Get list of alternative codes."""
        if self.alt_codes:
            return [code.strip() for code in self.alt_codes.split(",")]
        return []

    @property
    def alternative_names(self) -> List[str]:
        """Get list of alternative names."""
        if self.alt_names:
            return [name.strip() for name in self.alt_names.split(",")]
        return []

    def matches_identifier(self, identifier: str) -> bool:
        """Check if the given identifier matches this team."""
        identifier_upper = identifier.upper()

        # Check primary code
        if self.code.upper() == identifier_upper:
            return True

        # Check alternative codes
        if identifier_upper in [code.upper() for code in self.alternative_codes]:
            return True

        # Check name variations
        identifier_lower = identifier.lower()
        if identifier_lower in self.name.lower():
            return True
        if identifier_lower in self.city.lower():
            return True
        if identifier_lower in self.full_name.lower():
            return True

        # Check alternative names
        for alt_name in self.alternative_names:
            if identifier_lower in alt_name.lower():
                return True

        return False

    def __repr__(self) -> str:
        return f"<Team(code='{self.code}', name='{self.full_name}', division='{self.division}')>"