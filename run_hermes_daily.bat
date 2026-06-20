@echo off
set "ROOT=%~dp0"
cd /d "%ROOT%"
python "%ROOT%scripts\run_hermes_daily.py" --max-records 8
pause
