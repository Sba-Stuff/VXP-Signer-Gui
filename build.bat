@echo off
setlocal
title VXP Signer — Build

echo ============================================
echo   VXP Signer  ^|  building standalone exe
echo ============================================
echo.

python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python not found on PATH. Install Python 3.10+ first.
    pause & exit /b 1
)

echo [1/2] Installing dependencies (pyinstaller, tkinterdnd2)...
python -m pip install --upgrade --quiet pyinstaller tkinterdnd2
if errorlevel 1 ( echo [ERROR] pip failed. & pause & exit /b 1 )

echo [2/2] Building single-file exe...
pyinstaller --noconfirm --clean --onefile --windowed ^
    --name VXPSigner ^
    --collect-all tkinterdnd2 ^
    --icon=vxpsigner.ico ^
    vxpsigner_gui.py
if errorlevel 1 ( echo [ERROR] PyInstaller failed. & pause & exit /b 1 )

echo.
echo [OK] Done  -^>  dist\VXPSigner.exe
echo      Copy that single file anywhere; no Python needed.
pause