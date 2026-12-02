# Actualización: boletines completos para docentes

Sistema de Calificaciones — Politécnico Profesor Plinio Martínez.

## ¿Qué cambia?

- Los docentes con una asignación en una sección pueden **consultar el boletín completo** de esa sección, incluidas las materias que imparten otros docentes y sus módulos técnicos/RA.
- Los docentes registrados como encargados de sección también pueden consultar los boletines de esa sección, aunque no tengan una asignación de materia.
- Se habilita el botón **Boletín final definitivo** en `Reportes y boletines` para docentes en sus secciones autorizadas.
- Se mantiene intacta la autorización de edición: un docente **solo puede guardar notas en sus propias asignaciones**.
- No se habilita el acta final para docentes. Tampoco se amplía el acceso de estudiantes, padres/tutores u otros roles.
- No se alteran la base de datos, las calificaciones, los cursos, las matrículas ni los reportes de otros roles.

## Instalación (Windows / PowerShell)

1. Detén Flask (Ctrl+C) y guarda un respaldo del proyecto y de `instance/calificaciones.db`.
2. Descomprime el ZIP **directamente en la raíz** de `politecnico_calificaciones` (no en una subcarpeta). Se añadirán:
   - `scripts/instalar_boletin_docentes.py`
   - `scripts/pruebas_boletin_docentes.py.txt`
3. Dentro de la carpeta del proyecto, verifica la compatibilidad, **sin escribir archivos**:

   .\.venv\Scripts\python.exe scripts\instalar_boletin_docentes.py

4. Si muestra `VERIFICACIÓN CORRECTA`, aplica:

   .\.venv\Scripts\python.exe scripts\instalar_boletin_docentes.py --aplicar

5. Ejecuta las pruebas específicas:

   .\.venv\Scripts\python.exe -m pytest -q tests\test_docentes_boletin_completo.py tests\test_boletin_final.py

6. Ejecuta todas las pruebas:

   .\.venv\Scripts\python.exe -m pytest -q tests

7. Inicia Flask:

   .\.venv\Scripts\python.exe run.py

## Comprobación visual

Accede como un docente que imparta, por ejemplo, Matemática en una sección que también tenga Lengua Española y módulos técnicos. Ve a **Reportes y boletines**, selecciona esa sección y prueba `Ver e imprimir boletines` y `Ver boletín final definitivo`. Deben mostrarse **todas las asignaturas** de la sección. El docente no debe poder editar las notas de otros profesores.

También verifica que ese docente no pueda abrir el boletín de una sección diferente a la que está asignado, y que los demás roles conserven sus permisos.

## Respaldo, límites y seguridad

El instalador comprueba los fragmentos de código esperados antes de cambiar nada, crea copias de los archivos que modifica bajo `respaldos_boletin_docentes/` y puede ejecutarse nuevamente de forma segura. La prueba nueva se crea en `tests/test_docentes_boletin_completo.py` únicamente al aplicar el instalador.

Si alguna pantalla del proyecto fue modificada desde la versión de referencia y no coincide, mostrará `VERIFICACIÓN FALLIDA` sin tocar archivos. En ese caso, no fuerces la instalación: comparte una copia actualizada del proyecto **sin base de datos ni `.env`**.

La actualización fue verificada por sintaxis e instalación sobre dos copias de código existentes, pero las pruebas integrales de Flask deben ejecutarse en el entorno Windows del centro.
