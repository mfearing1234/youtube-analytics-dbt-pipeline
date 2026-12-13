@echo off
cd /d "%~dp0"
docker compose down > stop_log.txt 2>&1
echo EXIT_CODE=%ERRORLEVEL% >> stop_log.txt
type stop_log.txt
timeout /t 5
