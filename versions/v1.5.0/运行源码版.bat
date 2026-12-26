@echo off
cd /d "%~dp0"
python -c "import PySide6, mutagen, zhconv" >nul 2>nul
if errorlevel 1 python -m pip install -r requirements.txt
python app.py
if errorlevel 1 pause