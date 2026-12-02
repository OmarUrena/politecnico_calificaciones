#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Instalador comprobable de la PWA, compatible con el ZIP mi proyecto2.zip.
Primero verifica y, con --aplicar, guarda respaldos antes de actualizar.
No accede a la base de datos ni a .env.
"""
import argparse
from datetime import datetime
import hashlib
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAYLOAD = ROOT / "pwa_archivos"
EXPECTED_ORIGINAL = {'app/__init__.py': '404877648005c7acb1d7d8df4b5483c341cb6d55b16b13e7733723abe9e392de', 'app/templates/base.html': '5b6246c712b81650a27016f09e9a8fa6ea747fd941280093359bb29f70bff7c9', 'app/templates/student/my_grades.html': 'c448cb0d9d1c9eba9fbd69d33acce8f7a67aeedbb141b2da7a7104947237c5ee', 'app/static/css/style.css': '46777a73156374a66ab92f6074ebc64741eafc3a8ba41981be58fd4cb12f0db2', 'app/pwa.py': None, 'app/templates/pwa/install.html': None, 'app/static/pwa/manifest.webmanifest': None, 'app/static/pwa/sw.js': None, 'app/static/pwa/install.js': None, 'app/static/pwa/offline.html': None, 'app/static/pwa/icon-192.png': None, 'app/static/pwa/icon-512.png': None, 'app/static/pwa/icon-maskable-512.png': None, 'tests/test_pwa.py': None}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description="Instalar PWA sin alterar datos.")
    parser.add_argument("--aplicar", action="store_true",
                        help="Realizar la actualización (por defecto solo verificar)")
    args = parser.parse_args()

    changes = []
    errors = []
    for rel, old_hash in EXPECTED_ORIGINAL.items():
        old = ROOT / rel
        new = PAYLOAD / rel
        if not new.is_file():
            errors.append("Falta archivo del paquete: " + rel)
            continue
        new_hash = digest(new)
        if old.exists():
            current_hash = digest(old)
            if current_hash == new_hash:
                continue  # Ya instalado.
            if old_hash is None or current_hash != old_hash:
                errors.append("Archivo modificado o de otra versión: " + rel)
                continue
        elif old_hash is not None:
            errors.append("Falta un archivo necesario del proyecto: " + rel)
            continue
        changes.append((old, new, rel))

    if errors:
        print("COMPATIBILIDAD NO VERIFICADA. No se cambió ningún archivo.")
        for detail in errors:
            print(" -", detail)
        print("Envía el ZIP actual del proyecto para adaptar el parche; no fuerces cambios.")
        return 1

    if not changes:
        print("ACTUALIZACIÓN YA INSTALADA. No se modificó nada.")
        return 0

    print("VERIFICACIÓN CORRECTA: {} archivos por actualizar.".format(len(changes)))
    if not args.aplicar:
        print("Para instalar: .\\.venv\\Scripts\\python.exe scripts\\instalar_pwa.py --aplicar")
        return 0

    backup = ROOT / "respaldos_pwa" / datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    for old, new, rel in changes:
        if old.exists():
            dest = backup / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(old, dest)

    for old, new, rel in changes:
        old.parent.mkdir(parents=True, exist_ok=True)
        temp = old.with_name(old.name + ".pwa_tmp")
        shutil.copy2(new, temp)
        temp.replace(old)

    print("INSTALACIÓN COMPLETADA. {} archivos actualizados.".format(len(changes)))
    print("Respaldos de originales:", backup if backup.exists() else "(sin archivos anteriores)")
    print("No se modificó ni leyó la base de datos ni el archivo .env.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
