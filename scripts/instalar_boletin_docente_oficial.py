"""Corrige el acceso completo al boletín: SOLO docente oficial de la sección.

Verificación por defecto; --aplicar realiza copias de seguridad antes de escribir.
NO modifica ninguna tabla ni calificación.
"""
import argparse
import hashlib
import json
import os
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAYLOAD = Path(__file__).resolve().parent / "boletin_oficial_payload"

# Las versiones de referencia incluyen la previa actualización de boletines,
# o la versión sin ella. En ambos casos se comprueban patrones antes de escribir.
VISIBLE_HELPER = 'def teacher_visible_section_ids():\n    """Secciones autorizadas para consulta, por asignación o encargaduría.\n\n    No concede permisos para registrar notas de otros docentes.\n    """\n    profile = db.session.query(TeacherProfile).filter_by(user_id=current_user.id).first()\n    if current_user.role != "teacher" or profile is None:\n        return set()\n    taught = db.session.query(TeachingAssignment.section_id).filter_by(\n        teacher_id=profile.id).distinct().all()\n    homeroom = db.session.query(SectionHomeroomTeacher.section_id).filter_by(\n        teacher_id=profile.id).all()\n    return {row[0] for row in taught} | {row[0] for row in homeroom}\n\n\n'
OFFICIAL_HELPER = 'def teacher_official_section_ids():\n    """Secciones cuyo docente oficial es el usuario autenticado.\n\n    Se consulta la asignación de encargaduría registrada, no las asignaturas\n    impartidas ni una coincidencia por nombre.\n    """\n    if current_user.role != "teacher":\n        return set()\n    profile = db.session.query(TeacherProfile).filter_by(user_id=current_user.id).first()\n    if profile is None:\n        return set()\n    rows = db.session.query(SectionHomeroomTeacher.section_id).filter_by(\n        teacher_id=profile.id).all()\n    return {row[0] for row in rows}\n\n\n'
TEST_PREVIOUS_SHA256 = "e4f86f8426697c501e8dcb37b2d99ae9c8d7982447a8c43c72357e8678be9735"


def update_text(name, original, patches):
    text = original.replace("\r\n", "\n")
    if name == "app/grading.py":
        if "def teacher_official_section_ids():" not in text:
            marker = "def allowed_assignment(assignment_id):\n"
            if text.count(marker) != 1:
                raise RuntimeError("No se encontró el lugar previsto para comprobar la encargaduría.")
            new_helpers = ("" if "def teacher_visible_section_ids():" in text
                           else VISIBLE_HELPER) + OFFICIAL_HELPER
            text = text.replace(marker, new_helpers + marker, 1)

    for patch in patches:
        after = patch["after"]
        if text.count(after) == 1:
            continue
        matching = [old for old in patch["before"] if text.count(old) == 1]
        if len(matching) != 1:
            raise RuntimeError(
                "Versión incompatible en " + name + " (" + patch["label"] + "). "
                "No se modificarán archivos."
            )
        text = text.replace(matching[0], after, 1)
    if name.endswith(".py"):
        compile(text, name, "exec")
    return text


def changes():
    if not (PAYLOAD / "patches.json").is_file():
        raise RuntimeError("Falta scripts/boletin_oficial_payload/patches.json.")
    patches = json.loads((PAYLOAD / "patches.json").read_text(encoding="utf-8"))
    results = {}
    for name, steps in patches.items():
        path = ROOT / name
        if not path.is_file() or path.is_symlink():
            raise RuntimeError("Falta archivo requerido (o es un enlace): " + name)
        original = path.read_bytes()
        is_crlf = b"\r\n" in original
        decoded = original.decode("utf-8")
        new = update_text(name, decoded, steps)
        if is_crlf:
            new = new.replace("\n", "\r\n")
        results[path] = (original, new.encode("utf-8"))

    test_src = PAYLOAD / "pruebas_docente_oficial.py.txt"
    if not test_src.is_file() or test_src.is_symlink():
        raise RuntimeError("Falta la prueba de seguridad.")
    source = test_src.read_bytes()
    compile(source, "tests/test_docentes_boletin_completo.py", "exec")
    target = ROOT / "tests/test_docentes_boletin_completo.py"
    if target.exists():
        if target.is_symlink():
            raise RuntimeError("Archivo de prueba enlazado: no se modificará.")
        original = target.read_bytes()
        existing_hash = hashlib.sha256(original).hexdigest()
        if original != source and existing_hash != TEST_PREVIOUS_SHA256:
            raise RuntimeError(
                "La prueba de boletines fue editada desde la actualización previa. "
                "No se reemplazará automáticamente."
            )
        results[target] = (original, source)
    else:
        results[target] = (None, source)
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--aplicar", action="store_true", help="Aplicar y respaldar.")
    args = parser.parse_args()

    try:
        all_changes = changes()
        modified = {path: pair for path, pair in all_changes.items() if pair[0] != pair[1]}
        if not modified:
            print("VERIFICACIÓN CORRECTA: ya se encuentra instalada la corrección.")
            return 0
        if not args.aplicar:
            print("VERIFICACIÓN CORRECTA: listo para corregir permisos.")
            for item in modified:
                print(" -", item.relative_to(ROOT))
            print("Para aplicar: python scripts/instalar_boletin_docente_oficial.py --aplicar")
            return 0

        backup_root = ROOT / "respaldos_boletin_oficial" / datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        written = []
        try:
            for path, (original, _) in modified.items():
                if original is not None:
                    backup = backup_root / path.relative_to(ROOT)
                    backup.parent.mkdir(parents=True, exist_ok=True)
                    backup.write_bytes(original)
            for path, (_, content) in modified.items():
                path.parent.mkdir(parents=True, exist_ok=True)
                tmp = path.with_name(path.name + ".oficial_tmp")
                try:
                    tmp.write_bytes(content)
                    os.replace(tmp, path)
                finally:
                    if tmp.exists():
                        tmp.unlink()
                written.append(path)
        except Exception:
            for path in reversed(written):
                previous = modified[path][0]
                if previous is None:
                    path.unlink(missing_ok=True)
                else:
                    path.write_bytes(previous)
            raise

        print("INSTALACIÓN CORRECTA: boletín completo solo para docente oficial.")
        print("Respaldos:", backup_root)
        print("No se alteró la base de datos.")
        return 0
    except (OSError, RuntimeError, UnicodeError, SyntaxError, ValueError) as exc:
        print("VERIFICACIÓN FALLIDA:", exc)
        return 1


if __name__ == "__main__":
    sys.exit(main())
