#!/usr/bin/env python3
# Muestra RA en modo vista previa para módulos todavía sin configurar.
from __future__ import annotations
import argparse
from datetime import datetime
from pathlib import Path
import shutil
import sys

MARKER = "RA_SIN_CONFIGURAR_V1"

REEMPLAZOS = [
(
'{% for ra in ras %}<th colspan="4" class="ra-head">RA{{ ra.number }} · {{ ra.maximum }} puntos</th>{% endfor %}',
'''{% for ra in ras %}<th colspan="4" class="ra-head">RA{{ ra.number }} · {{ ra.maximum }} puntos</th>{% endfor %}
          {# RA_SIN_CONFIGURAR_V1: Solo vista previa, nunca notas. #}
          {% if not ras %}{% for n in range(1,6) %}
            <th colspan="4" class="ra-head">RA{{ n }} · Por configurar</th>
          {% endfor %}{% endif %}'''
),
(
'''          {% for ra in ras %}
            <th>1.ª</th><th>2.ª</th><th>3.ª</th><th>Especial</th>
          {% endfor %}''',
'''          {% for ra in ras %}
            <th>1.ª</th><th>2.ª</th><th>3.ª</th><th>Especial</th>
          {% endfor %}
          {% if not ras %}{% for n in range(1,6) %}
            <th>1.ª</th><th>2.ª</th><th>3.ª</th><th>Especial</th>
          {% endfor %}{% endif %}'''
),
(
'''          {% endfor %}
          <td>{% if total %}''',
'''          {% endfor %}
          {% if not ras %}{% for n in range(1,6) %}{% for attempt in range(1,5) %}
            <td><input type="text" disabled placeholder="—"
              aria-label="RA{{ n }} oportunidad {{ attempt }} por configurar"
              title="Primero configura los RA hasta sumar 100"></td>
          {% endfor %}{% endfor %}{% endif %}
          <td>{% if total %}'''
),
(
'{% else %}<tr><td colspan="{{ ras|length * 4 + 3 }}">No hay estudiantes matriculados en esta sección.</td></tr>{% endfor %}',
'{% else %}<tr><td colspan="{{ ((ras|length) if ras else 5) * 4 + 3 }}">No hay estudiantes matriculados en esta sección.</td></tr>{% endfor %}'
)
]
ANCLA = '  <form method="post" id="ra-marks-form">'
AVISO = '''  {% if not ras %}
  <div class="alert alert-info no-print">
    Tabla de ejemplo con cinco RA. Para habilitar las casillas, configura la cantidad
    real de RA y sus valores hasta sumar 100; después pulsa «Guardar valores de RA».
    No se asignan valores automáticamente.
  </div>
  {% endif %}
'''

def ejecutar():
    parser=argparse.ArgumentParser(description="Vista previa de RA sin configurar")
    parser.add_argument('--aplicar',action='store_true',help='Modificar la plantilla y crear respaldo')
    args=parser.parse_args()
    path=Path(__file__).resolve().parent.parent/'app/templates/grading/technical.html'
    if not path.is_file():
        print('ERROR: no se encontró',path)
        return 2
    original=path.read_text(encoding='utf-8')
    if MARKER in original:
        print('La corrección ya está aplicada. No se modificó nada.')
        return 0
    nuevo=original
    for viejo,reemplazo in REEMPLAZOS:
        if nuevo.count(viejo)!=1:
            print('ERROR: la plantilla no coincide con la versión esperada. No se modificó nada.')
            print('Envíame app/templates/grading/technical.html para adaptarlo.')
            return 2
        nuevo=nuevo.replace(viejo,reemplazo,1)
    if nuevo.count(ANCLA)!=1:
        print('ERROR: no se encontró el formulario de notas; no se modificó nada.')
        return 2
    nuevo=nuevo.replace(ANCLA,AVISO+ANCLA,1)
    try:
        from jinja2 import Environment
        Environment().parse(nuevo)
    except ImportError:
        print('AVISO: Jinja2 no está disponible para comprobar la sintaxis.')
    except Exception as exc:
        print('ERROR: sintaxis de la plantilla:',exc)
        return 2
    print('VERIFICACIÓN CORRECTA: los módulos sin RA mostrarán casillas de vista previa.')
    print('Los módulos ya configurados no cambian.')
    if not args.aplicar:
        print('Para aplicar, ejecuta nuevamente el comando con --aplicar.')
        return 0
    respaldo=path.with_name(path.name+'.bak_ra_'+datetime.now().strftime('%Y%m%d_%H%M%S'))
    shutil.copy2(path,respaldo)
    temporal=path.with_suffix('.html.tmp')
    try:
        temporal.write_text(nuevo,encoding='utf-8')
        temporal.replace(path)
    finally:
        if temporal.exists():
            temporal.unlink()
    print('CORRECCIÓN APLICADA. Respaldo:',respaldo)
    return 0

if __name__=='__main__':
    sys.exit(ejecutar())
