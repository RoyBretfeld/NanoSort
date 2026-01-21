@echo off
title NanoSort AI v1.0 Launcher
echo ==========================================
echo    NanoSort AI v1.0 - Wird gestartet...
echo ==========================================
echo.
python src/gui/app.py
if %ERRORLEVEL% NEQ 0 (
    echo.
    echo ❌ Ein Fehler ist aufgetreten!
    echo Bitte sicherstellen, dass Python installiert ist.
    echo.
    pause
)
