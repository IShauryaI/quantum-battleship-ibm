@echo off
REM Set up and start the game server on http://localhost:5001
cd /d "%~dp0"
if not exist venv python -m venv venv
call venv\Scripts\activate
pip install -q -r requirements.txt
python app.py
