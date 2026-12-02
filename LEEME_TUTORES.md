# Actualización: Padre/Madre/Tutor — solo consulta

Sistema de Gestión de Calificaciones del Politécnico Profesor Plinio Martínez
Compatible con `mi proyecto2.zip` y con la actualización PWA previamente instalada.

## Qué incorpora

- Nuevo rol **Padre/Madre/Tutor** en el formulario de usuarios.
- Vínculos familiares autorizados **exclusivamente por un administrador**, desde `Administrar usuarios → Vincular hijos`. Cada tutor puede ver varios hijos y un estudiante puede tener varios tutores.
- Página `Mis hijos y sus calificaciones` con las notas oficiales por período, recuperaciones y módulos técnicos/RA del estudiante vinculado.
- El tutor no puede guardar cambios, consultar fichas generales, entrar a la administración, ver bitácoras ni consultar estudiantes sin vinculación.
- Los vínculos y su revocación se registran en la bitácora administrativa (quién realizó la acción, cuándo y qué relación se modificó).
- Si un administrador cambia una cuenta de tutor a otro rol, se eliminan sus vínculos anteriores. Volver al rol de tutor exige vincular nuevamente a los hijos.
- No crea usuarios ni vínculos automáticamente. Ningún padre/tutor ve notas hasta que el centro confirme su relación y lo autorice.

## Instalar en Windows (PowerShell)

1. **Detén Flask** con Ctrl+C.
2. Haz una copia de seguridad de todo el proyecto y, especialmente, del archivo SQLite (`instance/calificaciones.db`, o la ubicación configurada en tu `.env`/`DATABASE_URL`).
3. Extrae el ZIP **dentro de la carpeta `politecnico_calificaciones`**, manteniendo `scripts` y `tutores_payload`.
4. En PowerShell, desde la raíz del proyecto:

```powershell
.\.venv\Scripts\python.exe scripts\instalar_tutores.py
```

Debe mostrar `VERIFICACIÓN CORRECTA` y cuántos archivos cambiará. Si la verificación falla, **no fuerces la instalación** y comparte el mensaje para adaptar el parche a tu versión.

5. Aplica los cambios (el instalador crea copias de respaldo de los archivos de código modificados):

```powershell
.\.venv\Scripts\python.exe scripts\instalar_tutores.py --aplicar
```

6. Crea **solo la nueva tabla de vínculos**. No afecta usuarios, notas, RA, matrículas ni las tablas ya existentes:

```powershell
.\.venv\Scripts\python.exe -m flask --app run.py init-guardian-links
```

Puedes ejecutar el comando nuevamente sin duplicar tablas ni vínculos. No ejecutes ningún comando que borre o reconstruya la base de datos.

7. Ejecuta las pruebas (usando `tests` evita archivos de pruebas duplicados que hayan quedado en antiguas carpetas de extracción):

```powershell
.\.venv\Scripts\python.exe -m pytest -q tests
```

8. Inicia Flask:

```powershell
.\.venv\Scripts\python.exe run.py
```

## Cómo utilizarlo

1. Inicia sesión con un **administrador**.
2. Ve a `Administrar usuarios → Crear usuario`. Selecciona `Padre/Madre/Tutor`, establece una contraseña segura y guarda.
3. En la lista de usuarios, para esa cuenta, pulsa **Vincular hijos**.
4. Verifica la identidad y autorización del adulto; busca al alumno por nombre o código y pulsa **Vincular**.
5. Si tiene otro hijo, repite el paso anterior. Para retirar el acceso, utiliza **Desvincular**.
6. El tutor inicia sesión con su propia cuenta y abre **Mis hijos y sus calificaciones**. Solo aparecerán los estudiantes expresamente vinculados.

Los estudiantes deben tener ficha y cuenta de estudiante **activas** para aparecer en el portal familiar. Si un hijo no tiene calificaciones registradas, la vista indica que aún no hay resultados. Se conservan los cálculos del portal del estudiante ya existente.

## Privacidad

- No vincules alumnos basándote solo en una coincidencia de apellido. Verifica la autorización familiar según los procedimientos del centro.
- Las páginas de calificaciones envían cabeceras para impedir la caché privada.
- No se incluye la base de datos, ningún archivo `.env`, contraseñas ni datos reales de estudiantes.
- Para acceso fuera del centro y uso PWA, publica el sistema con HTTPS, cuentas individuales y controles de acceso adecuados.
- Los reportes oficiales imprimibles no se habilitan automáticamente para tutores; la primera versión es solo consulta de calificaciones.

## Archivos modificados

El instalador ajusta únicamente `app/models.py`, `app/admin.py`, `app/student_portal.py`, `app/__init__.py` y los archivos HTML de menús/formularios indicados en `tutores_payload/patches.json`.
Añade `app/guardians.py`, `app/templates/guardian/index.html`, `app/templates/admin/guardian_links.html` y `tests/test_guardian_portal.py`.
No reemplaza el PWA, las actas, los boletines, los registros de notas o la configuración del servidor.

**Pruebas:** el instalador y los archivos se validaron estáticamente; ejecuta `pytest` en el entorno del proyecto para confirmar la compatibilidad funcional.
