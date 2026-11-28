@echo off
REM Starts the KrishiDrishti API and website in two windows.
cd /d "%~dp0"
start "KrishiDrishti API" cmd /k "cd backend && venv\Scripts\activate && uvicorn api.main:app --reload --port 8000"
start "KrishiDrishti app" cmd /k "cd frontend && npm run dev"
echo Farmer app: http://localhost:5173    Officer: http://localhost:5173/officer
