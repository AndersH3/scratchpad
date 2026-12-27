@rem Set up the isolated Windows x64 Python environment without administrator rights.
@echo off
setlocal
pushd "%~dp0" || exit /b 1
rem Keep Deal's runtime checks enabled and isolate the selected Qt binding.
set "PYTHONOPTIMIZE="
rem Reuse only this repository's dedicated Windows virtual environment.
if not exist ".venv-windows\Scripts\python.exe" (
    py -3.13 -m venv ".venv-windows"
    if errorlevel 1 goto failed
)
rem QScintilla's Windows wheel is x64; fail before attempting incompatible builds.
".venv-windows\Scripts\python.exe" -c "import sys, struct, platform; sys.exit(0 if sys.version_info[:2] == (3, 13) and struct.calcsize('P') == 8 and platform.machine().upper() in ('AMD64', 'X86_64') else 'Install x64 CPython 3.13 and recreate .venv-windows')"
if errorlevel 1 goto failed
rem Require the published wheels, not a compiler or system Qt installation.
".venv-windows\Scripts\python.exe" -m pip install --only-binary=:all: -r requirements-windows.txt
if errorlevel 1 goto failed
".venv-windows\Scripts\python.exe" -m pip check
if errorlevel 1 goto failed
rem Verify that the complete Qt6 native binding and real Deal runtime import.
".venv-windows\Scripts\python.exe" -c "import scratchpad as s, deal; print(s.QtCore.__package__, s.QtCore.QT_VERSION_STR, s.Qsci.QSCINTILLA_VERSION_STR, deal.__version__); raise SystemExit(0 if s.QtCore.__package__ == 'PyQt6' else 'Expected the complete PyQt6 binding')"
if errorlevel 1 goto failed
echo Setup complete. Run run-windows.cmd.
popd
exit /b 0

:failed
echo Scratchpad setup failed. Review the diagnostic above.
popd
exit /b 1
