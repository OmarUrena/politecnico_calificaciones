# Actualización — Acta Final de Calificaciones (MINERD)

Preparada para `proyecto(2).zip` del Politécnico Profesor Plinio Martínez.

## Incluye
- `app/actas.py`: ruta de solo lectura `/grading/actas/section/<ID>`.
- `app/templates/grading/acta_print.html`: acta en papel **carta horizontal**.
- `app/__init__.py`: registro del nuevo blueprint.
- `app/templates/grading/reports.html`: opción «Acta final de calificaciones».
- `tests/test_acta_final.py`: pruebas de permisos, notas, 40 espacios y paginación.

## Cómo instalar (Windows PowerShell)
1. Cierra Flask con `Ctrl+C`.
2. **Haz una copia completa de seguridad** de tu proyecto y del archivo SQLite
   (normalmente `instance/calificaciones.db`). No trabajes sin esa copia.
3. Extrae el ZIP dentro de la carpeta principal `politecnico_calificaciones`,
   **conservando** la estructura `app/` y `tests/`.
   Reemplaza únicamente los archivos indicados por el ZIP.
4. Ejecuta:

   .\.venv\Scripts\python.exe -m pytest -q

5. Si pasan las pruebas, inicia Flask:

   .\.venv\Scripts\python.exe run.py

6. Inicia sesión como administrador, abre **Reportes y boletines**, elige
   la sección y pulsa **Seleccionar**. Después pulsa
   **Ver acta final / imprimir o guardar PDF**.

## Impresión
En Chrome/Edge: papel **Carta / Letter**, orientación **horizontal**,
escala 100 %, gráficos de fondo activados y encabezados/pies del navegador
desactivados. El diseño usa 40 espacios por hoja.

- **3.º:** una hoja académica por bloque de 40 estudiantes.
- **4.º–6.º:** una hoja académica y otra de módulos técnicos por bloque de 40.
- Si hay más de 40 estudiantes, se generan los bloques necesarios.
- El número de orden de la matrícula se conserva; si falta, se muestra «S/N».
- Se incluyen las asignaturas según el orden correspondiente al grado, y los
  módulos según las asignaciones y el catálogo de orden ya instalado.
- C.F., C.C. y C.EX. se obtienen de los registros MINERD existentes.
- El total de un módulo solo aparece cuando todos sus RA están completados;
  la condición A aparece únicamente cuando el módulo está aprobado.
- Las casillas pendientes permanecen vacías. No se inventan calificaciones.

## IMPORTANTE
Esta actualización **no modifica la base de datos, las notas ni las matrículas**.
No requiere `init-db` ni migraciones.
El acta muestra explícitamente **DOCUMENTO DE REVISIÓN** porque la aplicación
todavía no registra una aprobación formal del cierre académico ni de la
promoción. Revisa las actas con la dirección antes de emitirlas como oficiales.

La actualización utiliza los dos logotipos ya presentes en
`app/static/img/`. No se incluyen en el ZIP.

## Verificación
- 64 pruebas del proyecto aprobado en entorno aislado (14 advertencias).
- Sintaxis Jinja y Python verificada.
- Simulación de impresión en carta horizontal: 40 estudiantes de 3.º (1 hoja),
  40 estudiantes de 6.º (2 hojas), 41 estudiantes de 6.º (4 hojas).
- Confirma la vista previa de Chrome/Edge en tu computadora antes de imprimir
  documentos reales.
