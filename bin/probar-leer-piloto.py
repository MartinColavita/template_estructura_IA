#!/usr/bin/env python3
"""Prueba de bin/leer-piloto.py sobre carpetas armadas a mano (sin red).
Se corre:  python -B bin/probar-leer-piloto.py   -> OK o FALLA, con el detalle de cada caso."""

import json
import os
import shutil
import sys
import tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _prueba  # noqa: E402  -- M-085: el primer caso lanza `python -I`; el resto corre en este proceso

AQUI = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(AQUI, 'leer-piloto.py')
ESPERADOS = []
CAB = '| # | Fecha | Señal (fuente) | Qué cambiar (archivo) | Por qué | Impacto | Estado |\n|---|---|---|---|---|---|---|\n'


def caso(nombre, ok, detalle=''):
    ESPERADOS.append((nombre, ok, detalle))
    print('  %s %s%s' % ('ok  ' if ok else 'FALLA', nombre, ('  -- ' + detalle) if (detalle and not ok) else ''))


def escribir(ruta, texto):
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    with open(ruta, 'w', encoding='utf-8', newline='\n') as f:
        f.write(texto)


def mejoras(carpeta, filas):
    escribir(os.path.join(carpeta, 'cerebro-digital', 'configuracion-ia', 'mejoras.md'), '# Mejoras\n\n' + CAB + ''.join(filas))


def main():
    print('== leer-piloto')
    tmp = tempfile.mkdtemp(prefix='probar-piloto-')
    try:
        tpl = os.path.join(tmp, 'template')
        piloto = os.path.join(tmp, 'piloto')
        os.makedirs(piloto)
        mejoras(tpl, ['| M-001 | 2026-12-01 | dueño | algo | x | y | propuesta |\n'])

        rc, o, e = _prueba.proceso(SCRIPT, ['--ruta', os.path.join(tmp, 'no-existe'), '--template', tpl])
        caso('ruta inexistente: SIN DATOS (2), proceso real', rc == 2, 'rc=%s %s%s' % (rc, o, e))

        rc, o, e = _prueba.lanzar(SCRIPT, ['--ruta', piloto, '--template', tpl])
        caso('piloto sin mejoras.md: SIN DATOS (2)', rc == 2, 'rc=%s %s%s' % (rc, o, e))

        escribir(os.path.join(piloto, 'cerebro-digital', 'configuracion-ia', 'mejoras.md'), '')
        rc, o, e = _prueba.lanzar(SCRIPT, ['--ruta', piloto, '--template', tpl])
        caso('mejoras.md vacio: SIN DATOS (2)', rc == 2, 'rc=%s %s%s' % (rc, o, e))

        escribir(os.path.join(piloto, 'cerebro-digital', 'configuracion-ia', 'mejoras.md'), '# Mejoras\n\n- M-003: Falta X (propuesta)\n')
        rc, o, e = _prueba.lanzar(SCRIPT, ['--ruta', piloto, '--template', tpl])
        caso('formato en lista, sin tabla: SIN DATOS (2)', rc == 2, 'rc=%s %s%s' % (rc, o, e))

        mejoras(piloto, ['| M-001 | 2026-12-01 | dueño | algo | x | y | propuesta |\n'])
        rc, o, e = _prueba.lanzar(SCRIPT, ['--ruta', piloto, '--template', tpl])
        caso('solo filas heredadas del template: OK (0), no cuentan', rc == 0 and 'SIN TRAER' not in o, 'rc=%s %s%s' % (rc, o, e))

        mejoras(piloto, ['| M-001 | 2026-12-01 | dueño | algo | x | y | propuesta |\n',
                         '| M-003 | 2026-12-03 | piloto | Falta X en la skill Y | traba | bajo | propuesta |\n',
                         '| M-004 | 2026-12-03 | piloto | Ya hecho | - | - | aplicada 2026-12-03 |\n',
                         '| M-005 | 2026-12-03 | piloto | Otra | - | - | diferida |\n'])
        rc, o, e = _prueba.lanzar(SCRIPT, ['--ruta', piloto, '--template', tpl])
        caso('propuesta abierta no traida: HALLAZGO (1)', rc == 1 and 'M-003' in o, 'rc=%s %s%s' % (rc, o, e))
        caso('aplicada, diferida y heredada no se listan', 'M-004' not in o and 'M-005' not in o and 'M-001' not in o, o)

        rc, o, e = _prueba.lanzar(SCRIPT, ['--ruta', piloto, '--template', tpl, '--json'])
        try:
            d = json.loads(o)
            ok = rc == 1 and [p['id'] for p in d['pendientes']] == ['M-003']
        except ValueError:
            ok = False
        caso('--json lista la pendiente', ok, 'rc=%s %s%s' % (rc, o, e))

        escribir(os.path.join(tpl, 'cerebro-digital', 'configuracion-ia', 'historial', 'mejoras-archivo.md'),
                 '# Archivo\n\n' + CAB + '| M-002 | 2026-12-03 | proyecto piloto, M-003 del piloto | Falta X | traba | bajo | aplicada |\n')
        antes = sorted(os.listdir(piloto))
        rc, o, e = _prueba.lanzar(SCRIPT, ['--ruta', piloto, '--template', tpl])
        caso('propuesta ya traida (en el archivo del template): OK (0)', rc == 0, 'rc=%s %s%s' % (rc, o, e))
        caso('no escribe en el piloto', sorted(os.listdir(piloto)) == antes)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    malos = [c for c in ESPERADOS if not c[1]]
    print('OK (%d casos)' % len(ESPERADOS) if not malos else 'FALLA: %d de %d' % (len(malos), len(ESPERADOS)))
    return 1 if malos else 0


if __name__ == '__main__':
    sys.exit(main())
