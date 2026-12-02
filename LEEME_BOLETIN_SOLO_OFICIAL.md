# Corrección definitiva: boletines solo para docentes oficiales

**Objetivo:** un docente que imparte asignaturas, pero NO figura como encargado oficial
de la sección en `section_homeroom_teachers`, NO puede abrir boletines de períodos
ni el boletín final. Conserva las hojas de sus propias materias.

## Qué modifica

- `app/grading.py`: lista de secciones SOLO oficiales y bloqueo 403 en la ruta
  `/grading/reports/section/<id>` para profesores sin encargaduría de esa sección.
  La comprobación se hace en el servidor en cada petición.
- `app/__init__.py` y `app/templates/base.html`: el enlace «Reportes y boletines»
  solo aparece a docentes con alguna sección oficial.
- `tests/test_docentes_boletin_completo.py`: 7 pruebas de permisos actualizadas.
- `tests/test_technical_ra.py`: el docente técnico de la prueba queda nombrado
  oficialmente encargado de su sección para que pueda consultar su propio boletín
  durante esa prueba. No se cambia código de notas técnicas.

**NO toca la base de datos ni las tablas existentes** y no crea usuarios o matrículas.

## Instalación desde PowerShell (en politecnico_calificaciones)

1. Detén Flask con Ctrl+C.
2. Guarda una copia de seguridad de la carpeta del proyecto y de la base de datos.
3. Extrae este ZIP dentro de `politecnico_calificaciones`, manteniendo el contenido
   dentro de `scripts/`. No ejecutes pytest desde la carpeta extraída.
4. Comprueba:
   `.\.venv\Scripts\python.exe scripts\instalar_acceso_exclusivo_boletines.py`
5. Si muestra `VERIFICACIÓN CORRECTA`, aplica:
   `.\.venv\Scripts\python.exe scripts\instalar_acceso_exclusivo_boletines.py --aplicar`
6. Verifica las pruebas relevantes:
   `.\.venv\Scripts\python.exe -m pytest -q tests\test_docentes_boletin_completo.py tests\test_technical_ra.py`
7. Verifica todo:
   `.\.venv\Scripts\python.exe -m pytest -q tests`
8. Inicia:
   `.\.venv\Scripts\python.exe run.py`

El instalador crea una copia de cada archivo sustituido bajo
`respaldos_boletin_docente_exclusivo/<fecha>/`.

## Prueba manual obligatoria

- Docente oficial de 3.º A: acceso a boletín completo de 3.º A.
- El MISMO docente, si también imparte Matemática en 3.º B, NO puede abrir
  el boletín de 3.º B, ni seleccionarlo desde el menú.
- Docente que solo imparte Matemática en 3.º B: puede editar su materia,
  pero NO puede entrar a «Reportes y boletines» ni abrir un boletín por URL.
- Administrador, Director, Secretaría Docente: se mantienen sus permisos.

Si el instalador indica `VERIFICACIÓN FALLIDA` no intentes reemplazar manualmente
los archivos: comparte el mensaje y la versión actualizada del ZIP del proyecto.
