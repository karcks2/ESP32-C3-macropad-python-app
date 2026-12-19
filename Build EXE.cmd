@echo off
setlocal
cd /d "%~dp0"
set "PY=%LOCALAPPDATA%\MacroPad\venv\Scripts\python.exe"
if not exist "%PY%" (
  echo Run Start MacroPad.cmd first to set up Python.
  pause
  exit /b 1
)
"%PY%" -m pip install "pyinstaller>=6.11,<7" -r requirements.txt
if errorlevel 1 goto fail
"%PY%" -m unittest discover -s tests -v
if errorlevel 1 goto fail
"%PY%" -m PyInstaller --noconfirm --clean --onefile --windowed --name MacroPad --hidden-import pynput.keyboard._win32 --hidden-import pynput.mouse._win32 macropad.py
if errorlevel 1 goto fail
echo Finished: dist\MacroPad.exe
pause
exit /b 0
:fail
echo Build failed. See the error above.
pause
exit /b 1
