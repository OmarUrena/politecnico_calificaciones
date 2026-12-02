#!/usr/bin/env python3
"""Ajusta portada y rendimiento del boletín definitivo: solamente plantilla HTML/CSS."""
import argparse
import datetime
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "app" / "templates" / "grading" / "final_print.html"
START = "/* INICIO AJUSTE DISTRIBUCION FINAL CARTA v1 */"
END = "/* FIN AJUSTE DISTRIBUCION FINAL CARTA v1 */"

CSS = r"""
/* INICIO AJUSTE DISTRIBUCION FINAL CARTA v1 */
.final-cover .cover-info .info span {
  display:flex; align-items:center; justify-content:center;
  padding:3px 7px; text-align:center; overflow-wrap:anywhere;
}
.final-report-top .right { display:none!important; }
.final-report-top .left { flex:1 1 100%; width:100%; }
.final-report-top .final-box-heading { width:100%; }
@media print {
  @page { size:letter landscape; margin:5mm 6mm; }
  .final-page {
    height:196mm!important; min-height:196mm!important; max-height:196mm!important;
    padding:3.5mm 4.5mm!important;
    overflow:hidden!important;
  }
  .final-cover {
    grid-template-columns:minmax(0,1fr) minmax(0,1fr);
    gap:6mm!important; align-items:stretch!important;
  }
  .final-cover .final-side {
    display:flex!important; flex-direction:column!important;
    justify-content:space-between!important; gap:2.2mm!important;
    min-height:0!important; height:100%!important;
  }
  .final-cover .final-logo-row { height:21mm!important; }
  .final-cover .final-logo-row img { max-height:19mm!important; }
  .final-cover h2 { margin:2mm 0 1mm!important; font-size:23px!important; }
  .final-cover .final-grade { font-size:30px!important; }
  .final-cover .cover-info { margin-top:1mm!important; font-size:11px!important; }
  .final-cover .cover-info .info { padding:1.4mm 0!important; min-height:7.3mm; }
  .final-cover .cover-info .info strong { display:flex; align-items:center; }
  .final-cover .parent-lines .sign-row { font-size:11px; }
  .final-cover .parent-lines .sign-row span:last-child { height:7.5mm!important; }
  .final-cover .line { min-height:8mm!important; }
  .final-cover .final-status tbody td { height:10mm!important; }
  .final-cover .signature { margin-top:0!important; break-inside:avoid; page-break-inside:avoid; }
  .final-cover .final-warning { margin:0!important; padding:1.5mm!important; }
  .final-cover .final-side:last-child > .small.muted[style*="margin-top:auto"] {
    margin-top:2mm!important;
  }
  .final-report-top { margin-bottom:3mm!important; }
  .final-results .academic tbody td { height:9.2mm!important; padding:1.1mm .5mm!important; }
  .final-results .modules tbody td { height:9.8mm!important; padding:1.1mm .5mm!important; }
  .final-results.compact .academic tbody td { height:7.8mm!important; padding:.7mm .4mm!important; }
  .final-results.compact .modules tbody td { height:7.2mm!important; padding:.7mm .4mm!important; }
  .final-results.extra-compact .academic tbody td { height:6mm!important; padding:.4mm .35mm!important; }
  .final-results.extra-compact .modules tbody td { height:5.4mm!important; padding:.4mm .35mm!important; }
  .final-results .academic { font-size:9.2px!important; }
  .final-results .modules { font-size:9.2px!important; margin-top:0!important; }
  .final-results.compact .academic, .final-results.compact .modules { font-size:8.3px!important; }
  .final-results.extra-compact .academic, .final-results.extra-compact .modules { font-size:7.6px!important; }
  .final-results .module-heading { padding:1.8mm!important; margin-top:3mm!important; }
  .final-results .footnotes { font-size:8.4px!important; margin-top:3mm!important; line-height:1.35; }
  .final-results .footnotes p { margin:1mm 0!important; }
  .final-results > .small.center.muted { margin-top:3mm!important; }
  .final-page table, .final-page tr, .final-page .signature {
    break-inside:avoid!important; page-break-inside:avoid!important;
  }
}
/* FIN AJUSTE DISTRIBUCION FINAL CARTA v1 */
"""

def transform(source: str) -> tuple[str, list[str]]:
    notes = []
    updated = source
    if START in updated:
        a = updated.find(START)
        b = updated.find(END, a)
        if b == -1:
            raise ValueError("El bloque de estilos existente está incompleto.")
        updated = updated[:a].rstrip("\n") + "\n" + updated[b + len(END):].lstrip("\n")
        notes.append("Reemplazar estilos anteriores de esta corrección")
    if "</style>" not in updated:
        raise ValueError("No se encontró el bloque <style> en la plantilla.")
    head, tail = updated.split("</style>", 1)
    updated = head.rstrip("\n") + "\n" + CSS.strip("\n") + "\n</style>" + tail
    notes.append("Equilibrar las dos páginas en papel carta horizontal")

    # Incorporar la petición anterior: maestro encargado en la ficha de portada.
    teacher_label = "<strong>MAESTRO/A ENCARGADO/A</strong>"
    reference = '<div class="info"><strong>CENTRO EDUCATIVO</strong><span>POLITÉCNICO PROFESOR PLINIO MARTÍNEZ</span></div>'
    if teacher_label not in updated:
        if reference not in updated:
            raise ValueError("La ficha del centro no coincide con la plantilla de referencia. No se hizo ningún cambio.")
        newrow = '<div class="info"><strong>MAESTRO/A ENCARGADO/A</strong><span>{{ sheet.teacher_name or "Pendiente de asignar" }}</span></div>'
        updated = updated.replace(reference, reference + "\n      " + newrow, 1)
        notes.append("Añadir el docente encargado a los datos de portada")
    # No se altera la expresión de la firma: ya usa sheet.teacher_name.
    # El logotipo en la página de rendimiento se oculta por CSS. En portada se mantiene.
    notes.append("Extender la barra azul de rendimiento y ocultar solo su logo lateral")
    return updated, notes

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--aplicar", action="store_true", help="Guardar cambios después de crear respaldo")
    args = parser.parse_args()
    if not TARGET.is_file():
        print(f"ERROR: no existe {TARGET}", file=sys.stderr)
        return 1
    old = TARGET.read_text(encoding="utf-8")
    try:
        new, messages = transform(old)
    except ValueError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 1
    for message in messages:
        print("-", message)
    if not args.aplicar:
        print("\nVERIFICACIÓN CORRECTA. No se modificó nada.")
        print("Para instalar: python scripts/ajustar_boletin_final_carta.py --aplicar")
        return 0
    if old == new:
        print("\nLa plantilla ya estaba actualizada.")
        return 0
    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    backup = TARGET.with_name(f"{TARGET.name}.respaldo_{stamp}")
    backup.write_text(old, encoding="utf-8")
    TARGET.write_text(new, encoding="utf-8")
    print("\nLISTO: plantilla actualizada. Respaldo:", backup)
    return 0

if __name__ == "__main__":
    sys.exit(main())
