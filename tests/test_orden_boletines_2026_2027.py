"""Pruebas del orden visual de los 16 boletines técnicos 2026-2027."""
from copy import deepcopy
from types import SimpleNamespace

from app.report_order import _CATALOG, clave_seccion, diagnosticar_orden, ordenar_filas_boletin


def make_section(grado, letra, ano="2026-2027"):
    return SimpleNamespace(
        grade=SimpleNamespace(name=f"{grado}to."),
        name=f"{letra} Especialidad",
        year=SimpleNamespace(name=ano),
    )


def test_todas_las_secciones_tienen_orden_exacto_y_no_alteran_las_notas():
    assert sum(map(len, _CATALOG["modules"].values())) == 16
    for grado, secciones in _CATALOG["modules"].items():
        for letra, esperados in secciones.items():
            section = make_section(grado, letra)
            assert clave_seccion(section) == (grado, letra)
            modulos = [
                {"name": nombre, "values": {1: f"{i}/15"}, "total": ""}
                for i, nombre in enumerate(reversed(esperados), start=1)
            ]
            academicas = [
                {"name": nombre, "groups": [[i, None, None, None]]}
                for i, nombre in enumerate(reversed(_CATALOG["academics"][grado]), start=1)
            ]
            datos_antes = {
                m["name"]: deepcopy(m["values"]) for m in modulos
            }
            notas_antes = {
                a["name"]: deepcopy(a["groups"]) for a in academicas
            }
            assert ordenar_filas_boletin(section, academicas, modulos)
            assert [m["name"] for m in modulos] == esperados
            assert [a["name"] for a in academicas] == _CATALOG["academics"][grado]
            assert all(m["values"] == datos_antes[m["name"]] for m in modulos)
            assert all(a["groups"] == notas_antes[a["name"]] for a in academicas)


def test_secciones_reales_nombre_ampliado_y_sin_renombrar():
    seccion = make_section(4, "A")
    seccion.name = "A Informática"
    modules = [
        {"name": "Diseño y desarrollo de bases de datos", "values": {1: "9/10"}},
        {"name": "Tecnologias digitales", "values": {1: "8/10"}},
        {"name": "Módulo adicional", "values": {}},
    ]
    ordenar_filas_boletin(seccion, [], modules)
    assert [m["name"] for m in modules] == [
        "Tecnologias digitales", "Diseño y desarrollo de bases de datos", "Módulo adicional"
    ]
    diag = diagnosticar_orden(seccion, [], modules)
    assert diag["modulos_sin_equivalencia"] == ["Módulo adicional"]


def test_no_cambia_tercero_ni_otros_anos():
    for grado, ano in [(3, "2026-2027"), (4, "2025-2026")]:
        section = make_section(grado, "A", ano)
        filas = [{"name": "Matemática"}, {"name": "Lengua Española"}]
        tecnicos = [{"name": "Otro"}, {"name": "Emprendimiento"}]
        assert not ordenar_filas_boletin(section, filas, tecnicos)
        assert [x["name"] for x in filas] == ["Matemática", "Lengua Española"]
        assert [x["name"] for x in tecnicos] == ["Otro", "Emprendimiento"]


def test_sexto_d_tributaria_en_orden_y_sin_duplicar():
    section = make_section(6, "D")
    nombres = _CATALOG["modules"]["6"]["D"]
    modules = [{"name": n, "values": {}} for n in reversed(nombres)]
    assert ordenar_filas_boletin(section, [], modules)
    assert [m["name"] for m in modules] == nombres
    assert len(modules) == 5
