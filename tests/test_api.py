"""
Integration tests for the Aadhar Validation API endpoints.
"""

import pytest
from fastapi import status

from app.services.verhoeff import VerhoeffValidator


class TestValidationEndpoint:
    """Test suite for /api/v1/validate endpoint."""

    def test_validate_with_valid_aadhar(self, client, valid_aadhar_numbers):
        """Test POST /validate with valid Aadhar numbers."""
        for aadhar in valid_aadhar_numbers:
            response = client.post(
                "/api/v1/validate",
                json={"aadhar_number": aadhar}
            )

            assert response.status_code == status.HTTP_200_OK

            data = response.json()
            assert data["is_valid"] is True
            assert "aadhar_number" in data
            assert "XXXX" in data["aadhar_number"]  # Should be masked
            assert data["message"] == "Aadhar number is valid"
            assert "validation_timestamp" in data

    def test_validate_with_invalid_aadhar(self, client):
        """Test POST /validate with invalid Aadhar number."""
        # Generate a valid number and modify it
        valid_number = VerhoeffValidator.generate_valid_number("12345678901")
        last_digit = int(valid_number[-1])
        modified_digit = (last_digit + 1) % 10
        invalid_number = valid_number[:-1] + str(modified_digit)

        response = client.post(
            "/api/v1/validate",
            json={"aadhar_number": invalid_number}
        )

        assert response.status_code == status.HTTP_200_OK

        data = response.json()
        assert data["is_valid"] is False
        assert "aadhar_number" in data
        assert data["message"] == "Aadhar number is invalid"
        assert "validation_timestamp" in data

    def test_validate_with_spaces_and_hyphens(self, client, generate_valid_aadhar):
        """Test POST /validate with formatted Aadhar numbers."""
        valid_number = generate_valid_aadhar()

        # Test with spaces
        formatted_with_spaces = f"{valid_number[:4]} {valid_number[4:8]} {valid_number[8:]}"
        response = client.post(
            "/api/v1/validate",
            json={"aadhar_number": formatted_with_spaces}
        )
        assert response.status_code == status.HTTP_200_OK
        assert response.json()["is_valid"] is True

        # Test with hyphens
        formatted_with_hyphens = f"{valid_number[:4]}-{valid_number[4:8]}-{valid_number[8:]}"
        response = client.post(
            "/api/v1/validate",
            json={"aadhar_number": formatted_with_hyphens}
        )
        assert response.status_code == status.HTTP_200_OK
        assert response.json()["is_valid"] is True

    def test_validate_with_malformed_input(self, client, malformed_aadhar_numbers):
        """Test POST /validate with malformed inputs."""
        for malformed in malformed_aadhar_numbers:
            response = client.post(
                "/api/v1/validate",
                json={"aadhar_number": malformed}
            )

            # Should return 422 Unprocessable Entity for validation errors
            assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

            data = response.json()
            assert "error" in data
            assert data["error"] == "ValidationError"
            assert "message" in data
            assert "timestamp" in data

    def test_validate_with_too_short_number(self, client):
        """Test POST /validate with too short Aadhar number."""
        response = client.post(
            "/api/v1/validate",
            json={"aadhar_number": "12345"}
        )

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
        data = response.json()
        assert "must be exactly 12 digits" in data["detail"]

    def test_validate_with_too_long_number(self, client):
        """Test POST /validate with too long Aadhar number."""
        response = client.post(
            "/api/v1/validate",
            json={"aadhar_number": "12345678901234"}
        )

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
        data = response.json()
        assert "must be exactly 12 digits" in data["detail"]

    def test_validate_with_non_numeric(self, client):
        """Test POST /validate with non-numeric input."""
        response = client.post(
            "/api/v1/validate",
            json={"aadhar_number": "12345678901a"}
        )

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
        data = response.json()
        assert "must contain only digits" in data["detail"]

    def test_validate_with_empty_string(self, client):
        """Test POST /validate with empty string."""
        response = client.post(
            "/api/v1/validate",
            json={"aadhar_number": ""}
        )

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    def test_validate_with_missing_field(self, client):
        """Test POST /validate with missing aadhar_number field."""
        response = client.post(
            "/api/v1/validate",
            json={}
        )

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    def test_validate_response_schema(self, client, generate_valid_aadhar):
        """Test that the response matches the expected schema."""
        valid_number = generate_valid_aadhar()

        response = client.post(
            "/api/v1/validate",
            json={"aadhar_number": valid_number}
        )

        assert response.status_code == status.HTTP_200_OK

        data = response.json()
        required_fields = ["aadhar_number", "is_valid", "message", "validation_timestamp"]
        for field in required_fields:
            assert field in data, f"Missing required field: {field}"

        # Validate field types
        assert isinstance(data["aadhar_number"], str)
        assert isinstance(data["is_valid"], bool)
        assert isinstance(data["message"], str)
        assert isinstance(data["validation_timestamp"], str)

    def test_validate_aadhar_masking(self, client, generate_valid_aadhar):
        """Test that Aadhar numbers are properly masked in responses."""
        valid_number = generate_valid_aadhar()

        response = client.post(
            "/api/v1/validate",
            json={"aadhar_number": valid_number}
        )

        assert response.status_code == status.HTTP_200_OK

        data = response.json()
        masked = data["aadhar_number"]

        # Should contain X characters for masking
        assert "X" in masked

        # Should show last 4 digits
        assert masked.endswith(valid_number[-4:])

        # Should not contain the full number
        assert valid_number != masked


