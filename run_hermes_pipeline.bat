@echo off
setlocal
set "ROOT=%~dp0"
cd /d "%ROOT%"

set "LOGDIR=%ROOT%outputs\opportunity-radar\logs"
if not exist "%LOGDIR%" mkdir "%LOGDIR%"
set "LOGFILE=%LOGDIR%\hermes_pipeline.log"

echo ==================================================>> "%LOGFILE%"
echo [%DATE% %TIME%] Hermes pipeline started>> "%LOGFILE%"

python "%ROOT%scripts\run_hermes_daily.py" --max-records 8 >> "%LOGFILE%" 2>&1
if errorlevel 1 (
  echo [%DATE% %TIME%] Hermes search failed>> "%LOGFILE%"
  exit /b 1
)

python "%ROOT%scripts\import_hermes_json.py" --no-feishu >> "%LOGFILE%" 2>&1
if errorlevel 1 (
  echo [%DATE% %TIME%] Hermes validation failed>> "%LOGFILE%"
  exit /b 1
)

python "%ROOT%scripts\import_hermes_json.py" >> "%LOGFILE%" 2>&1
if errorlevel 1 (
  echo [%DATE% %TIME%] Feishu import failed>> "%LOGFILE%"
  exit /b 1
)

echo [%DATE% %TIME%] Hermes pipeline finished>> "%LOGFILE%"
exit /b 0
