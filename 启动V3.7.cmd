@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" py -3.14 -m venv .venv || goto fail
if not exist ".venv\ready37" (
  .venv\Scripts\python.exe -m pip install -r requirements.txt || goto fail
  echo ok> .venv\ready37
)
.venv\Scripts\python.exe launcher.py
exit /b %errorlevel%
:fail
pause
exit /b 1
