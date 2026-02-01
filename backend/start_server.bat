@echo off
cd /d "%~dp0"
echo.
echo ============================================
echo   KPMG Market Analysis - Backend Server
echo ============================================
echo.
echo Demarrage du serveur...
echo Repertoire: %CD%
echo.
.\env_market\Scripts\python.exe main.py
if %ERRORLEVEL% NEQ 0 (
    echo.
    echo Erreur lors du demarrage!
    pause
)

