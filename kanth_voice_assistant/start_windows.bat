@echo off
cd /d %~dp0
if not exist .venv (
  python -m venv .venv
)
call .venv\Scripts\activate
pip install -r requirements.txt
if not exist .env (
  copy .env.example .env
  echo.
  echo Created .env file. Please add your OPENROUTER_API_KEY, then run this file again.
  pause
  exit /b
)
python app.py
pause
