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
>> "ultimo_arranque.txt" echo API esperada: v3 (comprobacion en /api/health/)

REM ---------- 0) Que hay en el puerto 8000? ----------
REM   - Nada: seguimos normal.
REM   - El backend NUEVO (/api/health/ responde): ya esta encendido.
REM   - Un backend VIEJO (sin /api/health/ pero con /api/servicios/): hay que
REM     cerrarlo, porque si no la app nueva recibe 404 al iniciar sesion.
call :puerto_ocupado
if errorlevel 1 goto preparar

call :api_responde "api/health/"
if not errorlevel 1 goto ya_encendido

call :api_responde "api/servicios/"
if not errorlevel 1 goto servidor_viejo

goto puerto_ocupado_por_otro

REM ---------- 1) Entorno virtual (se prepara solo la primera vez) ----------
:preparar
if not exist "venv\Scripts\python.exe" goto preparar_entorno
call :probar_venv
if not exist "venv\Scripts\python.exe" goto preparar_entorno
call :verificar_dependencias
if errorlevel 1 goto error_pip
goto preparar_base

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
call :instalar_dependencias
if errorlevel 1 goto error_pip
call :log "Dependencias instaladas"
goto preparar_base

REM El entorno ya existia: puede ser viejo y no tener Django REST Framework.
REM Si falta algo, se instala sin borrar el entorno.
:verificar_dependencias
"venv\Scripts\python.exe" -c "import django, rest_framework, rest_framework_simplejwt" >nul 2>&1
if not errorlevel 1 (
    call :log "Dependencias OK"
    exit /b 0
)
echo.
echo   El entorno de Python quedo viejo: le faltan programas que el
echo   servidor necesita. Se instalan ahora (necesita internet).
echo.
call :instalar_dependencias
if errorlevel 1 exit /b 1
"venv\Scripts\python.exe" -c "import django, rest_framework, rest_framework_simplejwt" >nul 2>&1
if errorlevel 1 exit /b 1
call :log "Dependencias actualizadas"
exit /b 0

:instalar_dependencias
if not exist "requirements.txt" exit /b 1
echo [2/3] Instalando lo que necesita...
"venv\Scripts\python.exe" -m pip install --upgrade pip >nul 2>&1
"venv\Scripts\python.exe" -m pip install -r requirements.txt
exit /b %errorlevel%

:preparar_base
echo [3/3] Preparando la base de datos y los datos de ejemplo...
"venv\Scripts\python.exe" manage.py migrate --noinput
if errorlevel 1 goto error_migrate
"venv\Scripts\python.exe" manage.py seed_data
if errorlevel 1 goto error_seed
"venv\Scripts\python.exe" manage.py check >nul 2>&1
if errorlevel 1 goto error_check
call :log "Base de datos y datos de ejemplo listos (admin / admin12345)"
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
echo   El servidor YA ESTA ENCENDIDO y es la version nueva.
echo   No hace falta abrir otra ventana.
echo.
echo   Podes usar la app directamente.
echo   Si igual no conecta: cerra esa otra ventana negra y volve
echo   a hacer doble clic en este archivo.
echo.
pause
exit /b 0

:servidor_viejo
echo.
echo ============================================================
echo   ATENCION: HAY UN SERVIDOR VIEJO ENCENDIDO
echo ============================================================
echo.
echo   En el puerto 8000 esta respondiendo una version ANTERIOR del
echo   backend (no tiene /api/health/). Con ese servidor la app nueva
echo   va a fallar al iniciar sesion con "404 Not Found".
echo.
echo   Que hacer:
echo     1. Busca la otra ventana negra del servidor y cerrala
echo        (o apreta Ctrl+C en esa ventana).
echo     2. Volve a hacer doble clic en este archivo.
echo.
call :log "ERROR: habia un servidor viejo en el puerto 8000"
pause
exit /b 1

:puerto_ocupado_por_otro
echo.
echo   ATENCION: el puerto 8000 esta ocupado por otro programa.
echo   El servidor no puede arrancar asi.
echo.
echo   Que hacer:
echo     1. Cerca otros programas que usen el puerto 8000.
echo     2. Volve a hacer doble clic en este archivo.
echo.
pause
exit /b 1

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

REM Responde una ruta de la API?  0 = si  1 = no
REM Uso: call :api_responde "api/health/"
:api_responde
powershell -NoProfile -Command "$ProgressPreference='SilentlyContinue'; try{ $r=Invoke-WebRequest -Uri 'http://127.0.0.1:8000/%~1' -TimeoutSec 5 -UseBasicParsing; if($r.StatusCode -eq 200){exit 0}else{exit 1} }catch{ exit 1 }" >nul 2>&1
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

:error_migrate
echo.
echo ERROR preparando la base de datos (migrate).
echo.
echo   Lo que paso quedo anotado arriba y en ultimo_arranque.txt
echo   Si el mensaje dice "database is locked", cerra las otras
echo   ventanas del servidor y volve a intentar.
echo.
pause
exit /b 1

:error_seed
echo.
echo ERROR cargando los datos de ejemplo (seed_data).
echo.
echo   Sin estos datos no se puede entrar con admin / admin12345.
echo   Proba de nuevo; si sigue, avisale al profesor.
echo.
pause
exit /b 1

:error_check
echo.
echo ERROR: el proyecto Django tiene un problema (manage.py check).
echo.
echo   Corre manualmente en esta carpeta:
echo      venv\Scripts\python.exe manage.py check
echo   y mostra el mensaje que aparece.
echo.
pause
exit /b 1
