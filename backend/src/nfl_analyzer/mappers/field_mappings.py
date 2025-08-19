from datetime import datetime
from typing import Any, Dict, Optional

from nfl_analyzer.mappers.base import (
    MapperRegistry,
    MappingConfig,
    MappingRule,
    StandardMapper,
)
from nfl_analyzer.models import Conference, Division, GameStatus, PlayerPosition
from nfl_analyzer.sources.base import DataType, SourceType


class FieldMapper:
    """Field mapping utilities."""

    @staticmethod
    def normalize_team_code(code: str) -> str:
        """Normalize team code to standard format.

        Args:
            code: Team code from source

        Returns:
            Normalized team code
        """
        # Common variations
        mappings = {
            "TAM": "TB",
            "TBB": "TB",
            "GBP": "GB",
            "KCC": "KC",
            "NEP": "NE",
            "NOS": "NO",
            "SFO": "SF",
            "LAR": "LA",
            "WSH": "WAS",
        }
        return mappings.get(code.upper(), code.upper())

    @staticmethod
    def normalize_position(position: str) -> Optional[PlayerPosition]:
        """Normalize player position.

        Args:
            position: Position from source

        Returns:
            Normalized position enum
        """
        position = position.upper().strip()

        # Direct match
        try:
            return PlayerPosition(position)
        except ValueError:
            pass

        # Common variations
        mappings = {
            "QUARTERBACK": PlayerPosition.QB,
            "RUNNING BACK": PlayerPosition.RB,
            "FULLBACK": PlayerPosition.FB,
            "WIDE RECEIVER": PlayerPosition.WR,
            "TIGHT END": PlayerPosition.TE,
            "OFFENSIVE LINE": PlayerPosition.OL,
            "CENTER": PlayerPosition.C,
            "GUARD": PlayerPosition.OG,
            "TACKLE": PlayerPosition.OT,
            "DEFENSIVE LINE": PlayerPosition.DL,
            "DEFENSIVE END": PlayerPosition.DE,
            "DEFENSIVE TACKLE": PlayerPosition.DT,
            "NOSE TACKLE": PlayerPosition.NT,
            "LINEBACKER": PlayerPosition.LB,
            "INSIDE LINEBACKER": PlayerPosition.ILB,
            "OUTSIDE LINEBACKER": PlayerPosition.OLB,
            "MIDDLE LINEBACKER": PlayerPosition.MLB,
            "DEFENSIVE BACK": PlayerPosition.DB,
            "CORNERBACK": PlayerPosition.CB,
            "SAFETY": PlayerPosition.S,
            "FREE SAFETY": PlayerPosition.FS,
            "STRONG SAFETY": PlayerPosition.SS,
            "KICKER": PlayerPosition.K,
            "PUNTER": PlayerPosition.P,
            "LONG SNAPPER": PlayerPosition.LS,
        }

        return mappings.get(position, None)

    @staticmethod
    def parse_height(height_str: str) -> Optional[int]:
        """Parse height string to inches.

        Args:
            height_str: Height string (e.g., "6'2\"" or "6-2")

        Returns:
            Height in inches
        """
        if not height_str:
            return None

        try:
            # Handle various formats
            height_str = height_str.replace('"', "").replace("'", "-")
            if "-" in height_str:
                parts = height_str.split("-")
                if len(parts) == 2:
                    feet = int(parts[0])
                    inches = int(parts[1])
                    return feet * 12 + inches
        except (ValueError, IndexError):
            pass

        return None

    @staticmethod
    def parse_weight(weight_str: str) -> Optional[int]:
        """Parse weight string to pounds.

        Args:
            weight_str: Weight string (e.g., "225 lbs" or "225")

        Returns:
            Weight in pounds
        """
        if not weight_str:
            return None

        try:
            # Remove non-numeric characters except digits
            weight_str = "".join(c for c in weight_str if c.isdigit())
            return int(weight_str) if weight_str else None
        except ValueError:
            return None

    @staticmethod
    def parse_date(date_str: str, formats: Optional[list] = None) -> Optional[datetime]:
        """Parse date string to datetime.

        Args:
            date_str: Date string
            formats: List of date formats to try

        Returns:
            Parsed datetime
        """
        if not date_str:
            return None

        if formats is None:
            formats = [
                "%Y-%m-%d",
                "%m/%d/%Y",
                "%Y-%m-%dT%H:%M:%S",
                "%Y-%m-%dT%H:%M:%SZ",
                "%Y-%m-%d %H:%M:%S",
            ]

        for fmt in formats:
            try:
                return datetime.strptime(date_str, fmt)
            except ValueError:
                continue

        return None

    @staticmethod
    def normalize_conference(conf: str) -> Optional[Conference]:
        """Normalize conference name.

        Args:
            conf: Conference from source

        Returns:
            Conference enum
        """
        conf = conf.upper().strip()
        if conf in ["AFC", "AMERICAN"]:
            return Conference.AFC
        elif conf in ["NFC", "NATIONAL"]:
            return Conference.NFC
        return None

    @staticmethod
    def normalize_division(div: str) -> Optional[Division]:
        """Normalize division name.

        Args:
            div: Division from source

        Returns:
            Division enum
        """
        div = div.upper().strip().replace(" ", "_")

        # Direct match
        try:
            return Division(div)
        except ValueError:
            pass

        # Try with conference prefix if not present
        if not div.startswith("AFC_") and not div.startswith("NFC_"):
            for conf in ["AFC", "NFC"]:
                try:
                    return Division(f"{conf}_{div}")
                except ValueError:
                    pass

        return None

    @staticmethod
    def normalize_game_status(status: str) -> GameStatus:
        """Normalize game status.

        Args:
            status: Status from source

        Returns:
            GameStatus enum
        """
        status = status.upper().strip()

        mappings = {
            "SCHEDULED": GameStatus.SCHEDULED,
            "PREGAME": GameStatus.SCHEDULED,
            "IN PROGRESS": GameStatus.IN_PROGRESS,
            "IN_PROGRESS": GameStatus.IN_PROGRESS,
            "LIVE": GameStatus.IN_PROGRESS,
            "HALFTIME": GameStatus.HALFTIME,
            "HALF": GameStatus.HALFTIME,
            "FINAL": GameStatus.FINAL,
            "FINAL_OT": GameStatus.FINAL_OT,
            "F/OT": GameStatus.FINAL_OT,
            "POSTPONED": GameStatus.POSTPONED,
            "CANCELED": GameStatus.CANCELED,
            "CANCELLED": GameStatus.CANCELED,
            "SUSPENDED": GameStatus.SUSPENDED,
        }

        return mappings.get(status, GameStatus.SCHEDULED)


