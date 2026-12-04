#!/usr/bin/env python3
"""Prueba de bin/portafolio.py (M-106) sobre un orquestador y proyectos falsos en una carpeta temporal.
Se corre:  python -B bin/probar-portafolio.py   -> OK o FALLA, con el detalle de cada caso."""

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(AQUI, 'portafolio.py')
ESPERADOS = []


def caso(nombre, ok, detalle=''):
    ESPERADOS.append((nombre, ok, detalle))
    print('  %s %s%s' % ('ok  ' if ok else 'FALLA', nombre, ('  -- ' + str(detalle)[:400]) if (detalle and not ok) else ''))


def correr(raiz, *args):
    r = subprocess.run([sys.executable, '-I', SCRIPT, '--raiz', raiz] + list(args), capture_output=True, text=True,
                       encoding='utf-8', errors='replace')
    return r.returncode, r.stdout + r.stderr


def escribir(p, t):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8', newline='\n') as h:
        h.write(t)


def foto(carpeta):
    """{ruta: sha256} de TODO lo que hay en la carpeta (para ver que no se escribio nada)."""
    out = {}
    for d, _, archivos in os.walk(carpeta):
        for a in archivos:
            p = os.path.join(d, a)
            with open(p, 'rb') as h:
                out[os.path.relpath(p, carpeta)] = hashlib.sha256(h.read()).hexdigest()
    return out


def tarjeta(dir_, i, estado, titulo='algo'):
    escribir(os.path.join(dir_, '%d-x.md' % i), '---\nid: %d\ntipo: Historia\nestado: %s\ntitulo: "%s"\n---\n# #%d\n' % (i, estado, titulo, i))


def proyecto_falso(base, nombre, git=True):
    r = os.path.join(base, nombre)
    cd = os.path.join(r, 'cerebro-digital')
    escribir(os.path.join(cd, 'log.md'), '---\nid: log\n---\n# Historial\n\n## 2026-12-01 (Arranque)\n- x\n\n## 2026-12-02 (Segunda)\n- y\n')
    escribir(os.path.join(cd, 'mod', 'arquitectura', 'decisiones.md'),
             '# Decisiones\n\n## DEC-001 — Primera\ntexto\n\n## DEC-002 — Segunda\ntexto\n')
    escribir(os.path.join(cd, 'mod', 'arquitectura', 'infraestructura.md'),
             '---\nestado: F-Draft\nlast_updated: 2026-12-01\n---\nCLAVE_SECRETA=no-se-copia\n')
    escribir(os.path.join(cd, 'mod', 'funcional', 'ficha.md'), '# Ficha\n<persona> Juan Perez DNI 12345678\n')
    b = os.path.join(cd, 'mod', 'backlog')
    escribir(os.path.join(b, 'tablero.json'), json.dumps({'columnas': [
        {'nombre': 'New', 'grupo': 'inicial'}, {'nombre': 'Active', 'grupo': 'en_curso'},
        {'nombre': 'Bloqueado', 'grupo': 'en_curso', 'pide_motivo': True},
        {'nombre': 'Closed', 'grupo': 'terminal'}, {'nombre': 'Removed', 'grupo': 'eliminado'}]}))
    tarjeta(b, 1, 'New', 'Tarjeta con Juan Perez')
    tarjeta(b, 2, 'Active')
    tarjeta(b, 3, 'Bloqueado')
    tarjeta(b, 4, 'Bloqueado')
    if git:
        env = dict(os.environ, GIT_AUTHOR_NAME='t', GIT_AUTHOR_EMAIL='t@t', GIT_COMMITTER_NAME='t', GIT_COMMITTER_EMAIL='t@t')
        for c in (['init', '-q', '-b', 'principal'], ['add', '-A'], ['commit', '-q', '-m', 'feat: primero']):
            subprocess.run(['git', '-C', r] + c, capture_output=True, env=env)
    return r


