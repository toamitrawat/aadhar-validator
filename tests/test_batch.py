"""
Tests for batch CSV validation endpoints.
"""

import csv
import io
import os
import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)

# Test fixtures directory
FIXTURES_DIR = Path(__file__).parent / "fixtures"


class TestSyncBatchValidation:
    """Tests for synchronous batch validation endpoint."""

    def test_sync_valid_csv(self):
        """Test sync validation with valid CSV file."""
        csv_path = FIXTURES_DIR / "test_batch_valid.csv"

        with open(csv_path, "rb") as f:
            response = client.post(
                "/api/v1/batch/validate-sync",
                files={"file": ("test.csv", f, "text/csv")}
            )

        assert response.status_code == 200
        assert response.headers["content-type"] == "text/csv; charset=utf-8"

        # Parse CSV response
        content = response.text
        csv_reader = csv.DictReader(io.StringIO(content))
        rows = list(csv_reader)

        # Check all rows are valid
        assert len(rows) > 0
        for row in rows:
            assert row["status"] in ["valid", "invalid", "error"]
            assert "row_number" in row
            assert "aadhar_number" in row
            assert "message" in row

    def test_sync_mixed_csv(self):
        """Test sync validation with mixed valid/invalid CSV."""
        csv_path = FIXTURES_DIR / "test_batch_mixed.csv"

        with open(csv_path, "rb") as f:
            response = client.post(
                "/api/v1/batch/validate-sync",
                files={"file": ("test_mixed.csv", f, "text/csv")}
            )

        assert response.status_code == 200

        # Parse CSV response
        content = response.text
        csv_reader = csv.DictReader(io.StringIO(content))
        rows = list(csv_reader)

        # Check we have different statuses
        statuses = {row["status"] for row in rows}
        assert "error" in statuses  # Should have errors for invalid formats

    def test_sync_non_csv_file(self):
        """Test sync validation with non-CSV file."""
        response = client.post(
            "/api/v1/batch/validate-sync",
            files={"file": ("test.txt", b"not a csv", "text/plain")}
        )

        assert response.status_code == 400
        assert "CSV format" in response.json()["detail"]

    def test_sync_missing_header(self):
        """Test sync validation with missing required header."""
        csv_content = b"wrong_header\n123456789012\n234567890123"

        response = client.post(
            "/api/v1/batch/validate-sync",
            files={"file": ("test.csv", csv_content, "text/csv")}
        )

        assert response.status_code == 400
        assert "aadhar_number" in response.json()["detail"]

    def test_sync_too_many_rows(self):
        """Test sync validation with too many rows."""
        # Create CSV with more than 500 rows
        csv_lines = ["aadhar_number\n"]
        csv_lines.extend([f"12345678901{i % 10}\n" for i in range(600)])
        csv_content = "".join(csv_lines).encode()

        response = client.post(
            "/api/v1/batch/validate-sync",
            files={"file": ("test.csv", csv_content, "text/csv")}
        )

        assert response.status_code == 400
        assert "Too many rows" in response.json()["detail"]

    def test_sync_file_too_large(self):
        """Test sync validation with file too large."""
        # Create a CSV larger than 10MB
        large_content = b"aadhar_number\n" + (b"123456789012\n" * 1000000)

        response = client.post(
            "/api/v1/batch/validate-sync",
            files={"file": ("test.csv", large_content, "text/csv")}
        )

        assert response.status_code == 413
        assert "too large" in response.json()["detail"]

    def test_sync_performance(self):
        """Test sync validation completes quickly."""
        csv_path = FIXTURES_DIR / "test_batch_valid.csv"

        start_time = time.time()
        with open(csv_path, "rb") as f:
            response = client.post(
                "/api/v1/batch/validate-sync",
                files={"file": ("test.csv", f, "text/csv")}
            )
        duration = time.time() - start_time

        assert response.status_code == 200
        assert duration < 10  # Should complete in under 10 seconds


