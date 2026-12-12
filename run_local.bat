@echo off
title ManishEdupath_Platform — Local HTTP Server
echo ================================================================
echo   Starting ManishEdupath_Platform Local HTTP Server...
echo   Browser will open automatically at http://127.0.0.1:5000
echo ================================================================
if not exist venv (
    echo Creating Python virtual environment...
    python -m venv venv
)
call venv\Scripts\activate
pip install -r requirements.txt
if not exist .env copy .env.example .env
python app.py
pause
