#!/usr/bin/env python3
"""Prueba de bin/asignar-tablero.py (M-077) sobre copias minimas del template en una carpeta temporal: instanciar.py,
asignar-tablero.py, tablero-local.py, la plantilla de decisiones.md y un archivo con los placeholders del tablero.
Tambien prueba que con el tablero "sin asignar" nada escribe en un tablero.
Se corre:  python -B bin/probar-asignar-tablero.py   -> OK o FALLA, con el detalle de cada caso. Solo biblioteca estandar."""

import os
import shutil
import stat
import subprocess
import sys
import tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
ESPERADOS = []
# armados por partes: instanciar.py reemplaza los literales en todo el repo, y esta prueba los necesita intactos
ORG, PROY, TEAM = '{{' + 'AZURE_ORG' + '}}', '{{' + 'AZURE_PROYECTO' + '}}', '{{' + 'AZURE_TEAM' + '}}'
SIN_ASIGNAR = '⚠ tablero sin asignar (se asigna con `bin/asignar-tablero.py`)'


def caso(nombre, ok, detalle=''):
    ESPERADOS.append((nombre, ok))
    print('  %s %s%s' % ('ok  ' if ok else 'FALLA', nombre, ('  -- ' + detalle) if (detalle and not ok) else ''))


def escribir(raiz, rel, texto):
    p = os.path.join(raiz, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8', newline='\n') as h:
        h.write(texto)


def leer(p):
    with open(p, encoding='utf-8') as h:
        return h.read()


def mini(tmp, nombre):
    raiz = os.path.join(tmp, nombre)
    ejemplo = 'modulo' + '-ejemplo'   # por partes: instanciar.py reemplaza el literal en todo el repo
    plantilla = os.path.join(RAIZ, 'cerebro-digital', ejemplo, 'arquitectura', 'decisiones.md')
    if not os.path.isfile(plantilla) or '<se fija al instanciar>' not in leer(plantilla):
        return None
    escribir(raiz, 'cerebro-digital/%s/arquitectura/decisiones.md' % ejemplo, leer(plantilla))
    escribir(raiz, 'tablero/conocimiento/guard.md', 'org `%s` proyecto `%s` team `%s`\nhttps://dev.azure.com/%s\n' % (ORG, PROY, TEAM, ORG))
    os.makedirs(os.path.join(raiz, 'bin'), exist_ok=True)
    for s in ('instanciar.py', 'asignar-tablero.py', 'tablero-local.py'):
        if os.path.isfile(os.path.join(AQUI, s)):
            shutil.copy(os.path.join(AQUI, s), os.path.join(raiz, 'bin', s))
    return raiz


def correr(raiz, script, *args):
    r = subprocess.run([sys.executable, '-I', os.path.join(raiz, 'bin', script)] + list(args), capture_output=True,
                       text=True, encoding='utf-8', errors='replace', cwd=raiz)
    return r.returncode, (r.stdout or '') + (r.stderr or '')


def dec(raiz):
    return leer(os.path.join(raiz, 'cerebro-digital', 'm', 'arquitectura', 'decisiones.md'))


def dec006(raiz):
    t = dec(raiz)
    return t.split('## DEC-006', 1)[1].split('\n## ', 1)[0] if '## DEC-006' in t else ''


def estado(raiz):
    """La linea de Estado de DEC-006 (la tabla de abajo nombra todos los tableros: no sirve para chequear)."""
    return next((l for l in dec006(raiz).splitlines() if l.startswith('**Estado:**')), '')


def guard(raiz):
    return leer(os.path.join(raiz, 'tablero', 'conocimiento', 'guard.md'))


def instanciar(raiz, *extra):
    return correr(raiz, 'instanciar.py', '--proyecto', 'X', '--producto', 'Y', '--organizacion', 'Z', '--modulo', 'm',
                  '--autor', 'ana', '--sin-espejos', *extra)


def main():
    print('== asignar-tablero')
    tmp = tempfile.mkdtemp(prefix='probar-asignar-')
    try:
        r = mini(tmp, 'a')
        if r is None:
            print('SIN DATOS -- el nucleo ya esta instanciado: no hay plantilla de decisiones.md que probar.')
            return 2
        if not os.path.isfile(os.path.join(r, 'bin', 'asignar-tablero.py')):
            caso('existe bin/asignar-tablero.py', False, 'no existe todavia')

        rc, out = instanciar(r, '--modo', 'equipo')
        caso('modo equipo sin --tablero: instancia (0) sin pedir datos de Azure', rc == 0, out[-300:])
        caso('DEC-006 queda con el tablero sin asignar', SIN_ASIGNAR in estado(r) and 'tablero azure' not in estado(r), dec006(r)[:300])
        caso('los placeholders del tablero quedan como estan (sin el relleno tablero-<x>)',
             ORG in guard(r) and PROY in guard(r) and 'tablero-' not in guard(r), guard(r))

        rc, out = correr(r, 'tablero-local.py', 'crear', '--tipo', 'Historia', '--titulo', 'h1')
        caso('con el tablero sin asignar, tablero-local.py crear FRENA (1) y no escribe', rc == 1 and 'sin asignar' in out
             and not os.path.isdir(os.path.join(r, 'cerebro-digital', 'm', 'backlog')), out[-300:])
        rc, out = correr(r, 'tablero-local.py', 'listar')
        caso('leer el tablero local no frena por eso (listar: SIN DATOS porque no existe, no FRENA)', rc == 2, out[-200:])

        for otra in (os.path.join(r, 'borrador', 'bk'), os.path.join(r, 'cerebro-digital', 'm', 'backlog', 'sub')):
            rc, out = correr(r, 'tablero-local.py', '--tablero', otra, 'crear', '--tipo', 'Historia', '--titulo', 'h1')
            caso('sin asignar, --tablero %s crear tambien FRENA (falla cerrado)' % os.path.relpath(otra, r),
                 rc == 1 and not os.path.isdir(otra), out[-300:])

        # datos invalidos: se rechazan ANTES de escribir nada (ni DEC-006 ni placeholders)
        antes, g_antes = dec(r), guard(r)
        for nombre, valor in (('placeholder', ORG), ('salto de linea', 'acme\n## inyectado'), ('URL codificada', '%7Bx'),
                              ('backtick', 'ac`me'), ('vacio con espacios', '   ')):
            rc, out = correr(r, 'asignar-tablero.py', '--tablero', 'azure', '--azure-org', valor, '--azure-proyecto', 'P',
                             '--azure-team', 'T', '--autor', 'ana', '--confirmado')
            caso('azure con --azure-org invalido (%s): FRENA (1) y no toca DEC-006 ni el guard' % nombre,
                 rc == 1 and dec(r) == antes and guard(r) == g_antes, out[-300:])
        rc, out = correr(r, 'asignar-tablero.py', '--tablero', 'jira', '--clave', 'PROY\n## x', '--autor', 'ana', '--confirmado')
        caso('--clave con salto de linea: FRENA (1)', rc == 1 and dec(r) == antes, out[-300:])
        i2 = mini(tmp, 'inyeccion')
        rc, out = instanciar(i2, '--modo', 'equipo', '--tablero', 'azure', '--azure-org', 'acme\n## inyectado',
                             '--azure-proyecto', 'P', '--azure-team', 'T')
        caso('instanciar con --azure-org con salto de linea: sale 1 sin tocar nada',
             rc == 1 and os.path.isdir(os.path.join(i2, 'cerebro-digital', 'modulo' + '-ejemplo')), out[-300:])

        antes = dec(r)
        rc, out = correr(r, 'asignar-tablero.py', '--tablero', 'local', '--autor', 'ana')
        caso('sin --confirmado: vista previa (0) y no toca nada', rc == 0 and 'VISTA PREVIA' in out and dec(r) == antes, out[-300:])
        rc, out = correr(r, 'asignar-tablero.py', '--tablero', 'local', '--autor', 'ana', '--confirmado')
        d = dec006(r)
        caso('--tablero local --confirmado: DEC-006 dice tablero local y deja de estar sin asignar',
             rc == 0 and 'tablero local' in estado(r) and SIN_ASIGNAR not in d and 'modo equipo' in estado(r), out[-300:] + d[:300])
        caso('con su pie de modificacion', '_Últ. modif.: ' in d and '@ana' in d and 'asignar-tablero' in d, d[-300:])
        rc, out = correr(r, 'tablero-local.py', 'crear', '--tipo', 'Historia', '--titulo', 'h1')
        caso('asignado el local, tablero-local.py crear escribe (0)', rc == 0, out[-200:])

        rc, out = correr(r, 'asignar-tablero.py', '--tablero', 'local', '--autor', 'ana', '--confirmado')
        caso('asignar el mismo tablero: nada que cambiar (0) y el archivo igual', rc == 0 and 'ya' in out.lower(), out[-200:])

        rc, out = correr(r, 'asignar-tablero.py', '--tablero', 'azure', '--confirmado')
        caso('azure sin los tres datos: FRENA (1)', rc == 1 and '--azure-org' in out and 'tablero local' in estado(r), out[-300:])
        rc, out = correr(r, 'asignar-tablero.py', '--tablero', 'jira', '--confirmado')
        caso('jira sin --clave: FRENA (1)', rc == 1 and '--clave' in out, out[-300:])

        rc, out = correr(r, 'asignar-tablero.py', '--tablero', 'gitlab', '--autor', 'ana')
        caso('cambiar de local a gitlab: la vista previa avisa el tablero anterior y sus tarjetas',
             rc == 0 and 'local' in out and '1 tarjeta' in out and 'no se mueven' in out and 'tablero local' in estado(r), out[-500:])
        rc, out = correr(r, 'asignar-tablero.py', '--tablero', 'gitlab', '--autor', 'ana', '--confirmado')
        caso('con --confirmado lo cambia', rc == 0 and 'tablero gitlab' in estado(r) and 'tablero local' not in estado(r), out[-300:])

        rc, out = correr(r, 'asignar-tablero.py', '--tablero', 'jira', '--clave', 'PROY', '--autor', 'ana', '--confirmado')
        caso('jira con --clave: queda la clave en DEC-006', rc == 0 and 'tablero jira (clave PROY)' in estado(r), out[-300:])

        rc, out = correr(r, 'asignar-tablero.py', '--tablero', 'azure', '--azure-org', 'acme', '--azure-proyecto', 'Res Web',
                         '--azure-team', 'Equipo', '--autor', 'ana')
        caso('azure, vista previa: nombra los archivos donde reemplazaria los placeholders',
             rc == 0 and 'guard.md' in out and ORG in guard(r), out[-400:])
        rc, out = correr(r, 'asignar-tablero.py', '--tablero', 'azure', '--azure-org', 'acme', '--azure-proyecto', 'Res Web',
                         '--azure-team', 'Equipo', '--autor', 'ana', '--confirmado')
        caso('azure con --confirmado: reemplaza los placeholders y DEC-006 dice azure',
             rc == 0 and 'org `acme`' in guard(r) and ORG not in guard(r) and 'tablero azure' in estado(r), out[-300:] + guard(r))
        antes = dec(r)
        rc, out = correr(r, 'asignar-tablero.py', '--tablero', 'local', '--autor', 'ana', '--confirmado')
        caso('de azure (placeholders ya reemplazados) a otro: FRENA (1), explica que hacer y no toca nada',
             rc == 1 and 'git' in out and dec(r) == antes, out[-400:])

        # el reemplazo de DEC-006 no puede dar OK si no quedo escrito
        b = mini(tmp, 'b')
        instanciar(b, '--modo', 'solo')
        p = os.path.join(b, 'cerebro-digital', 'm', 'arquitectura', 'decisiones.md')
        os.chmod(p, stat.S_IREAD)
        try:
            rc, out = correr(b, 'asignar-tablero.py', '--tablero', 'local', '--autor', 'ana', '--confirmado')
        finally:
            os.chmod(p, stat.S_IREAD | stat.S_IWRITE)
        caso('si no puede escribir decisiones.md: no da OK (sale distinto de 0)', rc != 0 and SIN_ASIGNAR in estado(b), out[-300:])
        escribir(b, 'cerebro-digital/m/arquitectura/decisiones.md', dec(b).replace('**Confirmado al instanciar', '**Fijado'))
        rc, out = correr(b, 'asignar-tablero.py', '--tablero', 'local', '--autor', 'ana', '--confirmado')
        caso('DEC-006 sin una linea de Estado reconocible: SIN DATOS (2), no adivina', rc == 2, out[-300:])

        # M-083: con las fichas de GitLab en "no aplica" (--repos github), GitLab Issues no se asigna en silencio
        g = mini(tmp, 'g')
        ejemplo = 'modulo' + '-ejemplo'
        for f in ('gitlab.md', 'gitlab-tablero.md'):
            escribir(g, 'cerebro-digital/%s/arquitectura/%s' % (ejemplo, f),
                     leer(os.path.join(RAIZ, 'cerebro-digital', ejemplo, 'arquitectura', f)))
        instanciar(g, '--modo', 'equipo', '--repos', 'github')
        antes = dec(g) if os.path.isdir(os.path.join(g, 'cerebro-digital', 'm')) else None
        rc, out = correr(g, 'asignar-tablero.py', '--tablero', 'gitlab', '--autor', 'ana', '--confirmado')
        caso('gitlab con las fichas de GitLab en "no aplica": FRENA (1), dice cual reabrir y no toca DEC-006',
             antes is not None and rc == 1 and 'no aplica' in out.lower() and 'gitlab.md' in out and dec(g) == antes, out[-400:])
        for f in ('gitlab.md', 'gitlab-tablero.md'):   # alguien borro los renglones, pero DEC-010 sigue "No aplica"
            p = os.path.join(g, 'cerebro-digital', 'm', 'arquitectura', f)
            if os.path.isfile(p):
                escribir(g, 'cerebro-digital/m/arquitectura/' + f,
                         ''.join(l for l in leer(p).splitlines(True) if not l.startswith('> **No aplica**')))
        antes = dec(g) if antes is not None else None
        rc, out = correr(g, 'asignar-tablero.py', '--tablero', 'gitlab', '--autor', 'ana', '--confirmado')
        caso('gitlab con las fichas reabiertas pero DEC-010 todavia "No aplica": FRENA (1) y nombra DEC-010',
             antes is not None and rc == 1 and 'DEC-010' in out and dec(g) == antes, out[-400:])
        caso('y la instruccion de que revertir sale legible (UTF-8, sin "??" en lugar de ⚠, « o —)',
             'Para reabrirlo' in out and '«⚠ A decidir»' in out and '??' not in out and 'Traceback' not in out, out[-400:])
        rc, out = correr(g, 'asignar-tablero.py', '--tablero', 'local', '--autor', 'ana', '--confirmado')
        caso('y otro tablero (local) se asigna igual', antes is not None and rc == 0 and 'tablero local' in estado(g), out[-300:])

        c = mini(tmp, 'c')
        rc, out = correr(c, 'asignar-tablero.py', '--tablero', 'local', '--confirmado')
        caso('en un template sin instanciar: SIN DATOS (2)', rc == 2, out[-300:])
        caso('dice lo que no mira', 'NO mira' in out or 'NO mira' in correr(r, 'asignar-tablero.py', '--tablero', 'azure')[1])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    fallas = [n for n, ok in ESPERADOS if not ok]
    print()
    print('%s -- %d de %d casos dieron lo esperado.' % ('OK' if not fallas else 'FALLA', len(ESPERADOS) - len(fallas), len(ESPERADOS)))
    return 1 if fallas else 0


if __name__ == '__main__':
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.exit(main())
