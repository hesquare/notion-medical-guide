@echo off
set PYTHON=C:\Users\hesqu\AppData\Local\Programs\Python\Python312\python.exe
"%PYTHON%" -m pip install flask requests -q
cd /d "%~dp0"
"%PYTHON%" app.py
pause