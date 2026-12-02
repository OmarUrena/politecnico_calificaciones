"""Instalador seguro de acceso familiar. Ejecutar desde el proyecto Flask.

Comprobar:  .\.venv\Scripts\python.exe scripts\instalar_tutores.py
Aplicar:   .\.venv\Scripts\python.exe scripts\instalar_tutores.py --aplicar
Crear tabla: .\.venv\Scripts\python.exe -m flask --app run.py init-guardian-links
"""
import argparse
import json
import os
from datetime import datetime
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PAYLOAD = ROOT / "tutores_payload"
MANIFEST = PAYLOAD / "patches.json"


class InstallationError(Exception):
    pass


def safe_path(path):
    relative = Path(path)
    if relative.is_absolute() or ".." in relative.parts:
        raise InstallationError(f"Ruta no permitida: {path}")
    return ROOT / relative


def apply_changes(text, changes, path):
    """Solo se aplican fragmentos únicos; detecta versiones diferentes."""
    for index, operation in enumerate(changes, start=1):
        old, new = operation["old"], operation["new"]
        if not old or not new:
            raise InstallationError(f"Parche vacío: {path} #{index}")
        if text.count(new) == 1:  # Segunda ejecución: no duplicar contenidos.
            continue
        if text.count(old) != 1:
            raise InstallationError(
                f"Archivo incompatible: {path} (cambio {index}). "
                "No se ha modificado ningún archivo."
            )
        text = text.replace(old, new, 1)
    return text


def plan_updates():
    if not MANIFEST.is_file():
        raise InstallationError("No se encuentra tutores_payload/patches.json.")
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    updates = {}
    for patch in manifest["patches"]:
        destination = safe_path(patch["path"])
        if not destination.is_file():
            raise InstallationError(f"Falta el archivo: {patch['path']}")
        old = destination.read_bytes()
        try:
            new_text = apply_changes(old.decode("utf-8"), patch["changes"], patch["path"])
        except UnicodeDecodeError as error:
            raise InstallationError(f"Archivo no UTF-8: {patch['path']}") from error
        updated = new_text.encode("utf-8")
        if updated != old:
            updates[destination] = updated
    for entry in manifest["new_files"]:
        destination = safe_path(entry["destination"])
        source = PAYLOAD / entry["payload"]
        if not source.is_file():
            raise InstallationError(f"Falta un archivo de actualización: {entry['payload']}")
        updated = source.read_bytes()
        if destination.is_file():
            if destination.read_bytes() != updated:
                raise InstallationError(
                    f"Archivo existente diferente: {entry['destination']}. "
                    "No se sobrescribe para proteger tus cambios."
                )
        elif destination.exists():
            raise InstallationError(f"Ruta ocupada: {entry['destination']}")
        else:
            updates[destination] = updated
    # Analizar sintaxis antes de sobrescribir cualquier archivo.
    for destination, content in updates.items():
        if destination.suffix == ".py":
            try:
                compile(content, str(destination), "exec")
            except SyntaxError as error:
                raise InstallationError(f"Error de sintaxis en {destination}: {error}") from error
    return updates


def apply(updates):
    if not updates:
        print("ACTUALIZACIÓN YA INSTALADA. No se necesitan cambios.")
        return
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_root = ROOT / "respaldos_actualizacion_tutores" / stamp
    backup_root.mkdir(parents=True, exist_ok=False)
    originals = {}
    written = []
    try:
        for destination in updates:
            original = destination.read_bytes() if destination.exists() else None
            originals[destination] = original
            if original is not None:
                relative = destination.relative_to(ROOT)
                backup = backup_root / relative
                backup.parent.mkdir(parents=True, exist_ok=True)
                backup.write_bytes(original)
        for destination, content in updates.items():
            destination.parent.mkdir(parents=True, exist_ok=True)
            temporary = destination.with_name(destination.name + ".tutores.tmp")
            temporary.write_bytes(content)
            os.replace(temporary, destination)
            written.append(destination)
    except Exception:
        for destination in reversed(written):
            original = originals.get(destination)
            if original is None:
                destination.unlink(missing_ok=True)
            else:
                destination.write_bytes(original)
        raise
    print(f"ACTUALIZACIÓN APLICADA. Archivos actualizados: {len(updates)}")
    print(f"Respaldos guardados en: {backup_root}")
    print("Ahora ejecuta: .\\.venv\\Scripts\\python.exe -m flask --app run.py init-guardian-links")
    print("Y luego: .\\.venv\\Scripts\\python.exe -m pytest -q tests")


def main():
    parser = argparse.ArgumentParser(description="Instalar rol Padre/Madre/Tutor")
    parser.add_argument("--aplicar", action="store_true",
                        help="Realizar cambios después de verificarlos")
    args = parser.parse_args()
    if not (ROOT / "app" / "models.py").is_file():
        parser.error("Ejecuta el instalador dentro del proyecto politecnico_calificaciones.")
    try:
        updates = plan_updates()
        if not args.aplicar:
            print("VERIFICACIÓN CORRECTA.")
            print(f"Archivos pendientes de actualización: {len(updates)}")
            print("Para instalar usa el mismo comando con --aplicar.")
        else:
            apply(updates)
    except InstallationError as error:
        parser.exit(1, f"ERROR: {error}\n")


if __name__ == "__main__":
    main()
