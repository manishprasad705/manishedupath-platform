@echo off
title ManishEdupath_Platform — Local HTTP Check Details
if exist venv\Scripts\activate (
    call venv\Scripts\activate
)
python check_local.py 5000
echo.
pause
