#!/usr/bin/env python3
"""Lee un proyecto piloto arrancado desde este template y dice que propuestas de su mejoras.md faltan traer al
mejoras.md del template (M-091, ficha proyectos-piloto.md). Solo lectura: nunca escribe en el piloto ni en el template.

Uso:  python -I bin/leer-piloto.py --ruta <carpeta del piloto> [--json]

Salida: 0 OK (ninguna propuesta abierta del piloto sin traer) / 1 HALLAZGO (hay propuestas sin traer) /
        2 SIN DATOS (no existe la ruta o el piloto no tiene cerebro-digital/configuracion-ia/mejoras.md).

Una propuesta del piloto (M-nnn) cuenta como traida si una fila del mejoras.md del template, o de su
historial/mejoras-archivo.md, dice "M-nnn del piloto" (el origen que fija la ficha proyectos-piloto.md).
Abierta = su ultima columna no dice aplicada, descartada ni rechazada.

Ademas muestra, para ver el estado del piloto: el resumen de `python -I bin/arrancar-proyecto.py --que-falta`
corrido en el piloto (items por etapa) y `git log --oneline -5` del piloto. No cambian el codigo de salida.

Lo que este script NO mira: si la propuesta es del ecosistema o del producto (eso lo decide una persona); si la fila
traida dice lo mismo que la original; a que piloto pertenece un "M-nnn del piloto" cuando hay mas de un piloto con
el mismo id; el contenido del codigo del piloto; nada remoto.
"""

import argparse
import json
import os
import re
import subprocess
import sys

OK, HALLAZGO, SIN_DATOS = 0, 1, 2
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REL_MEJORAS = os.path.join('cerebro-digital', 'configuracion-ia', 'mejoras.md')
REL_ARCHIVO = os.path.join('cerebro-digital', 'configuracion-ia', 'historial', 'mejoras-archivo.md')
FILA = re.compile(r'^\|\s*(M-\d+)\s*\|')
CERRADA = re.compile(r'aplicada|descartada|rechazada', re.I)


def leer(ruta):
    try:
        with open(ruta, encoding='utf-8') as f:
            return f.read()
    except OSError:
        return None


def filas(texto):
    out = []
    for linea in (texto or '').splitlines():
        m = FILA.match(linea)
        if m:
            celdas = [c.strip() for c in linea.strip().strip('|').split('|')]
            out.append({'id': m.group(1), 'propuesta': celdas[3] if len(celdas) > 3 else '', 'estado': celdas[-1]})
    return out


def salida_de(cmd, cwd):
    try:
        r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=120)
        return r.stdout
    except (OSError, subprocess.SubprocessError):
        return ''


def que_falta(piloto):
    script = os.path.join(piloto, 'bin', 'arrancar-proyecto.py')
    if not os.path.isfile(script):
        return None
    etapas, actual = {}, None
    for linea in salida_de([sys.executable, '-I', script, '--que-falta'], piloto).splitlines():
        if linea.startswith('  ') and not linea.startswith('    ') and linea.rstrip().endswith(':'):
            actual = linea.strip().rstrip(':')
            etapas[actual] = 0
        elif linea.startswith('    - ') and actual:
            etapas[actual] += 1
    return etapas


def main():
    ap = argparse.ArgumentParser(description='Propuestas de un proyecto piloto que faltan traer al template.')
    ap.add_argument('--ruta', required=True, help='carpeta del piloto')
    ap.add_argument('--json', action='store_true')
    ap.add_argument('--template', default=RAIZ, help=argparse.SUPPRESS)
    a = ap.parse_args()
    piloto = os.path.abspath(a.ruta)
    if not os.path.isdir(piloto):
        print('SIN DATOS -- no existe la carpeta del piloto.')
        return SIN_DATOS
    propio = leer(os.path.join(piloto, REL_MEJORAS))
    if propio is None:
        print('SIN DATOS -- el piloto no tiene %s.' % REL_MEJORAS.replace(os.sep, '/'))
        return SIN_DATOS
    abiertas = [f for f in filas(propio) + filas(leer(os.path.join(piloto, REL_ARCHIVO)))
                if not CERRADA.search(f['estado'])]
    tpl = (leer(os.path.join(a.template, REL_MEJORAS)) or '') + '\n' + (leer(os.path.join(a.template, REL_ARCHIVO)) or '')
    for f in abiertas:
        f['traida'] = bool(re.search(r'\b%s del piloto\b' % re.escape(f['id']), tpl, re.I))
    pendientes = [f for f in abiertas if not f['traida']]
    etapas = que_falta(piloto)
    log = salida_de(['git', 'log', '--oneline', '-5'], piloto).strip()
    rc = HALLAZGO if pendientes else OK
    if a.json:
        print(json.dumps({'veredicto': 'HALLAZGO' if pendientes else 'OK', 'abiertas': abiertas, 'pendientes': pendientes,
                          'que_falta': etapas, 'git_log': log.splitlines()}, ensure_ascii=False, indent=2))
        return rc
    print('%s -- %d propuesta(s) abierta(s) en el piloto, %d sin traer al template.' %
          ('HALLAZGO' if pendientes else 'OK', len(abiertas), len(pendientes)))
    for f in abiertas:
        print('  %s %s: %s [%s]' % ('ya traida' if f['traida'] else 'SIN TRAER', f['id'], f['propuesta'][:100], f['estado'][:40]))
    print('Que falta en el piloto (items por etapa):' if etapas else 'Que falta en el piloto: SIN DATOS (no corre arrancar-proyecto.py --que-falta).')
    for k, v in (etapas or {}).items():
        print('  %s: %d' % (k, v))
    print('Ultimos commits del piloto:' if log else 'Ultimos commits del piloto: SIN DATOS (no es un repo git o no hay commits).')
    for linea in log.splitlines():
        print('  ' + linea)
    if pendientes:
        print('Cada una se trae de a una con mejorar-ecosistema, con origen "piloto <nombre>, M-nnn del piloto" (proyectos-piloto.md).')
    return rc


if __name__ == '__main__':
    sys.exit(main())
