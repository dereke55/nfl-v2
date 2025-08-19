from pathlib import Path
from typing import Any, Dict, Optional

import yaml
from pydantic import Field, PostgresDsn, ValidationError, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class DatabaseSettings(BaseSettings):
    url: str = Field(default="sqlite+aiosqlite:///./data/nfl.db")
    echo: bool = Field(default=False)
    pool_size: int = Field(default=5)
    max_overflow: int = Field(default=10)


class APISettings(BaseSettings):
    host: str = Field(default="0.0.0.0")
    port: int = Field(default=8000)
    workers: int = Field(default=4)
    reload: bool = Field(default=False)
    cors_origins: list[str] = Field(default=["*"])
    api_version: str = Field(default="v1")


class ScrapingSettings(BaseSettings):
    default_rate_limit: float = Field(default=10.0)  # requests per second
    default_timeout: int = Field(default=30)  # seconds
    retry_attempts: int = Field(default=3)
    retry_delay: float = Field(default=1.0)
    user_agent: str = Field(
        default="Mozilla/5.0 (compatible; NFLAnalyzer/1.0; +http://example.com/bot)"
    )


class AnalysisSettings(BaseSettings):
    default_season: int = Field(default=2024)
    weeks_lookback: int = Field(default=8)
    min_games_for_average: int = Field(default=3)
    confidence_threshold: float = Field(default=0.75)


class LoggingSettings(BaseSettings):
    level: str = Field(default="INFO")
    format: str = Field(
        default="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )
    file: Optional[str] = Field(default="logs/nfl_framework.log")
    console: bool = Field(default=True)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        env_nested_delimiter="__",
    )

    # Sub-settings
    database: DatabaseSettings = Field(default_factory=DatabaseSettings)
    api: APISettings = Field(default_factory=APISettings)
    scraping: ScrapingSettings = Field(default_factory=ScrapingSettings)
    analysis: AnalysisSettings = Field(default_factory=AnalysisSettings)
    logging: LoggingSettings = Field(default_factory=LoggingSettings)

    # App settings
    app_name: str = Field(default="NFL Analyzer")
    debug: bool = Field(default=False)
    environment: str = Field(default="development")
    config_file: Optional[str] = Field(default=None)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        if self.config_file:
            self.load_from_yaml(self.config_file)

    def load_from_yaml(self, config_path: str) -> None:
        """Load settings from a YAML configuration file."""
        path = Path(config_path)
        if not path.exists():
            raise FileNotFoundError(f"Config file not found: {config_path}")

        with open(path) as f:
            config_data = yaml.safe_load(f)

        if config_data:
            for key, value in config_data.items():
                if hasattr(self, key):
                    if isinstance(value, dict) and hasattr(getattr(self, key), "__dict__"):
                        # Update nested settings
                        for sub_key, sub_value in value.items():
                            if hasattr(getattr(self, key), sub_key):
                                setattr(getattr(self, key), sub_key, sub_value)
                    else:
                        setattr(self, key, value)

    @field_validator("environment")
    @classmethod
    def validate_environment(cls, v: str) -> str:
        """Validate environment setting."""
        allowed = {"development", "testing", "production"}
        if v not in allowed:
            raise ValueError(f"Environment must be one of {allowed}")
        return v

    @property
    def is_production(self) -> bool:
        """Check if running in production mode."""
        return self.environment == "production"

    @property
    def is_development(self) -> bool:
        """Check if running in development mode."""
        return self.environment == "development"

    @property
    def is_testing(self) -> bool:
        """Check if running in testing mode."""
        return self.environment == "testing"


# Create global settings instance
settings = Settings()