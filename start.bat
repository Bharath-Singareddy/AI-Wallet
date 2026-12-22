@echo off
cd /d "%~dp0"
where py >nul 2>&1
if errorlevel 1 (
 python server.py --open
) else (
 py -3 server.py --open
)
pause
