# Aadhar Validation API

A production-ready REST API for validating 12-digit Indian Aadhar numbers using the Verhoeff algorithm, with comprehensive OpenTelemetry instrumentation for observability.

## Features

- **Verhoeff Algorithm Validation**: Accurate validation using the Verhoeff checksum algorithm
- **Batch CSV Processing**: Process thousands of Aadhar numbers with sync/async modes
- **Parallel Processing**: 4-8x faster processing using multi-threading (8 workers)
- **FastAPI Framework**: Modern, fast, async API with automatic OpenAPI documentation
- **OpenTelemetry Integration**: Full observability with distributed tracing and metrics
- **Structured Logging**: JSON-formatted logs with trace correlation
- **Comprehensive Testing**: 75%+ test coverage with unit and integration tests
- **Security**: Aadhar number masking in single validation (configurable for batch)
- **Production Ready**: Error handling, CORS, health checks, and monitoring

## Table of Contents

- [Installation](#installation)
- [Configuration](#configuration)
- [Running the API](#running-the-api)
- [API Documentation](#api-documentation)
- [Testing](#testing)
- [OpenTelemetry Setup](#opentelemetry-setup)
- [Project Structure](#project-structure)
- [Development](#development)
- [Security Considerations](#security-considerations)

## Installation

### Prerequisites

- Python 3.9 or higher
- pip (Python package manager)
- An OpenTelemetry Collector (optional, for full observability)

### Setup

1. Clone the repository:
```bash
git clone <repository-url>
cd aadhar-validator
```

2. Create and activate a virtual environment:

**Windows:**
```bash
python -m venv venv
venv\Scripts\activate
```

**macOS/Linux:**
```bash
python -m venv venv
source venv/bin/activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Configure environment variables:
```bash
cp .env.example .env
# Edit .env with your configuration
```

## Configuration

The application uses environment variables for configuration. Copy `.env.example` to `.env` and modify as needed:

```env
# Application Settings
APP_NAME=Aadhar Validation API
APP_VERSION=1.0.0
APP_ENVIRONMENT=development

# Server Settings
HOST=0.0.0.0
PORT=8000
WORKERS=4

# OpenTelemetry Settings
OTEL_COLLECTOR_ENDPOINT=http://localhost:4317
OTEL_SERVICE_NAME=aadhar-validator
OTEL_INSECURE=true

# Logging Settings
LOG_LEVEL=INFO
LOG_FORMAT=json

# CORS Settings
CORS_ORIGINS=["http://localhost:3000","http://localhost:8000"]

# Batch Processing Settings
BATCH_OUTPUT_DIR=./data/output
BATCH_MAX_FILE_SIZE_MB=50
BATCH_MAX_ROWS=50000
BATCH_SYNC_MAX_ROWS=500
BATCH_PARALLEL_WORKERS=8
```

## Running the API

### Development Mode

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Or using Python directly:

```bash
python -m app.main
```

### Production Mode

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4
```

The API will be available at `http://localhost:8000`

## API Documentation

### Interactive Documentation

Once the API is running, access the interactive documentation:

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
- **OpenAPI JSON**: http://localhost:8000/openapi.json

### Endpoints

#### POST /api/v1/validate

Validate an Aadhar number using the Verhoeff algorithm.

**Request:**
```json
{
  "aadhar_number": "123456789012"
}
```

The Aadhar number can be formatted with spaces or hyphens:
- `123456789012`
- `1234-5678-9012`
- `1234 5678 9012`

**Response (200 OK):**
```json
{
  "aadhar_number": "XXXXXXXX9012",
  "is_valid": true,
  "message": "Aadhar number is valid",
  "validation_timestamp": "2024-01-15T10:30:00.000Z"
}
```

**Error Response (422 Unprocessable Entity):**
```json
{
  "error": "ValidationError",
  "message": "Invalid request data",
  "detail": "aadhar_number: Aadhar number must be exactly 12 digits, got 5",
  "timestamp": "2024-01-15T10:30:00.000Z"
}
```

#### GET /api/v1/health

Health check endpoint for monitoring.

**Response (200 OK):**
```json
{
  "status": "healthy",
  "service": "Aadhar Validation API",
  "version": "1.0.0",
  "timestamp": "2024-01-15T10:30:00.000Z"
}
```

### Batch Processing Endpoints

Process CSV files containing multiple Aadhar numbers.

#### POST /api/v1/batch/validate-sync

Synchronous batch validation for small files (≤500 rows, ≤10MB). Returns CSV results immediately.

**Request:**
```bash
curl -X POST http://localhost:8000/api/v1/batch/validate-sync \
  -F "file=@input.csv" \
  -o results.csv
```

**Input CSV Format:**
```csv
aadhar_number
234567890166
345678901279
456789012382
```

**Output CSV:**
```csv
row_number,aadhar_number,status,message,error_detail,validation_timestamp
2,234567890166,valid,Valid Aadhar,,2026-02-10T12:34:56Z
3,345678901279,valid,Valid Aadhar,,2026-02-10T12:34:56Z
4,456789012382,valid,Valid Aadhar,,2026-02-10T12:34:56Z
```

**Performance:** ~3-5 seconds for 500 rows

#### POST /api/v1/batch/upload

Upload CSV for asynchronous batch processing (up to 50,000 rows, ≤50MB).

**Request:**
```bash
curl -X POST http://localhost:8000/api/v1/batch/upload \
  -F "file=@large_file.csv"
```

**Response (200 OK):**
```json
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "pending",
  "message": "Batch validation job started",
  "estimated_time_seconds": 30,
  "created_at": "2026-02-10T12:34:56Z"
}
```

**Performance:** ~15-30 seconds for 20,000 rows

#### GET /api/v1/batch/status/{job_id}

Check the status of an async batch job.

**Response (200 OK):**
```json
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "processing",
  "total_rows": 20000,
  "processed_rows": 15000,
  "valid_count": 12000,
  "invalid_count": 2500,
  "error_count": 500,
  "progress_percentage": 75.0,
  "created_at": "2026-02-10T12:34:56Z",
  "started_at": "2026-02-10T12:34:58Z",
  "completed_at": null
}
```

**Status values:** `pending`, `processing`, `completed`, `failed`

#### GET /api/v1/batch/download/{job_id}

Download the validation results CSV file.

**Request:**
```bash
curl -O http://localhost:8000/api/v1/batch/download/{job_id}
```

**Response:** CSV file with validation results

**Complete Async Workflow Example:**
```bash
# 1. Upload file
JOB_ID=$(curl -X POST http://localhost:8000/api/v1/batch/upload \
  -F "file=@large_file.csv" | jq -r '.job_id')

# 2. Check status (repeat until completed)
curl http://localhost:8000/api/v1/batch/status/$JOB_ID | jq

# 3. Download results
curl -O http://localhost:8000/api/v1/batch/download/$JOB_ID
```

For detailed batch processing documentation, see:
- **Implementation Details**: [BATCH_PROCESSING_IMPLEMENTATION.md](BATCH_PROCESSING_IMPLEMENTATION.md)
- **Quick Start Guide**: [BATCH_QUICK_START.md](BATCH_QUICK_START.md)

### Example Usage

Using `curl`:

```bash
# Validate a valid Aadhar number
curl -X POST http://localhost:8000/api/v1/validate \
  -H "Content-Type: application/json" \
  -d '{"aadhar_number": "123456789012"}'

# Validate with formatted number
curl -X POST http://localhost:8000/api/v1/validate \
  -H "Content-Type: application/json" \
  -d '{"aadhar_number": "1234-5678-9012"}'

# Health check
curl http://localhost:8000/api/v1/health
```

Using Python `requests`:

```python
import requests

# Validate Aadhar
response = requests.post(
    "http://localhost:8000/api/v1/validate",
    json={"aadhar_number": "123456789012"}
)
print(response.json())
```

## Testing

The project includes comprehensive unit and integration tests.

### Run All Tests

```bash
pytest
```

### Run with Coverage Report

```bash
pytest --cov=app --cov-report=html --cov-report=term-missing
```

View the HTML coverage report:
```bash
open htmlcov/index.html  # On macOS
start htmlcov/index.html  # On Windows
```

### Run Specific Tests

```bash
# Run only Verhoeff algorithm tests
pytest tests/test_verhoeff.py

# Run only API tests
pytest tests/test_api.py

# Run only batch processing tests
pytest tests/test_batch.py

# Run a specific test
pytest tests/test_api.py::TestValidationEndpoint::test_validate_with_valid_aadhar
```

### Test Coverage

- Overall coverage: 75%+
- Batch processing: 22 comprehensive tests
- Single validation: High coverage on critical paths

## OpenTelemetry Setup

The API includes comprehensive OpenTelemetry instrumentation for observability.

### Metrics

The following custom metrics are exported:

**Single Validation:**
- `aadhar.validations.total`: Total number of validation requests
- `aadhar.validations.by_result`: Validation requests by result (valid/invalid)
- `aadhar.validation.duration`: Duration of validation operations (histogram)

**Batch Processing:**
- `aadhar.batch.jobs.total`: Total batch validation jobs
- `aadhar.batch.rows.processed`: Total rows processed in batch jobs
- `aadhar.batch.duration`: Batch job processing duration (histogram)

### Traces

Automatic tracing is enabled for:
- All HTTP requests (via FastAPI instrumentation)
- Custom spans for validation operations
- Trace correlation with logs

### Setting up OTEL Collector

1. Download and install the [OpenTelemetry Collector](https://opentelemetry.io/docs/collector/getting-started/)

2. Create a `otel-collector-config.yaml`:

```yaml
receivers:
  otlp:
    protocols:
      grpc:
        endpoint: 0.0.0.0:4317
      http:
        endpoint: 0.0.0.0:4318

processors:
  batch:

exporters:
  logging:
    loglevel: debug
  # Add your backend exporters here (Jaeger, Prometheus, etc.)

service:
  pipelines:
    traces:
      receivers: [otlp]
      processors: [batch]
      exporters: [logging]
    metrics:
      receivers: [otlp]
      processors: [batch]
      exporters: [logging]
```

3. Run the collector:
```bash
otelcol --config otel-collector-config.yaml
```

4. Update `.env` with collector endpoint:
```env
OTEL_COLLECTOR_ENDPOINT=http://localhost:4317
```

## Project Structure

```
aadhar-validator/
├── app/
│   ├── __init__.py
│   ├── main.py              # FastAPI app + OTEL setup
│   ├── config.py            # Settings management
│   ├── models.py            # Pydantic models
│   ├── routers/
│   │   ├── __init__.py
│   │   ├── validation.py    # Single validation endpoints
│   │   └── batch.py         # Batch processing endpoints
│   └── services/
│       ├── __init__.py
│       ├── verhoeff.py      # Verhoeff algorithm
│       └── batch_processor.py  # Batch CSV processing
├── tests/
│   ├── __init__.py
│   ├── conftest.py          # Pytest fixtures
│   ├── test_verhoeff.py     # Algorithm tests
│   ├── test_api.py          # API integration tests
│   ├── test_batch.py        # Batch processing tests
│   └── fixtures/
│       └── test_batch_*.csv # Test CSV files
├── data/
│   └── output/              # Batch processing results
├── .env.example             # Environment template
├── .gitignore
├── pytest.ini               # Pytest configuration
├── requirements.txt         # Dependencies
├── README.md                # Main documentation
├── BATCH_PROCESSING_IMPLEMENTATION.md  # Batch details
└── BATCH_QUICK_START.md     # Quick reference
```

## Development

### Code Style

The project follows PEP 8 style guidelines. Key conventions:

- Use type hints for all function parameters and returns
- Write docstrings for all public functions and classes
- Keep functions focused and single-purpose
- Maximum line length: 100 characters

### Adding New Features

1. Create a new branch:
```bash
git checkout -b feature/your-feature-name
```

2. Implement your feature with tests

3. Run tests and ensure coverage:
```bash
pytest --cov=app
```

4. Update documentation if needed

5. Submit a pull request

### Logging

Use structured logging with appropriate levels:

```python
import logging

logger = logging.getLogger(__name__)

# Info level for normal operations
logger.info("Validation completed", extra={"result": "valid"})

# Warning level for recoverable issues
logger.warning("Invalid format", extra={"error": "too_short"})

# Error level for unexpected errors
logger.error("Unexpected error", exc_info=True)
```

## Security Considerations

### Aadhar Number Handling

**Single Validation:**
- **Masking**: Aadhar numbers are masked in all responses (only last 4 digits shown)
- **Logging**: Only masked Aadhar numbers are logged, never full numbers
- **Validation Only**: The API only validates; it doesn't store Aadhar numbers

**Batch Processing:**
- **Output**: Full Aadhar numbers in CSV output (NOT masked) - for local/internal use
- **Production**: Add masking if deploying to shared/production environments
- **Files**: Output files auto-deleted after 24 hours (configurable)

### Best Practices

1. **HTTPS**: Always use HTTPS in production
2. **CORS**: Configure CORS with specific origins, not `*`
3. **Rate Limiting**: Implement rate limiting for production deployments
4. **Data Protection**: Comply with Indian data protection regulations
5. **Input Validation**: All inputs are validated using Pydantic models

### Compliance

When deploying this API:

- Ensure compliance with Aadhaar Act 2016 and UIDAI regulations
- Implement proper data handling and privacy measures
- Use secure communication channels
- Maintain audit logs of validation requests

## About the Verhoeff Algorithm

The Verhoeff algorithm is a checksum formula for error detection developed by Dutch mathematician Jacobus Verhoeff. It detects:

- All single-digit errors
- All transposition errors (swapping two adjacent digits)
- Most twin errors (e.g., 22 → 44)
- Most jump transpositions (e.g., 132 → 231)

The algorithm uses three tables:
1. **Multiplication table**: Based on the dihedral group D5
2. **Permutation table**: For position-based operations
3. **Inverse table**: For check digit generation

This makes it more robust than simpler checksums like the Luhn algorithm, which is why it's used for Aadhar numbers.

## License

[Your License Here]

## Contributing

Contributions are welcome! Please read the contributing guidelines before submitting pull requests.

## Support

For issues, questions, or contributions, please open an issue in the GitHub repository.
