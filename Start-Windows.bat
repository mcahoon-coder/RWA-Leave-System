@echo off
setlocal
title RWA Leave System
if not exist venv (
  echo [1/3] Creating virtual environment...
  py -3 -m venv venv 2>nul || python -m venv venv
)
echo [2/3] Activating virtual environment...
call venv\Scripts\activate
echo [3/3] Installing requirements (first run may take a minute)...
python -m pip install --upgrade pip >nul
pip install -r requirements.txt
if not exist ".env" (
  copy ".env.example" ".env" >nul
)
echo.
echo ==== RWA Leave System ====
echo Admin:    admin / admin123
echo Employee: jdoe  / password123
echo ==========================
echo.
start "" http://127.0.0.1:5000/login
python app.py
pause
