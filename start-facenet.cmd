@echo off
setlocal
if not "%~2"=="" goto usage
set "SFR_ACTION=run"
if /I "%~1"=="--check" set "SFR_ACTION=doctor"
if not "%~1"=="" if /I not "%~1"=="--check" goto usage

if not exist "%~dp0.venv-facenet\Scripts\python.exe" (
    echo Missing isolated FaceNet environment. Follow docs/FACENET_SETUP.md first.
    exit /b 1
)
if not exist "%~dp0project.facenet.local.json" (
    echo Missing project.facenet.local.json. Follow docs/FACENET_SETUP.md first.
    exit /b 1
)

pushd "%~dp0" || exit /b 1
"%~dp0.venv-facenet\Scripts\python.exe" -m python.project --config project.facenet.local.json %SFR_ACTION%
set "SFR_EXIT=%ERRORLEVEL%"
popd
exit /b %SFR_EXIT%

:usage
echo Usage: start-facenet.cmd [--check]
exit /b 2
