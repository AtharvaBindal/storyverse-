@echo off
setlocal enabledelayedexpansion
title Storyverse V0.1 Server

cd /d "%~dp0"

set "PORT=8765"
set "URL=http://127.0.0.1:%PORT%"
set "VENV_PY=%~dp0.venv\Scripts\python.exe"

echo ========================================================
echo   STORYVERSE V0.1 - FOUNDATION
echo   Local-First Cosmic Worldbuilding Platform
echo ========================================================
echo.

if not exist "%VENV_PY%" (
    echo [ERROR] Python virtual environment not found at .venv
    echo Please run:
    echo   python -m venv .venv
    echo   .venv\Scripts\pip install -r backend\requirements.txt
    echo.
    pause
    exit /b 1
)

REM Check if Storyverse is already running
powershell -NoProfile -Command "try { Invoke-WebRequest -UseBasicParsing -Uri '%URL%/api/health' -TimeoutSec 2 | Out-Null; exit 0 } catch { exit 1 }"
if %errorlevel%==0 (
    echo Storyverse is already running at %URL%
    goto open_chrome
)

echo Starting Storyverse server on %URL% ...
cd /d "%~dp0backend"
start "Storyverse Backend" /min "%VENV_PY%" -m uvicorn app.main:app --host 127.0.0.1 --port %PORT%

echo Waiting for Storyverse to initialize...
set "READY=0"
for /l %%i in (1,1,20) do (
    if "!READY!"=="0" (
        powershell -NoProfile -Command "try { Invoke-WebRequest -UseBasicParsing -Uri '%URL%/api/health' -TimeoutSec 1 | Out-Null; exit 0 } catch { exit 1 }"
        if !errorlevel!==0 (
            set "READY=1"
        ) else (
            timeout /t 1 /nobreak >nul
        )
    )
)

if "%READY%"=="0" (
    echo [ERROR] Server did not respond in time. Check the minimized "Storyverse Backend" window for errors.
    pause
    exit /b 1
)

:open_chrome
echo Opening Storyverse in Google Chrome...
if exist "C:\Program Files\Google\Chrome\Application\chrome.exe" (
    start "" "C:\Program Files\Google\Chrome\Application\chrome.exe" "%URL%"
) else if exist "C:\Program Files (x86)\Google\Chrome\Application\chrome.exe" (
    start "" "C:\Program Files (x86)\Google\Chrome\Application\chrome.exe" "%URL%"
) else (
    start "" "%URL%"
)

echo.
echo Storyverse is running at %URL%
echo To stop Storyverse safely:
echo   - Click "Shut Down Storyverse" inside Settings, OR
echo   - Double-click stop.bat
echo.
timeout /t 4 >nul
exit /b 0
