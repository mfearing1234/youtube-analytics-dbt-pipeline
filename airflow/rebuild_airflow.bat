@echo off
cd /d "%~dp0"
docker compose up -d --build > rebuild_log.txt 2>&1
echo EXIT_CODE=%ERRORLEVEL% >> rebuild_log.txt
docker compose ps >> rebuild_log.txt 2>&1
type rebuild_log.txt
pause
