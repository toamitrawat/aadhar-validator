# CLAUDE.md - AI Assistant Guide

This file helps Claude (or other AI assistants) understand this project's architecture, patterns, and conventions for making modifications efficiently.

## Project Overview

**Purpose:** REST API for validating Indian Aadhar numbers using the Verhoeff algorithm with batch CSV processing capability.

**Tech Stack:**
- FastAPI (async web framework)
- Pydantic (validation, settings)
- OpenTelemetry (observability)
- ThreadPoolExecutor (parallel processing)
- Python 3.9+

**Key Features:**
1. Single Aadhar validation via REST API
2. Batch CSV processing (sync & async modes)
3. Parallel processing (8 workers)
4. Full OpenTelemetry instrumentation
5. Comprehensive testing (90%+ coverage)

## Project Structure

```
app/
├── main.py              # FastAPI app, OTEL setup, error handlers
├── config.py            # Settings (env vars via Pydantic)
├── models.py            # Pydantic request/response models
├── routers/
│   ├── validation.py    # Single validation endpoint
│   └── batch.py         # Batch processing endpoints (4 endpoints)
└── services/
    ├── verhoeff.py      # Verhoeff algorithm (DO NOT MODIFY)
    └── batch_processor.py  # CSV processing logic

tests/
├── conftest.py          # Pytest fixtures
├── test_verhoeff.py     # Algorithm tests
├── test_api.py          # Single validation tests
├── test_batch.py        # Batch processing tests (22 tests)
└── fixtures/            # Test CSV files

data/output/             # Batch processing output (auto-created)
```

## Architecture Patterns

### 1. Configuration Management
**Pattern:** Pydantic Settings with environment variables
```python
# app/config.py
class Settings(BaseSettings):
    setting_name: type = Field(default=value, alias="ENV_VAR_NAME")

    model_config = SettingsConfigDict(
        env_file=".env",
        case_sensitive=False,
        extra="ignore"
    )

# Usage
from app.config import settings
value = settings.setting_name
```

**When adding settings:**
1. Add to `Settings` class in `app/config.py`
2. Use `Field()` with `alias` for env var name
3. Provide sensible default
4. Document in README.md and .env.example

### 2. Request/Response Models
**Pattern:** Pydantic BaseModel with validation
```python
# app/models.py
class MyRequest(BaseModel):
    field: str = Field(..., description="...")

    @field_validator('field')
    @classmethod
    def validate_field(cls, v: str) -> str:
        # Validation logic
        return v

class MyResponse(BaseModel):
    field: str = Field(..., description="...")
```

**When adding models:**
1. Add to `app/models.py`
2. Use descriptive Field descriptions
3. Add validators if needed
4. Include in router type hints

### 3. Routing Pattern
**Pattern:** APIRouter with prefix and tags
```python
# app/routers/my_router.py
router = APIRouter(prefix="/api/v1/myprefix", tags=["mytag"])

@router.post("/endpoint", response_model=MyResponse)
async def my_endpoint(request: MyRequest) -> MyResponse:
    # Implementation
    pass

# app/routers/__init__.py
from .my_router import router as my_router
__all__ = ["validation_router", "batch_router", "my_router"]

# app/main.py
from app.routers import my_router
app.include_router(my_router)
```

### 4. OpenTelemetry Instrumentation
**Pattern:** Tracer, Meter, manual spans
```python
from opentelemetry import metrics, trace

tracer = trace.get_tracer(__name__)
meter = metrics.get_meter(__name__)

# Metrics
counter = meter.create_counter(
    name="my.metric.total",
    description="Description"
)

# Spans
with tracer.start_as_current_span("operation_name") as span:
    span.set_attribute("key", "value")
    # Do work

# Record metric
counter.add(1, {"environment": settings.app_environment})
```

**CRITICAL: Logging reserved fields**
- NEVER use `filename` in logging `extra={}` (reserved by Python)
- Use alternatives: `csv_filename`, `file_name`, `source_file`

### 5. Batch Processing Pattern
**Two modes:**
1. **Sync** (≤500 rows): Process immediately, return CSV
2. **Async** (≤50k rows): Background job with status tracking

