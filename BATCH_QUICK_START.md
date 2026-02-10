# Batch Processing Quick Start Guide

## Installation

```bash
# Install dependencies
pip install python-multipart

# Or from requirements.txt
pip install -r requirements.txt
```

## Start the Server

```bash
python run.py
```

Server starts at: http://localhost:8000

## API Documentation

Interactive API docs: http://localhost:8000/docs

## Quick Examples

### 1. Sync Processing (Small Files ≤500 rows)

**Create test CSV:**
```bash
cat > test_input.csv <<EOF
aadhar_number
234567890166
345678901279
456789012382
invalid_number
123
EOF
```

**Validate and get results immediately:**
```bash
curl -X POST http://localhost:8000/api/v1/batch/validate-sync \
  -F "file=@test_input.csv" \
  -o results.csv

# View results
cat results.csv
```

**Output:**
```csv
row_number,aadhar_number,status,message,error_detail,validation_timestamp
2,234567890166,valid,Valid Aadhar,,2026-02-10T12:34:56Z
3,345678901279,valid,Valid Aadhar,,2026-02-10T12:34:56Z
4,456789012382,valid,Valid Aadhar,,2026-02-10T12:34:56Z
5,invalid_number,error,Invalid format,Must be 12 digits got 0,2026-02-10T12:34:56Z
6,123,error,Invalid format,Must be 12 digits got 3,2026-02-10T12:34:56Z
```

### 2. Async Processing (Large Files up to 50,000 rows)

**Upload file:**
```bash
JOB_ID=$(curl -X POST http://localhost:8000/api/v1/batch/upload \
  -F "file=@large_file.csv" | jq -r '.job_id')

echo "Job ID: $JOB_ID"
```

**Check status:**
```bash
curl http://localhost:8000/api/v1/batch/status/$JOB_ID | jq
```

**Response:**
```json
{
  "job_id": "abc123...",
  "status": "processing",
  "total_rows": 20000,
  "processed_rows": 15000,
  "valid_count": 12000,
  "invalid_count": 2500,
  "error_count": 500,
  "progress_percentage": 75.0
}
```

**Download results (when completed):**
```bash
curl -O http://localhost:8000/api/v1/batch/download/$JOB_ID
```

### 3. Using Python

**Sync validation:**
```python
import requests

with open('test.csv', 'rb') as f:
    response = requests.post(
        'http://localhost:8000/api/v1/batch/validate-sync',
        files={'file': f}
    )

with open('results.csv', 'wb') as out:
    out.write(response.content)

print("Results saved to results.csv")
```

**Async validation:**
```python
import requests
import time

# Upload
with open('large.csv', 'rb') as f:
    resp = requests.post(
        'http://localhost:8000/api/v1/batch/upload',
        files={'file': f}
    )
    job_id = resp.json()['job_id']
    print(f"Job ID: {job_id}")

# Poll status
while True:
    status = requests.get(
        f'http://localhost:8000/api/v1/batch/status/{job_id}'
    ).json()

    progress = status['progress_percentage']
    print(f"Progress: {progress:.1f}% - {status['status']}")

    if status['status'] == 'completed':
        break
    elif status['status'] == 'failed':
        print(f"Error: {status['error_message']}")
        exit(1)

    time.sleep(1)

# Download
result = requests.get(
    f'http://localhost:8000/api/v1/batch/download/{job_id}'
)
with open(f'results_{job_id}.csv', 'wb') as out:
    out.write(result.content)

print(f"Results saved to results_{job_id}.csv")
```

## Input Format

**Required:**
- CSV file with UTF-8 encoding
- Header row with `aadhar_number` column
- One Aadhar number per row

**Accepted formats:**
- Plain: `234567890166`
- With spaces: `2345 6789 0166`
- With hyphens: `2345-6789-0166`

**Example:**
```csv
aadhar_number
234567890166
2345 6789 0166
2345-6789-0166
```

## Limits

### Sync Endpoint
- Max 500 rows
- Max 10 MB file size
- Returns results immediately

### Async Endpoint
- Max 50,000 rows
- Max 50 MB file size
- Background processing

## Configuration

Set via environment variables or `.env` file:

```bash
# Batch processing settings
BATCH_OUTPUT_DIR=./data/output
BATCH_MAX_FILE_SIZE_MB=50
BATCH_MAX_ROWS=50000
BATCH_SYNC_MAX_ROWS=500
BATCH_SYNC_MAX_FILE_SIZE_MB=10
BATCH_JOB_RETENTION_HOURS=24
BATCH_PARALLEL_WORKERS=8
```

## Testing

**Run tests:**
```bash
# All batch tests
pytest tests/test_batch.py -v

# Specific test
pytest tests/test_batch.py::TestSyncBatchValidation::test_sync_valid_csv -v

# With coverage
pytest tests/test_batch.py --cov=app.routers.batch --cov=app.services.batch_processor
```

**Manual test files:**
- `tests/fixtures/test_batch_valid.csv` - Valid Aadhar numbers
- `tests/fixtures/test_batch_mixed.csv` - Mixed valid/invalid/errors
- `test_batch_manual.csv` - Quick manual testing

## Troubleshooting

### Error: "python-multipart" not installed
```bash
pip install python-multipart
```

### Error: File too large
- Use async endpoint for files >10MB
- Or split into smaller files for sync endpoint

### Error: Too many rows
- Sync: Max 500 rows → use async endpoint
- Async: Max 50,000 rows → split file or adjust `BATCH_MAX_ROWS`

### Slow processing
- Increase parallel workers: `BATCH_PARALLEL_WORKERS=16`
- Check CPU utilization
- Consider smaller batches

### Job not found
- Jobs are auto-deleted after 24 hours (default)
- Adjust `BATCH_JOB_RETENTION_HOURS` if needed

## Performance Tips

1. **Use sync endpoint for <500 rows** (faster, simpler)
2. **Parallel workers**: Default 8, adjust based on CPU cores
3. **File format**: Plain numbers process slightly faster than formatted
4. **Batch size**: 10,000-20,000 rows is optimal sweet spot

## Output Directory

Results stored in: `./data/output/`

**Structure:**
```
data/
└── output/
    ├── validation_results_job-id-1.csv
    ├── validation_results_job-id-2.csv
    └── ...
```

Auto-created if not present. Jobs auto-cleaned after retention period.

## Support

- API Docs: http://localhost:8000/docs
- Implementation Details: See `BATCH_PROCESSING_IMPLEMENTATION.md`
- Tests: `tests/test_batch.py`
