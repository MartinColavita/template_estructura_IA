#!/usr/bin/env python3
"""Donde esta la suite de pruebas de punta a punta, visto desde este repo. Es el UNICO lugar que decide como
se ubica: lo usan la skill pruebas-punta-a-punta y bin/lote.py.

    python bin/repo-e2e.py                      la carpeta de la suite
    python bin/repo-e2e.py --app <nombre>       la de esa aplicacion (qa/<nombre>-e2e), si hay varias
    python bin/repo-e2e.py --skill <nombre>     la ruta de la SKILL.md de esa skill (en este repo)
    python bin/repo-e2e.py --desde <carpeta>    como si se corriera desde la raiz de esa carpeta (pruebas)

Donde busca, en orden: la variable de entorno E2E_PROYECTO (el repositorio propio de QA, si lo tiene);
qa/e2e de este repositorio (M-045); y qa/<app>-e2e (la unica que haya, o la que dice --app). Acepta solo una
carpeta con playwright.config.ts: la del molde (qa/plantillas/playwright) no es una suite. Desde un worktree
vale el del worktree: qa/ se versiona con el repositorio.

Sale 0 con la ruta en stdout; 2 (SIN DATOS) con el motivo en stderr: no hay suite (y dice como armarla), hay
varias y no se dijo cual, E2E_PROYECTO no es una suite, o falta la skill.

Solo biblioteca estandar. ASCII puro en este archivo.
"""

import argparse
import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from auditoria import cerebro  # noqa: E402

SIN_DATOS = 2


def _rel(ruta, raiz):
    try:
        return os.path.relpath(ruta, raiz).replace(os.sep, '/')
    except ValueError:
        return ruta.replace(os.sep, '/')


def main(argv=None):
    ap = argparse.ArgumentParser(description='Donde esta la suite de punta a punta.')
    ap.add_argument('--app', default=None)
    ap.add_argument('--skill', default=None)
    ap.add_argument('--desde', default=None)
    a = ap.parse_args(argv)
    raiz = os.path.abspath(a.desde) if a.desde else cerebro.raiz_repo()
    if a.skill:
        ruta = os.path.join(raiz, 'cerebro-digital', 'configuracion-ia', 'skills', a.skill, 'SKILL.md')
        if not os.path.isfile(ruta):
            print('SIN DATOS: no esta la skill ' + a.skill + ' (' + _rel(ruta, raiz) + ').', file=sys.stderr)
            return SIN_DATOS
        print(ruta.replace(os.sep, '/'))
        return 0
    propio = os.environ.get('E2E_PROYECTO', '')
    if propio and not cerebro.es_repo_e2e(propio):
        print('SIN DATOS: E2E_PROYECTO apunta a ' + propio + ', que no es una suite (le falta '
              'playwright.config.ts). Corregila o sacala para usar la de qa/.', file=sys.stderr)
        return SIN_DATOS
    suite = cerebro.repo_e2e(raiz, app=a.app)
    if suite:
        print(suite.replace(os.sep, '/'))
        return 0
    suites = cerebro.suites_e2e(raiz)
    if len(suites) > 1:
        print('SIN DATOS: hay varias suites (' + ', '.join(_rel(c, raiz) for c in suites) + ') y no '
              'se dijo cual: --app <nombre>.', file=sys.stderr)
        return SIN_DATOS
    print('SIN DATOS: no encuentro la suite de punta a punta (una carpeta con playwright.config.ts): '
          'ni en E2E_PROYECTO ni en qa/e2e ni en qa/<app>-e2e. Para armarla: python bin/armar-suite-e2e.py '
          '(copia el molde de qa/plantillas/playwright/ a qa/e2e/).', file=sys.stderr)
    return SIN_DATOS


if __name__ == '__main__':
    sys.exit(main())
