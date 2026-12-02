#!/usr/bin/env python3
"""Corrige orden y numeración visual del registro de 3.º sin tocar SQLite."""
from __future__ import annotations
import argparse
import datetime
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ROUTE_FILE = ROOT / "app" / "grading.py"
TEMPLATE_FILE = ROOT / "app" / "templates" / "grading" / "official.html"
EXPECTED_ORDER = "Enrollment.numero_orden.is_(None), Enrollment.numero_orden, Enrollment.id"

def corregir_ruta(source: str) -> tuple[str, bool]:
    marker = "def official_sheet("
    if marker not in source:
        raise RuntimeError("No aparece official_sheet() en app/grading.py. No se modificó nada.")
    start = source.index(marker)
    nxt = source.find("\n@grading_bp.route(", start + len(marker))
    end = len(source) if nxt == -1 else nxt
    body = source[start:end]
    if EXPECTED_ORDER in body:
        return source, False
    new_body, count = re.subn(
        r"\.order_by\(\s*Enrollment\.id\s*\)",
        ".order_by(" + EXPECTED_ORDER + ")",
        body,
    )
    if count != 1:
        raise RuntimeError(
            f"Se esperaban 1 consulta por ID en official_sheet(), pero hay {count}. "
            "No se modificó nada; revisa el código actual."
        )
    return source[:start] + new_body + source[end:], True

def corregir_plantilla(source: str) -> tuple[str, bool]:
    if "enrollment.numero_orden" in source:
        return source, False
    pattern = (r"\{\{\s*loop\.index\s*\}\}"
               r"(\s*\.\s*)"
               r"\{\{\s*enrollment\.student\.user\.full_name\s*\}\}")
    replacement = ("{{ enrollment.numero_orden if enrollment.numero_orden "
                   "is not none else '—' }}. "
                   "{{ enrollment.student.user.full_name }}")
    new_source, count = re.subn(pattern, lambda _: replacement, source)
    if count != 1:
        raise RuntimeError(
            f"Se esperaba 1 numeración con loop.index en official.html, pero hay {count}. "
            "No se modificó nada; revisa la plantilla actual."
        )
    return new_source, True

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Ordenar calificaciones de 3.º por número de orden manual."
    )
    parser.add_argument(
        "--aplicar", action="store_true",
        help="Aplicar la corrección creando copias de seguridad de los archivos."
    )
    args = parser.parse_args()

    original = {}
    updated = {}
    changed = {}
    for path, fixer in ((ROUTE_FILE, corregir_ruta), (TEMPLATE_FILE, corregir_plantilla)):
        if not path.is_file():
            raise SystemExit(f"Archivo no encontrado: {path}")
        raw = path.read_text(encoding="utf-8")
        original[path] = raw
        try:
            new, did_change = fixer(raw)
        except RuntimeError as exc:
            raise SystemExit(f"ERROR: {exc}")
        updated[path] = new
        changed[path] = did_change

    # Verificar sintaxis de Python antes de escribir.
    import ast
    ast.parse(updated[ROUTE_FILE], filename=str(ROUTE_FILE))
    print("Sección: 3.º, registro MINERD.")
    for path in (ROUTE_FILE, TEMPLATE_FILE):
        print(f"- {path.relative_to(ROOT)}: {'hay cambios pendientes' if changed[path] else 'ya está corregido'}")

    if not args.aplicar:
        print("COMPROBACIÓN: no se cambió ningún archivo. Ejecuta con --aplicar para corregir.")
        return

    if not any(changed.values()):
        print("No se necesitan cambios.")
        return

    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    for path in (ROUTE_FILE, TEMPLATE_FILE):
        if not changed[path]:
            continue
        backup = path.with_name(path.name + f".backup_{stamp}")
        shutil.copy2(path, backup)
        path.write_text(updated[path], encoding="utf-8")
        print(f"Corregido: {path.relative_to(ROOT)}")
        print(f"Respaldo: {backup.name}")
    print("Listo. SQLite y las calificaciones NO fueron modificadas.")
    print("Reinicia Flask, abre el registro MINERD y verifica el orden de los estudiantes.")

if __name__ == "__main__":
    main()
