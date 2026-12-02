r"""Instalar los tres roles de consulta desde la raíz del proyecto, con respaldo automático.

Uso:
  .\.venv\Scripts\python.exe scripts\instalar_roles_consulta.py
  .\.venv\Scripts\python.exe scripts\instalar_roles_consulta.py --aplicar
"""
import argparse
import json
import shutil
import sys
from datetime import datetime
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description="Instalar Psicólogo/a, Coordinador/a y Vinculadora (solo consulta).")
    parser.add_argument("--aplicar", action="store_true", help="Aplicar los cambios después de verificarlos.")
    args = parser.parse_args()

    script_dir = Path(__file__).resolve().parent
    root = script_dir.parent
    if not (root / "run.py").is_file() or not (root / "app/models.py").is_file():
        print("ERROR: Coloca la carpeta scripts en la raíz del proyecto, junto a run.py.")
        return 1
    if "ROL_CONSULTA_V1" in (root / "app/__init__.py").read_text(encoding="utf-8"):
        print("Roles de consulta ya instalados. No hay cambios que aplicar.")
        return 0

    changes = json.loads((script_dir / "roles_consulta_cambios.json").read_text(encoding="utf-8"))
    staged = {}
    try:
        for change in changes:
            relative = change["file"]
            path = root / relative
            # La ruta del acta no existe en versiones anteriores: no obliga a crearla.
            if relative == "app/actas.py" and not path.exists():
                continue
            original = staged.get(relative)
            if original is None:
                original = path.read_text(encoding="utf-8")
            old, new, count = change["old"], change["new"], change["count"]
            found = original.count(old)
            if (count == -1 and found == 0) or (count != -1 and found != count):
                raise RuntimeError(
                    f"{relative}: la plantilla o el código no coincide con esta versión "
                    f"(esperado {count}, encontrado {found})."
                )
            staged[relative] = original.replace(old, new)

        for relative, value in staged.items():
            if relative.endswith(".py"):
                compile(value, relative, "exec")
        try:
            from jinja2 import Environment
        except ImportError:
            print("Aviso: no se pudo validar la sintaxis Jinja (dependencia no instalada).")
        else:
            for relative, value in staged.items():
                if relative.endswith(".html"):
                    Environment().parse(value)
    except (OSError, RuntimeError, SyntaxError) as exc:
        print("ERROR EN LA VERIFICACIÓN:", exc)
        print("No se ha modificado ningún archivo.")
        return 1

    print(f"VERIFICACIÓN CORRECTA. Archivos listos: {len(staged)}.")
    for file in staged:
        print("  -", file)
    if not args.aplicar:
        print("Para aplicar: .\\.venv\\Scripts\\python.exe scripts\\instalar_roles_consulta.py --aplicar")
        return 0

    backup_dir = root / "respaldos_roles_consulta" / datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    try:
        for relative in staged:
            target = backup_dir / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(root / relative, target)
        for relative, value in staged.items():
            (root / relative).write_text(value, encoding="utf-8")
    except OSError as exc:
        for relative in staged:
            source = backup_dir / relative
            if source.exists():
                shutil.copy2(source, root / relative)
        print("ERROR; se restauraron los archivos desde el respaldo:", exc)
        return 1

    print("LISTO: roles de consulta instalados sin modificar SQLite.")
    print("Respaldo de los archivos:", backup_dir)
    print("Ejecuta pytest -q antes de iniciar Flask.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
