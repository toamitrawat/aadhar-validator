"""
Pydantic models for request and response validation.
"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field, field_validator


class AadharValidationRequest(BaseModel):
    """Request model for Aadhar validation."""

    aadhar_number: str = Field(
        ...,
        description="12-digit Aadhar number (with or without spaces/hyphens)",
        examples=["123456789012", "1234-5678-9012", "1234 5678 9012"]
    )

    @field_validator('aadhar_number')
    @classmethod
    def validate_format(cls, v: str) -> str:
        """
        Validate Aadhar number format.

        Args:
            v: The aadhar number string

        Returns:
            Cleaned aadhar number (digits only)

        Raises:
            ValueError: If the format is invalid
        """
        # Strip whitespace and hyphens
        cleaned = v.replace(" ", "").replace("-", "").strip()

        # Verify all characters are numeric
        if not cleaned.isdigit():
            raise ValueError("Aadhar number must contain only digits")

        # Verify exactly 12 digits
        if len(cleaned) != 12:
            raise ValueError(f"Aadhar number must be exactly 12 digits, got {len(cleaned)}")

        return cleaned

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "aadhar_number": "123456789012"
                }
            ]
        }
    }


class AadharValidationResponse(BaseModel):
    """Response model for Aadhar validation."""

    aadhar_number: str = Field(
        ...,
        description="The Aadhar number that was validated (masked for security)"
    )
    is_valid: bool = Field(
        ...,
        description="Whether the Aadhar number is valid according to Verhoeff algorithm"
    )
    message: str = Field(
        ...,
        description="Human-readable validation result message"
    )
    validation_timestamp: datetime = Field(
        ...,
        description="Timestamp when validation was performed"
    )

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "aadhar_number": "XXXXXXXX9012",
                    "is_valid": True,
                    "message": "Aadhar number is valid",
                    "validation_timestamp": "2024-01-15T10:30:00Z"
                }
            ]
        }
    }


class HealthResponse(BaseModel):
    """Response model for health check."""

    status: str = Field(..., description="Service status")
    service: str = Field(..., description="Service name")
    version: str = Field(..., description="Service version")
    timestamp: datetime = Field(..., description="Current server timestamp")


class ErrorResponse(BaseModel):
    """Response model for errors."""

    error: str = Field(..., description="Error type")
    message: str = Field(..., description="Error message")
    detail: Optional[str] = Field(None, description="Additional error details")
    timestamp: datetime = Field(..., description="Error timestamp")


class BatchUploadResponse(BaseModel):
    """Response model for batch upload."""

    job_id: str = Field(..., description="Unique job identifier for tracking")
    status: str = Field(..., description="Initial job status (pending)")
    message: str = Field(..., description="Status message")
    estimated_time_seconds: int = Field(..., description="Estimated processing time")
    created_at: datetime = Field(..., description="Job creation timestamp")


class BatchStatusResponse(BaseModel):
    """Response model for batch job status."""

    job_id: str = Field(..., description="Unique job identifier")
    status: str = Field(..., description="Job status (pending/processing/completed/failed)")
    total_rows: int = Field(..., description="Total number of rows in the CSV")
    processed_rows: int = Field(..., description="Number of rows processed so far")
    valid_count: int = Field(..., description="Count of valid Aadhar numbers")
    invalid_count: int = Field(..., description="Count of invalid Aadhar numbers")
    error_count: int = Field(..., description="Count of rows with errors")
    progress_percentage: float = Field(..., description="Processing progress percentage")
    created_at: datetime = Field(..., description="Job creation timestamp")
    started_at: Optional[datetime] = Field(None, description="Processing start timestamp")
    completed_at: Optional[datetime] = Field(None, description="Processing completion timestamp")
    error_message: Optional[str] = Field(None, description="Error message if job failed")
    output_filename: Optional[str] = Field(None, description="Output CSV filename if completed")


class BatchValidationResult(BaseModel):
    """Result model for individual batch validation."""

    row_number: int = Field(..., description="Original row number in CSV (1-based)")
    aadhar_number: str = Field(..., description="Aadhar number")
    status: str = Field(..., description="Validation status (valid/invalid/error)")
    message: str = Field(..., description="Validation message")
    error_detail: Optional[str] = Field(None, description="Error details if status is error")
    validation_timestamp: datetime = Field(..., description="Validation timestamp")
