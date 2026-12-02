# Sistema de Gestión de Calificaciones — Etapa 1

Politécnico Profesor Plinio Martínez, Santiago, República Dominicana.

## Requisitos
Windows 10/11 y Python 3.11 o superior. Conexión a Internet para instalar dependencias y cargar Bootstrap CDN.

## Instalación (PowerShell)
```powershell
cd politecnico_calificaciones
py -m venv .venv
.\.venv\Scripts\Activate.ps1
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```
Si PowerShell bloquea la activación, se puede ejecutar todo con `.\.venv\Scripts\python.exe` en lugar de `py` sin activar el entorno. Si `py` no existe, usar `python`.

## Configuración de clave secreta
Crea `.env` copiando `.env.example`:
```powershell
Copy-Item .env.example .env
```
Genera una clave con:
```powershell
py -c "import secrets; print(secrets.token_hex(32))"
```
Pega el resultado en `SECRET_KEY=` dentro de `.env`. No compartas ni subas `.env` a repositorios.

## Crear tablas y primer administrador
```powershell
.\.venv\Scripts\python.exe -m flask --app run.py init-db
.\.venv\Scripts\python.exe -m flask --app run.py create-admin
```
El segundo comando solicitará usuario, nombre, correo y contraseña dos veces. No aparecerá la contraseña en pantalla. La contraseña debe tener al menos 8 caracteres. No se crea ninguna cuenta por defecto.

## Ejecutar
```powershell
.\.venv\Scripts\python.exe run.py
```
Abre http://127.0.0.1:5000/ en el navegador. Inicia sesión con el administrador recién creado.

## Pruebas
```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

## Estructura
- `app/__init__.py`: configuración, extensiones y comandos CLI.
- `app/models.py`: usuarios y roles.
- `app/auth.py`: inicio/cierre de sesión.
- `app/main.py`: panel y protección de rutas.
- `app/templates/`: HTML y Bootstrap.
- `app/static/`: CSS y futuros recursos institucionales.
- `tests/`: pruebas de autenticación y base de datos.
- `instance/calificaciones.db`: base de datos local (se crea al inicializar).

## Protección de datos
No ejecutar `drop_all()` ni borrar el directorio `instance`. `init-db` crea tablas faltantes, pero NO es un sistema de migraciones; los cambios de esquema posteriores deben hacerse con migraciones versionadas y respaldos. Para producción: HTTPS, `SESSION_COOKIE_SECURE=1`, PostgreSQL, limitación de intentos de login, auditoría, gestión de secretos y servidor WSGI. El servidor de `run.py` es solo para desarrollo local.

## Estado
Etapa 1: inicio de sesión, usuario administrador inicial y estructura de base de datos.
Etapas 2 a 7: pendientes. No hay gestión de notas todavía.
