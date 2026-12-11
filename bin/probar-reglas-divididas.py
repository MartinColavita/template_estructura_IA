#!/usr/bin/env python3
"""Prueba de bin/verificar-reglas-divididas.py (M-111) sin modelos ni red: arma repos de mentira y mira que el techo del
nucleo frene siempre (con reglas por tema o sin ellas), que sin reglas no se exija nada mas, que con reglas adoptadas
(GATES, FRASES y SKILL_REGLAS inyectados en el modulo, como los declararia un proyecto) el chequeo marque cada HALLAZGO
-un archivo de reglas fuera del indice, un indice sin archivo, una barrera sin renglon o sin puntero, la frase textual
perdida y una skill sin su primer paso-, y que --perdidas encuentre una linea perdida y respete lo que se ignora a
proposito. Tambien corre el script sobre el AGENTS.md real del repo: tiene que estar bajo su techo.
Se corre:  python -B bin/probar-reglas-divididas.py   -> OK o FALLA, con el detalle de cada caso."""

import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
SCRIPT = os.path.join(AQUI, 'verificar-reglas-divididas.py')
ESPERADOS = []

GATES = (('GATE de TABLERO', 'tablero.md'), ('GATE de WORKTREE', 'worktrees.md'))
FRASE = 'No busqu\u00e9 duplicados: buscalos vos en el tablero antes de pegar.'
FRASES = ((FRASE, ('cerebro-digital/configuracion-ia/reglas/tablero.md',)),)
SKILL_REGLAS = {'tomar-tarea': ('tablero.md',), 'desarrollar-asignadas': ('worktrees.md', 'tablero.md')}


def caso(nombre, ok, detalle=''):
    ESPERADOS.append((nombre, ok, detalle))
    print('  %s %s%s' % ('ok  ' if ok else 'FALLA', nombre, ('  -- ' + detalle) if (detalle and not ok) else ''))


