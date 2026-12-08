# smartbooking-backend

API REST del proyecto **SmartBooking** (Django + SQLite, sin Django REST Framework).

> **IMPORTANTE:** este proyecto es **Python / Django**. **NO se abre con Android
> Studio** y **no** es la app Android. Android Studio solo sirve para la app, que
> está en la otra carpeta: `smartbooking-app`. Aca alcanza con un **doble clic**
> en `iniciar_servidor.bat` desde el Explorador de Windows.

> **DEMO COMPLETA (backend + app):** en la carpeta de arriba, `RONI`, hay un
> lanzador llamado **`DEMO_SmartBooking.bat`** que con un solo doble clic levanta
> este servidor, enciende el emulador Android, instala la app y la abre.
> Ver `RONI/GUIA_DEMO.md`.

> **Nota sobre la carpeta `app/`:** este repositorio arrastra por error los
> archivos de una **plantilla Android** (`app/`, `gradlew`, `build.gradle.kts`,
> `.idea/`, etc.). **No se usan** para nada: el backend funciona solo con
> `manage.py`, `core/` y `smartbooking_project/`. La app real está en
> `RONI/smartbooking-app`.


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

La ventana negra debe quedar **abierta** durante toda la demo: mientras este
abierta, el backend responde. Si se cierra, la app deja de traer datos.

Para detener el servidor: cerrar la ventana o `Ctrl+C`.

Si la ventana se cerrara sola o mostrara un error, el `.bat` ahora termina
siempre con una pausa, para que el mensaje quede visible en pantalla.

## Endpoints

| Método | Ruta | Descripción |
|--------|------|-------------|
| GET  | `/api/servicios/` | Lista de servicios |
| GET  | `/api/turnos/`    | Lista de turnos |
| POST | `/api/turnos/`    | Crea un turno reservado |

Panel de administración: **http://127.0.0.1:8000/admin/** (usuario `admin` / contraseña `admin12345`).

## Conexión desde la app Android

La app elige sola la dirección del backend. El script `iniciar_app.bat` del repo
`smartbooking-app` se encarga de todo:

- **Emulador**: la app usa `http://10.0.2.2:8000/` (10.0.2.2 = el localhost del PC
  visto desde el emulador).
- **Celular físico por cable USB**: la app usa `http://127.0.0.1:8000/` y el script
  ejecuta `adb reverse tcp:8000 tcp:8000`. Así el celular llega al backend por el
  cable, sin depender de la red WiFi ni del firewall de Windows.
- **Celular por WiFi** (solo si no se usa el cable): habría que poner la IP LAN del
  PC, ej. `http://192.168.1.6:8000/`, en `ApiClient.java`. Con el cable no hace falta.

El servidor escucha en `0.0.0.0:8000` justamente para que el emulador o el celular
puedan llegar a él.

## Si algo falla al crear el entorno

Ejecutar **`recrear_venv.bat`** (reconstruye manualmente el entorno virtual e instala dependencias).
