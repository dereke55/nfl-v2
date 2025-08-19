from datetime import date, datetime
from enum import Enum
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import Date, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from nfl_analyzer.core.database import Base
from nfl_analyzer.models.base import (
    AuditMixin,
    IdentifiableMixin,
    NamedMixin,
    TimestampMixin,
)

if TYPE_CHECKING:
    from nfl_analyzer.models.statistics import PlayerStatistics
    from nfl_analyzer.models.team import Team


class PlayerPosition(str, Enum):
    """Player position enumeration."""

    # Offense
    QB = "QB"  # Quarterback
    RB = "RB"  # Running Back
    FB = "FB"  # Fullback
    WR = "WR"  # Wide Receiver
    TE = "TE"  # Tight End
    OL = "OL"  # Offensive Line (general)
    C = "C"  # Center
    OG = "OG"  # Offensive Guard
    OT = "OT"  # Offensive Tackle

    # Defense
    DL = "DL"  # Defensive Line (general)
    DE = "DE"  # Defensive End
    DT = "DT"  # Defensive Tackle
    NT = "NT"  # Nose Tackle
    LB = "LB"  # Linebacker
    ILB = "ILB"  # Inside Linebacker
    OLB = "OLB"  # Outside Linebacker
    MLB = "MLB"  # Middle Linebacker
    DB = "DB"  # Defensive Back (general)
    CB = "CB"  # Cornerback
    S = "S"  # Safety (general)
    FS = "FS"  # Free Safety
    SS = "SS"  # Strong Safety

    # Special Teams
    K = "K"  # Kicker
    P = "P"  # Punter
    LS = "LS"  # Long Snapper
    KR = "KR"  # Kick Returner
    PR = "PR"  # Punt Returner


class Player(Base, IdentifiableMixin, NamedMixin, TimestampMixin, AuditMixin):
    """Player model."""

    __tablename__ = "players"

    # Basic information
    first_name: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    last_name: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    jersey_number: Mapped[Optional[int]] = mapped_column(nullable=True)
    position: Mapped[PlayerPosition] = mapped_column(String(10))

    # Team affiliation
    team_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("teams.id"),
        nullable=True,
    )

    # Physical attributes
    height_inches: Mapped[Optional[int]] = mapped_column(nullable=True)
    weight_lbs: Mapped[Optional[int]] = mapped_column(nullable=True)

    # Biographical information
    birth_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    birth_place: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    college: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    draft_year: Mapped[Optional[int]] = mapped_column(nullable=True)
    draft_round: Mapped[Optional[int]] = mapped_column(nullable=True)
    draft_pick: Mapped[Optional[int]] = mapped_column(nullable=True)
    years_pro: Mapped[Optional[int]] = mapped_column(nullable=True)

    # Status
    status: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True,
        comment="Active, Injured, Suspended, Retired, etc.",
    )
    injury_status: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    injury_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)

    # External identifiers
    nfl_id: Mapped[Optional[str]] = mapped_column(String(50), nullable=True, unique=True)
    espn_id: Mapped[Optional[str]] = mapped_column(String(50), nullable=True, unique=True)
    pfr_id: Mapped[Optional[str]] = mapped_column(String(50), nullable=True, unique=True)

    # Alternative names for mapping
    alt_names: Mapped[Optional[str]] = mapped_column(
        String(500),
        nullable=True,
        comment="Comma-separated alternative names",
    )

    # Relationships
    team: Mapped[Optional["Team"]] = relationship(
        "Team",
        back_populates="players",
        lazy="selectin",
    )
    statistics: Mapped[List["PlayerStatistics"]] = relationship(
        "PlayerStatistics",
        back_populates="player",
        lazy="dynamic",
    )

    @property
    def full_name(self) -> str:
        """Get the player's full name."""
        if self.first_name and self.last_name:
            return f"{self.first_name} {self.last_name}"
        return self.name

    @property
    def age(self) -> Optional[int]:
        """Calculate player's current age."""
        if self.birth_date:
            today = date.today()
            age = today.year - self.birth_date.year
            if today.month < self.birth_date.month or (
                today.month == self.birth_date.month and today.day < self.birth_date.day
            ):
                age -= 1
            return age
        return None

    @property
    def height_formatted(self) -> Optional[str]:
        """Get height in feet and inches format."""
        if self.height_inches:
            feet = self.height_inches // 12
            inches = self.height_inches % 12
            return f"{feet}'{inches}\""
        return None

    @property
    def alternative_names(self) -> List[str]:
        """Get list of alternative names."""
        if self.alt_names:
            return [name.strip() for name in self.alt_names.split(",")]
        return []

    def matches_identifier(self, identifier: str) -> bool:
        """Check if the given identifier matches this player."""
        identifier_lower = identifier.lower()

        # Check primary name
        if identifier_lower in self.name.lower():
            return True
        if identifier_lower in self.full_name.lower():
            return True

        # Check last name only
        if self.last_name and identifier_lower == self.last_name.lower():
            return True

        # Check alternative names
        for alt_name in self.alternative_names:
            if identifier_lower in alt_name.lower():
                return True

        # Check external IDs
        if self.nfl_id and identifier == self.nfl_id:
            return True
        if self.espn_id and identifier == self.espn_id:
            return True
        if self.pfr_id and identifier == self.pfr_id:
            return True

        return False

    def __repr__(self) -> str:
        team_code = self.team.code if self.team else "FA"
        return f"<Player(name='{self.full_name}', position='{self.position}', team='{team_code}')>"