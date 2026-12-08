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
echo   SmartBooking - Servidor
echo ============================================================
echo.

REM ---------- Registro de lo que va pasando ----------
> "ultimo_arranque.txt" echo SmartBooking - registro del servidor
>> "ultimo_arranque.txt" echo Fecha: %DATE% %TIME%
>> "ultimo_arranque.txt" echo PC: %COMPUTERNAME%   Usuario de Windows: %USERNAME%

REM ---------- 0) El servidor ya esta encendido en otra ventana? ----------
call :puerto_ocupado
if not errorlevel 1 goto ya_encendido

REM ---------- 1) Entorno virtual (se prepara solo la primera vez) ----------
if not exist "venv\Scripts\python.exe" goto preparar_entorno
call :probar_venv
if exist "venv\Scripts\python.exe" goto preparar_base

:preparar_entorno
echo Primera ejecucion: se prepara todo solo. Solo pasa una vez.
echo Necesita internet y puede tardar unos minutos.
echo.

call :buscar_python
if not defined PYEXE goto sin_python
if not exist "requirements.txt" goto error_sin_requirements
call :log "Python: %PYEXE% %PYARG%"

echo [1/3] Preparando el programa de Python...
"%PYEXE%" %PYARG% -m venv venv
if errorlevel 1 goto error_venv

echo [2/3] Instalando lo que necesita...
"venv\Scripts\python.exe" -m pip install --upgrade pip
"venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto error_pip

:preparar_base
echo [3/3] Preparando la base de datos y los datos de ejemplo...
"venv\Scripts\python.exe" manage.py migrate
"venv\Scripts\python.exe" manage.py seed_data
call :log "Base de datos y datos de ejemplo listos"
echo.

:servidor
echo ============================================================
echo   SERVIDOR ENCENDIDO
echo ============================================================
echo.
echo   DEJA ESTA VENTANA ABIERTA mientras mostras la app.
echo.
echo   Para apagarlo: cerra esta ventana.
echo ============================================================
echo.
call :log "Servidor escuchando en el puerto 8000"
"venv\Scripts\python.exe" manage.py runserver 0.0.0.0:8000
echo.
echo El servidor se detuvo. Ya podes cerrar esta ventana.
pause
exit /b 0

:ya_encendido
echo.
echo   El servidor YA ESTA ENCENDIDO en otra ventana.
echo   No hace falta abrir otra.
echo.
echo   Si la app no conecta: cerra esa otra ventana negra
echo   y volve a hacer doble clic en este archivo.
echo.
pause
exit /b 0

REM ============================================================
REM  Apoyo
REM ============================================================

REM Busca un Python utilizable: py, python, o la ruta de una
REM instalacion normal. Deja el resultado en PYEXE / PYARG.
:buscar_python
set "PYEXE="
set "PYARG="
py -3 --version >nul 2>&1
if not errorlevel 1 (
    set "PYEXE=py"
    set "PYARG=-3"
)
if defined PYEXE exit /b 0
python --version >nul 2>&1
if not errorlevel 1 set "PYEXE=python"
if defined PYEXE exit /b 0
for /d %%D in ("%LOCALAPPDATA%\Programs\Python\Python3*") do if not defined PYEXE if exist "%%D\python.exe" set "PYEXE=%%D\python.exe"
if defined PYEXE exit /b 0
for /d %%D in ("%ProgramFiles%\Python3*") do if not defined PYEXE if exist "%%D\python.exe" set "PYEXE=%%D\python.exe"
if defined PYEXE exit /b 0
for /d %%D in ("C:\Python3*") do if not defined PYEXE if exist "%%D\python.exe" set "PYEXE=%%D\python.exe"
exit /b 0

REM El entorno virtual existe pero puede estar roto (creado en otra PC
REM o con otra version de Python). Si no funciona, se borra.
:probar_venv
"venv\Scripts\python.exe" -c "print(1)" >nul 2>&1
if not errorlevel 1 exit /b 0
echo.
echo El entorno que habia no funciona en esta PC. Se prepara de nuevo.
echo.
rmdir /s /q venv
exit /b 0

REM El puerto 8000 esta ocupado?  0 = si  1 = no
:puerto_ocupado
powershell -NoProfile -Command "try{ $c=New-Object Net.Sockets.TcpClient; $c.Connect('127.0.0.1',8000); $c.Close(); exit 0 }catch{ exit 1 }" >nul 2>&1
exit /b %errorlevel%

REM Anota una linea en ultimo_arranque.txt
:log
>> "ultimo_arranque.txt" echo   %~1
exit /b 0

REM ============================================================
REM  Errores
REM ============================================================
:sin_python
echo.
echo ERROR: no se encontro Python en esta PC.
echo.
echo Que hacer:
echo   1. Instala Python desde https://www.python.org/downloads/
echo   2. Al instalar, MARCA la casilla "Add python.exe to PATH".
echo   3. Volve a hacer doble clic en este archivo.
echo.
echo   Si no podes instalarlo, avisale al profesor.
echo.
pause
exit /b 1

:error_sin_requirements
echo.
echo ERROR: falta el archivo requirements.txt en esta carpeta.
echo   Estas ejecutando este archivo en la carpeta correcta?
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
