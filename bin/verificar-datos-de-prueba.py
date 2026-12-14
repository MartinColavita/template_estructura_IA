#!/usr/bin/env python3
"""Control de deriva de los datos de prueba de las pruebas de punta a punta. SIN RED.

    python bin/verificar-datos-de-prueba.py [--suite <carpeta de la suite>] [--ficha <ruta>] [--json]
                                            [--salida <archivo>]

Compara la ficha de datos de prueba del Cerebro (cerebro-digital/modulo-ejemplo/arquitectura/datos-de-prueba.md)
con los datos que usa la suite (qa/e2e/src/datos/, o su datos/ si la suite no es la del molde: la que da bin/repo-e2e.py), DATO POR DATO:

  DP-1  cada dato de la ficha (la primera celda de cada fila de sus tablas: CLI-001, PRO-001, CB-001) esta en los
        datos de la suite, salvo el que la ficha dice que "no se carga" (un documento que no existe).
  DP-2  cada valor literal de un dato de la ficha (lo que va entre «» o entre `comillas invertidas`, salvo un
        marcador <asi>) esta en los datos de la suite: un valor que cambio de un lado y no del otro es deriva.
  DP-3  cada identificador de dato que aparece en los datos de la suite esta en la ficha: la suite no inventa datos.

No decide cual de los dos tiene razon: dice que no coinciden. La ficha manda (es la que cita una Tarea de punta
a punta), asi que lo normal es corregir la suite. Una ficha sin filas de datos (el molde sin completar) da AVISO,
no OK: no hay nada que comparar.

Tres estados, nunca dos:  0 = sin hallazgos   1 = HALLAZGO o NO AUDITABLE   2 = SIN DATOS (no se pudo leer la ficha).
Sin la suite (no armada, o sin carpeta de datos): NO AUDITABLE de DP-1 a DP-3: lo que no se pudo mirar no se da por
bueno. Solo biblioteca estandar. ASCII puro en este archivo.
"""

import argparse
import os
import re
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
from auditoria import cerebro, tarea, texto  # noqa: E402
from auditoria import reporte as rep  # noqa: E402

HERRAMIENTA = 'verificar-datos-de-prueba'
RAIZ = cerebro.raiz_repo()
FICHA = os.path.join(RAIZ, *tarea.FICHA_DATOS_DE_PRUEBA.split('/'))
EXTENSIONES = ('.ts', '.js', '.mjs', '.json', '.csv', '.yaml', '.yml', '.md', '.txt')
LIT = re.compile('[' + chr(0xab) + '`]([^' + chr(0xbb) + '`\\n]+)[' + chr(0xbb) + '`]')
NO_SE_CARGA = re.compile(r'no se carga', re.I)


def filas_de_la_ficha(s):
    """{id: (texto de la fila)} de la primera celda de cada fila de tabla de la ficha."""
    res = {}
    for linea in s.replace('\r\n', '\n').split('\n'):
        if not linea.startswith('|'):
            continue
        celdas = linea.split('|')
        for x in tarea.ids_dato(celdas[1] if len(celdas) > 1 else ''):
            res.setdefault(x, linea)
    return res


def valores(linea):
    """Los literales de la fila (entre «» o `...`), sin los marcadores <asi> ni los vacios."""
    celdas = linea.split('|')[2:]
    out = []
    for m in LIT.finditer('|'.join(celdas)):
        v = m.group(1).strip()
        if v and not re.fullmatch(r'<[^>]*>', v) and v not in out:
            out.append(v)
    return out


def datos_de_la_suite(suite):
    """El texto de todos los archivos de datos de la suite, o None si no hay carpeta de datos."""
    carpetas = [os.path.join(suite, *p) for p in (('src', 'datos'), ('datos',)) if os.path.isdir(os.path.join(suite, *p))]
    if not carpetas:
        return None
    partes = []
    for base in carpetas:
        for d, subs, archivos in os.walk(base):
            subs[:] = [x for x in subs if x != 'node_modules']
            for a in sorted(archivos):
                if a.lower().endswith(EXTENSIONES) and a.lower() != 'readme.md':
                    try:
                        partes.append(texto.leer(os.path.join(d, a)))
                    except (OSError, UnicodeDecodeError):
                        pass
    return '\n'.join(partes)


def auditar(ficha_txt, suite_txt, ruta_ficha=''):
    r = rep.Reporte(HERRAMIENTA, ruta_ficha or '<ficha>')
    if ficha_txt is None or not ficha_txt.strip():
        r.falta_insumo('la ficha de datos de prueba no se pudo leer o esta vacia')
        return r
    filas = filas_de_la_ficha(ficha_txt)
    if not filas:
        r.aviso('DP-0', 'la ficha no tiene filas de datos (el molde sin completar): no hay nada que comparar')
    if suite_txt is None:
        for c in ('DP-1', 'DP-2', 'DP-3'):
            r.no_auditable(c, 'no hay datos de la suite que comparar (sin suite armada o sin carpeta de datos: '
                              'src/datos/ o datos/)')
        return r
    faltan, cambiados = [], []
    for x, linea in filas.items():
        if NO_SE_CARGA.search(linea):
            continue
        if x not in suite_txt:
            faltan.append(x)
            continue
        for v in valores(linea):
            if v not in suite_txt:
                cambiados.append('%s: %s' % (x, v))
    if faltan:
        r.hallazgo('DP-1', 'datos de la ficha que la suite no tiene: %s' % ', '.join(faltan),
                   'la ficha manda: agregarlos a la suite, o sacarlos de la ficha si ya no se usan')
    elif filas:
        r.ok('DP-1', 'los %d datos de la ficha estan en la suite' % len(filas))
    if cambiados:
        r.hallazgo('DP-2', 'valores de la ficha que no estan en los datos de la suite (%d): %s'
                   % (len(cambiados), '; '.join(cambiados[:8]) + (' ...' if len(cambiados) > 8 else '')),
                   'un valor cambio de un lado: la ficha manda')
    elif filas:
        r.ok('DP-2', 'los valores literales de la ficha estan en la suite')
    sobran = [x for x in tarea.ids_dato(suite_txt) if x not in filas]
    if sobran:
        r.hallazgo('DP-3', 'datos de la suite que la ficha no define: %s' % ', '.join(sobran),
                   'la suite no inventa datos: agregarlos a la ficha con la confirmacion de siempre')
    else:
        r.ok('DP-3', 'la suite no usa datos que la ficha no tenga')
    return r


def main(argv=None):
    p = argparse.ArgumentParser(prog='verificar-datos-de-prueba.py', description=__doc__.split('\n\n')[0])
    p.add_argument('--suite', help='carpeta de la suite (por defecto, la de bin/repo-e2e.py)')
    p.add_argument('--ficha', default=FICHA, help='ruta de datos-de-prueba.md')
    p.add_argument('--json', action='store_true')
    p.add_argument('--salida')
    a = p.parse_args(argv)
    try:
        try:
            ficha_txt = texto.leer(a.ficha)
        except (OSError, UnicodeDecodeError):
            ficha_txt = None
        suite = a.suite or cerebro.repo_e2e()
        suite_txt = datos_de_la_suite(suite) if suite and os.path.isdir(suite) else None
        r = auditar(ficha_txt, suite_txt, a.ficha)
        return rep.emitir(r, a.json, a.salida)
    except Exception as e:  # nunca 0 ni 1 por un error que no se esperaba
        sys.stderr.write('SIN DATOS -- error inesperado en verificar-datos-de-prueba (%s: %s)\n'
                         % (type(e).__name__, e))
        return rep.SIN_DATOS


if __name__ == '__main__':
    sys.exit(main())