def register_default_mappings():
    """Register default field mappings."""

    # NFL.com team mapping
    nfl_team_config = MappingConfig(
        source_type=SourceType.NFL_COM,
        target_model=Dict[str, Any],  # Would be Team model
        rules=[
            MappingRule(
                source_field="id",
                target_field="code",
                transform=FieldMapper.normalize_team_code,
                required=True,
            ),
            MappingRule(
                source_field="name",
                target_field="name",
                required=True,
            ),
            MappingRule(
                source_field="city",
                target_field="city",
                required=True,
            ),
            MappingRule(
                source_field="conference",
                target_field="conference",
                transform=FieldMapper.normalize_conference,
                required=True,
            ),
            MappingRule(
                source_field="division",
                target_field="division",
                transform=FieldMapper.normalize_division,
                required=True,
            ),
        ],
    )
    MapperRegistry.register(
        SourceType.NFL_COM,
        DataType.TEAMS,
        StandardMapper(nfl_team_config),
    )

    # NFL.com player mapping
    nfl_player_config = MappingConfig(
        source_type=SourceType.NFL_COM,
        target_model=Dict[str, Any],  # Would be Player model
        rules=[
            MappingRule(
                source_field="id",
                target_field="nfl_id",
                required=True,
            ),
            MappingRule(
                source_field="displayName",
                target_field="name",
                required=True,
            ),
            MappingRule(
                source_field="firstName",
                target_field="first_name",
            ),
            MappingRule(
                source_field="lastName",
                target_field="last_name",
            ),
            MappingRule(
                source_field="position",
                target_field="position",
                transform=FieldMapper.normalize_position,
                required=True,
            ),
            MappingRule(
                source_field="jerseyNumber",
                target_field="jersey_number",
                transform=lambda x: int(x) if x else None,
            ),
            MappingRule(
                source_field="height",
                target_field="height_inches",
                transform=FieldMapper.parse_height,
            ),
            MappingRule(
                source_field="weight",
                target_field="weight_lbs",
                transform=FieldMapper.parse_weight,
            ),
            MappingRule(
                source_field="birthDate",
                target_field="birth_date",
                transform=lambda x: FieldMapper.parse_date(x),
            ),
        ],
    )
    MapperRegistry.register(
        SourceType.NFL_COM,
        DataType.PLAYERS,
        StandardMapper(nfl_player_config),
    )

    # ESPN mappings would follow similar pattern
    # ...

    # PFR mappings would follow similar pattern
    # ...