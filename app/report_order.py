"""Orden de filas de boletines 2026-2027, sin alterar notas ni datos académicos.

Catálogo: app/data/orden_boletines_2026_2027.json.
El orden es exclusivamente visual: se aplican sort() a listas ya construidas.
"""
from difflib import SequenceMatcher
from functools import lru_cache
import json
from pathlib import Path
import re
import unicodedata


_CATALOG_FILE = Path(__file__).resolve().parent / "data" / "orden_boletines_2026_2027.json"
_CATALOG = json.loads(_CATALOG_FILE.read_text(encoding="utf-8"))


def _normalizar(valor):
    texto = unicodedata.normalize("NFKD", str(valor or "").casefold())
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    texto = texto.replace("&", " y ")
    return " ".join(re.findall(r"[a-z0-9]+", texto))


def clave_seccion(seccion):
    """Retorna (grado, letra) solo para secciones del año catalogado."""
    year = getattr(getattr(seccion, "year", None), "name", "")
    if str(year).strip().replace("–", "-") != _CATALOG["reference_year"]:
        return None
    grado_texto = str(getattr(getattr(seccion, "grade", None), "name", "")).strip()
    grado = re.match(r"^([456])(?=\D|$)", grado_texto)
    if not grado:
        return None
    seccion_texto = str(getattr(seccion, "name", "")).strip()
    letra = re.match(r"^([A-F])(?=\W|$)", seccion_texto, flags=re.I)
    if not letra:
        letra = re.search(r"\bsecci[oó]n\s+([A-F])\b", seccion_texto, flags=re.I)
    if not letra:
        return None
    clave = (grado.group(1), letra.group(1).upper())
    return clave if clave[1] in _CATALOG["modules"].get(clave[0], {}) else None


def _indice_academico(nombre):
    """Equivalencias amplias para los ocho grupos de asignaturas de 4.º a 6.º."""
    texto = _normalizar(nombre)
    if "espanol" in texto or "lengua espanola" in texto:
        return 0
    if "ingles" in texto:
        return 1
    if "matemat" in texto:
        return 2
    if "social" in texto:
        return 3
    if "artist" in texto:
        return 5
    if "educacion fisica" in texto:
        return 6
    if "religios" in texto or "formacion integral" in texto:
        return 7
    if "naturaleza" in texto or "biologia" in texto or "quimica" in texto or (
        "fisica" in texto and ("ciencia" in texto or "natur" in texto)
    ):
        return 4
    return None


@lru_cache(maxsize=1024)
def _indice_modulo(nombre, grado, letra):
    catalogo = _CATALOG["modules"].get(grado, {}).get(letra, [])
    texto = _normalizar(nombre)
    if not texto:
        return None
    esperado = [_normalizar(item) for item in catalogo]
    if texto in esperado:
        return esperado.index(texto)
    # Algunas fichas existentes tienen pequeñas diferencias de ortografía
    # (p. ej., "base" frente a "bases"). No equiparar nombres ambiguos.
    similitudes = sorted(
        ((SequenceMatcher(None, texto, key).ratio(), indice)
         for indice, key in enumerate(esperado)),
        reverse=True,
    )
    if similitudes and similitudes[0][0] >= 0.87:
        segundo = similitudes[1][0] if len(similitudes) > 1 else 0.0
        if similitudes[0][0] - segundo >= 0.06:
            return similitudes[0][1]
    return None


def diagnosticar_orden(seccion, courses, modules):
    """Retorna nombres no reconocidos; no modifica las listas recibidas."""
    clave = clave_seccion(seccion)
    if clave is None:
        return None
    grado, letra = clave
    return {
        "grado": grado,
        "seccion": letra,
        "academicas_sin_equivalencia": [
            item["name"] for item in courses
            if _indice_academico(item["name"]) is None
        ],
        "modulos_sin_equivalencia": [
            item["name"] for item in modules
            if _indice_modulo(item["name"], grado, letra) is None
        ],
        "academicas_esperadas": list(_CATALOG["academics"][grado]),
        "modulos_esperados": list(_CATALOG["modules"][grado][letra]),
    }


def _ordenar_filas_boletin_base(seccion, courses, modules):
    """Ordena *in situ* las filas existentes, conservando las notas y el resto.

    Materias o módulos desconocidos se dejan al final sin descartarlos.
    No crea asignaturas, módulos, notas ni matrículas.
    """
    clave = clave_seccion(seccion)
    if clave is None:
        return False
    grado, letra = clave
    courses.sort(key=lambda item: (
        _indice_academico(item["name"])
        if _indice_academico(item["name"]) is not None else 999
    ))
    modules.sort(key=lambda item: (
        _indice_modulo(item["name"], grado, letra)
        if _indice_modulo(item["name"], grado, letra) is not None else 999
    ))
    return True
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
