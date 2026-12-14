#!/usr/bin/env python3
"""Prueba de bin/repo-e2e.py y de cerebro.repo_e2e / suites_e2e. SIN RED, en carpetas temporales.

    python bin/probar-repo-e2e.py

Sale 0 si todos los casos dan lo esperado, 1 si alguno no. ASCII puro.
"""

import os
import subprocess
import sys
import tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
from auditoria import cerebro  # noqa: E402

fallas = []


def esperar(nombre, obtenido, esperado):
    if obtenido != esperado:
        fallas.append('%s: dio %r, se esperaba %r' % (nombre, obtenido, esperado))


def suite(raiz, *partes):
    d = os.path.join(raiz, *partes)
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, 'playwright.config.ts'), 'w') as f:
        f.write('export default {};\n')
    return os.path.abspath(d)


def nombre(ruta):
    return os.path.basename(ruta) if ruta else None


def correr(raiz, *args, entorno=None):
    env = dict(os.environ)
    env.pop('E2E_PROYECTO', None)
    env.update(entorno or {})
    p = subprocess.run([sys.executable, '-I', os.path.join(AQUI, 'repo-e2e.py'), '--desde', raiz] + list(args),
                       capture_output=True, text=True, env=env)
    return p.returncode, p.stdout.strip(), p.stderr.strip()


with tempfile.TemporaryDirectory() as tmp:
    sin = os.path.join(tmp, 'sin')
    os.makedirs(os.path.join(sin, 'qa', 'plantillas', 'playwright'))
    suite(sin, 'qa', 'plantillas', 'playwright')      # el molde NO es una suite
    esperar('sin suite: lista', cerebro.suites_e2e(sin), [])
    esperar('sin suite: repo_e2e', cerebro.repo_e2e(sin, entorno={}), None)
    cod, _, err = correr(sin)
    esperar('sin suite: codigo', cod, 2)
    esperar('sin suite: dice como armarla', 'armar-suite-e2e.py' in err, True)

    una = os.path.join(tmp, 'una')
    e2e = suite(una, 'qa', 'e2e')
    esperar('qa/e2e: repo_e2e', cerebro.repo_e2e(una, entorno={}), e2e)
    esperar('qa/e2e: lista', [nombre(c) for c in cerebro.suites_e2e(una)], ['e2e'])
    cod, out, _ = correr(una)
    esperar('qa/e2e: codigo', cod, 0)
    esperar('qa/e2e: ruta', out.endswith('/qa/e2e'), True)

    sola = os.path.join(tmp, 'sola')
    web = suite(sola, 'qa', 'tienda-web-e2e')
    esperar('una sola qa/<app>-e2e: se toma', cerebro.repo_e2e(sola, entorno={}), web)
    esperar('--app con el nombre corto', cerebro.repo_e2e(sola, entorno={}, app='tienda-web'), web)

    varias = os.path.join(tmp, 'varias')
    suite(varias, 'qa', 'tienda-web-e2e')
    suite(varias, 'qa', 'admin-e2e')
    esperar('varias sin decir cual: ninguna', cerebro.repo_e2e(varias, entorno={}), None)
    cod, _, err = correr(varias)
    esperar('varias sin decir cual: codigo', cod, 2)
    esperar('varias sin decir cual: las nombra', 'qa/admin-e2e' in err and 'qa/tienda-web-e2e' in err, True)
    cod, out, _ = correr(varias, '--app', 'admin')
    esperar('varias con --app: codigo', (cod, out.endswith('/qa/admin-e2e')), (0, True))
    cod, _, _ = correr(varias, '--app', 'nadie')
    esperar('--app que no existe', cod, 2)

    mezcla = os.path.join(tmp, 'mezcla')
    base = suite(mezcla, 'qa', 'e2e')
    suite(mezcla, 'qa', 'admin-e2e')
    esperar('qa/e2e es la de siempre', cerebro.repo_e2e(mezcla, entorno={}), base)

    # Una carpeta que se llama como una suite pero no tiene playwright.config.ts no cuenta.
    hueca = os.path.join(tmp, 'hueca')
    os.makedirs(os.path.join(hueca, 'qa', 'e2e'))
    esperar('sin playwright.config.ts: no es suite', cerebro.repo_e2e(hueca, entorno={}), None)

    # El repositorio propio de QA (E2E_PROYECTO) gana, y si no es una suite se dice (no se cae a otra).
    propio = suite(tmp, 'repo-de-qa')
    esperar('E2E_PROYECTO gana', cerebro.repo_e2e(una, entorno={'E2E_PROYECTO': propio}), propio)
    esperar('E2E_PROYECTO que no es suite: ninguna', cerebro.repo_e2e(una, entorno={'E2E_PROYECTO': os.path.join(tmp, 'x')}), None)
    cod, out, _ = correr(una, entorno={'E2E_PROYECTO': propio})
    esperar('E2E_PROYECTO por el script', (cod, out.endswith('/repo-de-qa')), (0, True))
    cod, _, err = correr(una, entorno={'E2E_PROYECTO': os.path.join(tmp, 'x')})
    esperar('E2E_PROYECTO roto por el script', (cod, 'no es una suite' in err), (2, True))

    # --skill: la ruta de la SKILL.md de este repo, o SIN DATOS.
    cod, out, _ = correr(os.path.dirname(AQUI), '--skill', 'disenar-pruebas')
    esperar('--skill existente', (cod, out.endswith('/disenar-pruebas/SKILL.md')), (0, True))
    cod, _, _ = correr(os.path.dirname(AQUI), '--skill', 'no-existe')
    esperar('--skill inexistente', cod, 2)

if fallas:
    print('FALLAN %d caso(s):' % len(fallas))
    for f in fallas:
        print('  - ' + f)
    sys.exit(1)
print('OK: repo-e2e.py ubica la suite (E2E_PROYECTO, qa/e2e, qa/<app>-e2e) y no toma el molde.')
