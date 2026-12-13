@echo off
setlocal
cd /d "%~dp0"
call Start.bat setup
if errorlevel 1 goto failed
".venv\Scripts\python.exe" -m pip install --disable-pip-version-check "pyinstaller>=6,<7"
if errorlevel 1 goto failed
".venv\Scripts\python.exe" -m PyInstaller --clean --noconfirm --onefile --windowed --name JarvisCinema --hidden-import PIL._tkinter_finder --hidden-import PIL.ImageTk --add-data "art;art" --icon "jarvis.ico" --add-data "jarvis.ico;." --collect-all vosk --collect-all _sounddevice_data --hidden-import pystray._win32 --hidden-import win32timezone --hidden-import win32crypt --hidden-import win32com.client main.py
if errorlevel 1 goto failed
echo Created dist\JarvisCinema.exe
if /i not "%~1"=="ci" pause
exit /b 0
:failed
echo Build stopped. See messages above.
if /i not "%~1"=="ci" pause
exit /b 1
