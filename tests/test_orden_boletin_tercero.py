# Verifica el orden en el que deben aparecer las materias de 3.º.
from app.grading import _clave_materia_tercero

def test_orden_oficial_tercero():
    desordenado = [
        "Matemática", "Formación Integral Humana y Religiosa",
        "Lengua Española", "Educación Física",
        "Lenguas Extranjeras - Inglés", "Educación Artística",
        "Lenguas Extranjeras - Francés", "Ciencias Sociales",
        "Ciencias Naturales",
    ]
    resultado = sorted(desordenado, key=lambda n: (_clave_materia_tercero(n), n.casefold()))
    assert resultado == [
        "Lengua Española",
        "Lenguas Extranjeras - Inglés",
        "Lenguas Extranjeras - Francés",
        "Matemática",
        "Ciencias Sociales",
        "Ciencias Naturales",
        "Educación Artística",
        "Educación Física",
        "Formación Integral Humana y Religiosa",
    ]
