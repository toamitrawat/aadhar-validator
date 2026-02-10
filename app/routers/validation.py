"""
Validation endpoints for Aadhar number validation.
"""

import logging
import time
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException
from opentelemetry import metrics, trace

from app.config import settings
from app.models import AadharValidationRequest, AadharValidationResponse, HealthResponse
from app.services.verhoeff import VerhoeffValidator

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1", tags=["validation"])

# OpenTelemetry instrumentation
tracer = trace.get_tracer(__name__)
meter = metrics.get_meter(__name__)

# Custom metrics
validation_counter = meter.create_counter(
    name="aadhar.validations.total",
    description="Total number of Aadhar validation requests",
    unit="1"
)

validation_result_counter = meter.create_counter(
    name="aadhar.validations.by_result",
    description="Aadhar validation requests by result (valid/invalid)",
    unit="1"
)

validation_duration_histogram = meter.create_histogram(
    name="aadhar.validation.duration",
    description="Duration of Aadhar validation operations",
    unit="ms"
)


def mask_aadhar(aadhar: str) -> str:
    """
    Mask Aadhar number for security (show only last 4 digits).

    Args:
        aadhar: The full Aadhar number

    Returns:
        Masked Aadhar number
    """
    if len(aadhar) < 4:
        return "X" * len(aadhar)
    return "X" * (len(aadhar) - 4) + aadhar[-4:]


@router.post(
    "/validate",
    response_model=AadharValidationResponse,
    summary="Validate Aadhar Number",
    description="Validates a 12-digit Indian Aadhar number using the Verhoeff algorithm",
    responses={
        200: {
            "description": "Validation completed successfully",
            "content": {
                "application/json": {
                    "example": {
                        "aadhar_number": "XXXXXXXX9012",
                        "is_valid": True,
                        "message": "Aadhar number is valid",
                        "validation_timestamp": "2024-01-15T10:30:00Z"
                    }
                }
            }
        },
        422: {
            "description": "Invalid input format"
        },
        500: {
            "description": "Internal server error"
        }
    }
)
async def validate_aadhar(request: AadharValidationRequest) -> AadharValidationResponse:
    """
    Validate an Aadhar number using the Verhoeff algorithm.

    The Verhoeff algorithm is a checksum formula that detects all single-digit errors
    and most transposition errors in identification numbers.

    Args:
        request: AadharValidationRequest containing the Aadhar number to validate

    Returns:
        AadharValidationResponse with validation result
    """
    start_time = time.time()

    with tracer.start_as_current_span("validate_aadhar") as span:
        try:
            # Add custom span attributes
            masked = mask_aadhar(request.aadhar_number)
            span.set_attribute("aadhar.masked", masked)
            span.set_attribute("aadhar.length", len(request.aadhar_number))

            # Log validation request (with masked Aadhar)
            logger.info(
                f"Validation request received",
                extra={
                    "aadhar_masked": masked,
                    "aadhar_length": len(request.aadhar_number)
                }
            )

            # Perform Verhoeff validation
            is_valid = VerhoeffValidator.validate(request.aadhar_number)

            # Record metrics
            validation_counter.add(1, {"environment": settings.app_environment})
            validation_result_counter.add(
                1,
                {
                    "result": "valid" if is_valid else "invalid",
                    "environment": settings.app_environment
                }
            )

            # Calculate duration
            duration_ms = (time.time() - start_time) * 1000
            validation_duration_histogram.record(
                duration_ms,
                {"environment": settings.app_environment}
            )

            # Add result to span
            span.set_attribute("validation.result", "valid" if is_valid else "invalid")
            span.set_attribute("validation.duration_ms", duration_ms)

            # Create response
            message = "Aadhar number is valid" if is_valid else "Aadhar number is invalid"

            # Log validation result
            logger.info(
                f"Validation completed",
                extra={
                    "aadhar_masked": masked,
                    "is_valid": is_valid,
                    "duration_ms": duration_ms
                }
            )

            return AadharValidationResponse(
                aadhar_number=masked,
                is_valid=is_valid,
                message=message,
                validation_timestamp=datetime.now(timezone.utc)
            )

        except Exception as e:
            # Log error
            logger.error(
                f"Validation error: {str(e)}",
                exc_info=True,
                extra={"error_type": type(e).__name__}
            )

            # Record error in span
            span.set_attribute("error", True)
            span.set_attribute("error.type", type(e).__name__)
            span.set_attribute("error.message", str(e))

            # Re-raise as HTTP exception
            raise HTTPException(
                status_code=500,
                detail=f"Internal validation error: {str(e)}"
            )


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Health Check",
    description="Check the health status of the API service",
    responses={
        200: {
            "description": "Service is healthy",
            "content": {
                "application/json": {
                    "example": {
                        "status": "healthy",
                        "service": "Aadhar Validation API",
                        "version": "1.0.0",
                        "timestamp": "2024-01-15T10:30:00Z"
                    }
                }
            }
        }
    }
)
async def health_check() -> HealthResponse:
    """
    Health check endpoint for monitoring and load balancers.

    Returns:
        HealthResponse with service status information
    """
    return HealthResponse(
        status="healthy",
        service=settings.app_name,
        version=settings.app_version,
        timestamp=datetime.now(timezone.utc)
    )
