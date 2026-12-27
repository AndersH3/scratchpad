@rem Build a local, unsigned one-folder portable Windows executable using PyInstaller.
@echo off
setlocal
pushd "%~dp0" || exit /b 1
if not exist ".venv-windows\Scripts\python.exe" (
    echo Run setup-windows.cmd first from a terminal.
    popd
    exit /b 1
)
rem Keep runtime/build dependencies local and require published wheels.
set "PYTHONOPTIMIZE="
".venv-windows\Scripts\python.exe" -m pip install --only-binary=:all: -r requirements-windows-build.txt
if errorlevel 1 goto failed
rem Freeze only Qt6; retain source and license documents for review.
rem A repeat build replaces the previous dist-windows\Scratchpad directory.
".venv-windows\Scripts\python.exe" -m PyInstaller --noconfirm --clean --onedir --windowed --noupx --name Scratchpad --distpath dist-windows --workpath build-windows --specpath build-windows --exclude-module PyQt5 --add-data "../LICENSE:." --add-data "../CREDITS.md:." --add-data "../AI_DISCLOSURE.md:." --add-data "../scratchpad*.py:." scratchpad.py
if errorlevel 1 goto failed
echo Build complete: dist-windows\Scratchpad\Scratchpad.exe
echo Keep the complete folder together.
popd
exit /b 0

:failed
echo Scratchpad build failed. Review the diagnostic above.
popd
exit /b 1
