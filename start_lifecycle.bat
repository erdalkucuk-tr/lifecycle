@echo off
echo Starting Lifecycle Ecosystem (Antigravity Mode)...
echo ==================================================
echo.


REM Check if Docker is installed
WHERE docker >nul 2>nul
IF %ERRORLEVEL% NEQ 0 (
    echo [ERROR] Docker was not found!
    echo This project requires Docker Desktop to run all services (Postgres, Redis, Rust, Python).
    echo Please install it from: https://www.docker.com/products/docker-desktop
    echo.
    echo Opening download page...
    start "" "https://www.docker.com/products/docker-desktop"
    pause
    exit /b
)

IF NOT EXIST .env (
    echo [WARNING] .env file not found! creating from .env.example...
    copy .env.example .env
)

echo Building and Starting Containers...
docker compose up --build -d

echo.
echo ==================================================
echo System Status:
echo [Dashboard] http://localhost:3000
echo [Core API]  http://localhost:8000/docs
echo.
echo To stop the system, run: docker compose down
pause
