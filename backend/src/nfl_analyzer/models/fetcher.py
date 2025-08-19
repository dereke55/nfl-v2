"""Models for URL fetching and queue management."""

from datetime import datetime
from typing import Optional, List, Dict, Any
from enum import Enum

from sqlalchemy import (
    String, Integer, Text, DateTime, Boolean, 
    ForeignKey, JSON, Enum as SQLEnum, Index, 
    UniqueConstraint, CheckConstraint
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from ..core.database import Base
from .base import TimestampMixin, IdentifiableMixin


class FetchType(str, Enum):
    """Type of fetch strategy to use."""
    SIMPLE = "simple"
    ADVANCED = "advanced"
    AUTO = "auto"  # Let system decide based on URL patterns


class FetchStatus(str, Enum):
    """Status of a fetch operation."""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    RETRYING = "retrying"
    SKIPPED = "skipped"


class URLPattern(Base, IdentifiableMixin, TimestampMixin):
    """Patterns for determining fetch type for URLs."""
    
    __tablename__ = "url_patterns"
    
    pattern: Mapped[str] = mapped_column(
        String(500),
        nullable=False,
        unique=True,
        comment="Regex or glob pattern for URL matching"
    )
    fetch_type: Mapped[FetchType] = mapped_column(
        SQLEnum(FetchType),
        nullable=False,
        default=FetchType.SIMPLE,
        comment="Default fetch type for matching URLs"
    )
    priority: Mapped[int] = mapped_column(
        Integer,
        default=0,
        comment="Priority for pattern matching (higher = higher priority)"
    )
    domain: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True,
        index=True,
        comment="Domain this pattern applies to"
    )
    description: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="Description of what this pattern matches"
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        comment="Whether this pattern is active"
    )
    
    # Relationships
    fetch_urls: Mapped[List["FetchURL"]] = relationship(
        back_populates="url_pattern",
        cascade="all, delete-orphan"
    )
    
    __table_args__ = (
        Index("ix_url_patterns_domain_priority", "domain", "priority"),
    )


class FetchURL(Base, IdentifiableMixin, TimestampMixin):
    """URLs to be fetched with their fetch configuration."""
    
    __tablename__ = "fetch_urls"
    
    url: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        unique=True,
        comment="URL to fetch"
    )
    fetch_type: Mapped[FetchType] = mapped_column(
        SQLEnum(FetchType),
        nullable=False,
        default=FetchType.AUTO,
        comment="Type of fetch to perform"
    )
    status: Mapped[FetchStatus] = mapped_column(
        SQLEnum(FetchStatus),
        nullable=False,
        default=FetchStatus.PENDING,
        index=True,
        comment="Current status of this URL"
    )
    priority: Mapped[int] = mapped_column(
        Integer,
        default=0,
        index=True,
        comment="Fetch priority (higher = higher priority)"
    )
    retry_count: Mapped[int] = mapped_column(
        Integer,
        default=0,
        comment="Number of retry attempts"
    )
    max_retries: Mapped[int] = mapped_column(
        Integer,
        default=3,
        comment="Maximum number of retries"
    )
    
    # Fetch configuration
    headers: Mapped[Optional[Dict[str, str]]] = mapped_column(
        JSON,
        nullable=True,
        comment="Custom headers for this URL"
    )
    timeout: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
        comment="Custom timeout in seconds"
    )
    user_agent: Mapped[Optional[str]] = mapped_column(
        String(500),
        nullable=True,
        comment="Custom user agent"
    )
    
    # Parent/child relationship for URL extraction
    parent_url_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("fetch_urls.id"),
        nullable=True,
        comment="Parent URL this was extracted from"
    )
    depth: Mapped[int] = mapped_column(
        Integer,
        default=0,
        comment="Depth from original URL"
    )
    
    # Results
    response_status: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
        comment="HTTP response status code"
    )
    error_message: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="Error message if fetch failed"
    )
    fetched_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="When the URL was successfully fetched"
    )
    content_hash: Mapped[Optional[str]] = mapped_column(
        String(64),
        nullable=True,
        comment="Hash of fetched content"
    )
    
    # Pattern matching
    pattern_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("url_patterns.id"),
        nullable=True,
        comment="Pattern that matched this URL"
    )
    
    # Additional metadata
    extra_metadata: Mapped[Optional[Dict[str, Any]]] = mapped_column(
        JSON,
        nullable=True,
        comment="Additional metadata"
    )
    
    # Relationships
    parent_url: Mapped[Optional["FetchURL"]] = relationship(
        "FetchURL",
        remote_side="FetchURL.id",
        backref="extracted_urls"
    )
    url_pattern: Mapped[Optional["URLPattern"]] = relationship(
        back_populates="fetch_urls"
    )
    fetch_history: Mapped[List["FetchHistory"]] = relationship(
        back_populates="fetch_url",
        cascade="all, delete-orphan"
    )
    
    __table_args__ = (
        Index("ix_fetch_urls_status_priority", "status", "priority"),
        Index("ix_fetch_urls_parent_depth", "parent_url_id", "depth"),
        CheckConstraint("retry_count >= 0", name="check_retry_count_positive"),
        CheckConstraint("depth >= 0", name="check_depth_positive"),
    )
    
    @property
    def should_retry(self) -> bool:
        """Check if this URL should be retried."""
        return (
            self.status == FetchStatus.FAILED and 
            self.retry_count < self.max_retries
        )
    
    @property
    def effective_fetch_type(self) -> FetchType:
        """Get the effective fetch type (resolve AUTO)."""
        if self.fetch_type != FetchType.AUTO:
            return self.fetch_type
        
        # If pattern matched, use its fetch type
        if self.url_pattern:
            return self.url_pattern.fetch_type
        
        # Default to simple
        return FetchType.SIMPLE


