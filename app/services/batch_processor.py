"""
Batch CSV processing service for Aadhar validation.
"""

import asyncio
import csv
import io
import logging
import os
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Dict, Optional

from opentelemetry import metrics, trace

from app.config import settings
from app.services.verhoeff import VerhoeffValidator


@dataclass
class JobInfo:
    """Tracks batch job information."""
    job_id: str
    filename: str
    status: str  # pending, processing, completed, failed
    total_rows: int = 0
    processed_rows: int = 0
    valid_count: int = 0
    invalid_count: int = 0
    error_count: int = 0
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    error_message: Optional[str] = None
    output_filename: Optional[str] = None


class BatchProcessor:
    """Handles CSV batch processing for Aadhar validation."""

    def __init__(self):
        self.jobs: Dict[str, JobInfo] = {}  # In-memory job tracking
        self.logger = logging.getLogger(__name__)
        self.tracer = trace.get_tracer(__name__)
        self.meter = metrics.get_meter(__name__)
        self._setup_metrics()

    def _setup_metrics(self):
        """Setup OTEL metrics for batch processing."""
        self.batch_counter = self.meter.create_counter(
            name="aadhar.batch.jobs.total",
            description="Total batch validation jobs"
        )
        self.batch_rows_counter = self.meter.create_counter(
            name="aadhar.batch.rows.processed",
            description="Total rows processed in batch jobs"
        )
        self.batch_duration_histogram = self.meter.create_histogram(
            name="aadhar.batch.duration",
            description="Batch job processing duration",
            unit="ms"
        )

    async def process_csv_file(
        self,
        job_id: str,
        file_content: bytes,
        filename: str
    ) -> None:
        """Process CSV file in background."""

        start_time = time.time()

        with self.tracer.start_as_current_span(f"batch_process_{job_id}") as span:
            try:
                # Update status to processing
                self.jobs[job_id].status = "processing"
                self.jobs[job_id].started_at = datetime.now(timezone.utc)

                span.set_attribute("job_id", job_id)
                span.set_attribute("csv_filename", filename)

                # Parse CSV
                csv_reader = csv.DictReader(io.StringIO(file_content.decode('utf-8')))

                # Validate header
                if 'aadhar_number' not in csv_reader.fieldnames:
                    raise ValueError("CSV must have 'aadhar_number' column")

                # Read all rows into list for parallel processing
                rows_data = []
                for idx, row in enumerate(csv_reader, start=2):  # Start from 2 (header is 1)
                    rows_data.append((idx, row.get('aadhar_number', '').strip()))

                total_rows = len(rows_data)
                self.jobs[job_id].total_rows = total_rows

                # Process rows in parallel using ThreadPoolExecutor
                def validate_single_row(row_data):
                    """Validate a single row. Returns BatchValidationResult dict."""
                    row_number, aadhar = row_data

                    try:
                        cleaned = aadhar.replace(" ", "").replace("-", "")
                        if not cleaned.isdigit() or len(cleaned) != 12:
                            return {
                                'row_number': row_number,
                                'aadhar_number': cleaned or aadhar,
                                'status': 'error',
                                'message': 'Invalid format',
                                'error_detail': f'Must be 12 digits, got {len(cleaned)}',
                                'validation_timestamp': datetime.now(timezone.utc),
                                'result_type': 'error'
                            }

                        # Validate using Verhoeff
                        is_valid = VerhoeffValidator.validate(cleaned)

                        return {
                            'row_number': row_number,
                            'aadhar_number': cleaned,
                            'status': 'valid' if is_valid else 'invalid',
                            'message': 'Valid Aadhar' if is_valid else 'Invalid checksum',
                            'error_detail': None,
                            'validation_timestamp': datetime.now(timezone.utc),
                            'result_type': 'valid' if is_valid else 'invalid'
                        }

                    except Exception as e:
                        self.logger.error(f"Error processing row {row_number}: {e}")
                        return {
                            'row_number': row_number,
                            'aadhar_number': aadhar[:12] if len(aadhar) >= 12 else aadhar,
                            'status': 'error',
                            'message': 'Processing error',
                            'error_detail': str(e),
                            'validation_timestamp': datetime.now(timezone.utc),
                            'result_type': 'error'
                        }

                # Run validation in parallel
                results = []
                with ThreadPoolExecutor(max_workers=settings.batch_parallel_workers) as executor:
                    # Submit all tasks
                    future_to_row = {
                        executor.submit(validate_single_row, row_data): row_data[0]
                        for row_data in rows_data
                    }

                    # Process results as they complete
                    for future in as_completed(future_to_row):
                        result = future.result()
                        results.append(result)

                        # Update counters
                        if result['result_type'] == 'valid':
                            self.jobs[job_id].valid_count += 1
                        elif result['result_type'] == 'invalid':
                            self.jobs[job_id].invalid_count += 1
                        else:  # error
                            self.jobs[job_id].error_count += 1

                        # Update progress
                        self.jobs[job_id].processed_rows = len(results)

                        # Yield control periodically
                        if len(results) % 100 == 0:
                            await asyncio.sleep(0)

                # Sort results by row_number to maintain CSV order
                results.sort(key=lambda x: x['row_number'])

                # Generate output CSV
                output_filename = f"validation_results_{job_id}.csv"
                output_path = os.path.join(settings.batch_output_directory, output_filename)

                os.makedirs(settings.batch_output_directory, exist_ok=True)

                with open(output_path, 'w', newline='', encoding='utf-8') as f:
                    writer = csv.DictWriter(f, fieldnames=[
                        'row_number', 'aadhar_number', 'status',
                        'message', 'error_detail', 'validation_timestamp'
                    ])
                    writer.writeheader()
                    for result in results:
                        # Convert datetime to ISO string for CSV
                        row_data = {
                            'row_number': result['row_number'],
                            'aadhar_number': result['aadhar_number'],
                            'status': result['status'],
                            'message': result['message'],
                            'error_detail': result['error_detail'] or '',
                            'validation_timestamp': result['validation_timestamp'].isoformat()
                        }
                        writer.writerow(row_data)

                # Update job status
                self.jobs[job_id].status = "completed"
                self.jobs[job_id].completed_at = datetime.now(timezone.utc)
                self.jobs[job_id].output_filename = output_filename

                # Record metrics
                duration_ms = (time.time() - start_time) * 1000
                self.batch_duration_histogram.record(
                    duration_ms,
                    {"environment": settings.app_environment}
                )
                self.batch_counter.add(1, {"status": "completed"})
                self.batch_rows_counter.add(
                    total_rows,
                    {"environment": settings.app_environment}
                )

                span.set_attribute("batch.rows_processed", total_rows)
                span.set_attribute("batch.valid_count", self.jobs[job_id].valid_count)
                span.set_attribute("batch.invalid_count", self.jobs[job_id].invalid_count)
                span.set_attribute("batch.duration_ms", duration_ms)

                self.logger.info(
                    "Batch processing completed",
                    extra={
                        "job_id": job_id,
                        "rows_processed": total_rows,
                        "valid": self.jobs[job_id].valid_count,
                        "invalid": self.jobs[job_id].invalid_count,
                        "errors": self.jobs[job_id].error_count,
                        "duration_ms": duration_ms
                    }
                )

            except Exception as e:
                self.jobs[job_id].status = "failed"
                self.jobs[job_id].error_message = str(e)
                self.jobs[job_id].completed_at = datetime.now(timezone.utc)

                span.set_attribute("error", True)
                span.set_attribute("error.message", str(e))

                self.logger.error(
                    f"Batch processing failed: {e}",
                    exc_info=True,
                    extra={"job_id": job_id}
                )

                self.batch_counter.add(1, {"status": "failed"})

    def get_job_status(self, job_id: str) -> Optional[JobInfo]:
        """Get current job status."""
        return self.jobs.get(job_id)

    def cleanup_old_jobs(self):
        """Remove jobs older than retention period."""
        retention_hours = settings.batch_job_retention_hours
        cutoff_time = datetime.now(timezone.utc)

        jobs_to_remove = []
        for job_id, job_info in self.jobs.items():
            if job_info.completed_at:
                age_hours = (cutoff_time - job_info.completed_at).total_seconds() / 3600
                if age_hours > retention_hours:
                    jobs_to_remove.append(job_id)

        for job_id in jobs_to_remove:
            # Remove output file if exists
            if self.jobs[job_id].output_filename:
                output_path = os.path.join(
                    settings.batch_output_directory,
                    self.jobs[job_id].output_filename
                )
                try:
                    if os.path.exists(output_path):
                        os.remove(output_path)
                except Exception as e:
                    self.logger.error(f"Failed to remove output file: {e}")

            # Remove job from tracking
            del self.jobs[job_id]

        if jobs_to_remove:
            self.logger.info(f"Cleaned up {len(jobs_to_remove)} old jobs")
