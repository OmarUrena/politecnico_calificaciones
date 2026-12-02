#!/usr/bin/env python3
r"""Corrección visual de orden académico 4.º a 6.º; sin tocar datos ni SQLite.

Ejecutar dentro de politecnico_calificaciones:
    .\.venv\Scripts\python.exe scripts\instalar_orden_academico_456.py
    .\.venv\Scripts\python.exe scripts\instalar_orden_academico_456.py --aplicar
"""
from __future__ import annotations

import argparse
import ast
import datetime as dt
from pathlib import Path
import re
import shutil
import sys

MARCA = "# ORDEN_ACADEMICO_4_5_6_GRADO_V1"
ROOT = Path(__file__).resolve().parent.parent
ARCHIVOS = (
    "app/report_order.py",
    "app/templates/grading/final_print.html",
    "app/templates/grading/report_print.html",
)
PRUEBA_ORIGEN = ROOT / "scripts" / "orden_456_payload" / "test_orden_academico_456.py.txt"
PRUEBA_DESTINO = ROOT / "tests" / "test_orden_academico_456.py"

AMPLIACION = r'''

# ORDEN_ACADEMICO_4_5_6_GRADO_V1
def _grado_para_boletin_oficial(seccion):
    """4, 5 o 6 en el año del catálogo; independiente de la letra de sección."""
    ano = str(getattr(getattr(seccion, "year", None), "name", "")).strip()
    if ano.replace("–", "-") != _CATALOG["reference_year"]:
        return None
    grado = str(getattr(getattr(seccion, "grade", None), "name", "")).strip()
    match = re.match(r"^([456])(?=\D|$)", grado)
    return match.group(1) if match else None


def _rotulo_academico_oficial(nombre, grado):
    """Solo presentación. No cambia las asignaciones reales ni las notas."""
    indice = _indice_academico(nombre)
    if indice is None:
        return nombre
    texto = _normalizar(nombre)
    # No ocultar una asignatura explícitamente diferente a la del grado.
    if indice == 1 and grado == "4" and "tecnico" in texto:
        return nombre
    incompatibles = {
        "4": ("quimica", "fisica"),
        "5": ("biologia", "fisica"),
        "6": ("biologia", "quimica"),
    }
    if indice == 4 and any(palabra in texto for palabra in incompatibles[grado]):
        return nombre
    return _CATALOG["academics"][grado][indice]


def ordenar_filas_boletin(seccion, courses, modules):
    """Conserva el orden técnico existente y corrige el orden visual académico.

    Las filas desconocidas o duplicadas se conservan, siempre con sus notas.
    Los rótulos oficiales se almacenan solo como display_name temporal.
    """
    resultado_anterior = _ordenar_filas_boletin_base(seccion, courses, modules)
    grado = _grado_para_boletin_oficial(seccion)
    if grado is None:
        return resultado_anterior

    def posicion(fila):
        indice = _indice_academico(fila.get("name", ""))
        return indice if indice is not None else 999

    courses.sort(key=posicion)
    frecuencias = {}
    for fila in courses:
        indice = _indice_academico(fila.get("name", ""))
        if indice is not None:
            frecuencias[indice] = frecuencias.get(indice, 0) + 1
    for fila in courses:
        original = fila.get("name", "")
        indice = _indice_academico(original)
        fila["display_name"] = (
            _rotulo_academico_oficial(original, grado)
            if indice is not None and frecuencias[indice] == 1
            else original
        )
    return True
'''


def actualizar_orden(texto: str) -> str:
    if MARCA in texto:
        return texto
    if "def _indice_academico(" not in texto or "def clave_seccion(" not in texto:
        raise ValueError("El catálogo de orden académico no tiene la estructura esperada.")
    arbol = ast.parse(texto)
    funciones = [
        node for node in arbol.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        and node.name == "ordenar_filas_boletin"
    ]
    if len(funciones) != 1:
        raise ValueError("No se encontró una sola función ordenar_filas_boletin.")
    lineas = texto.splitlines(keepends=True)
    indice = funciones[0].lineno - 1
    patron = r"^def ordenar_filas_boletin\("
    if not re.match(patron, lineas[indice]):
        raise ValueError("La función de orden no tiene una declaración compatible.")
    lineas[indice] = re.sub(
        patron, "def _ordenar_filas_boletin_base(", lineas[indice], count=1
    )
    actualizado = "".join(lineas).rstrip() + "\n" + AMPLIACION.lstrip("\n")
    compile(actualizado, "app/report_order.py", "exec")
    return actualizado


