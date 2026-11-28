@echo off
cd /d "%~dp0"
echo =================================================
echo CareerMatch AI - Docker / FastAPI edition
 echo =================================================
echo Before starting, make sure Docker Desktop is running.
echo When the server is ready, open http://localhost:8000
echo Interactive API docs: http://localhost:8000/docs
echo Press Ctrl+C here to stop the service.
echo.
where docker >nul 2>nul
if errorlevel 1 (
  echo ERROR: Docker CLI is not installed or not in PATH.
  echo Please install Docker Desktop and try again.
  pause
  exit /b 1
)
docker compose up --build
if errorlevel 1 (
  echo Could not start Docker. Check whether Docker Desktop is running.
)
pause
