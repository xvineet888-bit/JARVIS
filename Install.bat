@echo off
setlocal
cd /d "%~dp0"
echo Installs JARVIS for this Windows user. Close any running Jarvis first.
py -3 -c "import sys" 2>nul
if errorlevel 1 goto fallback
py -3 install.py
goto result
:fallback
python install.py
:result
if errorlevel 1 echo Could not finish setup. Check that 64-bit Python 3.11+ is installed.
pause
