# Corrección — Distribución del boletín final (papel carta horizontal)

**Aplica únicamente a** `app/templates/grading/final_print.html`. No cambia SQLite, matrículas, calificaciones, RA ni lógica de evaluación.

## Cambios incluidos

- Página 1 (portada): reparte verticalmente las firmas de tutores, situación final, observaciones, datos del estudiante y firmas del docente y director.
- Los datos de la derecha se centran dentro de su columna.
- Se agrega «Maestro/a encargado/a» a la ficha; utiliza `sheet.teacher_name` (la configuración de la sección). Si falta, indica que está pendiente de asignar.
- Las firmas siguen utilizando los nombres guardados; **si falta el maestro encargado, debes asignarlo desde Gestión académica → Firmas de boletines**.
- Página 2 (rendimiento): elimina visualmente el logo MINERD lateral *solo de esa página* y extiende el título azul de rendimiento a todo lo ancho. Los logos se conservan en la portada.
- Aumenta la altura de las filas y la distribución para aprovechar la carta horizontal. Ajusta más compactamente cuando hay más de cinco módulos y especialmente con más de nueve módulos.
- Conserva dos páginas por estudiante; portada y hoja de rendimiento sin mezcla entre estudiantes.

## Instalación (Windows PowerShell)

1. Detén Flask (Ctrl+C). Haz una copia de seguridad del proyecto, incluida su base de datos.
2. Descomprime la carpeta `scripts` de este ZIP en la raíz del proyecto, junto a `run.py`.
3. Comprueba sin cambiar ningún archivo:

    .\.venv\Scripts\python.exe scripts\ajustar_boletin_final_carta.py

4. Si indica `VERIFICACIÓN CORRECTA`, aplica:

    .\.venv\Scripts\python.exe scripts\ajustar_boletin_final_carta.py --aplicar

5. Ejecuta tus pruebas e inicia Flask:

    .\.venv\Scripts\python.exe -m pytest -q
    .\.venv\Scripts\python.exe run.py

6. En Reportes y boletines → Boletín final definitivo, imprime con «Carta», «Horizontal», escala 100 %, gráficos de fondo activos y encabezados/pies del navegador desactivados.

## Comprobación

Se hizo validación de sintaxis e idempotencia del corrector, y una prueba de paginación con WeasyPrint en tamaño carta horizontal:
- 4, 5, 9 y 11 módulos → 2 páginas por estudiante.
- 3 estudiantes, 5 módulos → 6 páginas.

La representación final en Chrome o Edge debe comprobarse con tus datos reales, especialmente si los nombres de materias o módulos son muy largos. **No se ha ejecutado la suite Flask completa en tu equipo.**

## Deshacer

El corrector genera un respaldo llamado `final_print.html.respaldo_YYYYMMDD_HHMMSS` en `app/templates/grading/`.
Detén Flask, copia de nuevo ese respaldo sobre `final_print.html` y reinicia Flask.
