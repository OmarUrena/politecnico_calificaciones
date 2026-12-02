"""Comprobar qué asignaturas y módulos del proyecto coinciden con el catálogo.

Solo consulta SQLite: no crea, edita ni elimina matrículas o calificaciones.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app import create_app, db
from app.models import Section, TeachingAssignment
from app.report_order import clave_seccion, diagnosticar_orden, ordenar_filas_boletin


def main():
    app = create_app()
    with app.app_context():
        secciones = [s for s in db.session.query(Section).all() if clave_seccion(s)]
        secciones.sort(key=lambda s: clave_seccion(s))
        if not secciones:
            print("No hay secciones 4.º–6.º del año 2026-2027 que coincidan con el catálogo.")
        for seccion in secciones:
            clave = clave_seccion(seccion)
            asignaciones = db.session.query(TeachingAssignment).filter_by(
                section_id=seccion.id
            ).order_by(TeachingAssignment.id).all()
            academicas = [{"name": a.course.name} for a in asignaciones if a.course.kind == "academic"]
            modulos = [{"name": a.course.name} for a in asignaciones if a.course.kind == "technical"]
            datos = diagnosticar_orden(seccion, academicas, modulos)
            ordenar_filas_boletin(seccion, academicas, modulos)
            print(f"\n{clave[0]}.º {clave[1]} (ID {seccion.id}): "
                  f"{len(academicas)} asignaciones académicas, {len(modulos)} módulos")
            print("  Orden académico: " + (" | ".join(x["name"] for x in academicas) or "(sin asignaciones)"))
            print("  Orden módulos:  " + (" | ".join(x["name"] for x in modulos) or "(sin asignaciones)"))
            if datos["academicas_sin_equivalencia"]:
                print("  REVISAR materias no reconocidas: " + ", ".join(datos["academicas_sin_equivalencia"]))
            if datos["modulos_sin_equivalencia"]:
                print("  REVISAR módulos no reconocidos: " + ", ".join(datos["modulos_sin_equivalencia"]))
        print("\nConsulta terminada. No se ha modificado SQLite.")


if __name__ == "__main__":
    main()
