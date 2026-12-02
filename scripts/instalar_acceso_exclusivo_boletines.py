"""Restringe boletines COMPLETAMENTE a docentes oficiales de SU sección.

Ejecución sin argumentos: VERIFICAR solamente.
--aplicar: crea respaldos, aplica cambios en código y pruebas.
No accede a SQLite, matrículas, RA, notas ni usuarios.
"""
import argparse
import hashlib
import json
import os
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAYLOAD = Path(__file__).resolve().parent / "acceso_bulletin_payload"
PREVIOUS_TEST_SHA = "d1db21bafe6f05e994eafcf150097999fdd3e230bb74d1e2afd37e7ea1aeeadd"


def patched_text(name, original, steps):
    value = original.replace("\r\n", "\n")
    for step in steps:
        target = step["after"]
        if value.count(target) == 1:
            continue
        candidates = [before for before in step["before"]
                      if value.count(before) == 1]
        if len(candidates) != 1:
            raise RuntimeError("Incompatible: " + name + " (" + step["label"] +
                               "). No se cambiarán archivos.")
        value = value.replace(candidates[0], target, 1)
    if name.endswith(".py"):
        compile(value, name, "exec")
    return value


def get_changes():
    patches = json.loads((PAYLOAD / "patches.json").read_text(encoding="utf-8"))
    output = {}
    for name, steps in patches.items():
        path = ROOT / name
        if not path.is_file() or path.is_symlink():
            raise RuntimeError("Falta archivo del proyecto: " + name)
        original = path.read_bytes()
        content = patched_text(name, original.decode("utf-8"), steps)
        if b"\r\n" in original:
            content = content.replace("\n", "\r\n")
        output[path] = (original, content.encode("utf-8"))

    # Es imprescindible conservar la protección del boletín final definitivo.
    final = ROOT / "app" / "final_reports.py"
    if not final.is_file() or final.is_symlink():
        raise RuntimeError("No se encontró app/final_reports.py.")
    code = final.read_text(encoding="utf-8")
    if ('if current_user.role == "teacher":' not in code
            or "if section_id not in teacher_official_section_ids():" not in code):
        raise RuntimeError(
            "Tu boletín final no contiene el bloqueo por docente oficial. "
            "No se han realizado cambios: envía tu ZIP actualizado.")

    grading = output[ROOT / "app" / "grading.py"][1].decode("utf-8")
    if ('if current_user.role == "teacher" and not is_official:\n        abort(403)'
            not in grading):
        raise RuntimeError("El guardia de acceso del boletín no quedó instalado.")

    source = (PAYLOAD / "pruebas_boletin_solo_docente_oficial_v2.py.txt").read_bytes()
    compile(source, "tests/test_docentes_boletin_completo.py", "exec")
    test = ROOT / "tests" / "test_docentes_boletin_completo.py"
    if test.exists():
        if test.is_symlink():
            raise RuntimeError("Archivo de prueba enlazado; no se modificará.")
        original = test.read_bytes()
        digest = hashlib.sha256(original).hexdigest()
        if original != source and digest != PREVIOUS_TEST_SHA:
            raise RuntimeError(
                "test_docentes_boletin_completo.py difiere de la versión "
                "instalada anteriormente. No se sobrescribirá.")
        output[test] = (original, source)
    else:
        output[test] = (None, source)
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--aplicar", action="store_true",
                        help="Aplicar los cambios con respaldos.")
    args = parser.parse_args()
    try:
        files = get_changes()
        changed = {p: data for p, data in files.items()
                   if data[0] != data[1]}
        if not changed:
            print("VERIFICACIÓN CORRECTA: ya se encuentra instalada esta corrección.")
            return 0
        if not args.aplicar:
            print("VERIFICACIÓN CORRECTA: la corrección es compatible.")
            for item in changed:
                print(" -", item.relative_to(ROOT))
            print("Para instalar, añade --aplicar al mismo comando.")
            return 0

        backup = (ROOT / "respaldos_boletin_docente_exclusivo" /
                  datetime.now().strftime("%Y%m%d_%H%M%S_%f"))
        written = []
        try:
            for path, (original, _) in changed.items():
                if original is None:
                    continue
                dest = backup / path.relative_to(ROOT)
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(original)
            for path, (_, content) in changed.items():
                path.parent.mkdir(parents=True, exist_ok=True)
                temp = path.with_name(path.name + ".solo_oficial_tmp")
                try:
                    temp.write_bytes(content)
                    os.replace(temp, path)
                finally:
                    if temp.exists():
                        temp.unlink()
                written.append(path)
        except Exception:
            for path in reversed(written):
                original = changed[path][0]
                if original is None:
                    path.unlink(missing_ok=True)
                else:
                    path.write_bytes(original)
            raise

        print("INSTALACIÓN CORRECTA: SOLO el docente oficial ve boletines de su sección.")
        print("Respaldos creados en:", backup)
        print("Sin modificar calificaciones, matrículas ni base de datos.")
        return 0
    except (OSError, UnicodeError, ValueError, RuntimeError, SyntaxError) as err:
        print("VERIFICACIÓN FALLIDA:", err)
        return 1


if __name__ == "__main__":
    sys.exit(main())
