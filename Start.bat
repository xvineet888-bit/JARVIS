@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" goto setup
py -3 -m venv .venv || python -m venv .venv || goto fail
:setup
set "PY=.venv\Scripts\python.exe"
"%PY%" -c "import sys;sys.exit(0 if sys.version_info>=(3,11) and sys.maxsize>2**32 else 1)" || goto fail
"%PY%" -c "import psutil,win32cred,win32crypt,PIL,pystray,win32gui,win32com.client,vosk,sounddevice" 2>nul
if not errorlevel 1 goto ready
"%PY%" -m pip install --disable-pip-version-check -r requirements.txt || goto fail
"%PY%" -c "import psutil,win32cred,win32crypt,PIL,pystray,win32gui,win32com.client,vosk,sounddevice" || goto fail
:ready
if /i "%~1"=="setup" exit /b 0
"%PY%" main.py
if errorlevel 1 goto fail
exit /b 0
:fail
echo Setup failed. Check 64-bit Python 3.11 or later with Tcl/Tk, your connection and the messages above.
if /i not "%~1"=="setup" pause
exit /b 1
