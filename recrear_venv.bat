@echo off
REM ============================================================
REM  Recrea el entorno virtual (venv) e instala dependencias.
REM  Uso SOLO si el venv falla o no existe en esta maquina.
REM  Requiere tener Python instalado (3.12).
REM ============================================================
cd /d "%~dp0"

echo [1/3] Creando entorno virtual...
python -m venv venv
if errorlevel 1 (
    echo ERROR: no se encontro Python. Instala Python 3.12 y volve a intentar.
    pause
    exit /b 1
)

echo [2/3] Instalando dependencias...
venv\Scripts\python.exe -m pip install --upgrade pip
venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 (
    echo ERROR: fallo la instalacion de dependencias.
    pause
    exit /b 1
)

echo [3/3] Aplicando migraciones y datos de ejemplo...
venv\Scripts\python.exe manage.py migrate
venv\Scripts\python.exe manage.py seed_data

echo.
echo Listo. Ahora podes ejecutar iniciar_servidor.bat
pause
