@echo off
setlocal
cd /d "%~dp0"
call Build-EXE.bat ci
if errorlevel 1 goto failed
set "COMPILER=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if not exist "%COMPILER%" set "COMPILER=%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe"
if not exist "%COMPILER%" set "COMPILER=ISCC.exe"
"%COMPILER%" installer.iss
if errorlevel 1 goto failed
echo Created dist\JARVIS-Setup.exe
if /i not "%~1"=="ci" pause
exit /b 0
:failed
echo Check the messages above. Inno Setup 6 is required for the setup EXE.
if /i not "%~1"=="ci" pause
exit /b 1