def cambiar_unico(texto: str, anterior: str, nuevo: str, nombre: str) -> str:
    if nuevo in texto:
        return texto
    if texto.count(anterior) != 1:
        raise ValueError(
            f"{nombre}: no se encontró exactamente una coincidencia para la celda académica."
        )
    return texto.replace(anterior, nuevo, 1)


def preparar():
    contenidos = {}
    for archivo in ARCHIVOS:
        ruta = ROOT / archivo
        if not ruta.is_file():
            raise ValueError(f"No existe {ruta}. Comprueba la carpeta del proyecto.")
        contenidos[archivo] = ruta.read_text(encoding="utf-8")

    nuevos = {}
    nuevos[ARCHIVOS[0]] = actualizar_orden(contenidos[ARCHIVOS[0]])
    nuevos[ARCHIVOS[1]] = cambiar_unico(
        contenidos[ARCHIVOS[1]],
        '<td class="subject">{{ a.name }}</td>',
        '<td class="subject">{{ a.display_name or a.name }}</td>',
        ARCHIVOS[1],
    )
    nuevos[ARCHIVOS[2]] = cambiar_unico(
        contenidos[ARCHIVOS[2]],
        '<tr><td class="subject">{{ course.name }}</td>',
        '<tr><td class="subject">{{ course.display_name or course.name }}</td>',
        ARCHIVOS[2],
    )
    if not PRUEBA_ORIGEN.is_file():
        raise ValueError("No se encontró el archivo de pruebas del instalador.")
    if not (ROOT / "app/data/orden_boletines_2026_2027.json").is_file():
        raise ValueError("No se encontró el catálogo de materias 2026-2027.")

    for grado, marcador in [("4", "Biología"), ("5", "Química"), ("6", "Física")]:
        if marcador not in (ROOT / "app/data/orden_boletines_2026_2027.json").read_text(encoding="utf-8"):
            raise ValueError(f"Falta la materia de Ciencias Naturales de {grado}.")

    cambios = {archivo: nuevo for archivo, nuevo in nuevos.items()
               if nuevo != contenidos[archivo]}
    pruebas_nuevas = PRUEBA_ORIGEN.read_text(encoding="utf-8")
    compile(pruebas_nuevas, str(PRUEBA_DESTINO), "exec")
    if PRUEBA_DESTINO.is_file() and PRUEBA_DESTINO.read_text(encoding="utf-8") != pruebas_nuevas:
        raise ValueError(
            "Ya existe tests/test_orden_academico_456.py con contenido diferente; "
            "no se reemplazará automáticamente."
        )
    return cambios, pruebas_nuevas


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--aplicar", action="store_true", help="Aplicar el cambio.")
    opciones = parser.parse_args()
    try:
        cambios, pruebas_nuevas = preparar()
    except (ValueError, OSError, SyntaxError) as e:
        print("VERIFICACIÓN FALLIDA:", e)
        print("No se modificó ningún archivo.")
        return 1

    print("VERIFICACION CORRECTA")
    print("Archivos de aplicación que requieren cambio:", len(cambios))
    for archivo in cambios:
        print(" -", archivo)
    if not opciones.aplicar:
        print("\nPara instalar ejecuta este mismo script con --aplicar.")
        return 0
    if not cambios and PRUEBA_DESTINO.exists():
        print("YA INSTALADO. No se realizaron modificaciones.")
        return 0

    fecha = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
    respaldo = ROOT / "respaldos_orden_academico_456" / fecha
    for archivo in cambios:
        destino = respaldo / archivo
        destino.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / archivo, destino)

    # Los archivos se validan todos ANTES de modificar el primero.
    for archivo, contenido in cambios.items():
        ruta = ROOT / archivo
        temporal = ruta.with_name(ruta.name + ".orden456.tmp")
        temporal.write_text(contenido, encoding="utf-8")
        temporal.replace(ruta)
    if not PRUEBA_DESTINO.exists():
        PRUEBA_DESTINO.parent.mkdir(parents=True, exist_ok=True)
        PRUEBA_DESTINO.write_text(pruebas_nuevas, encoding="utf-8")
    print("ACTUALIZACIÓN APLICADA CORRECTAMENTE")
    if cambios:
        print("Respaldos en:", respaldo)
    print("No se modificaron matrículas, cursos, notas ni la base de datos.")
    return 0


if __name__ == "__main__":
    sys.exit(main())