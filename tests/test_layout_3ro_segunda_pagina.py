"""Comprobaciones del ajuste exclusivo de distribucion del boletin final de 3ro."""
from pathlib import Path

from jinja2 import Environment


TEMPLATE = Path(__file__).resolve().parents[1] / "app/templates/grading/final_print.html"


def _section_html(grade, count, technical=0):
    source = TEMPLATE.read_text(encoding="utf-8")
    marker = '<section class="final-page final-results'
    part = source.split(marker, 1)[1].split("\n  <div class=\"final-report-top\">", 1)[0]
    fragment = marker + part
    section = type("Section", (), {"grade": type("Grade", (), {"name": grade})()})()
    sheet = {"courses": [{}] * count, "modules": [{}] * technical}
    return Environment().from_string(fragment).render(section=section, sheet=sheet)


def test_boletin_tercero_redistribuye_solo_su_segunda_pagina():
    source = TEMPLATE.read_text(encoding="utf-8")
    Environment().parse(source)
    assert "/* INICIO DISTRIBUCION BOLETIN FINAL 3RO v1 */" in source
    third = _section_html("3.º", 9)
    assert "final-third-grade" in third
    assert "--third-row-mm: 15.0mm" in third
    assert "final-third-grade" not in _section_html("4.º", 8)
    assert "final-third-grade" not in _section_html("6.º", 8, technical=5)
    assert "final-third-grade" not in _section_html("3.º", 9, technical=1)


def test_boletin_tercero_adapta_alto_filas_segun_asignaturas():
    short = _section_html("3ro.", 6)
    ten = _section_html("3ro.", 10)
    eleven = _section_html("3ro.", 11)
    assert "--third-row-mm: 22mm" in short
    assert "--third-row-mm: 13.5mm" in ten
    assert "--third-row-mm: 12.27mm" in eleven
