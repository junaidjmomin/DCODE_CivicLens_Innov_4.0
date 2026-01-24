@echo off
echo ========================================
echo   CivicLens Backend Server
echo ========================================
echo.
echo Starting backend on http://0.0.0.0:8000
echo.
cd backend
python -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload
