# Actualización: Roles Director y Secretaría Docente

Sistema de Calificaciones — Politécnico Profesor Plinio Martínez

## Qué permite
Los nuevos roles `director` (Director) y `academic_secretary` (Secretaría Docente)
pueden ver, registrar y editar:
- Estudiantes y docentes (fichas personales).
- Gestión académica: años, grados, secciones, asignaturas, matrículas y firmas.
- Calificaciones académicas, notas MINERD y módulos técnicos por RA.
- Configuración de componentes de evaluación y de valores de RA (si aún no hay notas).
- Boletines por período, boletines finales y actas finales.

Las modificaciones de notas siguen registrando su autor en los historiales existentes.
Los cambios de fichas y matrículas siguen utilizando la bitácora si ya se instaló
la actualización previa Portal de Estudiantes + Bitácora.

### Restricciones que se mantienen
- Crear, editar, desactivar cuentas o cambiar contraseñas desde Administración de usuarios: solo Administrador.
- Abrir la Bitácora administrativa: solo Administrador.
- Eliminar componentes de evaluación: solo Administrador.
- Los tres roles de consulta siguen sin poder guardar.
- Los estudiantes siguen pudiendo consultar solo sus propias calificaciones.

## Instalación (Windows / PowerShell)
1. Haz una copia de seguridad de todo el proyecto y de `instance/calificaciones.db`.
2. Detén Flask con Ctrl+C.
3. Descomprime ESTE ZIP en la raíz de `politecnico_calificaciones`, conservando las carpetas `scripts` y `tests`.
4. Abre PowerShell en la raíz y ejecuta la revisión (NO modifica archivos):

    .\.venv\Scripts\python.exe scripts\instalar_roles_director_secretaria.py

5. Si ves «VERIFICACIÓN CORRECTA», ejecuta:

    .\.venv\Scripts\python.exe scripts\instalar_roles_director_secretaria.py --aplicar

6. Ejecuta las pruebas:

    .\.venv\Scripts\python.exe -m pytest -q

7. Reinicia Flask:

    .\.venv\Scripts\python.exe run.py

8. En Administración de usuarios > Crear usuario, selecciona el nuevo rol
   Director o Secretaría Docente.

## Seguridad de la instalación
- El instalador solo modifica 12 archivos de código/plantillas, con comprobación
  estricta de estructura. Si tu instalación difiere, se detiene antes de escribir.
- Guarda los archivos anteriores en `respaldos_roles_director_secretaria/FECHA_HORA/`.
- No crea tablas, ejecuta migraciones ni toca `.env`, `instance`, SQLite ni contraseñas.
- Se puede ejecutar de nuevo sin duplicar cambios.
- El ZIP contiene solamente instalador, pruebas y este archivo de instrucciones.

Probado en una copia del proyecto ZIP suministrado, junto con la actualización
de Portal de Estudiantes y Bitácora: 81 pruebas superadas, 19 avisos de
deprecación de WTForms no bloqueantes.
