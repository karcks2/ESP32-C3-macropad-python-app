@echo off
setlocal
cd /d "%~dp0"
title MacroPad - Launcher
set "ENV=%LOCALAPPDATA%\MacroPad\venv"
set "VPY=%ENV%\Scripts\python.exe"
if exist "%VPY%" goto deps
call :find_python
if defined PY_EXE goto create_env

echo MacroPad needs Python for the source-code version.
echo Python and the required packages will be installed for your user account.
choice /C YN /M "Install Python using Windows Package Manager (WinGet)"
if errorlevel 2 goto cancelled
where winget.exe >nul 2>nul
if errorlevel 1 goto no_python
winget install --id Python.Python.3.13 --exact --source winget --scope user
if errorlevel 1 goto no_python
call :find_python
if not defined PY_EXE goto no_python

:create_env
echo Creating MacroPad's private Python environment...
"%PY_EXE%" -m venv "%ENV%"
if errorlevel 1 goto failed

:deps
"%VPY%" -c "import tkinter; import serial; from pynput.keyboard import Controller, Key, KeyCode" >nul 2>nul
if not errorlevel 1 goto launch
echo Installing required Python packages. Internet is needed for this step.
"%VPY%" -m pip install --disable-pip-version-check -r "%~dp0requirements.txt"
if errorlevel 1 goto failed
"%VPY%" -c "import tkinter; import serial; from pynput.keyboard import Controller, Key, KeyCode" >nul 2>nul
if errorlevel 1 goto failed

:launch
start "" "%ENV%\Scripts\pythonw.exe" "%~dp0macropad.py"
exit /b 0

:find_python
set "PY_EXE="
for /f "delims=" %%P in ('py -3.13 -c "import tkinter; import sys; print(sys.executable)" 2^>nul') do set "PY_EXE=%%P"
if defined PY_EXE exit /b 0
for %%V in (313 314 312 311 310) do if not defined PY_EXE if exist "%LOCALAPPDATA%\Programs\Python\Python%%V\python.exe" call :check_python "%LOCALAPPDATA%\Programs\Python\Python%%V\python.exe"
if defined PY_EXE exit /b 0
for /f "delims=" %%P in ('py -3 -c "import tkinter; import sys; assert sys.version_info ^>= ^(3,10^); print(sys.executable)" 2^>nul') do set "PY_EXE=%%P"
if defined PY_EXE exit /b 0
for /f "delims=" %%P in ('where python.exe 2^>nul ^| findstr /V /I /L "WindowsApps"') do if not defined PY_EXE call :check_python "%%P"
exit /b 0

:check_python
"%~1" -c "import sys, tkinter; assert sys.version_info >= (3,10)" >nul 2>nul
if not errorlevel 1 set "PY_EXE=%~1"
exit /b 0

:no_python
echo.
echo Could not install or locate Python. Install Python 3.13 from:
echo https://www.python.org/downloads/windows/
echo Keep the Tcl/Tk and pip features enabled, then run this launcher again.
pause
exit /b 1

:failed
echo.
echo Setup failed. Check the error above and your internet connection.
echo If the private environment is broken, remove only this folder and retry:
echo %ENV%
pause
exit /b 1

:cancelled
echo Setup cancelled. No app was started.
pause
exit /b 1
