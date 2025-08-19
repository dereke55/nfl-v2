from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, Type, Union

from pydantic import BaseModel, ValidationError

from nfl_analyzer.core.logging import get_logger
from nfl_analyzer.sources.base import DataType, SourceResult, SourceType

logger = get_logger(__name__)


class ConflictStrategy(str, Enum):
    """Strategy for handling data conflicts."""

    NEWEST = "newest"  # Use the newest data
    OLDEST = "oldest"  # Use the oldest data
    HIGHEST_CONFIDENCE = "highest_confidence"  # Use data with highest confidence
    MANUAL = "manual"  # Require manual resolution
    MERGE = "merge"  # Attempt to merge data


@dataclass
class MappingRule:
    """Rule for mapping a field from source to target."""

    source_field: str
    target_field: str
    transform: Optional[Callable[[Any], Any]] = None
    required: bool = False
    default: Any = None
    validation: Optional[Callable[[Any], bool]] = None

    def apply(self, value: Any) -> Any:
        """Apply the mapping rule to a value.

        Args:
            value: Source value

        Returns:
            Transformed value
        """
        # Apply transformation if provided
        if self.transform:
            try:
                value = self.transform(value)
            except Exception as e:
                logger.error(f"Transform failed for {self.source_field}: {e}")
                if self.required and self.default is None:
                    raise
                value = self.default

        # Validate if provided
        if self.validation and not self.validation(value):
            if self.required:
                raise ValueError(f"Validation failed for {self.source_field}")
            value = self.default

        return value


@dataclass
class MappingConfig:
    """Configuration for data mapping."""

    source_type: SourceType
    target_model: Type[BaseModel]
    rules: List[MappingRule] = field(default_factory=list)
    conflict_strategy: ConflictStrategy = ConflictStrategy.NEWEST
    confidence_threshold: float = 0.5


class DataMapper(ABC):
    """Abstract base class for data mappers."""

    def __init__(self, config: MappingConfig):
        """Initialize data mapper.

        Args:
            config: Mapping configuration
        """
        self.config = config
        self._rules_by_source = {rule.source_field: rule for rule in config.rules}
        self._rules_by_target = {rule.target_field: rule for rule in config.rules}

    @abstractmethod
    def map(self, source_data: Dict[str, Any]) -> Dict[str, Any]:
        """Map source data to target format.

        Args:
            source_data: Data from source

        Returns:
            Mapped data
        """
        pass

    def map_field(self, source_field: str, value: Any) -> tuple[str, Any]:
        """Map a single field.

        Args:
            source_field: Source field name
            value: Field value

        Returns:
            Tuple of (target_field, mapped_value)
        """
        rule = self._rules_by_source.get(source_field)
        if not rule:
            # No mapping rule, pass through unchanged
            return source_field, value

        try:
            mapped_value = rule.apply(value)
            return rule.target_field, mapped_value
        except Exception as e:
            logger.error(f"Failed to map field {source_field}: {e}")
            if rule.required:
                raise
            return rule.target_field, rule.default

    def validate(self, mapped_data: Dict[str, Any]) -> bool:
        """Validate mapped data against target model.

        Args:
            mapped_data: Mapped data

        Returns:
            True if valid
        """
        try:
            self.config.target_model(**mapped_data)
            return True
        except ValidationError as e:
            logger.error(f"Validation failed: {e}")
            return False

    def resolve_conflict(
        self, existing: Dict[str, Any], new: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Resolve conflict between existing and new data.

        Args:
            existing: Existing data
            new: New data

        Returns:
            Resolved data
        """
        strategy = self.config.conflict_strategy

        if strategy == ConflictStrategy.NEWEST:
            return new
        elif strategy == ConflictStrategy.OLDEST:
            return existing
        elif strategy == ConflictStrategy.HIGHEST_CONFIDENCE:
            existing_conf = existing.get("confidence_score", 0)
            new_conf = new.get("confidence_score", 0)
            return new if new_conf > existing_conf else existing
        elif strategy == ConflictStrategy.MERGE:
            return self._merge_data(existing, new)
        else:
            # Manual resolution required
            logger.warning("Manual conflict resolution required")
            return existing

    def _merge_data(
        self, existing: Dict[str, Any], new: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Merge existing and new data.

        Args:
            existing: Existing data
            new: New data

        Returns:
            Merged data
        """
        merged = existing.copy()

        for key, value in new.items():
            if key not in merged or merged[key] is None:
                merged[key] = value
            elif value is not None and value != merged[key]:
                # Conflict - use confidence score if available
                if "confidence_score" in merged and "confidence_score" in new:
                    if new.get("confidence_score", 0) > merged.get("confidence_score", 0):
                        merged[key] = value
                else:
                    # Default to new value
                    merged[key] = value

        return merged


class StandardMapper(DataMapper):
    """Standard implementation of data mapper."""

    def map(self, source_data: Dict[str, Any]) -> Dict[str, Any]:
        """Map source data to target format.

        Args:
            source_data: Data from source

        Returns:
            Mapped data
        """
        mapped = {}

        # Apply mapping rules
        for source_field, value in source_data.items():
            target_field, mapped_value = self.map_field(source_field, value)
            if target_field:
                mapped[target_field] = mapped_value

        # Add required fields with defaults if missing
        for rule in self.config.rules:
            if rule.required and rule.target_field not in mapped:
                if rule.default is not None:
                    mapped[rule.target_field] = rule.default
                else:
                    raise ValueError(f"Required field {rule.target_field} is missing")

        # Add metadata
        mapped["source"] = self.config.source_type.value
        mapped["source_updated_at"] = datetime.now()

        return mapped


class MapperRegistry:
    """Registry for data mappers."""

    _mappers: Dict[tuple[SourceType, DataType], DataMapper] = {}

    @classmethod
    def register(
        cls,
        source_type: SourceType,
        data_type: DataType,
        mapper: DataMapper,
    ):
        """Register a mapper.

        Args:
            source_type: Source type
            data_type: Data type
            mapper: Mapper instance
        """
        key = (source_type, data_type)
        cls._mappers[key] = mapper
        logger.info(f"Registered mapper for {source_type} -> {data_type}")

    @classmethod
    def get(
        cls,
        source_type: SourceType,
        data_type: DataType,
    ) -> Optional[DataMapper]:
        """Get a registered mapper.

        Args:
            source_type: Source type
            data_type: Data type

        Returns:
            Mapper instance or None
        """
        key = (source_type, data_type)
        return cls._mappers.get(key)

    @classmethod
    def map_result(cls, result: SourceResult) -> List[Dict[str, Any]]:
        """Map a source result.

        Args:
            result: Source result

        Returns:
            List of mapped data
        """
        mapper = cls.get(result.source, result.data_type)
        if not mapper:
            logger.warning(
                f"No mapper found for {result.source} -> {result.data_type}"
            )
            return []

        mapped_data = []
        data_items = result.data if isinstance(result.data, list) else [result.data]

        for item in data_items:
            try:
                mapped = mapper.map(item)
                if mapper.validate(mapped):
                    mapped_data.append(mapped)
                else:
                    logger.warning(f"Validation failed for mapped data: {item}")
            except Exception as e:
                logger.error(f"Failed to map data: {e}")

        return mapped_data