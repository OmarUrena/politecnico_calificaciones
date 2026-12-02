"""Regresión del orden oficial académico de 4.º a 6.º (sin base de datos)."""
from copy import deepcopy
import importlib.util
from pathlib import Path
from types import SimpleNamespace

import pytest


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "catalogo_academico_456", ROOT / "app" / "report_order.py"
)
CATALOGO = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CATALOGO)


def seccion(grado, letra="A", ano="2026-2027"):
    return SimpleNamespace(
        grade=SimpleNamespace(name=f"{grado}to."),
        name=f"{letra} Informática",
        year=SimpleNamespace(name=ano),
    )


@pytest.mark.parametrize("grado,ciencia,ingles", [
    (4, "Biología", "Inglés"),
    (5, "Química", "Inglés Técnico"),
    (6, "Física", "Inglés Técnico"),
])
def test_orden_y_rotulos_oficiales_por_grado(grado, ciencia, ingles):
    nombres = [
        "Matemática", "Formación Integral Humana y Religiosa",
        "Ciencias Sociales", "Inglés", "Educación Física",
        "Ciencias de la Naturaleza", "Lengua Española", "Educación Artística",
    ]
    filas = [{"name": nombre, "groups": [[indice, 75, None, None]]}
             for indice, nombre in enumerate(nombres)]
    guardado = {fila["name"]: deepcopy(fila["groups"]) for fila in filas}
    assert CATALOGO.ordenar_filas_boletin(seccion(grado), filas, [])
    assert [fila["display_name"] for fila in filas] == CATALOGO._CATALOG["academics"][str(grado)]
    assert ciencia in filas[4]["display_name"]
    assert ingles in filas[1]["display_name"]
    assert set(fila["name"] for fila in filas) == set(nombres)
    assert all(fila["groups"] == guardado[fila["name"]] for fila in filas)


def test_catalogo_explicito_coincide_con_las_imagenes():
    esperado = {
        "4": ("Lenguas Extranjeras – Inglés", "Ciencias de la Naturaleza – Biología"),
        "5": ("Lenguas Extranjeras – Inglés Técnico", "Ciencias de la Naturaleza – Química"),
        "6": ("Lenguas Extranjeras – Inglés Técnico", "Ciencias de la Naturaleza – Física"),
    }
    for grado, (ingles, ciencia) in esperado.items():
        materias = CATALOGO._CATALOG["academics"][grado]
        assert len(materias) == 8
        assert materias[1] == ingles
        assert materias[4] == ciencia


def test_no_oculta_materia_de_otra_especialidad_ni_descarta_desconocidas():
    filas = [
        {"name": "Taller opcional", "cf": "88"},
        {"name": "Ciencias de la Naturaleza - Química", "cf": "77"},
        {"name": "Lengua Española", "cf": "90"},
    ]
    assert CATALOGO.ordenar_filas_boletin(seccion(4), filas, [])
    assert [f["name"] for f in filas] == [
        "Lengua Española",
        "Ciencias de la Naturaleza - Química",
        "Taller opcional",
    ]
    assert filas[1]["display_name"] == "Ciencias de la Naturaleza - Química"
    assert [f["cf"] for f in filas] == ["90", "77", "88"]


def test_no_finge_asignaturas_duplicadas():
    filas = [{"name": "Inglés"}, {"name": "Inglés Técnico"}]
    CATALOGO.ordenar_filas_boletin(seccion(5), filas, [])
    assert [f["display_name"] for f in filas] == ["Inglés", "Inglés Técnico"]


def test_otro_ano_y_tercero_inalterados():
    for s in (seccion(3), seccion(4, ano="2025-2026")):
        filas = [{"name": "Matemática"}, {"name": "Lengua Española"}]
        sin_cambios = deepcopy(filas)
        assert not CATALOGO.ordenar_filas_boletin(s, filas, [])
        assert filas == sin_cambios


def test_secciones_fuera_del_catalogo_de_modulos_conservan_orden_academico():
    filas = [{"name": "Matemática"}, {"name": "Lengua Española"}]
    assert CATALOGO.ordenar_filas_boletin(seccion(6, letra="G"), filas, [])
    assert [f["display_name"] for f in filas] == ["Lengua Española", "Matemática"]


def test_tablas_de_boletin_utilizan_rotulos_sin_modificar_nombres_originales():
    final = (ROOT / "app/templates/grading/final_print.html").read_text(encoding="utf-8")
    periodico = (ROOT / "app/templates/grading/report_print.html").read_text(encoding="utf-8")
    assert '{{ a.display_name or a.name }}' in final
    assert '{{ course.display_name or course.name }}' in periodico
