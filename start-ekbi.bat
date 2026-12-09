@echo off
REM ============================================================================
REM  EKBI - Windows starter
REM  Double-click this file. The first run installs the requirements (1-2 min),
REM  creates the sample database, starts the app and opens your browser.
REM ============================================================================
cd /d "%~dp0"

where python >nul 2>nul
if errorlevel 1 (
  echo.
  echo Python 3.11 or newer is required but was not found.
  echo Install it from https://www.python.org/downloads/ and tick "Add to PATH".
  echo.
  pause
  exit /b 1
)

if not exist venv (
  echo Creating a virtual environment...
  python -m venv venv
)

call venv\Scripts\activate.bat

echo Installing requirements...
python -m pip install --upgrade pip >nul 2>nul
pip install -r requirements.txt

if not exist ekbi.db (
  echo Creating the sample database...
  python database\seed\seed_all.py
)

echo.
echo Starting EKBI at http://127.0.0.1:5000
echo Sign in with: aisha.kamal@kamal.co.za / KamalAdmin@2026
echo (or click "Sign in as demo Administrator" on the login page)
echo Press Ctrl+C in this window to stop the server.
echo.

start "" http://127.0.0.1:5000
python backend\run.py

pause
