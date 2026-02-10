@echo off
echo Activating virtual environment...
call venv\Scripts\activate.bat

echo.
echo Starting Aadhar Validation API...
echo Access the API at: http://localhost:8000
echo API Documentation: http://localhost:8000/docs
echo.

python run.py
