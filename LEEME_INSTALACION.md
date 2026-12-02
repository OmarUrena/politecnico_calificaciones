# BOLETÍN FINAL DE CALIFICACIONES — Politécnico Profesor Plinio Martínez

Esta actualización **no cambia las tablas ni las calificaciones**.
Añade un nuevo boletín de **dos caras por estudiante**:
- Cara 1: portada, datos institucionales, firmas de tutores, observaciones, situación de cierre sin marcar y firmas del centro.
- Cara 2: rendimiento por período, calificaciones finales/completivas/extraordinarias y módulos por RA.

## Compatibilidad
Diseñado para instalar **sobre tu proyecto más reciente**, conservando `app/grading.py`,
los boletines de períodos, el catálogo de orden de materias y los estilos ya instalados.
El archivo de firmas debe estar instalado si deseas ver automáticamente director y
docente encargado. Utiliza el logotipo MINERD en `app/static/img/logo_minerd_boletin.png`.

## Instalación en Windows PowerShell
1. Detén Flask con Ctrl+C.
2. Haz copia del proyecto y de `instance/calificaciones.db`. No uses datos reales en pruebas de desarrollo.
3. Extrae este ZIP **dentro de la carpeta del proyecto** (la carpeta que contiene `run.py`),
   conservando las rutas `app/`, `scripts/` y `tests/`.
4. Verifica, sin cambiar archivos:
   ```
   .\.venv\Scripts\python.exe scripts\instalar_boletin_final.py
   ```
5. Si indica VERIFICACIÓN CORRECTA, aplica:
   ```
   .\.venv\Scripts\python.exe scripts\instalar_boletin_final.py --aplicar
   ```
6. Ejecuta:
   ```
   .\.venv\Scripts\python.exe -m pytest -q
   ```
7. Arranca Flask:
   ```
   .\.venv\Scripts\python.exe run.py
   ```
8. Entra en Reportes y boletines, selecciona la sección y pulsa
   "Ver boletín final para revisar / imprimir".

## Impresión
Papel **CARTA / Letter**, horizontal, escala 100%, gráficos de fondo activados,
encabezados y pies de página del navegador desactivados.
Cada estudiante ocupa dos páginas; para impresión masiva: dos páginas por alumno,
sin compartir páginas entre estudiantes.

## Seguridad y situación académica
- Disponible en esta etapa solo para administración y personal autorizado (admin/staff).
- Las calificaciones y RA se consultan sin escritura.
- Calificaciones pendientes permanecen vacías (nunca se convierten en 0).
- C.F., C.C.F. y C.EX.F. reutilizan los cálculos de `official_calculate` existentes.
- La vista **no certifica automáticamente la promoción**. No hay aún un flujo
  de autorización/cierre anual en el esquema; la situación final debe validarla el centro.
- % A.A. y C.A.P. permanecen en blanco porque no existe un registro validado de
  esos campos en el proyecto. No inventar su información.

## Cambios del instalador
- Registra `final_reports_bp` en `app/__init__.py`.
- Añade un acceso desde `app/templates/grading/reports.html`.
- Los dos archivos anteriores reciben una copia `.bak_final_FECHA` al aplicar.
- **No modifica** `app/grading.py`, `app/models.py`, SQLite, notas o matrículas.
- Si no encuentra los puntos de integración reconocibles, se detiene sin modificar.

## Verificación visual
Probar primero en 3.º A y después en un grupo técnico con 5 módulos (por ejemplo
4.º F o 5.º F). Revisar portada, cara de resultados, firmas y paginación en Chrome/Edge.
El formato debe validarse institucionalmente antes de usarlo como documento oficial.
