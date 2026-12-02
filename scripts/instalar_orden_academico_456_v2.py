#!/usr/bin/env python3
r"""Corrige la presentación del orden académico por grado en boletines 4.º a 6.º.

Uso (PowerShell en la raíz del proyecto):
    .\.venv\Scripts\python.exe scripts\instalar_orden_academico_456_v2.py
    .\.venv\Scripts\python.exe scripts\instalar_orden_academico_456_v2.py --aplicar
"""
from __future__ import annotations

import argparse
import ast
from datetime import datetime
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parent.parent
MARK = "# ORDEN_ACADEMICO_4_5_6_V2"
CODE = r'''
# ORDEN_ACADEMICO_4_5_6_V2
# Corrección visual: respeta las calificaciones y asignaciones almacenadas.
_ordenar_boletin_previo_v2 = ordenar_filas_boletin

def _grado_boletin_456_v2(seccion):
    """Reconoce 4to., 5to. y 6to. sin depender del nombre de la sección ni del año."""
    grado = _normalizar(getattr(getattr(seccion, "grade", None), "name", ""))
    encontrado = re.match(r"^([456])(?=\D|$)", grado)
    return encontrado.group(1) if encontrado else None


def _indice_fila_boletin_456_v2(nombre):
    texto = _normalizar(nombre)
    if not texto:
        return None
    if "espanol" in texto or "lengua espanola" in texto:
        return 0
    if "ingles" in texto:
        return 1
    if "matemat" in texto:
        return 2
    if "social" in texto:
        return 3
    if "educacion fisica" in texto:
        return 6
    if "artistica" in texto or "artist" in texto:
        return 5
    if "religios" in texto or "formacion integral" in texto:
        return 7
    if "naturale" in texto or "biologia" in texto or "quimica" in texto or "fisica" == texto:
        return 4
    if "fisica" in texto and ("ciencias" in texto or "naturaleza" in texto):
        return 4
    return None


def _materia_explicita_contraria_v2(nombre, grado, indice):
    """No cambiar visualmente Química por Biología si está asignada explícitamente."""
    if indice != 4:
        return False
    texto = _normalizar(nombre)
    esperada = {"4": "biologia", "5": "quimica", "6": "fisica"}[grado]
    otras = {"biologia", "quimica", "fisica"} - {esperada}
    return any(re.search(r"\b" + otra + r"\b", texto) for otra in otras)


def ordenar_filas_boletin(seccion, courses, modules):
    """Orden y nombre oficial en boletines, solo en las filas ya existentes.

    No añade, borra ni combina asignaturas: preserva exactamente las notas de cada fila.
    La ordenación técnica anterior se conserva.
    """
    anterior = _ordenar_boletin_previo_v2(seccion, courses, modules)
    grado = _grado_boletin_456_v2(seccion)
    if grado is None or grado not in _CATALOG["academics"]:
        return anterior
    ano = str(getattr(getattr(seccion, "year", None), "name", "")).strip().replace("–", "-").replace("/", "-")
    if ano != _CATALOG["reference_year"]:
        return anterior

    courses.sort(key=lambda fila: (
        _indice_fila_boletin_456_v2(fila.get("name", ""))
        if _indice_fila_boletin_456_v2(fila.get("name", "")) is not None else 999
    ))
    ocurrencias = {}
    for fila in courses:
        indice = _indice_fila_boletin_456_v2(fila.get("name", ""))
        if indice is not None:
            ocurrencias[indice] = ocurrencias.get(indice, 0) + 1
    for fila in courses:
        nombre = fila.get("name", "")
        indice = _indice_fila_boletin_456_v2(nombre)
        if indice is None or ocurrencias.get(indice, 0) != 1:
            fila["display_name"] = nombre
        elif _materia_explicita_contraria_v2(nombre, grado, indice):
            fila["display_name"] = nombre
        else:
            fila["display_name"] = _CATALOG["academics"][grado][indice]
    return True
'''
PROOF = ROOT / "scripts" / "orden456_v2" / "test_orden_456_v2.py.txt"
PROOF_DEST = ROOT / "tests" / "test_orden_456_v2.py"
FILES = (
    "app/report_order.py",
    "app/templates/grading/report_print.html",
    "app/templates/grading/final_print.html",
)

