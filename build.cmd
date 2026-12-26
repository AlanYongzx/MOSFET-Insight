@echo off
cd /d "%~dp0"
py -3.14 -m venv .venv || exit /b 1
.venv\Scripts\python.exe -m pip install -r requirements.txt pyinstaller==6.22.3 || exit /b 1
.venv\Scripts\python.exe -m PyInstaller --clean --onedir --hidden-import sicenergy --hidden-import siclog --name MOSFET-Insight --add-data "static;static" --add-data "tessdata;tessdata" --collect-binaries tesserocr --collect-binaries pymupdf --exclude-module pymupdf.layout --exclude-module pymupdf4llm --exclude-module onnxruntime launcher.py || exit /b 1
xcopy datasheets dist\MOSFET-Insight\datasheets\ /E /I /Y