**Parallel processing:**
```python
from concurrent.futures import ThreadPoolExecutor, as_completed

def process_item(item):
    # Process single item
    return result

with ThreadPoolExecutor(max_workers=N) as executor:
    futures = {executor.submit(process_item, item): item for item in items}
    for future in as_completed(futures):
        result = future.result()
        # Handle result
```

**Job tracking:**
- In-memory dict: `jobs: Dict[str, JobInfo] = {}`
- UUID job IDs
- Status: pending → processing → completed/failed

## Important Implementation Details

### Verhoeff Algorithm (`app/services/verhoeff.py`)
**DO NOT MODIFY** - This is a standard algorithm implementation.

**Usage:**
```python
from app.services.verhoeff import VerhoeffValidator

is_valid = VerhoeffValidator.validate("123456789012")  # Returns bool
check_digit = VerhoeffValidator.generate_check_digit("12345678901")
full_number = VerhoeffValidator.generate_valid_number("12345678901")
```

### Aadhar Number Handling

**Single Validation:**
- Always mask in responses: `XXXXXXXX9012`
- Always mask in logs
- Use `mask_aadhar()` function in validation.py

**Batch Processing:**
- Full numbers in output CSV (NOT masked)
- For local/internal use only
- Add masking if deploying to production

### CSV Processing

**Input format:**
- Must have header: `aadhar_number`
- UTF-8 encoded
- One number per row
- Accepts spaces/hyphens (auto-stripped)

**Output format:**
```csv
row_number,aadhar_number,status,message,error_detail,validation_timestamp
2,123456789012,valid,Valid Aadhar,,2026-02-10T...
```

**Key fields:**
- `row_number`: 1-based (header is row 1)
- `status`: valid/invalid/error
- `error_detail`: Only for errors

### Error Handling

**Validation errors:** HTTPException 422
**File too large:** HTTPException 413
**Too many rows:** HTTPException 400
**Invalid format:** HTTPException 400
**Not found:** HTTPException 404
**Internal errors:** HTTPException 500

**Pattern:**
```python
raise HTTPException(
    status_code=400,
    detail="Clear error message"
)
```

## Common Modification Scenarios

### Adding a New Endpoint

1. **Create/update router:**
```python
# app/routers/my_router.py
@router.post("/new-endpoint", response_model=ResponseModel)
async def new_endpoint(request: RequestModel) -> ResponseModel:
    with tracer.start_as_current_span("new_endpoint") as span:
        # Add logging
        logger.info("Operation started", extra={"key": "value"})

        # Do work
        result = do_work(request)

        # Add metrics
        counter.add(1, {"status": "success"})

        return ResponseModel(...)
```

2. **Add models to `app/models.py`**
3. **Include router in `app/main.py`**
4. **Add tests to `tests/`**
5. **Update documentation**

### Adding Configuration

1. **Add to Settings class:**
```python
# app/config.py
new_setting: str = Field(default="value", alias="NEW_SETTING")
```

2. **Use in code:**
```python
from app.config import settings
value = settings.new_setting
```

3. **Document in:**
   - README.md (Configuration section)
   - .env.example
   - QUICK_START.md if user-facing

### Adding OTEL Metrics

```python
# In service/router __init__ or function
meter = metrics.get_meter(__name__)

# Counter
my_counter = meter.create_counter(
    name="namespace.metric.total",
    description="What it counts"
)
my_counter.add(1, {"label": "value"})

# Histogram
my_histogram = meter.create_histogram(
    name="namespace.metric.duration",
    description="What it measures",
    unit="ms"
)
my_histogram.record(duration_ms, {"label": "value"})
```

**Naming convention:** `aadhar.category.metric_name`

### Modifying Batch Processing

**Sync endpoint:** `app/routers/batch.py:validate_batch_sync()`
- Processes immediately
- Returns StreamingResponse with CSV
- Max 500 rows, 10MB

**Async endpoint:** `app/routers/batch.py:upload_batch_file()`
- Creates job, starts background task
- Returns job_id
- Max 50,000 rows, 50MB

