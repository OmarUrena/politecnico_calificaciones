"""Pruebas basadas en los nombres de las asignaturas ya registradas."""
from pathlib import Path
from types import SimpleNamespace
from copy import deepcopy
import importlib.util
import pytest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("orden456_v2_pruebas", ROOT / "app/report_order.py")
ORDER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(ORDER)


def section(n, year="2026-2027"):
    return SimpleNamespace(
        name="A - Especialidad",
        grade=SimpleNamespace(name=f"{n}to."),
        year=SimpleNamespace(name=year),
    )


def filas_reales():
    names = [
        "Matemática",
        "Ciencias Naturales",
        "Lengua Española",
        "Formación Integral. Húmana y Religiosa",
        "Ciencias Sociales",
        "Educación Física",
        "Inglés Técnico",
        "Educación Artística",
    ]
    return [{"name": n, "score": n + "_nota"} for n in names]


@pytest.mark.parametrize("grade,english,science", [
    (4, "Lenguas Extranjeras – Inglés", "Ciencias de la Naturaleza – Biología"),
    (5, "Lenguas Extranjeras – Inglés Técnico", "Ciencias de la Naturaleza – Química"),
    (6, "Lenguas Extranjeras – Inglés Técnico", "Ciencias de la Naturaleza – Física"),
])
def test_nombres_y_orden_con_asignaturas_reales(grade, english, science):
    rows = filas_reales()
    before = {r["name"]: r["score"] for r in rows}
    assert ORDER.ordenar_filas_boletin(section(grade), rows, [])
    assert [r["display_name"] for r in rows] == [
        "Lengua Española", english, "Matemática", "Ciencias Sociales", science,
        "Educación Artística", "Educación Física", "Formación Integral Humana y Religiosa"
    ]
    assert {r["name"]: r["score"] for r in rows} == before
    assert len(rows) == 8


def test_orden_de_cualquier_seccion_del_ano_catalogado():
    rows = filas_reales()
    seccion = section(5, "2026-2027")
    seccion.name = "H - Sección nueva"
    assert ORDER.ordenar_filas_boletin(seccion, rows, [])
    assert "Química" in rows[4]["display_name"]


def test_otros_anos_no_se_modifican():
    rows = filas_reales()
    antes = deepcopy(rows)
    assert not ORDER.ordenar_filas_boletin(section(5, "2025-2026"), rows, [])
    assert rows == antes


def test_tercero_no_se_modifica():
    rows = filas_reales()
    before = deepcopy(rows)
    ORDER.ordenar_filas_boletin(section(3), rows, [])
    assert rows == before


def test_materias_desconocidas_o_incompatibles_no_se_convierten_en_otra():
    rows = [
        {"name": "Optativa", "score": "60"},
        {"name": "Ciencias de la Naturaleza - Química", "score": "77"},
        {"name": "Matemática", "score": "99"},
    ]
    ORDER.ordenar_filas_boletin(section(4), rows, [])
    assert [r["name"] for r in rows] == [
        "Matemática", "Ciencias de la Naturaleza - Química", "Optativa"
    ]
    assert rows[1]["display_name"] == "Ciencias de la Naturaleza - Química"
    assert [r["score"] for r in rows] == ["99", "77", "60"]


def test_no_elimina_duplicados():
    rows = [{"name": "Formación Integral Humana y Religiosa", "score": i} for i in (87, 90)]
    ORDER.ordenar_filas_boletin(section(5), rows, [])
    assert len(rows) == 2
    assert {r["score"] for r in rows} == {87, 90}


def test_plantillas_leen_nombre_visual():
    p1 = (ROOT / "app/templates/grading/final_print.html").read_text(encoding="utf-8")
    p2 = (ROOT / "app/templates/grading/report_print.html").read_text(encoding="utf-8")
    assert "{{ a.display_name or a.name }}" in p1
    assert "{{ course.display_name or course.name }}" in p2
