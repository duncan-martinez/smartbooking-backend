@echo off
REM ============================================================
REM  SmartBooking - Inicia el servidor Django (backend)
REM  Doble clic para arrancar. Dejar esta ventana abierta.
REM  La PRIMERA vez se instala solo (crea venv, dependencias y base).
REM ============================================================
cd /d "%~dp0"

REM --- Si no existe el entorno virtual, instalarlo automaticamente ---
if not exist "venv\Scripts\python.exe" (
    echo ============================================================
    echo  Primera ejecucion: preparando el entorno (solo una vez)...
    echo  Esto necesita INTERNET. Puede tardar unos minutos.
    echo ============================================================

    REM Buscar Python (probando 'py' y 'python')
    set "PYCMD="
    py -3 --version >nul 2>&1 && set "PYCMD=py -3"
    if not defined PYCMD (
        python --version >nul 2>&1 && set "PYCMD=python"
    )
    if not defined PYCMD (
        echo.
        echo ERROR: No se encontro Python instalado.
        echo Instala Python 3.12 desde https://www.python.org/downloads/
        echo IMPORTANTE: marca la casilla "Add Python to PATH" al instalar.
        echo Luego volve a ejecutar este archivo.
        pause
        exit /b 1
    )

    echo [1/3] Creando entorno virtual...
    %PYCMD% -m venv venv
    if errorlevel 1 (
        echo ERROR al crear el entorno virtual.
        pause
        exit /b 1
    )

    echo [2/3] Instalando dependencias...
    venv\Scripts\python.exe -m pip install --upgrade pip
    venv\Scripts\python.exe -m pip install -r requirements.txt
    if errorlevel 1 (
        echo ERROR instalando dependencias. Revisa tu conexion a internet.
        pause
        exit /b 1
    )

    echo [3/3] Preparando la base de datos...
    venv\Scripts\python.exe manage.py migrate
    venv\Scripts\python.exe manage.py seed_data
    echo.
    echo Entorno listo. Arrancando servidor...
    echo ============================================================
)

echo Iniciando servidor SmartBooking en http://localhost:8000 ...
echo (El emulador Android lo vera como http://10.0.2.2:8000)
echo.
echo Deja esta ventana ABIERTA mientras mostras la app.
echo Para detener el servidor, cerra esta ventana o apreta Ctrl+C.
echo.

".\venv\Scripts\python.exe" manage.py runserver 0.0.0.0:8000

pause

