"""
Application configuration management using Pydantic Settings.
"""

from typing import List

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Application Settings
    app_name: str = Field(default="Aadhar Validation API", alias="APP_NAME")
    app_version: str = Field(default="1.0.0", alias="APP_VERSION")
    app_environment: str = Field(default="development", alias="APP_ENVIRONMENT")

    # Server Settings
    host: str = Field(default="0.0.0.0", alias="HOST")
    port: int = Field(default=8000, alias="PORT")
    workers: int = Field(default=4, alias="WORKERS")

    # OpenTelemetry Settings
    otel_collector_endpoint: str = Field(
        default="http://localhost:4317",
        alias="OTEL_COLLECTOR_ENDPOINT"
    )
    otel_service_name: str = Field(
        default="aadhar-validator",
        alias="OTEL_SERVICE_NAME"
    )
    otel_insecure: bool = Field(default=True, alias="OTEL_INSECURE")

    # Logging Settings
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")
    log_format: str = Field(default="json", alias="LOG_FORMAT")

    # CORS Settings
    cors_origins: List[str] = Field(
        default=["http://localhost:3000", "http://localhost:8000"],
        alias="CORS_ORIGINS"
    )
    cors_allow_credentials: bool = Field(default=True, alias="CORS_ALLOW_CREDENTIALS")
    cors_allow_methods: List[str] = Field(default=["*"], alias="CORS_ALLOW_METHODS")
    cors_allow_headers: List[str] = Field(default=["*"], alias="CORS_ALLOW_HEADERS")

    # Batch Processing Settings
    batch_output_directory: str = Field(default="./data/output", alias="BATCH_OUTPUT_DIR")
    batch_max_file_size_mb: int = Field(default=50, alias="BATCH_MAX_FILE_SIZE_MB")
    batch_max_rows: int = Field(default=50000, alias="BATCH_MAX_ROWS")
    batch_sync_max_rows: int = Field(default=500, alias="BATCH_SYNC_MAX_ROWS")
    batch_sync_max_file_size_mb: int = Field(default=10, alias="BATCH_SYNC_MAX_FILE_SIZE_MB")
    batch_job_retention_hours: int = Field(default=24, alias="BATCH_JOB_RETENTION_HOURS")
    batch_parallel_workers: int = Field(default=8, alias="BATCH_PARALLEL_WORKERS")

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )


# Global settings instance
settings = Settings()
