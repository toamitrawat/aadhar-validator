# Aadhar Validation API - Quick Start Guide

## 🚀 Get Started in 4 Steps

### 1️⃣ Create & Activate Virtual Environment

**Windows:**
```bash
# Create venv (already created)
python -m venv venv

# Activate it
venv\Scripts\activate
```

**macOS/Linux:**
```bash
# Create venv
python -m venv venv

# Activate it
source venv/bin/activate
```

### 2️⃣ Install Dependencies
```bash
pip install -r requirements.txt
```

### 3️⃣ Start the Server
```bash
python run.py
```

The API will start at: **http://localhost:8000**

### 4️⃣ Test It!

**Using your browser:**
- Open http://localhost:8000/docs

**Using curl:**
```bash
curl -X POST http://localhost:8000/api/v1/validate \
  -H "Content-Type: application/json" \
  -d '{"aadhar_number": "123456789010"}'
```

**Using Python:**
```python
import requests

response = requests.post(
    "http://localhost:8000/api/v1/validate",
    json={"aadhar_number": "123456789010"}
)
print(response.json())
```

## 📚 API Endpoints

### Single Validation
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/validate` | Validate an Aadhar number |
| GET | `/api/v1/health` | Health check |

### Batch Processing
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/batch/validate-sync` | Sync validation (≤500 rows) |
| POST | `/api/v1/batch/upload` | Upload CSV for async processing |
| GET | `/api/v1/batch/status/{job_id}` | Check job status |
| GET | `/api/v1/batch/download/{job_id}` | Download results |

### Documentation
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/docs` | Interactive API documentation |
| GET | `/redoc` | Alternative API documentation |

## ✅ Valid Test Numbers

Use these pre-generated valid Aadhar numbers for testing:

```
123456789010
234567890126
345678901239
987654321096
111111111116
999999999995
555555555551
123400000002
```

To generate your own:
```python
from app.services.verhoeff import VerhoeffValidator
valid = VerhoeffValidator.generate_valid_number("12345678901")
print(valid)  # 123456789010
```

## 📦 Batch Processing (New!)

Process CSV files with multiple Aadhar numbers:

**Quick Sync Validation:**
```bash
# Create test CSV
cat > test.csv <<EOF
aadhar_number
123456789010
234567890126
345678901239
EOF

# Validate and get results immediately
curl -X POST http://localhost:8000/api/v1/batch/validate-sync \
  -F "file=@test.csv" \
  -o results.csv
```

**Async Processing for Large Files:**
```bash
# Upload file (returns job_id)
JOB_ID=$(curl -X POST http://localhost:8000/api/v1/batch/upload \
  -F "file=@large.csv" | jq -r '.job_id')

# Check status
curl http://localhost:8000/api/v1/batch/status/$JOB_ID | jq

# Download results when completed
curl -O http://localhost:8000/api/v1/batch/download/$JOB_ID
```

**Performance:**
- Sync mode: 500 rows in ~3-5 seconds
- Async mode: 20,000 rows in ~15-30 seconds (parallel processing)

See [BATCH_QUICK_START.md](BATCH_QUICK_START.md) for detailed guide.

## 🧪 Run Tests

```bash
# Run all tests
pytest

# Run batch processing tests
pytest tests/test_batch.py -v

# Run with coverage report
pytest --cov=app --cov-report=html

# View coverage report
open htmlcov/index.html  # macOS
start htmlcov/index.html # Windows
```

## 📊 OpenTelemetry (Optional)

The API exports telemetry to an OTEL collector. To use:

1. Install OTEL Collector
2. Configure endpoint in `.env`:
   ```
   OTEL_COLLECTOR_ENDPOINT=http://localhost:4317
   ```
3. Start the collector
4. Restart the API

The API works fine without a collector - it just logs warnings.

## 🔧 Configuration

Edit `.env` to customize:

```env
# Server
PORT=8000
HOST=0.0.0.0

# Logging
LOG_LEVEL=INFO
LOG_FORMAT=json

# OTEL
OTEL_COLLECTOR_ENDPOINT=http://localhost:4317
OTEL_SERVICE_NAME=aadhar-validator

# Batch Processing
BATCH_MAX_ROWS=50000
BATCH_PARALLEL_WORKERS=8
```

## 📖 Full Documentation

- **README.md** - Complete documentation
- **BATCH_QUICK_START.md** - Batch processing quick guide
- **BATCH_PROCESSING_IMPLEMENTATION.md** - Batch technical details
- **IMPLEMENTATION_SUMMARY.md** - Technical details
- **example_usage.py** - Code examples

## 🐛 Troubleshooting

**Port already in use?**
```bash
# Change port in .env
PORT=8001
```

**Import errors?**
```bash
# Reinstall dependencies
pip install -r requirements.txt --force-reinstall
```

**Tests failing?**
```bash
# Clear cache and rerun
pytest --cache-clear
```

## 💡 Common Use Cases

### Validate with formatting
```json
{
  "aadhar_number": "1234-5678-9010"
}
```
or
```json
{
  "aadhar_number": "1234 5678 9010"
}
```

### Get validation result
```json
{
  "aadhar_number": "XXXXXXXX9010",
  "is_valid": true,
  "message": "Aadhar number is valid",
  "validation_timestamp": "2024-01-15T10:30:00.000Z"
}
```

## 🎯 Next Steps

1. Read the [README.md](README.md) for detailed documentation
2. Explore the [API docs](http://localhost:8000/docs) (start server first)
3. Check out [example_usage.py](example_usage.py) for code samples
4. Review [IMPLEMENTATION_SUMMARY.md](IMPLEMENTATION_SUMMARY.md) for technical details

## 🤝 Need Help?

- Check the logs for error messages
- Ensure all dependencies are installed
- Verify Python version >= 3.9
- Review the README.md for detailed setup

---

**Happy Validating! 🎉**
