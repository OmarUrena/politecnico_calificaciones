# Boletín definitivo de 3.º — segunda página mejor distribuida

## Qué cambia
Se redistribuye el alto de las filas de la tabla académica **solo en la segunda página** del
Boletín final definitivo de **3.º de secundaria**, cuando no hay módulos técnicos. Las filas
ocupan más espacio vertical para reducir el área blanca de la hoja carta horizontal.
La altura se calcula automáticamente a partir del número de materias; la tabla mantiene
las mismas columnas, encabezados, calificaciones, textos y advertencias.

NO cambia:
- la portada o primera página;
- los boletines finales de 4.º, 5.º y 6.º;
- los reportes por períodos, actas, maestros y permisos;
- estudiantes, notas, asignaturas, matrículas ni la base de datos SQLite.

## Instalar en Windows
1. Detener Flask (Ctrl+C) y hacer respaldo del proyecto.
2. Descomprimir el ZIP **en la raíz** de `politecnico_calificaciones`, de forma que exista
   `politecnico_calificaciones\scripts\instalar_distribucion_boletin_3ro.py`.
   No dejar una segunda carpeta con copias de `tests` dentro del proyecto.
3. Abrir PowerShell en `politecnico_calificaciones`.
4. Verificar sin cambios:
   .\.venv\Scripts\python.exe scripts\instalar_distribucion_boletin_3ro.py
5. Si muestra VERIFICACION CORRECTA, aplicar:
   .\.venv\Scripts\python.exe scripts\instalar_distribucion_boletin_3ro.py --aplicar
6. Ejecutar:
   .\.venv\Scripts\python.exe -m pytest -q tests
7. Reiniciar Flask:
   .\.venv\Scripts\python.exe run.py
8. Como administrador o docente oficial, abrir Boletín final definitivo de 3.º A,
   imprimir / guardar como PDF en tamaño **Carta**, horizontal, escala **100 %**,
   y desactivar encabezados y pies del navegador. Activar gráficos de fondo si se
   quieren imprimir las barras azul oscuro. Refrescar con Ctrl+F5 si aparece el diseño viejo.

## Respaldo y reversión
El instalador guarda una copia sin modificar de
`app/templates/grading/final_print.html` en
`respaldos_distribucion_boletin_3ro\<fecha-hora>\app\templates\grading\final_print.html`.
Para revertir, detener Flask y restaurar ese archivo de respaldo.

## Seguridad e idempotencia
El instalador no abre la base de datos. Solo edita una plantilla HTML después
de comprobar anclas específicas. Ante una plantilla incompatible, no realiza cambios.
Se puede ejecutar de nuevo: si ya está aplicado, informa YA INSTALADO.
