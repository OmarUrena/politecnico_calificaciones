#!/usr/bin/env python3
"""Ajusta SOLO los dos rótulos de la primera columna en los boletines acumulativos.
No toca SQLite ni las calificaciones.
"""
from datetime import datetime
from pathlib import Path
import re
import shutil
import sys

RUTA = Path("app/templates/grading/report_print.html")
PATRON = re.compile(
    r'<th\b[^>]*>\s*Áreas\s+curriculares\s*</th>',
    flags=re.IGNORECASE,
)
MARCADOR = "/* Encabezado MINERD: Competencias fundamentales / Periodos */"
CSS = """
/* Encabezado MINERD: Competencias fundamentales / Periodos */
.report-table thead th.report-fundamentales {
  background: #a5c9e7 !important;
  color: #10253a !important;
  text-align: center !important;
  vertical-align: middle !important;
  font-weight: 700;
  font-size: 12px;
  line-height: 1.15;
  white-space: normal;
  padding: 10px 6px;
}
.report-table thead th.report-periodos {
  background: #d0d0d0 !important;
  color: #101010 !important;
  text-align: center !important;
  vertical-align: middle !important;
  font-weight: 700;
  font-size: 11px;
  padding: 7px 4px;
}
"""

def main():
    ruta = Path(__file__).resolve().parent / RUTA
    if not ruta.is_file():
        print("ERROR: no encuentro app/templates/grading/report_print.html.")
        print("Coloca este script en la carpeta principal del proyecto, junto a run.py.")
        return 1

    with ruta.open("r", encoding="utf-8-sig", newline="") as archivo:
        original = archivo.read()
    if 'class="subject report-fundamentales"' in original and 'class="subject report-periodos"' in original:
        print("LISTO: esos dos encabezados ya estan colocados. No cambie nada.")
        return 0

    inicio = original.find('<table class="report-table">')
    if inicio < 0:
        print("ERROR: no encontre la tabla de boletines esperada. No se modifico nada.")
        return 2
    ini_thead = original.find("<thead>", inicio)
    fin_thead = original.find("</thead>", ini_thead)
    if ini_thead < 0 or fin_thead < 0:
        print("ERROR: no encontre el encabezado de la tabla. No se modifico nada.")
        return 3
    head = original[ini_thead:fin_thead]
    if len(PATRON.findall(head)) != 1:
        print("ERROR: no encontre exactamente una celda 'Áreas curriculares'.")
        print("No se modifico nada. Comparte report_print.html si tu version es diferente.")
        return 4
    # La primera fila contiene los cuatro grupos de competencias; la segunda, P1..P4.
    head = PATRON.sub(
        '<th class="subject report-fundamentales">COMPETENCIAS<br>FUNDAMENTALES</th>',
        head,
        count=1
    )
    filas = list(re.finditer(r"<tr\b[^>]*>", head, flags=re.IGNORECASE))
    if len(filas) != 2:
        print("ERROR: la tabla tiene una estructura distinta a la esperada.")
        print("No se modifico nada.")
        return 5
    posicion = filas[1].end()
    head = (
        head[:posicion]
        + '<th class="subject report-periodos">PERÍODOS</th>'
        + head[posicion:]
    )
    actualizado = original[:ini_thead] + head + original[fin_thead:]
    if MARCADOR not in actualizado:
        if "</style>" not in actualizado:
            print("ERROR: no encontre </style>. No se modifico nada.")
            return 6
        actualizado = actualizado.replace("</style>", CSS + "</style>", 1)

    # Validaciones previas al guardado
    if actualizado.count('class="subject report-fundamentales"') != 1 or actualizado.count('class="subject report-periodos"') != 1:
        print("ERROR: no pude verificar la nueva estructura. No se modifico nada.")
        return 7

    respaldo = ruta.with_name(
        ruta.name + ".bak_" + datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    )
    shutil.copy2(ruta, respaldo)
    temporal = ruta.with_name(ruta.name + ".tmp_rotulos")
    try:
        with temporal.open("w", encoding="utf-8", newline="") as archivo:
            archivo.write(actualizado)
        temporal.replace(ruta)
    except Exception:
        temporal.unlink(missing_ok=True)
        print("ERROR al guardar; respaldo disponible en: " + str(respaldo))
        raise

    print("LISTO: COMPETENCIAS FUNDAMENTALES y PERIODOS en el boletin.")
    print("Copia de seguridad: " + str(respaldo))
    print("No se modificaron notas, matriculas ni bases de datos.")
    print("Reinicia Flask y recarga el boletin con Ctrl+F5.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
