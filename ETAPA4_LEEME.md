# Etapa 4 — Registro MINERD de 3.º de Secundaria

Actualización incremental para el proyecto Flask que ya tiene instalada la Etapa 3.
Incluye la Etapa 4 inicial (modelos, vistas y pruebas) y el registro visual de 3.º.

## Instalación segura
1. Detener Flask y realizar copia COMPLETA del proyecto, incluida la base de datos.
2. Extraer este ZIP sobre la carpeta del proyecto y reemplazar los archivos.
3. Ejecutar: `.\.venv\Scripts\python.exe -m flask --app run.py init-db`
   `init-db` crea tablas faltantes; NO actualiza columnas de tablas existentes.
4. Ejecutar: `.\.venv\Scripts\python.exe -m pytest -q`
5. Iniciar: `.\.venv\Scripts\python.exe run.py`

## Uso
- Crear una sección cuyo grado sea "3ro", "Tercero", "3.º", etc.
- Asignar una asignatura académica a un docente.
- En Calificaciones, pulsar "Registro MINERD 3.º".
- Registrar las notas P1..P4 por cada uno de los cuatro grupos de competencias.
- RP se permite solo si P es menor de 70; el promedio usa RP cuando existe.
- PC y CF se muestran cuando están completos los cuatro períodos y grupos.
- Completiva (CEC) requiere CF inferior a 70; extraordinaria (CEX) requiere
  completiva no aprobada.
- La evaluación especial debe ser validada por la dirección del centro: la
  elegibilidad de máximo dos asignaturas pendientes NO se automatiza todavía.

## Precauciones
- El formato de 3.º no reemplaza la evaluación por RA de módulos técnicos.
- La nota especial y situación final requieren validación administrativa.
- Las tablas nuevas son official_grades y official_grade_audit.
- El registro se adapta visualmente al documento, no pretende ser un facsímil.
- Los cálculos aplican redondeo HALF_UP a enteros para CF y finales; confirme
  esta política con la dirección del centro antes de uso oficial.
- El cálculo de PC conserva un decimal; el PDF presenta inconsistencias
  tipográficas en algunos ejemplos. No se deben interpretar como reglas.
- No se han ejecutado las pruebas funcionales en este entorno: faltan
  dependencias Flask. Se verificó la compilación de Python.