class FetchHistory(Base, IdentifiableMixin, TimestampMixin):
    """History of fetch attempts for URLs."""
    
    __tablename__ = "fetch_history"
    
    url_id: Mapped[int] = mapped_column(
        ForeignKey("fetch_urls.id"),
        nullable=False,
        comment="URL this history entry belongs to"
    )
    fetch_type: Mapped[FetchType] = mapped_column(
        SQLEnum(FetchType),
        nullable=False,
        comment="Type of fetch performed"
    )
    status: Mapped[FetchStatus] = mapped_column(
        SQLEnum(FetchStatus),
        nullable=False,
        comment="Status of this fetch attempt"
    )
    response_status: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
        comment="HTTP response status code"
    )
    error_message: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="Error message if failed"
    )
    duration_ms: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
        comment="Fetch duration in milliseconds"
    )
    content_size: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
        comment="Size of fetched content in bytes"
    )
    extracted_urls_count: Mapped[int] = mapped_column(
        Integer,
        default=0,
        comment="Number of URLs extracted"
    )
    
    # Relationships
    fetch_url: Mapped["FetchURL"] = relationship(
        back_populates="fetch_history"
    )
    
    __table_args__ = (
        Index("ix_fetch_history_url_created", "url_id", "created_at"),
    )


class FetchQueue(Base, IdentifiableMixin, TimestampMixin):
    """Queue management for URL fetching."""
    
    __tablename__ = "fetch_queue"
    
    url_id: Mapped[int] = mapped_column(
        ForeignKey("fetch_urls.id"),
        unique=True,
        nullable=False,
        comment="URL in the queue"
    )
    priority: Mapped[int] = mapped_column(
        Integer,
        default=0,
        index=True,
        comment="Queue priority (higher = higher priority)"
    )
    scheduled_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        index=True,
        comment="When to fetch this URL"
    )
    assigned_to: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
        comment="Worker assigned to this URL"
    )
    assigned_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="When it was assigned to a worker"
    )
    
    # Relationships
    fetch_url: Mapped["FetchURL"] = relationship(
        "FetchURL",
        uselist=False
    )
    
    __table_args__ = (
        Index("ix_fetch_queue_priority_scheduled", "priority", "scheduled_at"),
        Index("ix_fetch_queue_assigned", "assigned_to", "assigned_at"),
    )