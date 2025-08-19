from datetime import datetime
from typing import Any, Optional

from sqlalchemy import DateTime, Integer, String, Text, func
from sqlalchemy.orm import Mapped, declarative_mixin, mapped_column


@declarative_mixin
class TimestampMixin:
    """Mixin that adds created_at and updated_at timestamps."""

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )


@declarative_mixin
class AuditMixin:
    """Mixin that adds audit fields for tracking data sources."""

    source: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True,
        comment="Data source identifier",
    )
    source_id: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
        comment="ID from the source system",
    )
    source_updated_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="Last update time from source",
    )
    confidence_score: Mapped[Optional[float]] = mapped_column(
        nullable=True,
        comment="Data confidence score (0-1)",
    )
    notes: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="Additional notes or metadata",
    )


class IdentifiableMixin:
    """Mixin for models with standard integer primary key."""

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True,
    )


class NamedMixin:
    """Mixin for models with a name field."""

    name: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
    )


class CodeMixin:
    """Mixin for models with a unique code/abbreviation."""

    code: Mapped[str] = mapped_column(
        String(10),
        unique=True,
        nullable=False,
        index=True,
    )