def main():
    base = tempfile.mkdtemp(prefix='portafolio-')
    try:
        orq = os.path.join(base, 'orquestador')
        os.makedirs(os.path.join(orq, 'cerebro-digital', 'sintel', 'arquitectura'))
        repro = proyecto_falso(base, 'reproductor')
        otro = proyecto_falso(base, 'otro', git=False)
        foto_repro = foto(repro)

        # --- registro
        rc, out = correr(orq, 'agregar', '--alias', 'reproductor', '--ruta', repro, '--umbral', '3')
        caso('agregar un proyecto valido da 0', rc == 0, out)
        reg = os.path.join(orq, 'cerebro-digital', 'configuracion-ia', 'portafolio.json')
        caso('el registro queda en el orquestador', os.path.isfile(reg))
        rc, out = correr(orq, 'agregar', '--alias', 'reproductor', '--ruta', otro)
        caso('alias repetido FRENA', rc == 1, out)
        rc, out = correr(orq, 'agregar', '--alias', 'repro2', '--ruta', repro)
        caso('la misma carpeta con otro alias FRENA', rc == 1, out)
        rc, out = correr(orq, 'agregar', '--alias', 'Mal Alias', '--ruta', otro)
        caso('alias invalido FRENA', rc == 1, out)
        rc, out = correr(orq, 'agregar', '--alias', 'nada', '--ruta', os.path.join(base, 'no-existe'))
        caso('ruta inexistente al agregar FRENA', rc == 1, out)
        sin_cerebro = os.path.join(base, 'sin-cerebro')
        os.makedirs(sin_cerebro)
        rc, out = correr(orq, 'agregar', '--alias', 'sincerebro', '--ruta', sin_cerebro)
        caso('ruta sin cerebro-digital/ FRENA', rc == 1, out)
        rc, out = correr(orq, 'agregar', '--alias', 'yo', '--ruta', orq)
        caso('el orquestador no se sigue a si mismo', rc == 1, out)
        rc, out = correr(orq, 'agregar', '--alias', 'red', '--ruta', r'\\servidor\share\proyecto')
        caso('una ruta de red FRENA', rc == 1, out)
        rc, out = correr(orq, 'agregar', '--alias', 'otro', '--ruta', otro)
        caso('agregar un segundo proyecto', rc == 0, out)
        rc, out = correr(orq, 'listar', '--json')
        try:
            filas = json.loads(out)
        except ValueError:
            filas = []
        caso('listar da los dos, con el umbral propio y el por defecto',
             sorted((f['alias'], f['umbral']) for f in filas) == [('otro', 10), ('reproductor', 3)], out)

        # --- estado
        rc, out = correr(orq, 'estado', '--json')
        try:
            est = {e['alias']: e for e in json.loads(out[out.index('['):])}
        except ValueError:
            est = {}
        r = est.get('reproductor', {})
        caso('estado da 0 con todo legible', rc == 0, out)
        t = r.get('tablero') or {}
        caso('tablero: 4 tarjetas, 2 bloqueadas, conteo por columna',
             t.get('total') == 4 and t.get('bloqueadas') == 2 and t.get('por_estado', {}).get('Bloqueado') == 2, t)
        caso('log: las ultimas entradas, la mas nueva primero', (r.get('log') or [''])[0].startswith('2026-12-02'), r.get('log'))
        caso('decisiones: dos, las dos nuevas (nunca se curo)', len(r.get('decisiones_nuevas') or []) == 2, r.get('decisiones'))
        caso('infraestructura: la ficha con su estado', (r.get('infraestructura') or [{}])[0].get('estado') == 'F-Draft', r.get('infraestructura'))
        g = r.get('git') or {}
        caso('git: rama y ultimo commit', g.get('rama') == 'principal' and (g.get('commit') or {}).get('asunto') == 'feat: primero', g)
        caso('sin git: SIN DATOS de esa parte, no fatal', est.get('otro', {}).get('git') is None and 'sin_datos' not in est.get('otro', {}))
        c = r.get('conocimiento') or {}
        caso('nunca curado: todo el cerebro cuenta y pasa el umbral 3', c.get('pendientes') == 4 and c.get('para_curar') is True, c)
        fdir = os.path.join(orq, 'cerebro-digital', 'sintel', 'proyectos')
        fr = os.path.join(fdir, 'reproductor-estado.md')
        caso('la ficha generada queda en el orquestador', os.path.isfile(fr))
        texto = open(fr, encoding='utf-8').read() if os.path.isfile(fr) else ''
        caso('la ficha tiene frontmatter, wikilink y la marca de generada',
             texto.startswith('---\nid: reproductor-estado') and '[[portafolio-proyectos]]' in texto and 'no editar' in texto)
        caso('la ficha no copia secretos ni datos de personas',
             'CLAVE_SECRETA' not in texto and 'Juan Perez' not in texto and '12345678' not in texto)
        caso('la ficha marca PARA CURAR', 'PARA CURAR' in texto)
        idx = os.path.join(fdir, 'portafolio-proyectos.md')
        caso('el indice enlaza las dos fichas', os.path.isfile(idx) and '[[reproductor-estado]]' in open(idx, encoding='utf-8').read()
             and '[[otro-estado]]' in open(idx, encoding='utf-8').read())
        with open(fr, 'rb') as h:
            b1 = h.read()
        correr(orq, 'estado', '--alias', 'reproductor')
        with open(fr, 'rb') as h:
            caso('determinista: dos corridas dan la misma ficha', h.read() == b1)
        caso('no se escribio nada en el proyecto seguido', foto(repro) == foto_repro)

        # --- umbral
        rc, out = correr(orq, 'curado', '--alias', 'reproductor')
        caso('curado actualiza la huella', rc == 0, out)
        rc, out = correr(orq, 'estado', '--alias', 'reproductor', '--json')
        r = json.loads(out[out.index('['):])[0] if rc == 0 else {}
        c = r.get('conocimiento') or {}
        caso('despues de curar: 0 pendientes, no para curar, 0 decisiones nuevas',
             c.get('pendientes') == 0 and not c.get('para_curar') and not r.get('decisiones_nuevas'), out)
        cd = os.path.join(repro, 'cerebro-digital', 'mod')
        escribir(os.path.join(cd, 'funcional', 'nueva-1.md'), '# n1\n')
        escribir(os.path.join(cd, 'funcional', 'ficha.md'), '# Ficha cambiada\n')
        escribir(os.path.join(cd, 'backlog', '9-x.md'), '---\nid: 9\ntipo: Tarea\nestado: New\ntitulo: "x"\n---\n')
        rc, out = correr(orq, 'estado', '--alias', 'reproductor', '--json')
        c = json.loads(out[out.index('['):])[0]['conocimiento']
        caso('una nueva y una cambiada (el backlog no cuenta): 2 de 3, bajo el umbral',
             len(c['nuevas']) == 1 and len(c['cambiadas']) == 1 and c['pendientes'] == 2 and not c['para_curar'], c)
        os.remove(os.path.join(cd, 'arquitectura', 'infraestructura.md'))
        rc, out = correr(orq, 'estado', '--alias', 'reproductor', '--json')
        c = json.loads(out[out.index('['):])[0]['conocimiento']
        caso('con una borrada llega al umbral: PARA CURAR', c['pendientes'] == 3 and c['para_curar'], c)
        escribir(os.path.join(cd, 'arquitectura', 'decisiones.md'), '## DEC-001 — Primera\n## DEC-002 — Segunda\n## DEC-003 — Tercera\n')
        rc, out = correr(orq, 'estado', '--alias', 'reproductor', '--json')
        r = json.loads(out[out.index('['):])[0]
        caso('una decision nueva desde la curacion', [d[0] for d in r['decisiones_nuevas']] == ['DEC-003'], r['decisiones_nuevas'])

        # --- ruta rota
        shutil.rmtree(otro)
        rc, out = correr(orq, 'estado')
        caso('una ruta rota da SIN DATOS (2), sin traza', rc == 2 and 'Traceback' not in out and 'otro: SIN DATOS' in out, out)
        caso('el otro proyecto igual se informa', 'reproductor:' in out, out)
        fo = os.path.join(fdir, 'otro-estado.md')
        caso('la ficha del roto dice SIN DATOS', os.path.isfile(fo) and 'SIN DATOS' in open(fo, encoding='utf-8').read())
        rc, out = correr(orq, 'curado', '--alias', 'otro')
        caso('curar un roto da SIN DATOS y no toca la huella', rc == 2, out)

        # --- quitar
        rc, out = correr(orq, 'quitar', '--alias', 'otro')
        caso('quitar da 0', rc == 0, out)
        rc, out = correr(orq, 'quitar', '--alias', 'otro')
        caso('quitar uno que no esta: SIN DATOS', rc == 2, out)
        rc, out = correr(orq, 'estado', '--alias', 'nadie')
        caso('estado de un alias que no esta: SIN DATOS', rc == 2, out)

        # --- registro roto
        escribir(reg, '{roto')
        rc, out = correr(orq, 'listar')
        caso('registro roto FRENA sin traza', rc == 1 and 'Traceback' not in out, out)
        # --- portafolio vacio
        vacio = os.path.join(base, 'vacio')
        os.makedirs(os.path.join(vacio, 'cerebro-digital', 'm', 'arquitectura'))
        rc, out = correr(vacio, 'estado')
        caso('portafolio vacio: SIN DATOS', rc == 2, out)

        # el proyecto seguido sigue sin nada escrito por el script (solo lo que la prueba cambio a mano)
        ajenos = [k for k in foto(repro) if 'portafolio' in k or k.endswith('-estado.md')]
        caso('nada del portafolio aparece en el proyecto seguido', not ajenos, ajenos)
    finally:
        shutil.rmtree(base, ignore_errors=True)

    fallas = [n for n, ok, _ in ESPERADOS if not ok]
    print('\n%d casos, %d fallas' % (len(ESPERADOS), len(fallas)))
    print('FALLA' if fallas else 'OK')
    return 1 if fallas else 0


if __name__ == '__main__':
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.exit(main())