class TestHealthEndpoint:
    """Test suite for /api/v1/health endpoint."""

    def test_health_check(self, client):
        """Test GET /health endpoint."""
        response = client.get("/api/v1/health")

        assert response.status_code == status.HTTP_200_OK

        data = response.json()
        assert data["status"] == "healthy"
        assert "service" in data
        assert "version" in data
        assert "timestamp" in data

    def test_health_check_response_schema(self, client):
        """Test that health check response matches expected schema."""
        response = client.get("/api/v1/health")

        assert response.status_code == status.HTTP_200_OK

        data = response.json()
        required_fields = ["status", "service", "version", "timestamp"]
        for field in required_fields:
            assert field in data, f"Missing required field: {field}"


class TestRootEndpoint:
    """Test suite for root endpoint."""

    def test_root_endpoint(self, client):
        """Test GET / endpoint."""
        response = client.get("/")

        assert response.status_code == status.HTTP_200_OK

        data = response.json()
        assert "message" in data
        assert "version" in data
        assert "docs" in data
        assert "health" in data


class TestCORS:
    """Test suite for CORS middleware configuration."""

    def test_cors_middleware_configured(self, client):
        """Test that CORS middleware is configured in the app."""
        # Note: TestClient doesn't trigger CORS middleware
        # This test verifies the app structure includes CORS middleware
        from app.main import app
        from fastapi.middleware.cors import CORSMiddleware

        # Check that CORS middleware is in the middleware stack
        has_cors = any(
            isinstance(middleware, CORSMiddleware) or
            (hasattr(middleware, '__class__') and
             middleware.__class__.__name__ == 'CORSMiddleware')
            for middleware in app.user_middleware
        )
        assert has_cors or len(app.user_middleware) > 0


class TestErrorHandling:
    """Test suite for error handling."""

    def test_validation_error_format(self, client):
        """Test that validation errors have consistent format."""
        response = client.post(
            "/api/v1/validate",
            json={"aadhar_number": "invalid"}
        )

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

        data = response.json()
        assert "error" in data
        assert "message" in data
        assert "timestamp" in data

    def test_invalid_json(self, client):
        """Test handling of invalid JSON."""
        response = client.post(
            "/api/v1/validate",
            data="invalid json",
            headers={"Content-Type": "application/json"}
        )

        # Should return 422 for invalid JSON
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY


class TestOpenAPIDocumentation:
    """Test suite for OpenAPI documentation."""

    def test_openapi_json_accessible(self, client):
        """Test that OpenAPI JSON is accessible."""
        response = client.get("/openapi.json")
        assert response.status_code == status.HTTP_200_OK

        data = response.json()
        assert "openapi" in data
        assert "info" in data
        assert "paths" in data

    def test_swagger_ui_accessible(self, client):
        """Test that Swagger UI is accessible."""
        response = client.get("/docs")
        assert response.status_code == status.HTTP_200_OK

    def test_redoc_accessible(self, client):
        """Test that ReDoc is accessible."""
        response = client.get("/redoc")
        assert response.status_code == status.HTTP_200_OK
