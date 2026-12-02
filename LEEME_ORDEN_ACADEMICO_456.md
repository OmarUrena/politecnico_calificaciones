# Actualización — Orden de materias académicas de 4.º, 5.º y 6.º

**Politécnico Profesor Plinio Martínez — Año escolar 2026–2027**

Actualiza la visualización del **Boletín acumulativo por períodos** y del
**Boletín Final Definitivo**. No cambia la base de datos, los cursos,
los RA, las calificaciones, las matrículas ni los números de orden.

## Orden oficial

| Posición | 4.º | 5.º | 6.º |
|---|---|---|---|
| 1 | Lengua Española | Lengua Española | Lengua Española |
| 2 | Lenguas Extranjeras – Inglés | Lenguas Extranjeras – Inglés Técnico | Lenguas Extranjeras – Inglés Técnico |
| 3 | Matemática | Matemática | Matemática |
| 4 | Ciencias Sociales | Ciencias Sociales | Ciencias Sociales |
| 5 | Ciencias de la Naturaleza – Biología | Ciencias de la Naturaleza – Química | Ciencias de la Naturaleza – Física |
| 6 | Educación Artística | Educación Artística | Educación Artística |
| 7 | Educación Física | Educación Física | Educación Física |
| 8 | Formación Integral Humana y Religiosa | Formación Integral Humana y Religiosa | Formación Integral Humana y Religiosa |

El orden se toma de `app/data/orden_boletines_2026_2027.json`, que ya
contiene los nombres oficiales. La corrección emplea la **etiqueta visual**
`display_name` para mostrarlos, sin modificar `course.name` ni las notas.
Una asignatura desconocida se conserva al final, sin desaparecer.
Una asignatura explícitamente contradictoria con el grado (por ejemplo,
Química en 4.º) mantiene su nombre original: el cambio **no oculta**
errores de asignación académica. Las materias duplicadas tampoco se
fusionan ni pierden sus calificaciones.

El cambio solo aplica a los boletines de 4.º a 6.º del año 2026–2027.
El orden de 3.º y los módulos técnicos no cambia.

## Instalación — PowerShell en Windows

1. Detener Flask mediante **Ctrl + C**.
2. Hacer respaldo de toda la carpeta del proyecto, especialmente
   `instance/calificaciones.db`.
3. Descomprimir este ZIP **dentro de** `politecnico_calificaciones`,
   conservando la estructura de carpetas `scripts`.
4. Abrir PowerShell en `politecnico_calificaciones` y ejecutar:

```powershell
.\.venv\Scripts\python.exe scripts\instalar_orden_academico_456.py
```

5. Si aparece `VERIFICACION CORRECTA`, aplicar:

```powershell
.\.venv\Scripts\python.exe scripts\instalar_orden_academico_456.py --aplicar
```

6. Ejecutar las pruebas:

```powershell
.\.venv\Scripts\python.exe -m pytest -q tests
```

7. Reiniciar Flask:

```powershell
.\.venv\Scripts\python.exe run.py
```

Revisar un boletín acumulativo y uno definitivo de cada uno
de los grados 4.º, 5.º y 6.º. Si el instalador muestra
`VERIFICACIÓN FALLIDA`, **no reemplazar los archivos manualmente**:
compartir el mensaje y el ZIP más reciente del proyecto para adaptar el parche.

## Archivos afectados

- `app/report_order.py`: orden y rótulos oficiales **solo en memoria**.
- `app/templates/grading/final_print.html`: utiliza el rótulo oficial.
- `app/templates/grading/report_print.html`: utiliza el rótulo oficial.
- `tests/test_orden_academico_456.py`: pruebas de regresión.

La instalación crea respaldos de los archivos modificados en
`respaldos_orden_academico_456/`. Puede ejecutarse de nuevo sin duplicar cambios.
Las pruebas se instalan únicamente con `--aplicar`; el ZIP no añade
una segunda carpeta de pruebas que interfiera con `pytest`.
