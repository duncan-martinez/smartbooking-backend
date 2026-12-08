# smartbooking-backend

API REST del proyecto **SmartBooking** (Django + SQLite, sin Django REST Framework).

## Requisitos

- **Python 3.12** instalado (marcar **"Add Python to PATH"** al instalar).
- Conexión a internet **solo la primera vez** (para bajar dependencias).

## Cómo ejecutarlo (2 pasos)

1. Doble clic en **`iniciar_servidor.bat`**.
   - La **primera vez** se instala solo: crea el entorno virtual, instala
     dependencias y prepara la base de datos. Puede tardar unos minutos.
   - Las siguientes veces arranca directo.
2. Probar que responde: abrir en el navegador
   **http://127.0.0.1:8000/api/servicios/** (debería verse un JSON con servicios).

Para detener el servidor: cerrar la ventana o `Ctrl+C`.

## Endpoints

| Método | Ruta | Descripción |
|--------|------|-------------|
| GET  | `/api/servicios/` | Lista de servicios |
| GET  | `/api/turnos/`    | Lista de turnos |
| POST | `/api/turnos/`    | Crea un turno reservado |

Panel de administración: **http://127.0.0.1:8000/admin/** (usuario `admin` / contraseña `admin12345`).

## Conexión desde la app Android

- **Emulador**: la app usa `http://10.0.2.2:8000/` (10.0.2.2 = el localhost del PC visto desde el emulador).
- **Celular físico por cable USB**: ejecutar `adb reverse tcp:8000 tcp:8000` y poner
  `BASE_URL = "http://127.0.0.1:8000/"` en `api/ApiClient.java`.
- **Celular físico por Wi-Fi**: usar la IP LAN de la PC, ej. `http://192.168.1.6:8000/`.

## Si algo falla al crear el entorno

Ejecutar **`recrear_venv.bat`** (reconstruye manualmente el entorno virtual e instala dependencias).
