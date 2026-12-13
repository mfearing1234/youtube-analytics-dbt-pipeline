@echo off
cd /d "%~dp0"
docker compose up -d > start_log.txt 2>&1
echo EXIT_CODE=%ERRORLEVEL% >> start_log.txt
docker compose ps >> start_log.txt 2>&1
type start_log.txt
timeout /t 5