**Background processing:** `app/services/batch_processor.py:process_csv_file()`
- Parallel processing with ThreadPoolExecutor
- Updates job status in real-time
- Writes output CSV

**Adjusting parallelism:**
- Change `BATCH_PARALLEL_WORKERS` env var
- Default: 8 workers
- More workers = faster, but higher CPU/memory

### Adding Tests

**Location:** `tests/test_*.py`

**Pattern:**
```python
def test_feature():
    """Test description."""
    # Arrange
    input_data = {...}

    # Act
    response = client.post("/endpoint", json=input_data)

    # Assert
    assert response.status_code == 200
    assert response.json()["field"] == expected
```

**Batch tests pattern:**
```python
# Upload
response = client.post(
    "/api/v1/batch/upload",
    files={"file": ("test.csv", csv_content, "text/csv")}
)
job_id = response.json()["job_id"]

# Check status
response = client.get(f"/api/v1/batch/status/{job_id}")
assert response.json()["status"] in ["pending", "processing", "completed"]
```

**Run tests:**
```bash
pytest tests/test_batch.py -v
pytest --cov=app
```

## Important Gotchas & Notes

### 1. Python Logging Reserved Fields
**CRITICAL:** Do NOT use these in `logger.info(..., extra={})`:
- `filename` - Use `csv_filename`, `file_name`, etc.
- `funcName`, `lineno`, `module`, `pathname` - All reserved

### 2. CSV DictWriter Extra Fields
When writing CSV, ignore extra fields:
```python
writer = csv.DictWriter(f, fieldnames=fields, extrasaction='ignore')
```

### 3. Async Background Tasks
Use `asyncio.create_task()`, not `await`:
```python
asyncio.create_task(long_running_task())
return immediate_response()
```

### 4. ThreadPoolExecutor in Async
It's OK to use ThreadPoolExecutor in async functions:
```python
async def async_function():
    with ThreadPoolExecutor() as executor:
        results = list(executor.map(sync_function, items))
    await asyncio.sleep(0)  # Yield control periodically
```

### 5. File Path Handling
Always use `os.path.join()` for cross-platform compatibility:
```python
output_path = os.path.join(settings.batch_output_directory, filename)
```

### 6. OTEL Collector Not Required
App works without OTEL collector - just logs warnings.
Ignore "Connection refused" errors in tests.

### 7. Verhoeff Validator Usage
```python
# Returns bool
is_valid = VerhoeffValidator.validate("123456789012")

# Don't try to instantiate
validator = VerhoeffValidator()  # NO - use classmethod
VerhoeffValidator.validate(...)   # YES
```

## Testing Strategy

### Unit Tests
- `test_verhoeff.py` - Algorithm validation
- Each service has focused tests
- Mock external dependencies

### Integration Tests
- `test_api.py` - Single validation endpoints
- `test_batch.py` - Batch processing (22 tests)
- Use FastAPI TestClient
- Test with fixtures

### Coverage Goals
- Overall: 75%+
- Critical paths: 100%
- New features: Add tests before implementing

### Test Data
- Valid Aadhar: 234567890166, 345678901279
- Use fixtures in `tests/fixtures/`
- Generate valid numbers: `VerhoeffValidator.generate_valid_number()`

## Performance Considerations

### Batch Processing
- Sync: ~100-150 rows/second
- Async: ~600-1200 rows/second (8 workers)
- Adjust `BATCH_PARALLEL_WORKERS` based on CPU cores

### Memory
- Rows loaded into memory for parallel processing
- 50k rows ≈ 5MB
- Generally not a concern

### Optimization Tips
1. Increase parallel workers (diminishing returns after 8-16)
2. Profile with large files to find bottlenecks
3. Consider chunked processing for 100k+ rows

## Dependencies

**Core:**
- fastapi - Web framework
- uvicorn - ASGI server
- pydantic - Validation
- python-multipart - File uploads

**Observability:**
- opentelemetry-* - Tracing, metrics
- python-json-logger - Structured logging

**Testing:**
- pytest - Test framework
- httpx - Test client

**Adding dependencies:**
1. Add to `requirements.txt`
2. Run `pip install -r requirements.txt`
3. Update documentation if user-facing

