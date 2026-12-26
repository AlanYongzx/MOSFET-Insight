@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  py -3 -m venv .venv || goto fail
)
.venv\Scripts\python.exe -c "import flask,pymupdf,waitress,xlsxwriter,numpy,scipy,openpyxl,PIL,tesserocr" 2>nul
if errorlevel 1 (
  .venv\Scripts\python.exe -m pip install -r requirements.txt || goto fail
)
.venv\Scripts\python.exe start3.py
if not errorlevel 1 exit /b 0
:fail
echo Check Python, network and the error above. Your library is in data310.
pause
exit /b 1
