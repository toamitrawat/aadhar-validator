#!/bin/bash

echo "Activating virtual environment..."
source venv/bin/activate

echo ""
echo "Starting Aadhar Validation API..."
echo "Access the API at: http://localhost:8000"
echo "API Documentation: http://localhost:8000/docs"
echo ""

python run.py
