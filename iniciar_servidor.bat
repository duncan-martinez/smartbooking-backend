@echo off
setlocal EnableExtensions
REM ============================================================
REM  SmartBooking - Inicia el servidor Django (backend)
REM  Uso: doble clic en este archivo. Dejar la ventana ABIERTA.
REM  La PRIMERA vez prepara todo solo: venv, dependencias y base.
REM ============================================================
cd /d "%~dp0"
title SmartBooking - Servidor Django

echo ============================================================
echo   SmartBooking - Backend Django
echo ============================================================
echo.

REM ---------- 1) Si ya existe el entorno virtual, ir directo al servidor ----------
if exist "venv\Scripts\python.exe" goto servidor

echo Primera ejecucion: preparando el entorno. Solo se hace una vez.
echo Necesita INTERNET y puede tardar unos minutos.
echo.

set "PYCMD="
py -3 --version >nul 2>&1
if not errorlevel 1 set "PYCMD=py -3"
if defined PYCMD goto crear_venv
python --version >nul 2>&1
if errorlevel 1 goto sin_python
set "PYCMD=python"

:crear_venv
echo [1/3] Creando entorno virtual...
%PYCMD% -m venv venv
if errorlevel 1 goto error_venv

echo [2/3] Instalando dependencias...
"venv\Scripts\python.exe" -m pip install --upgrade pip
"venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto error_pip

echo [3/3] Preparando la base de datos y datos de ejemplo...
"venv\Scripts\python.exe" manage.py migrate
"venv\Scripts\python.exe" manage.py seed_data
echo.
echo Entorno listo.
echo.

:servidor
echo Iniciando servidor en http://127.0.0.1:8000
echo El emulador Android lo ve como http://10.0.2.2:8000
echo.
echo DEJA ESTA VENTANA ABIERTA mientras mostras la app.
echo Para detener el servidor: cerra esta ventana o apreta Ctrl+C.
echo ============================================================
echo.
"venv\Scripts\python.exe" manage.py runserver 0.0.0.0:8000
echo.
echo El servidor se detuvo.
pause
exit /b 0

:sin_python
echo.
echo ERROR: No se encontro Python instalado.
echo Instala Python 3.12 desde https://www.python.org/downloads/
echo IMPORTANTE: al instalar, marca la casilla "Add Python to PATH".
echo Luego volve a ejecutar este archivo.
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
echo ERROR instalando las dependencias. Revisa tu conexion a internet.
echo.
pause
exit /b 1
