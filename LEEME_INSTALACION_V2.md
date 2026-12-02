# Corrección V2 — Acceso al Boletín Final Definitivo

## ¿Por qué no aparecía?
El enlace de la actualización anterior estaba oculto mientras no se seleccionara una
sección en **Reportes y boletines**. Además, solo está disponible para
administración o personal autorizado (`admin`/`staff`).

Esta corrección hace visible el apartado antes de seleccionar la sección.
Cuando selecciones una sección y pulses **Seleccionar**, aparecerá el botón
**Ver boletín final definitivo / imprimir**.

## Instalación

1. Detén Flask con Ctrl+C. Haz una copia de seguridad del proyecto (incluida SQLite).
2. Extrae el ZIP en `politecnico_calificaciones`, junto a `run.py`,
   **manteniendo** las carpetas `app`, `assets` y `scripts`.
3. Desde PowerShell, dentro del proyecto, comprueba:

   .\.venv\Scripts\python.exe scripts\instalar_boletin_final_v2.py

4. Si indica `VERIFICACIÓN CORRECTA` y enumera archivos pendientes, aplica:

   .\.venv\Scripts\python.exe scripts\instalar_boletin_final_v2.py --aplicar

5. Ejecuta:

   .\.venv\Scripts\python.exe -m pytest -q
   .\.venv\Scripts\python.exe run.py

6. Entra con un usuario administrador a **Reportes y boletines**.
   El título «Boletín final definitivo» ahora debe aparecer incluso si todavía
   no elegiste una sección. Selecciona la sección y pulsa `Seleccionar`.
   Entonces aparecerá el botón para abrir e imprimir.

## Qué modifica
- `app/__init__.py`: registra la nueva ruta si aún no lo estaba.
- `app/templates/grading/reports.html`: inserta el acceso siempre visible
  para administrador y personal autorizado.
- Aporta, si faltan, `app/final_reports.py`,
  `app/templates/grading/final_print.html` y el logotipo MINERD.

Crea archivos de respaldo `.bak_final_v2_...` antes de modificar archivos existentes.
No ejecuta cambios sobre SQLite ni modifica calificaciones, matrículas o módulos.

## Si sigue sin aparecer
Ejecuta el comando de comprobación del paso 3 y copia todo lo que imprima.
Comprueba también que iniciaste sesión como administrador; para profesores y
estudiantes este documento final permanece restringido por privacidad.

## Importante
El boletín es **una vista previa** hasta que la dirección valide el cierre.
No certifica automáticamente promoción, reprobación ni notas faltantes.
