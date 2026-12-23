@echo off
cd /d "%~dp0"

where py >nul 2>nul
if %errorlevel%==0 (
    py enviar_cv.py
    goto :end
)

where python >nul 2>nul
if %errorlevel%==0 (
    python enviar_cv.py
    goto :end
)

where python3 >nul 2>nul
if %errorlevel%==0 (
    python3 enviar_cv.py
    goto :end
)

echo.
echo No se encontro Python.
echo Instalalo desde: https://www.python.org/downloads/
echo (Marca "Add Python to PATH" durante la instalacion)
echo.
pause

:end