@echo off
REM ============================================================
REM  SmartBooking - Inicia el servidor Django (backend)
REM  Doble clic para arrancar. Dejar esta ventana abierta.
REM ============================================================
cd /d "%~dp0"

echo Iniciando servidor SmartBooking en http://localhost:8000 ...
echo (El emulador Android lo vera como http://10.0.2.2:8000)
echo.
echo Deja esta ventana ABIERTA mientras mostras la app.
echo Para detener el servidor, cerra esta ventana o apreta Ctrl+C.
echo.

".\venv\Scripts\python.exe" manage.py runserver 0.0.0.0:8000

pause