def transformed(path, data):
    if path == FILES[0]:
        if MARK in data:
            return data
        if "def ordenar_filas_boletin(" not in data or "def _normalizar(" not in data:
            raise ValueError("No coincide el módulo app/report_order.py.")
        new = data.rstrip() + "\n\n" + CODE.strip() + "\n"
        ast.parse(new)
        return new

    if path == FILES[1]:
        old = '<tr><td class="subject">{{ course.name }}</td>'
        new = '<tr><td class="subject">{{ course.display_name or course.name }}</td>'
    else:
        old = '<td class="subject">{{ a.name }}</td>'
        new = '<td class="subject">{{ a.display_name or a.name }}</td>'
    if new in data:
        return data
    if data.count(old) != 1:
        raise ValueError(f"No se localizó la celda de nombre de asignatura: {path}")
    return data.replace(old, new, 1)

def prepare():
    if not PROOF.is_file():
        raise ValueError("Falta scripts/orden456_v2/test_orden_456_v2.py.txt")
    if not (ROOT / "app/data/orden_boletines_2026_2027.json").is_file():
        raise ValueError("Falta el catálogo académico instalado.")
    for path in ("app/grading.py", "app/final_reports.py"):
        if not (ROOT / path).is_file():
            raise ValueError(f"Falta {path}")
    if "ordenar_filas_boletin(section, courses, modules)" not in (
        ROOT / "app/grading.py").read_text(encoding="utf-8"):
        raise ValueError("Esta versión del boletín por períodos requiere revisión.")
    if "ordenar_filas_boletin(section, courses, modules)" not in (
        ROOT / "app/final_reports.py").read_text(encoding="utf-8"):
        raise ValueError("Esta versión del boletín definitivo requiere revisión.")

    changed = {}
    for path in FILES:
        p = ROOT / path
        if not p.is_file():
            raise ValueError(f"Falta {path}")
        data = p.read_text(encoding="utf-8")
        new = transformed(path, data)
        if new != data:
            changed[path] = new

    test = PROOF.read_text(encoding="utf-8")
    compile(test, str(PROOF_DEST), "exec")
    if PROOF_DEST.is_file() and PROOF_DEST.read_text(encoding="utf-8") != test:
        raise ValueError("tests/test_orden_456_v2.py ya existe con contenido diferente.")
    return changed, test

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--aplicar", action="store_true")
    args = parser.parse_args()
    try:
        changed, test = prepare()
    except (ValueError, OSError, SyntaxError) as exc:
        print("VERIFICACIÓN FALLIDA:", exc)
        print("No se modificó ningún archivo.")
        return 1
    print("VERIFICACIÓN CORRECTA")
    print("Archivos de aplicación por actualizar:", len(changed))
    for p in changed:
        print(" -", p)
    if not args.aplicar:
        print("Para aplicar, vuelve a ejecutar con --aplicar.")
        return 0
    if not changed and PROOF_DEST.exists():
        print("YA INSTALADO. No se realizaron cambios.")
        return 0
    respaldo = ROOT / "respaldos_orden_456_v2" / datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    for path in changed:
        backup = respaldo / path
        backup.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / path, backup)
    for path, data in changed.items():
        target = ROOT / path
        tmp = target.with_name(target.name + ".orden456v2.tmp")
        tmp.write_text(data, encoding="utf-8")
        tmp.replace(target)
    if not PROOF_DEST.is_file():
        PROOF_DEST.parent.mkdir(parents=True, exist_ok=True)
        PROOF_DEST.write_text(test, encoding="utf-8")
    print("ACTUALIZACIÓN APLICADA CORRECTAMENTE")
    if changed:
        print("Respaldos:", respaldo)
    print("No se modificó SQLite ni se tocaron las calificaciones.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
