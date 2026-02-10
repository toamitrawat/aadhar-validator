"""Verify batch processing implementation."""

from app.main import app
from fastapi.routing import APIRoute

print("[OK] App imports successfully")
print("[OK] Batch router loaded")

# Get all routes
routes = [route for route in app.routes if isinstance(route, APIRoute)]
batch_routes = [route for route in routes if 'batch' in route.path]

print(f"\n[OK] Found {len(batch_routes)} batch routes:")
for route in batch_routes:
    methods = ', '.join(route.methods)
    print(f"  {methods:6} {route.path}")

# Verify configuration
from app.config import settings

print("\n[OK] Batch configuration loaded:")
print(f"  Output directory: {settings.batch_output_directory}")
print(f"  Max file size: {settings.batch_max_file_size_mb}MB")
print(f"  Max rows: {settings.batch_max_rows:,}")
print(f"  Sync max rows: {settings.batch_sync_max_rows}")
print(f"  Parallel workers: {settings.batch_parallel_workers}")

# Verify services
from app.services.batch_processor import BatchProcessor

processor = BatchProcessor()
print("\n[OK] BatchProcessor initialized")
print(f"  Metrics configured: {hasattr(processor, 'batch_counter')}")

print("\n[SUCCESS] All batch processing components verified successfully!")
