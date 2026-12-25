@echo off
title Stop Storyverse

echo Stopping Storyverse local server...
powershell -NoProfile -Command "try { Invoke-RestMethod -Method Post -Uri 'http://127.0.0.1:8765/api/system/shutdown' -TimeoutSec 3 | Out-Null; Write-Host 'Storyverse stopped safely.' } catch { Write-Host 'Storyverse does not appear to be running.' }"
timeout /t 2 >nul
exit /b 0
