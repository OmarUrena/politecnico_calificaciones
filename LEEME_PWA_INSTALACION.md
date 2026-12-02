# Actualización PWA — Politécnico Profesor Plinio Martínez

## Qué incorpora

Convierte el sistema Flask existente en una aplicación web instalable desde un enlace
(Progressive Web App / PWA), sin Play Store ni App Store:

- Manifiesto instalable con nombre del centro, escudo e íconos de 192 y 512 px.
- Service worker raíz con caché EXCLUSIVA de CSS, JavaScript de instalación, escudo,
  íconos y página pública de "sin conexión".
- **No** se guardan calificaciones, boletines, páginas autenticadas, matrículas,
  fotos privadas, respuestas de formularios ni contraseñas en la caché de la PWA.
- Página `/instalar` con pasos para Android/Chrome e iPhone/Safari.
- Acceso a «Instalar aplicación» desde el encabezado y mejor adaptación móvil,
  especialmente la tabla de calificaciones de estudiantes.
- Cabeceras `Cache-Control: private, no-store` en respuestas dinámicas y `nosniff`.

No cambia los modelos, la base de datos ni el cálculo de notas; conserva
el portal de estudiantes, bitácora, actas y roles vigentes.

## Cómo instalar en Windows

1. **Detén Flask** (Ctrl+C).
2. Haz una copia de seguridad COMPLETA de la carpeta del proyecto, especialmente
   `instance/calificaciones.db` y tu configuración `.env`. No compartas `.env`.
3. Descomprime el ZIP **en la raíz de `politecnico_calificaciones`**. Deben quedar
   allí `pwa_archivos/`, `scripts/instalar_pwa.py` y este LEEME.
   No reemplaza archivos de `app/` al descomprimir: lo hace el instalador tras verificar.
4. En PowerShell, dentro de `politecnico_calificaciones`, **verifica primero**:

   ```powershell
   .\.venv\Scripts\python.exe scripts\instalar_pwa.py
   ```

   Si aparece `VERIFICACIÓN CORRECTA`, aplica la actualización:

   ```powershell
   .\.venv\Scripts\python.exe scripts\instalar_pwa.py --aplicar
   ```

   El instalador rechaza una versión distinta del ZIP que se usó para el desarrollo.
   Si detecta incompatibilidad NO fuerza ningún reemplazo.
   Crea copias de los archivos originales que modifique en `respaldos_pwa/`.
   Es repetible: una segunda ejecución indica que la actualización ya está instalada.

5. Ejecuta las pruebas:

   ```powershell
   .\.venv\Scripts\python.exe -m pytest -q
   ```

6. Para probar **en la computadora** (solo desarrollo):

   ```powershell
   .\.venv\Scripts\python.exe run.py
   ```

   Abre `http://127.0.0.1:5000/instalar`.
   `localhost`/`127.0.0.1` se consideran contexto seguro para pruebas locales en
   navegadores compatibles. Las instrucciones aparecerán aun si el navegador no
   ofrece instalar.

**No ejecutes `init-db`, no borres `instance/`, no subas la base de datos a internet.**

## Cómo se instala en Android o iPhone

**Primero hay que publicar el sistema de manera segura.** `run.py` actual solo escucha
en `127.0.0.1`, y NO es apropiado para exponerlo a internet ni para acceder desde
teléfonos fuera de la computadora. El ZIP NO crea ni incluye un enlace público.

1. Configura hosting que ejecute Python/Flask mediante un servidor WSGI de producción,
   dominio o subdominio institucional, y HTTPS con certificado válido.
2. Asegura el backend: `SECRET_KEY` privada, `SESSION_COOKIE_SECURE=1` en producción,
   controles de acceso, respaldos, actualizaciones y protección contra intentos
   repetidos de acceso. Revisar almacenamiento de estudiantes, privacidad y auditoría.
   Si habrá muchos usuarios concurrentes, evaluar PostgreSQL frente a SQLite.
3. El sistema PWA se instala bajo la **raíz del dominio** (`/`). Si el hosting usa
   una ruta base como `/notas/`, hay que adaptar rutas de manifiesto y service worker.
4. Entrega al alumnado el enlace HTTPS oficial del sistema (sin URL ficticia).
5. Android (Chrome): menú ⋮ > «Instalar aplicación» o «Añadir a pantalla de inicio».
   iPhone (Safari): Compartir > «Añadir a pantalla de inicio» y «Añadir».

Se necesita Internet e inicio de sesión para consultar notas. Este proyecto **no**
ofrece acceso a calificaciones sin conexión, notificaciones push ni publicación
automática en las tiendas.

## Archivos actualizados

- `app/__init__.py`
- `app/templates/base.html`
- `app/templates/student/my_grades.html`
- `app/static/css/style.css`

## Archivos agregados

- `app/pwa.py`
- `app/templates/pwa/install.html`
- `app/static/pwa/manifest.webmanifest`
- `app/static/pwa/sw.js`, `install.js`, `offline.html`
- `app/static/pwa/icon-192.png`, `icon-512.png`, `icon-maskable-512.png`
- `tests/test_pwa.py`

## Revertir

Detén Flask. Restaura los cuatro archivos reemplazados desde la copia de seguridad
de `respaldos_pwa/` de esa instalación. Los nuevos archivos PWA pueden retirarse
después de desregistrar el service worker en el navegador. No se efectuaron
migraciones ni cambios en `instance/calificaciones.db`.

## Verificación realizada

Sobre una copia sin datos reales de `mi proyecto2.zip`:
**87 pruebas aprobadas**, 19 advertencias de deprecación de WTForms no bloqueantes.
Pruebas en navegadores móviles y publicación HTTPS quedan pendientes, porque no
se han proporcionado hosting, certificado ni dominio.
