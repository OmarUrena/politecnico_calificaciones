# Corrección: boletín completo exclusivamente para el docente oficial

Politécnico Profesor Plinio Martínez · Flask / SQLite

## Regla exacta

- El docente oficial o encargado de la sección (registro `SectionHomeroomTeacher`)
  puede consultar **todas las asignaturas y módulos** del boletín por períodos,
  así como el **Boletín final definitivo**, únicamente de esa sección.
- Si ese docente también imparte una materia en otra sección, allí solo podrá
  consultar **las materias que imparte**; no verá el Boletín final definitivo.
- Los docentes que NO son oficiales de una sección solo consultan
  **sus asignaciones**. Sin asignaciones ni encargaduría, acceso denegado.
- Registrar o editar calificaciones sigue sujeto a la asignación del docente.
  Ser oficial no concede permisos de escritura sobre materias ajenas.
- Otros roles mantienen sus permisos actuales. No se cambia la base de datos,
  calificaciones, matrículas, módulos técnicos, usuarios ni el portal PWA.

## Instalación en Windows PowerShell

**Antes:** detener Flask (`Ctrl+C`) y guardar una copia de seguridad del
proyecto y la base de datos (normalmente `instance/calificaciones.db`).

1. Extraer el ZIP en la raíz de `politecnico_calificaciones`, conservando la
   carpeta `scripts`.
2. Verificar compatibilidad sin modificar archivos:

   .\.venv\Scripts\python.exe scripts\instalar_boletin_docente_oficial.py

3. Si aparece `VERIFICACIÓN CORRECTA`, instalar:

   .\.venv\Scripts\python.exe scripts\instalar_boletin_docente_oficial.py --aplicar

4. Probar los boletines:

   .\.venv\Scripts\python.exe -m pytest -q tests\test_docentes_boletin_completo.py tests\test_boletin_final.py

5. Probar todo el sistema:

   .\.venv\Scripts\python.exe -m pytest -q tests

6. Arrancar:

   .\.venv\Scripts\python.exe run.py

Nota: usar `pytest ... tests` (carpeta oficial) evita el conflicto
previo con pruebas duplicadas en la carpeta `pwa_archivos`.

## Cómo comprobarlo con usuarios reales

Iniciar sesión con el docente oficial de, por ejemplo, 3.º A.
En Reportes y boletines, seleccionar 3.º A. Deben aparecer todas las
asignaturas y el botón Boletín final definitivo.

Si también imparte Matemática en 3.º B, seleccionar 3.º B. Allí solo
debe verse Matemática (más cualquier otra materia suya en B) y NO aparecer
el botón del boletín final. La dirección directa
`/grading/final/section/<id-de-3B>` debe devolver acceso denegado.

Un docente sin encargaduría en 3.º A no debe poder ver el boletín completo,
aunque imparta una materia allí.

La condición de "docente oficial" depende de que el administrador
haya configurado esa encargaduría con la cuenta correcta.

## Seguridad, respaldo y compatibilidad

Este ZIP contiene únicamente el instalador, fragmentos de código
verificables y 7 pruebas de autorización actualizadas.
No contiene `.env`, contraseñas, la base de datos ni datos estudiantiles.

La verificación compara las secciones concretas del código para evitar
sobrescribir personalizaciones; si falla, no fuerza la actualización.
El instalador crea respaldos de los archivos afectados bajo
`respaldos_boletin_oficial/`. Se puede ejecutar varias veces.

Probado al instalar contra el código del proyecto compartido y contra
esa versión con la actualización de "Boletín completo para docentes".
Se verificaron sintaxis de Python y plantillas Jinja. La suite
completa de Flask necesita ejecutarse en el entorno de Windows del centro.

Si muestra `VERIFICACIÓN FALLIDA`, no fuerces el cambio; comparte un
ZIP actualizado sin `.env`, `.venv` ni datos privados.
