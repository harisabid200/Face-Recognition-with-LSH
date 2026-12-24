@echo off
setlocal
if not "%~2"=="" goto usage
set "SFR_ACTION=run"
if /I "%~1"=="--check" set "SFR_ACTION=doctor"
if not "%~1"=="" if /I not "%~1"=="--check" goto usage

if not exist "%~dp0.venv\Scripts\python.exe" (
    echo Missing project Python environment. Follow docs/PORTABLE_SETUP.md first.
    echo Create it with: python -m venv .venv
    exit /b 1
)

pushd "%~dp0" || exit /b 1
"%~dp0.venv\Scripts\python.exe" -m python.project %SFR_ACTION%
set "SFR_EXIT=%ERRORLEVEL%"
popd
exit /b %SFR_EXIT%

:usage
echo Usage: start.cmd [--check]
exit /b 2
