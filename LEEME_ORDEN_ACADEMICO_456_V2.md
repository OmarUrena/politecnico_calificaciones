# Corrección V2 – orden de materias de 4.º, 5.º y 6.º

## Motivo
La versión anterior podía dejar **Inglés Técnico** en 4.º porque conservaba
expresamente ese rótulo. Esta actualización corrige la presentación de las
asignaturas existentes según el grado del año escolar 2026–2027.

Orden:
- 4.º: Lengua Española / Lenguas Extranjeras – Inglés / Matemática /
  Ciencias Sociales / Ciencias de la Naturaleza – Biología / Educación
  Artística / Educación Física / Formación Integral Humana y Religiosa.
- 5.º: el mismo orden, con Inglés Técnico y Química.
- 6.º: el mismo orden, con Inglés Técnico y Física.

Los nombres visuales en los boletines por períodos y final se adaptan,
pero los nombres de las asignaturas en la base de datos y las calificaciones
NO se modifican. No se crean materias inexistentes. Asignaturas inesperadas
o duplicadas se conservan; si existe una materia de ciencia explícitamente
contradictoria al grado, NO se disfraza y debe revisarse la asignación.

## Instalación segura (Windows / PowerShell)
1. Detén Flask (Ctrl+C) y haz una copia de seguridad del proyecto y SQLite.
2. Extrae este ZIP en la raíz de `politecnico_calificaciones` manteniendo
   la carpeta `scripts` (no lo dejes dentro de otra subcarpeta).
3. Comprueba sin cambiar nada:

   .\.venv\Scripts\python.exe scripts\instalar_orden_academico_456_v2.py

4. Si imprime VERIFICACIÓN CORRECTA, aplica:

   .\.venv\Scripts\python.exe scripts\instalar_orden_academico_456_v2.py --aplicar

5. Comprueba la instalación:

   .\.venv\Scripts\python.exe -m pytest -q tests\test_orden_456_v2.py
   .\.venv\Scripts\python.exe -m pytest -q tests

6. Reinicia Flask y abre un boletín **nuevo** de 4.º, 5.º y 6.º.
   Refresca la página con Ctrl+F5. No compares con un PDF ya guardado
   antes de la actualización.

## Qué archivos modifica
- `app/report_order.py`
- `app/templates/grading/report_print.html`, solo si el instalador anterior
  no había agregado `display_name`.
- `app/templates/grading/final_print.html`, igual que el anterior.
- Crea `tests/test_orden_456_v2.py` a partir de archivo de texto.
- Respalda cada archivo de aplicación que modifique.

No modifica `instance/calificaciones.db`, usuarios, matrículas, módulos,
asignaciones docentes, notas ni fórmulas de cálculo.

## Diagnóstico si todavía se muestra igual
Ejecuta:

   .\.venv\Scripts\python.exe -c "from app.report_order import _grado_boletin_456_v2; print('CORRECCION V2 ACTIVA')"

Si aparece un error de importación, la actualización no se ha aplicado
en la carpeta desde la que se está ejecutando Flask. Asegúrate de reiniciar
Flask después de aplicar el cambio.

Si la corrección está activa pero en el boletín sigue apareciendo otro
orden, envía la última versión del ZIP del proyecto SIN `.env`,
SIN la base de datos real y SIN `.venv`, junto a una captura del boletín.
Así se podrá verificar la ruta y plantilla realmente utilizada.
