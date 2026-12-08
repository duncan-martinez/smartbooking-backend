@echo off
setlocal EnableExtensions
REM ============================================================
REM  SmartBooking - Recrea el entorno virtual e instala todo.
REM  Uso SOLO si el venv falla o no existe en esta maquina.
REM  Requiere tener Python instalado, version 3.12.
REM ============================================================
cd /d "%~dp0"
title SmartBooking - Recrear entorno

echo ============================================================
echo   SmartBooking - Recrear entorno virtual
echo ============================================================
echo.

python --version >nul 2>&1
if errorlevel 1 goto sin_python

echo [1/3] Creando entorno virtual...
python -m venv venv
if errorlevel 1 goto error_venv

echo [2/3] Instalando dependencias...
"venv\Scripts\python.exe" -m pip install --upgrade pip
"venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto error_pip

echo [3/3] Aplicando migraciones y datos de ejemplo...
"venv\Scripts\python.exe" manage.py migrate
"venv\Scripts\python.exe" manage.py seed_data

echo.
echo Listo. Ahora podes ejecutar iniciar_servidor.bat
echo.
pause
exit /b 0

:sin_python
echo.
echo ERROR: No se encontro Python instalado.
echo Instala Python 3.12 y marca "Add Python to PATH".
echo.
pause
exit /b 1

:error_venv
echo.
echo ERROR al crear el entorno virtual.
echo.
pause
exit /b 1

:error_pip
echo.
echo ERROR instalando las dependencias.
echo.
pause
exit /b 1
