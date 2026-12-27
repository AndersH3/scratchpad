@rem Launch the memory-only Scratchpad with the native Windows Qt platform.
@echo off
setlocal
pushd "%~dp0" || exit /b 1
if not exist ".venv-windows\Scripts\python.exe" (
    echo Run setup-windows.cmd first from a terminal.
    popd
    exit /b 1
)
rem Override any inherited offscreen platform or optimization setting locally.
set "QT_QPA_PLATFORM=windows"
set "PYTHONOPTIMIZE="
".venv-windows\Scripts\python.exe" scratchpad.py
set "SCRATCHPAD_EXIT=%ERRORLEVEL%"
popd
exit /b %SCRATCHPAD_EXIT%
