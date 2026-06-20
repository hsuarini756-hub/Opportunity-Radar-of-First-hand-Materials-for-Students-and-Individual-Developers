@echo off
set "ROOT=%~dp0"
cd /d "%ROOT%"
python "%ROOT%scripts\opportunity_radar.py" --limit 30
pause
