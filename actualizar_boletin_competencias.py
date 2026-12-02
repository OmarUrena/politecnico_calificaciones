#!/usr/bin/env python3
# Corrige UNICAMENTE los titulos del encabezado del boletin academico.
# No modifica la base de datos, matriculas ni calificaciones.
from pathlib import Path
from datetime import datetime
import re
import shutil
import sys

TARGET = Path("app/templates/grading/report_print.html")
OLD = re.compile(
    r"\{%\s*for\s+group\s+in\s+range\(\s*1\s*,\s*5\s*\)\s*%\}\s*"
    r"<th\s+colspan\s*=\s*['\"]4['\"]\s*>\s*"
    r"Grupo de competencias\s*\{\{\s*group\s*\}\}\s*</th>\s*"
    r"\{%\s*endfor\s*%\}",
    flags=re.IGNORECASE
)
NEW = """
<th colspan="4">Comunicativa</th>
<th colspan="4">Pensamiento Lógico, Creativo y Crítico<br>Resolución de Problemas</th>
<th colspan="4">Científica y Tecnológica<br>Ambiental y de la Salud</th>
<th colspan="4">Ética y Ciudadana<br>Desarrollo Personal y Espiritual</th>
""".strip()
CSS_MARKER = "/* Ajuste de encabezados de competencias MINERD */"
CSS = """/* Ajuste de encabezados de competencias MINERD */
.report-table thead tr:first-child th {
    white-space: normal;
    vertical-align: middle;
    line-height: 1.2;
    overflow-wrap: break-word;
    padding: 8px 3px;
}
"""

def main():
    root = Path(__file__).resolve().parent
    target = root / TARGET
    if not target.is_file():
        print("ERROR: No encuentro " + str(target))
        print("Coloca este archivo Python en la carpeta principal del proyecto,")
        print("la misma donde esta run.py, y vuelve a ejecutar el comando.")
        return 1
    with target.open("r", encoding="utf-8-sig", newline="") as f:
        original = f.read()
    if "Grupo de competencias" not in original and "Pensamiento Lógico, Creativo y Crítico" in original:
        print("El boletin ya parece tener los encabezados actualizados. No hice cambios.")
        return 0
    matches = list(OLD.finditer(original))
    if len(matches) != 1:
        print(f"ERROR: esperaba encontrar 1 encabezado antiguo; encontre {len(matches)}.")
        print("No modifique nada. Si este mensaje aparece, comparte report_print.html")
        print("para adaptar la correccion a tu version.")
        return 2
    newline = "\r\n" if "\r\n" in original else "\n"
    new = OLD.sub(NEW.replace("\n", newline), original, count=1)
    if CSS_MARKER not in new:
        if "</style>" not in new:
            print("ERROR: no encontre el cierre </style>. No modifique nada.")
            return 3
        new = new.replace("</style>", CSS.replace("\n", newline) + "</style>", 1)
    backup = target.with_name(target.name + ".bak_" + datetime.now().strftime("%Y%m%d_%H%M%S_%f"))
    shutil.copy2(target, backup)
    tmp = target.with_name(target.name + ".tmp_competencias")
    try:
        with tmp.open("w", encoding="utf-8", newline="") as f:
            f.write(new)
        tmp.replace(target)
    except Exception:
        if tmp.exists():
            tmp.unlink()
        print("Hubo un error al guardar. Copia de seguridad: " + str(backup))
        raise
    print("LISTO: actualizados los 4 encabezados del boletin.")
    print("Archivo modificado: " + str(target))
    print("Copia de seguridad: " + str(backup))
    print("No se modificaron notas, matriculas ni la base de datos.")
    print("Actualiza el boletin en el navegador con Ctrl+F5.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
