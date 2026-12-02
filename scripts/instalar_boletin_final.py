"""Instalador seguro del boletín final definitivo (solo nuevas rutas y plantilla).

Uso: python scripts/instalar_boletin_final.py [--aplicar]
Sin --aplicar verifica los archivos. No toca SQLite ni grading.py.
"""
import argparse
from datetime import datetime
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
APPFILE = ROOT / "app" / "__init__.py"
MENUFILE = ROOT / "app" / "templates" / "grading" / "reports.html"
NEWROUTE = ROOT / "app" / "final_reports.py"
NEWTPL = ROOT / "app" / "templates" / "grading" / "final_print.html"
LOGOSRC = ROOT / "assets" / "logo_minerd_boletin.png"
LOGODST = ROOT / "app" / "static" / "img" / "logo_minerd_boletin.png"
REGISTER = """    from app.final_reports import final_reports_bp
    app.register_blueprint(final_reports_bp)
"""
MENU = """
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
    for path in (APPFILE, MENUFILE, NEWROUTE, NEWTPL):
        if not path.is_file():
            raise RuntimeError(f"No se encuentra {path.relative_to(ROOT)}; verifica dónde extrajiste el ZIP.")
    src = APPFILE.read_text(encoding="utf8")
    menu = MENUFILE.read_text(encoding="utf8")
    if "app.register_blueprint(grading_bp)" not in src and "app.register_blueprint(final_reports_bp)" not in src:
        raise RuntimeError("No se encontró el punto seguro de registro de rutas. No se modificó nada.")
    if "{% endblock %}" not in menu:
        raise RuntimeError("No se reconoce la plantilla de Reportes. No se modificó nada.")
    if "app.register_blueprint(final_reports_bp)" not in src:
        src = src.replace("    app.register_blueprint(grading_bp)\n",
                          "    app.register_blueprint(grading_bp)\n" + REGISTER, 1)
    if "final_reports.section_final" not in menu:
        menu = menu.replace("{% endblock %}", MENU + "{% endblock %}", 1)
    return src, menu


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--aplicar", action="store_true", help="Instalar con copias de seguridad")
    opts = parser.parse_args()
    try:
        src, menu = plan()
    except RuntimeError as exc:
        print("ERROR:", exc)
        return 1
    changes = []
    for path, text in ((APPFILE, src), (MENUFILE, menu)):
        if path.read_text(encoding="utf8") != text:
            changes.append((path, text))
    logo_missing = not LOGODST.exists() and LOGOSRC.is_file()
    if not opts.aplicar:
        print("VERIFICACIÓN CORRECTA.")
        print("Archivos nuevos presentes; se conectará el boletín final a la aplicación.")
        for p, _ in changes:
            print("  Se modificará:", p.relative_to(ROOT))
        if logo_missing:
            print("  Se agregará el logotipo MINERD si falta.")
        print("Para instalar: .\\.venv\\Scripts\\python.exe scripts\\instalar_boletin_final.py --aplicar")
        return 0
    if not changes and not logo_missing:
        print("LISTO: el boletín final ya estaba conectado. No se duplicaron cambios.")
        return 0
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    for path, content in changes:
        backup = path.with_name(path.name + ".bak_final_" + stamp)
        shutil.copy2(path, backup)
        path.write_text(content, encoding="utf8")
        print("Actualizado:", path.relative_to(ROOT), "| Copia:", backup.name)
    if logo_missing:
        LOGODST.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(LOGOSRC, LOGODST)
        print("Logo MINERD instalado (no se reemplazó ningún logo existente).")
    print("LISTO: boletín final conectado. No se modificó SQLite.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
