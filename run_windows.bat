@echo off
setlocal

cd /d "%~dp0"

set "PYTHON_CMD="

where py >nul 2>nul
if not errorlevel 1 (
  py -3 -c "import tkinter" >nul 2>nul
  if not errorlevel 1 set "PYTHON_CMD=py -3"
)

if not defined PYTHON_CMD (
  where python >nul 2>nul
  if not errorlevel 1 (
    python -c "import tkinter" >nul 2>nul
    if not errorlevel 1 set "PYTHON_CMD=python"
  )
)

if not defined PYTHON_CMD (
  echo Python 3 with tkinter was not found.
  echo Install Python 3 from https://www.python.org/downloads/windows/
  echo Make sure "tcl/tk and IDLE" is selected during installation.
  pause
  exit /b 1
)

%PYTHON_CMD% backup_integrity_app.py

if errorlevel 1 (
  echo.
  echo Backup Integrity exited with an error.
  pause
  exit /b 1
)

endlocal
