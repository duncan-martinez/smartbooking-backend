# smartbooking-backend

API REST del proyecto **SmartBooking** (Django + Django REST Framework + SQLite,
con autenticación por JWT).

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
   **http://127.0.0.1:8000/api/health/** (debería verse un JSON con `"status": "ok"`).

La ventana negra debe quedar **abierta** durante toda la demo: mientras este
abierta, el backend responde. Si se cierra, la app deja de traer datos.

Para detener el servidor: cerrar la ventana o `Ctrl+C`.

Si la ventana se cerrara sola o mostrara un error, el `.bat` ahora termina
siempre con una pausa, para que el mensaje quede visible en pantalla.

## Endpoints

La ruta base es `http://127.0.0.1:8000/api/`.

| Método | Ruta | Qué hace | ¿Pide token? |
|--------|------|----------|--------------|
| GET  | `/api/health/` | Estado del servidor (versión de la API, rutas, base) | No |
| GET  | `/api/servicios/` | Lista de servicios | No |
| GET  | `/api/turnos/` | Lista de turnos (ruta que usa el APK anterior) | No |
| POST | `/api/auth/login/` | Inicia sesión y devuelve `access` + `refresh` | No |
| POST | `/api/auth/register/` | Crea un usuario cliente | No |
| POST | `/api/auth/refresh/` | Renueva el `access` | No |
| POST | `/api/auth/logout/` | Anula el `refresh` | Sí |
| GET/PUT/PATCH | `/api/perfil/` | Perfil del usuario logueado | Sí |
| GET/POST | `/api/reservas/` | Reservas (el cliente ve solo las suyas) | Sí |
| GET/PATCH | `/api/usuarios/` | Administración de usuarios (solo admin) | Sí |
| GET  | `/api/v2/servicios/` | Servicios activos (los usa la app Android) | Sí |
| GET  | `/api/v2/disponibilidad/?fecha=&servicio=` | Horarios libres para un día y servicio | Sí |
| GET/POST | `/api/v2/turnos/` | Lista / crea turnos (el cliente ve solo los suyos) | Sí |
| GET/PATCH/DELETE | `/api/v2/turnos/{id}/` | Ver, reprogramar o cancelar un turno | Sí |
| GET  | `/api/v2/mis-turnos/` | Turnos del usuario logueado | Sí |

Las rutas `/api/v2/...` aceptan **tanto** el token propio (`Authorization: Token ...`)
**como** el `access` JWT que devuelve `/api/auth/login/`
(`Authorization: Bearer ...`), que es el que usa la app Android. Así la app no
necesita un segundo login para consultar servicios, disponibilidad o turnos.

### Usuarios de la demo

| Usuario | Clave | Rol |
|---------|-------|-----|
| `admin` | `admin12345` | Administrador |
| `cliente` | `cliente12345` | Cliente |

`seed_data` **restablece estas claves en cada arranque**, así la demo siempre se
puede probar con las mismas credenciales.

Panel de administración: **http://127.0.0.1:8000/admin/** (usuario `admin` /
contraseña `admin12345`).

## Comprobar que el servidor es el nuevo

Abrir en el navegador **http://127.0.0.1:8000/api/health/**. Debe verse un JSON
que empieza con `{"status": "ok", "servicio": "SmartBooking", "api_version": "3" ...}`.

- Si responde `200` con ese JSON: es el backend **nuevo**.
- Si da `404`: en el puerto 8000 quedó encendido el backend **viejo**. Cerrar esa
  ventana y volver a ejecutar `iniciar_servidor.bat`.

## La base de datos no se versiona

`db.sqlite3` **no** está en el repositorio: es un archivo local que cambia cada
vez que se usa la app. Se crea solo con `migrate` + `seed_data` (lo hace
`iniciar_servidor.bat`). Si querés empezar de cero, cerrá el servidor, borrá
`db.sqlite3` y volvé a ejecutar el `.bat`.

## Si después de `git pull` el login devuelve 404

Pasa cuando el APK nuevo se conecta a un servidor viejo (el que solo tenía
`/api/v2/auth/login/`). Solución:

1. Cerrar **todas** las ventanas negras del servidor.
2. Ejecutar `iniciar_servidor.bat` otra vez.
3. Verificar `http://127.0.0.1:8000/api/health/` antes de abrir la app.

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
