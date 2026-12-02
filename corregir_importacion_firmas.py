"""Añade los imports de firmas que faltan en app/grading.py.
No modifica SQLite ni reemplaza el resto del archivo.
"""
from pathlib import Path
from datetime import datetime
import ast
import re
import shutil
import sys

REQUIRED = ("SchoolYearDirector", "SectionHomeroomTeacher")

def main():
    root = Path(__file__).resolve().parent
    path = root / "app" / "grading.py"
    models = root / "app" / "models.py"
    if not path.is_file() or not models.is_file():
        print("ERROR: Coloca este script en la carpeta principal del proyecto, junto a run.py.")
        return 1

    model_names = {node.name for node in ast.parse(models.read_text(encoding="utf-8-sig")).body
                   if isinstance(node, ast.ClassDef)}
    absent = [name for name in REQUIRED if name not in model_names]
    if absent:
        print("ERROR: Faltan modelos en app/models.py:", ", ".join(absent))
        print("Comprueba que instalaste todos los archivos de la actualización de firmas.")
        return 1

    raw = path.read_bytes()
    content = raw.decode("utf-8-sig")
    tree = ast.parse(content)
    imported = {
        alias.name
        for node in tree.body
        if isinstance(node, ast.ImportFrom) and node.module == "app.models"
        for alias in node.names
    }
    missing = [name for name in REQUIRED if name not in imported]
    if not missing:
        print("LISTO: las importaciones ya están presentes; no se modificó nada.")
        return 0

    match = re.search(r"^from app\.models import \(\r?\n(?P<body>.*?)^\)", content,
                      re.MULTILINE | re.DOTALL)
    if not match:
        print("ERROR: no reconozco el bloque de importaciones de app/grading.py.")
        print("No se modificó nada. Comparte las primeras 20 líneas del archivo.")
        return 1

    ending = "\r\n" if "\r\n" in content else "\n"
    new_content = (content[:match.end()-1] +
                   "    " + ", ".join(missing) + "," + ending +
                   content[match.end()-1:])
    ast.parse(new_content)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    backup = path.with_name(f"grading.py.bak_firmas_{stamp}")
    shutil.copy2(path, backup)
    try:
        path.write_bytes((b"\xef\xbb\xbf" if raw.startswith(b"\xef\xbb\xbf") else b"") +
                         new_content.encode("utf-8"))
    except Exception:
        shutil.copy2(backup, path)
        raise

    print("LISTO: se corrigieron las importaciones de firmas.")
    print("Archivo:", path)
    print("Copia de seguridad:", backup)
    print("Prueba ahora: .\\.venv\\Scripts\\python.exe -m pytest -q")
    return 0

if __name__ == "__main__":
    try:
        sys.exit(main())
    except (SyntaxError, UnicodeError, OSError) as error:
        print("ERROR:", error)
        sys.exit(1)