def cargar(adoptadas):
    sys.dont_write_bytecode = True
    spec = importlib.util.spec_from_file_location('reglas_divididas_%d' % adoptadas, SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    if adoptadas:
        mod.GATES, mod.FRASES, mod.SKILL_REGLAS = GATES, FRASES, SKILL_REGLAS
    return mod


def escribir(raiz, rel, texto):
    ruta = os.path.join(raiz, rel)
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    with open(ruta, 'w', encoding='utf-8', newline='\n') as h:
        h.write(texto)


def armar(v, base):
    """Un repo de mentira que cierra: nucleo con indice y una barrera por GATE, un archivo por cada detalle, la frase
    donde va y cada skill de SKILL_REGLAS con su primer paso."""
    archivos = sorted({f for _n, f in v.GATES} | {f for fs in v.SKILL_REGLAS.values() for f in fs})
    renglones = ['- **%s.** texto. -> `reglas/%s`' % (n, f) for n, f in v.GATES]
    indice = ['| tema %d | `reglas/%s` |' % (i, f) for i, f in enumerate(archivos)]
    nucleo = '# Nucleo\n\n## Indice\n\n' + '\n'.join(indice) + '\n\n## Barreras\n\n' + '\n'.join(renglones) + '\n\n' + FRASE + '\n'
    escribir(base, v.NUCLEO, nucleo)
    for f in archivos:
        extra = '\n' + FRASE + '\n' if f == 'tablero.md' else ''
        escribir(base, v.REGLAS + '/' + f, '# %s\n\nDetalle de %s\n%s' % (f, f, extra))
    for skill, fs in v.SKILL_REGLAS.items():
        escribir(base, v.SKILLS + '/' + skill + '/SKILL.md',
                 '---\nname: %s\ndescription: x\n---\n# %s\n\nPrimer paso: leer %s\n' % (skill, skill, ' '.join('reglas/' + f for f in fs)))


def codigos(v, raiz):
    return sorted(c for c, _t in v.permanente(raiz))


def proceso(*args):
    return subprocess.run([sys.executable, '-I', SCRIPT] + list(args), capture_output=True, text=True, encoding='utf-8',
                          errors='replace', timeout=120)


def main():
    try:
        sys.stdout.reconfigure(errors='backslashreplace')
    except (AttributeError, ValueError):
        pass
    tmp = tempfile.mkdtemp(prefix='probar-reglas-divididas-')
    try:
        print('== nucleo sin reglas por tema (como el template)')
        s = cargar(False)
        caso('el template no declara barreras, frases ni skills con primer paso', s.GATES == () and s.FRASES == () and s.SKILL_REGLAS == {})
        d = os.path.join(tmp, 'sin')
        escribir(d, s.NUCLEO, '# Nucleo\n\n- **GATE de algo.** entero, sin puntero.\n')
        caso('sin carpeta de reglas y bajo el techo: sin problemas (no exige indice ni punteros)', codigos(s, d) == [], str(s.permanente(d)))
        escribir(d, s.NUCLEO, '# Nucleo\n\n' + ('relleno ' * 3000))
        caso('sin carpeta de reglas y sobre el techo: nucleo-grande (el techo corre siempre)', codigos(s, d) == ['nucleo-grande'], str(s.permanente(d)))
        txt = 'x' * (s.NUCLEO_MAX - 2) + '\r\n\r\n'
        escribir(d, s.NUCLEO, txt)
        caso('el techo se mide en LF: con CRLF justo arriba en disco y justo abajo en LF, no frena', codigos(s, d) == [], str(s.permanente(d)))
        escribir(d, s.NUCLEO, 'x' * (s.NUCLEO_MAX + 1))
        caso('un byte sobre el techo: frena', codigos(s, d) == ['nucleo-grande'])
        escribir(d, s.REGLAS + '/README.md', '# Reglas\n')
        escribir(d, s.NUCLEO, '# Nucleo\n')
        caso('un README.md en la carpeta de reglas no cuenta como regla (no la adopta)', s.archivos_de_reglas(d) == [] and codigos(s, d) == [])

        print('== nucleo con reglas por tema adoptadas')
        v = cargar(True)
        r = os.path.join(tmp, 'a')
        armar(v, r)
        caso('un repo que cierra: sin problemas', codigos(v, r) == [], str(v.permanente(r)))

        def con(nombre, cambio, esperado):
            d = os.path.join(tmp, 'c%d' % len(ESPERADOS))
            shutil.copytree(r, d)
            cambio(d)
            got = codigos(v, d)
            caso(nombre, esperado in got, 'dio %s' % got)

        con('un archivo de reglas que el indice no nombra: regla-sin-indice',
            lambda d: escribir(d, v.REGLAS + '/huerfano.md', '# huerfano\n'), 'regla-sin-indice')

        def indice_roto(d):
            escribir(d, v.NUCLEO, open(os.path.join(d, v.NUCLEO), encoding='utf-8').read() + '\n| otro | `reglas/no-existe.md` |\n')
        con('el indice nombra un archivo que no existe: indice-sin-archivo', indice_roto, 'indice-sin-archivo')

        def sin_gate(d):
            t = open(os.path.join(d, v.NUCLEO), encoding='utf-8').read().replace('- **GATE de TABLERO.', '- **Otra cosa.')
            escribir(d, v.NUCLEO, t)
        con('falta el renglon de una barrera: gate-faltante', sin_gate, 'gate-faltante')

        def gate_sin_puntero(d):
            t = open(os.path.join(d, v.NUCLEO), encoding='utf-8').read().replace(
                '- **GATE de WORKTREE.** texto. -> `reglas/worktrees.md`', '- **GATE de WORKTREE.** texto.')
            escribir(d, v.NUCLEO, t)
        con('un renglon de barrera sin puntero: gate-sin-puntero', gate_sin_puntero, 'gate-sin-puntero')

        def sin_frase(d):
            ruta = os.path.join(d, v.REGLAS, 'tablero.md')
            escribir(d, v.REGLAS + '/tablero.md', open(ruta, encoding='utf-8').read().replace(FRASE, 'otra frase'))
        con('la frase textual perdida de un archivo: frase', sin_frase, 'frase')

        def nucleo_grande(d):
            escribir(d, v.NUCLEO, open(os.path.join(d, v.NUCLEO), encoding='utf-8').read() + '\n' + ('relleno ' * 3000))
        con('el nucleo pasa el techo: nucleo-grande', nucleo_grande, 'nucleo-grande')

        con('una skill sin su primer paso: skill-sin-primer-paso',
            lambda d: escribir(d, v.SKILLS + '/tomar-tarea/SKILL.md', '---\nname: tomar-tarea\ndescription: x\n---\n# tomar\n'),
            'skill-sin-primer-paso')

        print('== --perdidas')
        base_txt = '# T\n\n## Una\n\nlinea uno\nlinea   dos con   espacios\n\n## Otra\n\nlinea tres\n- item\n'
        d = os.path.join(tmp, 'p')
        escribir(d, v.NUCLEO, '# T\n\nlinea uno\n')
        escribir(d, v.REGLAS + '/x.md', 'linea dos con espacios\nlinea tres\n- item\n## Una\n## Otra\n')
        faltan, total, ign = v.perdidas(d, base_txt)
        caso('todo esta en el nucleo o en un archivo (los espacios no cuentan): 0 faltan', faltan == [] and total == 7, str((faltan, total)))
        escribir(d, v.REGLAS + '/x.md', 'linea dos con espacios\n- item\n## Una\n## Otra\n')
        faltan, total, ign = v.perdidas(d, base_txt)
        caso('una linea perdida se lista', faltan == ['linea tres'], str(faltan))
        faltan, total, ign = v.perdidas(d, base_txt, ignorar_secciones=('Otra',))
        caso('una seccion ignorada a proposito no cuenta, y se informa cuantas', faltan == [] and ign == {'seccion Otra': 3}, str((faltan, ign)))
        faltan, total, ign = v.perdidas(d, base_txt, ignorar_lineas=('linea tres',))
        caso('una linea ignorada a proposito no cuenta, y se informa', faltan == [] and ign == {'linea linea tres': 1}, str((faltan, ign)))

        print('== el script como proceso real')
        p = proceso('--raiz', RAIZ, '--json')
        try:
            j = json.loads(p.stdout)
        except ValueError:
            j = {}
        caso('el AGENTS.md de este repo esta bajo su techo (0)', p.returncode == 0 and j.get('problemas') == []
             and isinstance(j.get('tamano'), int) and j['tamano'] <= j.get('techo', 0), p.stdout + p.stderr)
        p = proceso('--raiz', os.path.join(tmp, 'no-existe'))
        caso('sin AGENTS.md: SIN DATOS (2)', p.returncode == 2, p.stdout + p.stderr)
        p = proceso('--perdidas', '--raiz', r)
        caso('--perdidas sin --base: SIN DATOS (2)', p.returncode == 2, p.stdout + p.stderr)
        p = proceso('--perdidas', '--base', '--json', '--raiz', r)
        caso('--perdidas con --base sin valor: SIN DATOS (2), no toma la bandera siguiente como ref', p.returncode == 2, p.stdout + p.stderr)
        g = os.path.join(tmp, 'git')
        escribir(g, v.NUCLEO, '# T\n\nlinea uno\n')
        subprocess.run(['git', 'init', '-q'], cwd=g)
        subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@t', 'add', '-A'], cwd=g)
        subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@t', '-c', 'commit.gpgsign=false', 'commit', '-q', '-m', 'x'], cwd=g)
        p = proceso('--perdidas', '--base', 'HEAD', '--raiz', g, '--json')
        try:
            j = json.loads(p.stdout)
        except ValueError:
            j = {}
        caso('--perdidas contra una base igual: 0 faltan (OK)', p.returncode == 0 and j.get('faltan') == [], p.stdout + p.stderr)
        escribir(g, v.NUCLEO, '# T\n')
        p = proceso('--perdidas', '--base', 'HEAD', '--raiz', g)
        caso('--perdidas con una linea que no quedo en ningun lado: HALLAZGO (1)', p.returncode == 1 and 'linea uno' in p.stdout, p.stdout + p.stderr)
        p = proceso('--perdidas', '--base', 'no-existe', '--raiz', g)
        caso('--perdidas con una base que no existe: SIN DATOS (2)', p.returncode == 2, p.stdout + p.stderr)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    malos = [e for e in ESPERADOS if not e[1]]
    print('%s -- %d de %d casos dieron lo esperado.' % ('OK' if not malos else 'FALLA', len(ESPERADOS) - len(malos), len(ESPERADOS)))
    return 1 if malos else 0


if __name__ == '__main__':
    sys.exit(main())
