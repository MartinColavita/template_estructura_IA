#!/usr/bin/env python3
"""Prueba de bin/verificar-datos-de-prueba.py con fichas y suites SINTETICAS, en carpetas temporales. SIN RED.

    python bin/probar-verificar-datos-de-prueba.py

Cubre: ficha y suite que coinciden (OK), un dato de la ficha que la suite no tiene (DP-1), un valor distinto
(DP-2), un dato de la suite que la ficha no define (DP-3), la fila "no se carga", la ficha sin filas (AVISO), la suite
sin carpeta de datos (NO AUDITABLE), la ficha que no se puede leer (SIN DATOS) y el codigo de salida por el script.
Sale 0 si todos los casos dan lo esperado, 1 si alguno no. ASCII puro.
"""

import os
import subprocess
import sys
import tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
from importlib import util  # noqa: E402

spec = util.spec_from_file_location('vdp', os.path.join(AQUI, 'verificar-datos-de-prueba.py'))
vdp = util.module_from_spec(spec)
spec.loader.exec_module(vdp)

AB, CE = chr(0xab), chr(0xbb)
FICHA = ('| Id | Que es | Valores |\n|---|---|---|\n'
         '| XYZ-001 | uno | documento `<documento>` nombre ' + AB + 'PRUEBA, UNO' + CE + ' estado `activo` |\n'
         '| XYZ-002 | dos | nombre ' + AB + 'PRUEBA, DOS' + CE + ' |\n'
         '| XYZ-099 | no existe | `00000000` no se carga en ningun ambiente |\n')
SUITE_OK = ("export const UNO = { id: 'XYZ-001', nombre: 'PRUEBA, UNO', estado: 'activo' };\n"
            "export const DOS = { id: 'XYZ-002', nombre: 'PRUEBA, DOS' };\n")

fallas = []


def esperar(nombre, obtenido, esperado):
    if obtenido != esperado:
        fallas.append('%s: dio %r, se esperaba %r' % (nombre, obtenido, esperado))


def hay(r, nivel, chequeo):
    return any(n == nivel and c == chequeo for n, c, _d, _e in r.renglones)


r = vdp.auditar(FICHA, SUITE_OK)
esperar('coinciden: codigo', r.codigo(), 0)
esperar('coinciden: DP-1/2/3 OK', all(hay(r, 'OK', c) for c in ('DP-1', 'DP-2', 'DP-3')), True)

r = vdp.auditar(FICHA, SUITE_OK.replace("id: 'XYZ-002', nombre: 'PRUEBA, DOS'", "id: 'XYZ-007', nombre: 'X'"))
esperar('falta un dato: DP-1', hay(r, 'HALLAZGO', 'DP-1'), True)
esperar('dato de mas en la suite: DP-3', hay(r, 'HALLAZGO', 'DP-3'), True)

r = vdp.auditar(FICHA, SUITE_OK.replace("PRUEBA, UNO", "PRUEBA, UNA"))
esperar('valor distinto: DP-2', (hay(r, 'HALLAZGO', 'DP-2'), hay(r, 'OK', 'DP-1')), (True, True))

r = vdp.auditar(FICHA, SUITE_OK)
esperar('XYZ-099 no se carga: no pide estar', hay(r, 'HALLAZGO', 'DP-1'), False)

r = vdp.auditar('# Ficha sin tablas\n', SUITE_OK)
esperar('ficha sin filas: AVISO', hay(r, 'AVISO', 'DP-0'), True)

r = vdp.auditar(FICHA, None)
esperar('sin suite: NO AUDITABLE y codigo 1', (hay(r, 'NO_AUDITABLE', 'DP-1'), r.codigo()), (True, 1))

r = vdp.auditar(None, SUITE_OK)
esperar('ficha ilegible: SIN DATOS (2)', r.codigo(), 2)

with tempfile.TemporaryDirectory() as tmp:
    suite = os.path.join(tmp, 'qa', 'e2e')
    os.makedirs(os.path.join(suite, 'src', 'datos'))
    with open(os.path.join(suite, 'src', 'datos', 'clientes.ts'), 'w', encoding='utf-8') as f:
        f.write(SUITE_OK)
    with open(os.path.join(suite, 'src', 'datos', 'README.md'), 'w', encoding='utf-8') as f:
        f.write('XYZ-555 es un ejemplo del README y no cuenta\n')
    ficha = os.path.join(tmp, 'ficha.md')
    with open(ficha, 'w', encoding='utf-8') as f:
        f.write(FICHA)
    p = subprocess.run([sys.executable, '-I', os.path.join(AQUI, 'verificar-datos-de-prueba.py'),
                        '--suite', suite, '--ficha', ficha], capture_output=True, text=True)
    esperar('script: coinciden -> 0', p.returncode, 0)
    esperar('el README de datos no cuenta', 'XYZ-555' in p.stdout, False)
    p = subprocess.run([sys.executable, '-I', os.path.join(AQUI, 'verificar-datos-de-prueba.py'),
                        '--suite', os.path.join(tmp, 'no-existe'), '--ficha', ficha], capture_output=True, text=True)
    esperar('script: sin suite -> 1', p.returncode, 1)
    p = subprocess.run([sys.executable, '-I', os.path.join(AQUI, 'verificar-datos-de-prueba.py'),
                        '--suite', suite, '--ficha', os.path.join(tmp, 'no-esta.md')], capture_output=True, text=True)
    esperar('script: sin ficha -> 2', p.returncode, 2)

if fallas:
    print('FALLAN %d caso(s):' % len(fallas))
    for f in fallas:
        print('  - ' + f)
    sys.exit(1)
print('OK: verificar-datos-de-prueba compara la ficha con los datos de la suite (DP-1 a DP-3).')
