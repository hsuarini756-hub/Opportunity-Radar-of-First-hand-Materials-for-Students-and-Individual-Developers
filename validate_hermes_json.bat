@echo off
set "ROOT=%~dp0"
cd /d "%ROOT%"
python "%ROOT%scripts\import_hermes_json.py" --no-feishu
pause
