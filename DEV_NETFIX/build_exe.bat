@echo off
setlocal
cd /d "%~dp0"

if not exist ".venv\Scripts\activate.bat" (
    py -m venv .venv
)
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt
if errorlevel 1 goto :error

pyinstaller --noconfirm --clean --windowed --name DEV_NETFIX --collect-all PySide6 run_dev_netfix.py
if errorlevel 1 goto :error

echo.
echo Build finished. Executable: dist\DEV_NETFIX\DEV_NETFIX.exe
pause
exit /b 0

:error
echo.
echo Build failed. Check the messages above.
pause
exit /b 1
