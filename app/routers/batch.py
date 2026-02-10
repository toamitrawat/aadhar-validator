"""
Batch validation endpoints for CSV file processing.
"""

import asyncio
import csv
import io
import logging
import os
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import FileResponse, StreamingResponse
from opentelemetry import trace

from app.config import settings
from app.models import BatchStatusResponse, BatchUploadResponse
from app.services.batch_processor import BatchProcessor, JobInfo
from app.services.verhoeff import VerhoeffValidator

logger = logging.getLogger(__name__)
tracer = trace.get_tracer(__name__)

router = APIRouter(prefix="/api/v1/batch", tags=["batch"])

# Global batch processor instance
batch_processor = BatchProcessor()


@router.post("/validate-sync")
async def validate_batch_sync(
    file: UploadFile = File(...)
) -> StreamingResponse:
    """
    Synchronously validate CSV file and return results immediately.

    For small files (≤500 rows). Processes and returns output CSV in single request.
    For larger files, use /upload endpoint for async processing.

    CSV Format:
    - Must have header row
    - Required column: 'aadhar_number'
    - Max 500 rows for sync processing
    """
    # Validate file type
    if not file.filename.endswith('.csv'):
        raise HTTPException(
            status_code=400,
            detail="File must be CSV format (.csv extension)"
        )

    # Read file content
    content = await file.read()

    # Validate file size
    file_size_mb = len(content) / (1024 * 1024)
    if file_size_mb > settings.batch_sync_max_file_size_mb:
        raise HTTPException(
            status_code=413,
            detail=f"File too large for sync processing. Max {settings.batch_sync_max_file_size_mb}MB. Use /upload endpoint for larger files."
        )

    # Count rows
    try:
        decoded_content = content.decode('utf-8')
        row_count = decoded_content.count('\n')
        if row_count > settings.batch_sync_max_rows:
            raise HTTPException(
                status_code=400,
                detail=f"Too many rows for sync processing ({row_count}). Max {settings.batch_sync_max_rows} rows. Use /upload endpoint for larger files."
            )
    except UnicodeDecodeError:
        raise HTTPException(
            status_code=400,
            detail="Invalid CSV file format - file must be UTF-8 encoded"
        )
    except HTTPException:
        raise

    start_time = time.time()

    with tracer.start_as_current_span("batch_validate_sync") as span:
        try:
            span.set_attribute("filename", file.filename)
            span.set_attribute("row_count", row_count)

            # Parse CSV
            csv_reader = csv.DictReader(io.StringIO(content.decode('utf-8')))

            # Validate header
            if 'aadhar_number' not in csv_reader.fieldnames:
                raise HTTPException(
                    status_code=400,
                    detail="CSV must have 'aadhar_number' column"
                )

            # Read all rows for parallel processing
            rows_data = []
            for idx, row in enumerate(csv_reader, start=2):
                rows_data.append((idx, row.get('aadhar_number', '').strip()))

            # Process rows in parallel
            def validate_single_row(row_data):
                """Validate a single row."""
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
                            'validation_timestamp': datetime.now(timezone.utc).isoformat(),
                            'result_type': 'error'
                        }

                    # Validate using Verhoeff
                    is_valid = VerhoeffValidator.validate(cleaned)

                    return {
                        'row_number': row_number,
                        'aadhar_number': cleaned,
                        'status': 'valid' if is_valid else 'invalid',
                        'message': 'Valid Aadhar' if is_valid else 'Invalid checksum',
                        'error_detail': '',
                        'validation_timestamp': datetime.now(timezone.utc).isoformat(),
                        'result_type': 'valid' if is_valid else 'invalid'
                    }

                except Exception as e:
                    return {
                        'row_number': row_number,
                        'aadhar_number': aadhar[:12] if len(aadhar) >= 12 else aadhar,
                        'status': 'error',
                        'message': 'Processing error',
                        'error_detail': str(e),
                        'validation_timestamp': datetime.now(timezone.utc).isoformat(),
                        'result_type': 'error'
                    }

            # Use ThreadPoolExecutor for parallel validation
            results = []
            valid_count = 0
            invalid_count = 0
            error_count = 0

            with ThreadPoolExecutor(max_workers=settings.batch_parallel_workers) as executor:
                # Process all rows in parallel
                for result in executor.map(validate_single_row, rows_data):
                    results.append(result)

                    # Count results
                    if result['result_type'] == 'valid':
                        valid_count += 1
                    elif result['result_type'] == 'invalid':
                        invalid_count += 1
                    else:
                        error_count += 1

            # Sort results by row_number to maintain CSV order
            results.sort(key=lambda x: x['row_number'])

            # Generate output CSV in memory
            output = io.StringIO()
            fieldnames = ['row_number', 'aadhar_number', 'status', 'message', 'error_detail', 'validation_timestamp']
            writer = csv.DictWriter(output, fieldnames=fieldnames, extrasaction='ignore')
            writer.writeheader()
            writer.writerows(results)

            # Calculate duration
            duration_ms = (time.time() - start_time) * 1000

            # Record metrics
            batch_processor.batch_counter.add(1, {"status": "completed", "mode": "sync"})
            batch_processor.batch_rows_counter.add(
                len(rows_data),
                {"environment": settings.app_environment, "mode": "sync"}
            )
            batch_processor.batch_duration_histogram.record(
                duration_ms,
                {"environment": settings.app_environment, "mode": "sync"}
            )

            span.set_attribute("batch.rows_processed", len(rows_data))
            span.set_attribute("batch.valid_count", valid_count)
            span.set_attribute("batch.invalid_count", invalid_count)
            span.set_attribute("batch.error_count", error_count)
            span.set_attribute("batch.duration_ms", duration_ms)

            logger.info(
                "Sync batch processing completed",
                extra={
                    "csv_filename": file.filename,
                    "rows_processed": len(rows_data),
                    "valid": valid_count,
                    "invalid": invalid_count,
                    "errors": error_count,
                    "duration_ms": duration_ms
                }
            )

            # Return CSV as streaming response
            output.seek(0)
            return StreamingResponse(
                iter([output.getvalue()]),
                media_type="text/csv",
                headers={
                    "Content-Disposition": f"attachment; filename=validation_results_{file.filename}"
                }
            )

        except HTTPException:
            raise
        except Exception as e:
            span.set_attribute("error", True)
            span.set_attribute("error.message", str(e))

            logger.error(
                f"Sync batch processing failed: {e}",
                exc_info=True,
                extra={"csv_filename": file.filename}
            )

            batch_processor.batch_counter.add(1, {"status": "failed", "mode": "sync"})

            raise HTTPException(
                status_code=500,
                detail=f"Processing error: {str(e)}"
            )


