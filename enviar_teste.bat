@echo off
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (python enviar_teste.py) else (py enviar_teste.py)
echo.
pause
