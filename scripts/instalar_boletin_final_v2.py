"""Conecta y hace visible el acceso al boletín final sin cambiar SQLite.

Comandos:
  python scripts/instalar_boletin_final_v2.py
  python scripts/instalar_boletin_final_v2.py --aplicar
"""
import argparse
from datetime import datetime
from pathlib import Path
import re
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
APPFILE = ROOT / "app" / "__init__.py"
MENUFILE = ROOT / "app" / "templates" / "grading" / "reports.html"
ROUTEFILE = ROOT / "app" / "final_reports.py"
TPLFILE = ROOT / "app" / "templates" / "grading" / "final_print.html"
LOGOSRC = ROOT / "assets" / "logo_minerd_boletin.png"
LOGODST = ROOT / "app" / "static" / "img" / "logo_minerd_boletin.png"

BEGIN = "<!-- FINAL_REPORT_LINK_V2_START -->"
END = "<!-- FINAL_REPORT_LINK_V2_END -->"
VISIBLE = """
<!-- FINAL_REPORT_LINK_V2_START -->
{% if current_user.role in ('admin', 'staff') %}
<section class="mt-4 pt-3 border-top" aria-label="Boletín final definitivo">
  <h2 class="h5">Boletín final definitivo</h2>
  <p class="text-muted">Documento de cierre, con portada y calificaciones de rendimiento.
     Dos páginas por estudiante, en carta horizontal.</p>
  {% if selected %}
  <a class="btn btn-outline-primary"
     href="{{ url_for('final_reports.section_final', section_id=selected.id) }}"
     target="_blank" rel="noopener">Ver boletín final definitivo / imprimir</a>
  {% else %}
  <p class="mb-0"><strong>Para abrirlo:</strong> elige arriba la sección y pulsa
     <strong>Seleccionar</strong>. El botón aparecerá aquí.</p>
  {% endif %}
</section>
{% endif %}
<!-- FINAL_REPORT_LINK_V2_END -->
"""

# Bloque del primer instalador, que ocultaba el acceso hasta elegir sección.
OLD_MENU = """
{% if selected and current_user.role in ('admin', 'staff') %}
<hr>
<h2 class="h5">Boletín final definitivo · Vista previa</h2>
<p class="text-muted">Portada y calificaciones de rendimiento en dos caras tamaño carta horizontal.
La situación final debe ser validada por el centro antes de emitirlo.</p>
<a class="btn btn-outline-primary"
   href="{{ url_for('final_reports.section_final', section_id=selected.id) }}"
   target="_blank" rel="noopener">Ver boletín final para revisar / imprimir</a>
{% endif %}
"""


def plan():
    for p in (APPFILE, MENUFILE, ROUTEFILE, TPLFILE):
        if not p.is_file():
            raise RuntimeError(
                f"No se encontró {p.relative_to(ROOT)}. Extrae el ZIP en la carpeta "
                "que contiene run.py, conservando las subcarpetas app y scripts."
            )
    src = APPFILE.read_text(encoding="utf8")
    menu = MENUFILE.read_text(encoding="utf8")

    if "app.register_blueprint(final_reports_bp)" not in src:
        match = re.search(r"(?m)^([ \t]*)app\.register_blueprint\(grading_bp\)[ \t]*$", src)
        if match is None:
            raise RuntimeError(
                "No se encontró el registro de rutas grading_bp; no se modificó nada. "
                "Envía el contenido de app/__init__.py para adaptar la corrección."
            )
        indent = match.group(1)
        insert = (
            "\n" + indent + "from app.final_reports import final_reports_bp" +
            "\n" + indent + "app.register_blueprint(final_reports_bp)"
        )
        src = src[:match.end()] + insert + src[match.end():]

    if BEGIN not in menu:
        if "</form>" not in menu:
            raise RuntimeError(
                "No encontré el formulario de selección en Reportes; no se modificó nada."
            )
        if OLD_MENU in menu:
            menu = menu.replace(OLD_MENU, "\n", 1)
        # El acceso se ve antes de elegir sección. La ruta sigue protegida por roles.
        menu = menu.replace("</form>", "</form>\n" + VISIBLE, 1)
    elif END not in menu:
        raise RuntimeError("Hay un bloque de boletín final incompleto; no se modificó nada.")
    return src, menu


def main():
    parser = argparse.ArgumentParser(description="Corregir acceso visible a Boletín Final")
    parser.add_argument("--aplicar", action="store_true", help="Aplicar con respaldo de archivos")
    args = parser.parse_args()
    try:
        src, menu = plan()
    except RuntimeError as e:
        print("ERROR:", e)
        return 1

    changes = [(p, txt) for p, txt in ((APPFILE, src), (MENUFILE, menu))
               if p.read_text(encoding="utf8") != txt]
    logo_missing = not LOGODST.exists() and LOGOSRC.exists()

    if not args.aplicar:
        print("VERIFICACIÓN CORRECTA.")
        if changes or logo_missing:
            for p, _ in changes:
                print("PENDIENTE:", p.relative_to(ROOT))
            if logo_missing:
                print("PENDIENTE: logotipo MINERD")
            print("Para instalar: .\\.venv\\Scripts\\python.exe "
                  "scripts\\instalar_boletin_final_v2.py --aplicar")
        else:
            print("INSTALADO: el acceso al boletín final ya está conectado.")
            print("Si no aparece, entra como administrador y revisa Reportes y boletines.")
        return 0

    if not changes and not logo_missing:
        print("LISTO: actualización ya instalada; no se duplicó ningún cambio.")
        return 0
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    for p, txt in changes:
        backup = p.with_name(p.name + ".bak_final_v2_" + stamp)
        shutil.copy2(p, backup)
        p.write_text(txt, encoding="utf8")
        print("ACTUALIZADO:", p.relative_to(ROOT), "| Respaldo:", backup.name)
    if logo_missing:
        LOGODST.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(LOGOSRC, LOGODST)
        print("Logotipo MINERD agregado.")
    print("LISTO: acceso visible a Boletín Final Definitivo.")
    print("Reinicia Flask y entra en Reportes y boletines como administrador.")
    print("No se modificó la base de datos.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