@router.post("/upload", response_model=BatchUploadResponse)
async def upload_batch_file(
    file: UploadFile = File(...)
) -> BatchUploadResponse:
    """
    Upload CSV file for batch Aadhar validation.

    CSV Format:
    - Must have header row
    - Required column: 'aadhar_number'
    - One Aadhar number per row
    - Max 50,000 rows
    """
    # Validate file type
    if not file.filename.endswith('.csv'):
        raise HTTPException(
            status_code=400,
            detail="File must be CSV format (.csv extension)"
        )

    # Read file content
    content = await file.read()

    # Validate file size
    file_size_mb = len(content) / (1024 * 1024)
    if file_size_mb > settings.batch_max_file_size_mb:
        raise HTTPException(
            status_code=413,
            detail=f"File too large. Max size: {settings.batch_max_file_size_mb}MB"
        )

    # Count rows (quick validation)
    try:
        decoded_content = content.decode('utf-8')
        row_count = decoded_content.count('\n')
        if row_count > settings.batch_max_rows:
            raise HTTPException(
                status_code=400,
                detail=f"Too many rows. Max: {settings.batch_max_rows}"
            )
    except UnicodeDecodeError:
        raise HTTPException(
            status_code=400,
            detail="Invalid CSV file format - file must be UTF-8 encoded"
        )
    except HTTPException:
        raise

    # Generate job ID
    job_id = str(uuid.uuid4())

    # Initialize job info
    job_info = JobInfo(
        job_id=job_id,
        filename=file.filename,
        status="pending",
        total_rows=0,
        processed_rows=0,
        valid_count=0,
        invalid_count=0,
        error_count=0,
        created_at=datetime.now(timezone.utc)
    )
    batch_processor.jobs[job_id] = job_info

    # Start background processing
    asyncio.create_task(
        batch_processor.process_csv_file(job_id, content, file.filename)
    )

    logger.info(
        "Batch job created",
        extra={
            "job_id": job_id,
            "csv_filename": file.filename,
            "file_size_mb": file_size_mb,
            "estimated_rows": row_count
        }
    )

    # Estimate processing time (rough: 0.1ms per row with parallel processing)
    estimated_time = max(int((row_count * 0.1) / 1000), 1)

    return BatchUploadResponse(
        job_id=job_id,
        status="pending",
        message="Batch validation job started",
        estimated_time_seconds=estimated_time,
        created_at=job_info.created_at
    )


@router.get("/status/{job_id}", response_model=BatchStatusResponse)
async def get_batch_status(job_id: str) -> BatchStatusResponse:
    """Get status of a batch validation job."""

    job = batch_processor.get_job_status(job_id)

    if not job:
        raise HTTPException(
            status_code=404,
            detail=f"Job {job_id} not found"
        )

    progress = 0.0
    if job.total_rows > 0:
        progress = (job.processed_rows / job.total_rows) * 100
    elif job.status == "processing" and job.processed_rows > 0:
        progress = 50.0  # Rough estimate while processing

    return BatchStatusResponse(
        job_id=job.job_id,
        status=job.status,
        total_rows=job.total_rows,
        processed_rows=job.processed_rows,
        valid_count=job.valid_count,
        invalid_count=job.invalid_count,
        error_count=job.error_count,
        progress_percentage=progress,
        created_at=job.created_at,
        started_at=job.started_at,
        completed_at=job.completed_at,
        error_message=job.error_message,
        output_filename=job.output_filename
    )


@router.get("/download/{job_id}")
async def download_batch_result(job_id: str) -> FileResponse:
    """Download validation results CSV file."""

    job = batch_processor.get_job_status(job_id)

    if not job:
        raise HTTPException(
            status_code=404,
            detail=f"Job {job_id} not found"
        )

    if job.status != "completed":
        raise HTTPException(
            status_code=400,
            detail=f"Job not completed. Current status: {job.status}"
        )

    if not job.output_filename:
        raise HTTPException(
            status_code=404,
            detail="Output file not found"
        )

    output_path = os.path.join(
        settings.batch_output_directory,
        job.output_filename
    )

    if not os.path.exists(output_path):
        raise HTTPException(
            status_code=404,
            detail="Output file not found on disk"
        )

    logger.info(
        "Batch result downloaded",
        extra={"job_id": job_id, "csv_filename": job.output_filename}
    )

    return FileResponse(
        path=output_path,
        media_type="text/csv",
        filename=f"aadhar_validation_results_{job_id}.csv",
        headers={
            "Content-Disposition": f"attachment; filename=aadhar_validation_results_{job_id}.csv"
        }
    )