## Environment Variables

**Application:**
- `APP_NAME`, `APP_VERSION`, `APP_ENVIRONMENT`
- `HOST`, `PORT`, `WORKERS`

**OpenTelemetry:**
- `OTEL_COLLECTOR_ENDPOINT`
- `OTEL_SERVICE_NAME`
- `OTEL_INSECURE`

**Logging:**
- `LOG_LEVEL` (DEBUG/INFO/WARNING/ERROR)
- `LOG_FORMAT` (json/text)

**CORS:**
- `CORS_ORIGINS` (JSON array)

**Batch Processing:**
- `BATCH_OUTPUT_DIR` (default: ./data/output)
- `BATCH_MAX_FILE_SIZE_MB` (default: 50)
- `BATCH_MAX_ROWS` (default: 50000)
- `BATCH_SYNC_MAX_ROWS` (default: 500)
- `BATCH_PARALLEL_WORKERS` (default: 8)

## Documentation

**When adding features:**
1. Update `README.md` (main reference)
2. Update `QUICK_START.md` if user-facing
3. Add detailed docs if complex feature
4. Update API docs via docstrings (auto-generated)
5. Update `CLAUDE.md` (this file) if architectural change

**Documentation files:**
- `README.md` - Complete reference
- `QUICK_START.md` - Quick start guide
- `BATCH_QUICK_START.md` - Batch quick reference
- `BATCH_PROCESSING_IMPLEMENTATION.md` - Batch details
- `CLAUDE.md` - This file (AI assistant guide)

## Quick Commands

```bash
# Install dependencies
pip install -r requirements.txt

# Run server (dev)
python run.py
uvicorn app.main:app --reload

# Run server (prod)
uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4

# Run tests
pytest
pytest tests/test_batch.py -v
pytest --cov=app --cov-report=html

# Verify batch components
python verify_batch.py

# Format code (if using)
black app/ tests/
isort app/ tests/

# Type check (if using)
mypy app/
```

## Future Enhancements (TODO)

**Batch Processing:**
- [ ] Redis for distributed job tracking
- [ ] Webhook callbacks on completion
- [ ] Email notifications
- [ ] Resume interrupted jobs
- [ ] Scheduled batch jobs

**Performance:**
- [ ] Streaming CSV for 100k+ rows
- [ ] Result caching
- [ ] Rate limiting

**Security:**
- [ ] Add Aadhar masking for batch (production)
- [ ] API key authentication
- [ ] Request signing

**Monitoring:**
- [ ] Grafana dashboards
- [ ] Alerting rules
- [ ] Performance metrics

## Troubleshooting Common Issues

**Import errors:** Check virtual environment activated

**Test failures:** Clear cache: `pytest --cache-clear`

**OTEL errors:** Expected if collector not running, safe to ignore

**Port in use:** Change `PORT` in .env

**CSV format errors:** Check UTF-8 encoding, header present

**Job not found:** Check retention hours (24h default)

**Slow batch processing:** Increase `BATCH_PARALLEL_WORKERS`

## Contact & Resources

**API Documentation:** http://localhost:8000/docs
**OpenAPI Spec:** http://localhost:8000/openapi.json
**Tests:** Run `pytest` for examples

---

## For Future Claude Sessions

When asked to modify this project:

1. **Read this file first** - Understand patterns and conventions
2. **Check existing code** - Follow established patterns
3. **Run tests** - Ensure nothing breaks: `pytest`
4. **Update docs** - Keep documentation in sync
5. **Verify** - Run `python verify_batch.py` for batch changes

**Key principles:**
- Follow existing patterns (don't reinvent)
- Add tests for new features
- Update documentation
- Use type hints
- Add OTEL instrumentation
- Handle errors gracefully
- Log with structured logging

**Common requests:**
- "Add endpoint" → See "Adding a New Endpoint"
- "Modify batch" → See "Modifying Batch Processing"
- "Add config" → See "Adding Configuration"
- "Performance issue" → Check "Performance Considerations"

This project follows best practices for FastAPI, has comprehensive testing, and full observability. Maintain these standards when making changes.

**Good luck! 🚀**
