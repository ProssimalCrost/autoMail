@echo off
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (python envio_locaweb.py) else (py envio_locaweb.py)
echo.
pause