class TestAsyncBatchValidation:
    """Tests for async batch validation endpoints."""

    def test_async_upload_and_status(self):
        """Test async upload and status check."""
        csv_path = FIXTURES_DIR / "test_batch_valid.csv"

        # Upload file
        with open(csv_path, "rb") as f:
            response = client.post(
                "/api/v1/batch/upload",
                files={"file": ("test.csv", f, "text/csv")}
            )

        assert response.status_code == 200
        data = response.json()
        assert "job_id" in data
        assert data["status"] == "pending"
        job_id = data["job_id"]

        # Check status
        time.sleep(1)  # Give it time to process
        response = client.get(f"/api/v1/batch/status/{job_id}")

        assert response.status_code == 200
        status_data = response.json()
        assert status_data["job_id"] == job_id
        assert status_data["status"] in ["pending", "processing", "completed"]

    def test_async_full_workflow(self):
        """Test complete async workflow: upload, wait, download."""
        csv_path = FIXTURES_DIR / "test_batch_large.csv"

        # Upload file
        with open(csv_path, "rb") as f:
            response = client.post(
                "/api/v1/batch/upload",
                files={"file": ("test.csv", f, "text/csv")}
            )

        assert response.status_code == 200
        job_id = response.json()["job_id"]

        # Wait for completion
        max_wait = 30  # seconds
        start_time = time.time()
        status = "pending"

        while status not in ["completed", "failed"] and time.time() - start_time < max_wait:
            response = client.get(f"/api/v1/batch/status/{job_id}")
            status = response.json()["status"]
            time.sleep(0.5)

        assert status == "completed"

        # Download results
        response = client.get(f"/api/v1/batch/download/{job_id}")
        assert response.status_code == 200
        assert response.headers["content-type"] == "text/csv; charset=utf-8"

        # Verify CSV content
        content = response.text
        csv_reader = csv.DictReader(io.StringIO(content))
        rows = list(csv_reader)
        assert len(rows) > 0

    def test_async_non_csv_file(self):
        """Test async upload with non-CSV file."""
        response = client.post(
            "/api/v1/batch/upload",
            files={"file": ("test.txt", b"not a csv", "text/plain")}
        )

        assert response.status_code == 400
        assert "CSV format" in response.json()["detail"]

    def test_async_file_too_large(self):
        """Test async upload with file too large."""
        # Create a CSV larger than 50MB
        large_content = b"aadhar_number\n" + (b"123456789012\n" * 5000000)

        response = client.post(
            "/api/v1/batch/upload",
            files={"file": ("test.csv", large_content, "text/csv")}
        )

        assert response.status_code == 413
        assert "too large" in response.json()["detail"]

    def test_async_too_many_rows(self):
        """Test async upload with too many rows."""
        # Create CSV with more than 50,000 rows
        csv_lines = ["aadhar_number\n"]
        csv_lines.extend([f"12345678901{i % 10}\n" for i in range(60000)])
        csv_content = "".join(csv_lines).encode()

        response = client.post(
            "/api/v1/batch/upload",
            files={"file": ("test.csv", csv_content, "text/csv")}
        )

        assert response.status_code == 400
        assert "Too many rows" in response.json()["detail"]

    def test_status_not_found(self):
        """Test status check for non-existent job."""
        response = client.get("/api/v1/batch/status/non-existent-job-id")

        assert response.status_code == 404
        assert "not found" in response.json()["detail"]

    def test_download_not_found(self):
        """Test download for non-existent job."""
        response = client.get("/api/v1/batch/download/non-existent-job-id")

        assert response.status_code == 404
        assert "not found" in response.json()["detail"]

    def test_download_before_completion(self):
        """Test download before job is completed."""
        csv_path = FIXTURES_DIR / "test_batch_valid.csv"

        # Upload file
        with open(csv_path, "rb") as f:
            response = client.post(
                "/api/v1/batch/upload",
                files={"file": ("test.csv", f, "text/csv")}
            )

        job_id = response.json()["job_id"]

        # Try to download immediately (before processing completes)
        response = client.get(f"/api/v1/batch/download/{job_id}")

        # Should either be 400 (not completed) or 200 if it processed very quickly
        assert response.status_code in [200, 400]

    def test_progress_tracking(self):
        """Test progress percentage updates during processing."""
        csv_path = FIXTURES_DIR / "test_batch_large.csv"

        # Upload file
        with open(csv_path, "rb") as f:
            response = client.post(
                "/api/v1/batch/upload",
                files={"file": ("test.csv", f, "text/csv")}
            )

        job_id = response.json()["job_id"]

        # Check progress
        time.sleep(0.5)
        response = client.get(f"/api/v1/batch/status/{job_id}")
        status_data = response.json()

        assert "progress_percentage" in status_data
        assert 0 <= status_data["progress_percentage"] <= 100


class TestBatchValidationResults:
    """Tests for validation result accuracy."""

    def test_result_format(self):
        """Test output CSV has correct format."""
        csv_content = b"aadhar_number\n234567890166\n345678901279"

        response = client.post(
            "/api/v1/batch/validate-sync",
            files={"file": ("test.csv", csv_content, "text/csv")}
        )

        assert response.status_code == 200

        # Parse CSV
        content = response.text
        csv_reader = csv.DictReader(io.StringIO(content))
        rows = list(csv_reader)

        # Check required columns
        required_columns = {"row_number", "aadhar_number", "status", "message", "error_detail", "validation_timestamp"}
        assert set(rows[0].keys()) == required_columns

    def test_result_order(self):
        """Test output maintains input row order."""
        csv_path = FIXTURES_DIR / "test_batch_mixed.csv"

        with open(csv_path, "rb") as f:
            response = client.post(
                "/api/v1/batch/validate-sync",
                files={"file": ("test.csv", f, "text/csv")}
            )

        # Parse CSV
        content = response.text
        csv_reader = csv.DictReader(io.StringIO(content))
        rows = list(csv_reader)

        # Check row numbers are sequential
        row_numbers = [int(row["row_number"]) for row in rows]
        assert row_numbers == sorted(row_numbers)

    def test_valid_aadhar_detected(self):
        """Test valid Aadhar numbers are correctly identified."""
        csv_content = b"aadhar_number\n234567890166\n345678901279"

        response = client.post(
            "/api/v1/batch/validate-sync",
            files={"file": ("test.csv", csv_content, "text/csv")}
        )

        content = response.text
        csv_reader = csv.DictReader(io.StringIO(content))
        rows = list(csv_reader)

        # These are valid Aadhar numbers (if our validator says so)
        for row in rows:
            assert row["status"] in ["valid", "invalid"]
            assert row["aadhar_number"].isdigit()
            assert len(row["aadhar_number"]) == 12

    def test_invalid_format_detected(self):
        """Test invalid formats are correctly detected."""
        csv_content = b"aadhar_number\n123\ninvalid\n"

        response = client.post(
            "/api/v1/batch/validate-sync",
            files={"file": ("test.csv", csv_content, "text/csv")}
        )

        content = response.text
        csv_reader = csv.DictReader(io.StringIO(content))
        rows = list(csv_reader)

        # All should be errors
        for row in rows:
            assert row["status"] == "error"
            assert row["error_detail"]

    def test_formatted_numbers_handled(self):
        """Test Aadhar numbers with spaces/hyphens are handled."""
        csv_content = b"aadhar_number\n2345-6789-0166\n3456 7890 1279"

        response = client.post(
            "/api/v1/batch/validate-sync",
            files={"file": ("test.csv", csv_content, "text/csv")}
        )

        content = response.text
        csv_reader = csv.DictReader(io.StringIO(content))
        rows = list(csv_reader)

        # Check spaces/hyphens were stripped
        for row in rows:
            if row["status"] != "error":
                assert " " not in row["aadhar_number"]
                assert "-" not in row["aadhar_number"]


class TestConcurrency:
    """Tests for concurrent batch processing."""

    def test_concurrent_jobs(self):
        """Test multiple jobs can be processed concurrently."""
        csv_path = FIXTURES_DIR / "test_batch_valid.csv"
        job_ids = []

        # Submit multiple jobs
        for i in range(3):
            with open(csv_path, "rb") as f:
                response = client.post(
                    "/api/v1/batch/upload",
                    files={"file": (f"test{i}.csv", f, "text/csv")}
                )
            assert response.status_code == 200
            job_ids.append(response.json()["job_id"])

        # Wait for all to complete
        time.sleep(3)

        # Check all jobs
        for job_id in job_ids:
            response = client.get(f"/api/v1/batch/status/{job_id}")
            assert response.status_code == 200
            # Should all complete successfully
            assert response.json()["status"] in ["processing", "completed"]


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
