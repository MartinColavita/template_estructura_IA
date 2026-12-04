#!/usr/bin/env python3
"""Prueba de bin/portafolio.py (M-106; casos de M-107) sobre un orquestador y proyectos falsos en una carpeta temporal.
Se corre:  py -3.11 -B bin/probar-portafolio.py   y   py -3.13 -B bin/probar-portafolio.py   -> OK o FALLA, con el detalle.
En Windows, un caso de junturas que no puede montar su mklink /J es FALLA (no se salta en silencio)."""

import hashlib
import io
import importlib.util
import json
import os
import shutil
import stat as modo_stat
import subprocess
import sys
import tempfile
import types
import unittest.mock

AQUI = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(AQUI, 'portafolio.py')
ESPERADOS = []
NO_CORRIDOS = []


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


def juntura(destino, origen):
    """Una juntura de Windows (no pide permisos). False si no se pudo montar (o no es Windows)."""
    return os.name == 'nt' and subprocess.run(['cmd', '/c', 'mklink', '/J', destino, origen], capture_output=True).returncode == 0


def no_corrido(nombre):
    """Un caso de junturas que no se pudo montar: en Windows es FALLA (la prueba no vale); en otro sistema, no aplica."""
    if os.name == 'nt':
        caso('%s (mklink /J no corrio: el caso no se pudo probar)' % nombre, False)
    else:
        print('  -- %s: no aplica fuera de Windows' % nombre)
        NO_CORRIDOS.append(nombre)


def sin_isjunction(fn):
    """Corre fn con os.path.isjunction ocultado, para probar la ruta de Python 3.11 tambien en 3.12+."""
    had = hasattr(os.path, 'isjunction')
    f = getattr(os.path, 'isjunction', None)
    if had:
        delattr(os.path, 'isjunction')
    try:
        return fn()
    finally:
        if had:
            os.path.isjunction = f


def proyecto_falso(base, nombre, git=True, asunto='feat: primero', extra_modulo=None):
    r = os.path.join(base, nombre)
    cd = os.path.join(r, 'cerebro-digital')
    escribir(os.path.join(cd, 'log.md'), '---\nid: log\n---\n# Historial\n\n## 2026-11-30 (Alta de juan.perez@empresa.com.ar)\n- z\n\n## 2026-12-01 (Arranque)\n- x\n\n## 2026-12-02 (Segunda)\n- y\n')
    # ruido de la plantilla que NO debe contar (M-107): modulo-ejemplo, configuracion-ia, index raiz
    escribir(os.path.join(cd, 'index.md'), '# indice de la plantilla\n')
    for sec in ('arquitectura', 'conocimiento', 'desarrollo', 'devops', 'diseno', 'modernizacion', 'networking', 'qa', 'seguridad', 'tickets'):
        escribir(os.path.join(cd, sec, 'index.md'), '# seccion transversal de la plantilla\n')
    escribir(os.path.join(cd, 'configuracion-ia', 'skills', 'x.md'), '# skill de la plantilla\n')
    escribir(os.path.join(cd, 'modulo-ejemplo', 'arquitectura', 'decisiones.md'), '## DEC-900 — De la plantilla\n')
    tarjeta(os.path.join(cd, 'modulo-ejemplo', 'backlog'), 90, 'New', 'Tarjeta de la plantilla')
    escribir(os.path.join(cd, 'mod', 'arquitectura', 'decisiones.md'),
             '# Decisiones\n\n## DEC-001 — Primera\ntexto\n\n## DEC-002 — Segunda\ntexto\n\n## DEC-003 — Base con password=Sup3rS3creto\ntexto\n')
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
    if extra_modulo:
        escribir(os.path.join(cd, extra_modulo, 'funcional', 'extra.md'), '# Modulo que no se registro\n')
        escribir(os.path.join(cd, extra_modulo, 'arquitectura', 'decisiones.md'), '## DEC-500 — Del otro modulo\n')
    if git:
        env = dict(os.environ, GIT_AUTHOR_NAME='t', GIT_AUTHOR_EMAIL='t@t', GIT_COMMITTER_NAME='t', GIT_COMMITTER_EMAIL='t@t')
        for c in (['init', '-q', '-b', 'principal'], ['add', '-A'], ['commit', '-q', '-m', asunto]):
            subprocess.run(['git', '-C', r] + c, capture_output=True, env=env)
    return r


def cargar_pf():
    """El modulo portafolio.py importado en este proceso, para probar funciones sueltas (enlaces)."""
    spec = importlib.util.spec_from_file_location('portafolio_prueba', SCRIPT)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def con_lstat(ruta_falsa, atributos, etiqueta):
    """Hace que os.lstat diga que `ruta_falsa` es un punto de reanalisis con esos atributos y etiqueta."""
    real = os.lstat
    objetivo = os.path.normcase(os.path.abspath(ruta_falsa))

    def falso(p, *a, **k):
        if os.path.normcase(os.path.abspath(p)) == objetivo:
            return types.SimpleNamespace(st_mode=modo_stat.S_IFDIR | 0o755, st_file_attributes=atributos, st_reparse_tag=etiqueta)
        return real(p, *a, **k)
    return unittest.mock.patch.object(os, 'lstat', falso)


def con_enlace_simulado(ruta_falsa):
    """Hace que os.lstat diga que `ruta_falsa` es un symlink (corre en cualquier sistema, sin permiso de symlink)."""
    real = os.lstat
    objetivo = os.path.normcase(os.path.abspath(ruta_falsa))

    def falso(p, *a, **k):
        if os.path.normcase(os.path.abspath(p)) == objetivo:
            return types.SimpleNamespace(st_mode=modo_stat.S_IFLNK | 0o777, st_file_attributes=0x410, st_reparse_tag=0xA000000C)
        return real(p, *a, **k)
    return unittest.mock.patch.object(os, 'lstat', falso)


def main():
    print('Python %s' % sys.version.split()[0])
    base = tempfile.mkdtemp(prefix='portafolio-')
    try:
        orq = os.path.join(base, 'orquestador')
        os.makedirs(os.path.join(orq, 'cerebro-digital', 'sintel', 'arquitectura'))
        log_orq = os.path.join(orq, 'cerebro-digital', 'log.md')
        escribir(log_orq, '# Historial\n')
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
        os.makedirs(os.path.join(repro, 'cerebro-digital', 'mod', 'cerebro-digital'), exist_ok=True)
        rc, out = correr(orq, 'agregar', '--alias', 'anidado', '--ruta', os.path.join(repro, 'cerebro-digital', 'mod'))
        caso('un proyecto anidado adentro de otro (con su propio cerebro-digital/) FRENA', rc == 1, out)
        os.rmdir(os.path.join(repro, 'cerebro-digital', 'mod', 'cerebro-digital'))
        os.makedirs(os.path.join(base, 'cerebro-digital'), exist_ok=True)
        rc, out = correr(orq, 'agregar', '--alias', 'contenedor', '--ruta', base)
        caso('una carpeta que contiene al orquestador y a otro proyecto FRENA', rc == 1, out)
        os.rmdir(os.path.join(base, 'cerebro-digital'))
        datos = json.load(open(reg, encoding='utf-8'))
        caso('el registro guarda la ruta real y no guarda huellas',
             datos['proyectos'][0]['ruta'] == os.path.realpath(repro) and 'huella' not in json.dumps(datos), datos)

        # M-107 (1): modulos de negocio
        solo_plantilla = os.path.join(base, 'solo-plantilla')
        escribir(os.path.join(solo_plantilla, 'cerebro-digital', 'configuracion-ia', 'x.md'), '# x\n')
        escribir(os.path.join(solo_plantilla, 'cerebro-digital', 'modulo-ejemplo', 'arquitectura', 'decisiones.md'), '## DEC-001 — x\n')
        rc, out = correr(orq, 'agregar', '--alias', 'soloplantilla', '--ruta', solo_plantilla)
        caso('M-107: un proyecto con solo la plantilla no se agrega (FRENA: no tiene modulo de negocio)', rc == 1 and 'módulo de negocio' in out, out)
        sinmod = proyecto_falso(base, 'sinmod', git=False)
        rc, out = correr(orq, 'agregar', '--alias', 'conplantilla', '--ruta', sinmod, '--modulo-seguido', 'modulo-ejemplo')
        caso('M-107: --modulo-seguido modulo-ejemplo FRENA (es de la plantilla)', rc == 1 and 'plantilla' in out, out)
        rc, out = correr(orq, 'agregar', '--alias', 'conseg', '--ruta', sinmod, '--modulo-seguido', 'Seguridad')
        caso('Q4: --modulo-seguido con una seccion de la plantilla en mayusculas FRENA', rc == 1 and 'plantilla' in out, out)
        rc, out = correr(orq, 'agregar', '--alias', 'conseg', '--ruta', sinmod, '--modulo-seguido', 'seguridad')
        caso('M-107: --modulo-seguido con el nombre de una seccion de la plantilla FRENA y lo dice', rc == 1 and 'plantilla' in out, out)
        rc, out = correr(orq, 'agregar', '--alias', 'conpunto', '--ruta', sinmod, '--modulo-seguido', 'seguridad.')
        caso('M-107: --modulo-seguido seguridad. (con punto final) FRENA', rc == 1, out)
        rc, out = correr(orq, 'agregar', '--alias', 'conplantilla', '--ruta', sinmod, '--modulo-seguido', 'noexiste')
        caso('M-107: --modulo-seguido que no existe FRENA', rc == 1 and 'no existe' in out, out)

        rc, out = correr(orq, 'agregar', '--alias', 'otro', '--ruta', otro)
        caso('agregar un segundo proyecto', rc == 0, out)
        rc, out = correr(orq, 'listar', '--json')
        try:
            filas = json.loads(out)
        except ValueError:
            filas = []
        caso('listar da los dos, con el umbral propio y el por defecto',
             sorted((f['alias'], f['umbral']) for f in filas) == [('otro', 10), ('reproductor', 3)], out)

        # M-107 (3): el modulo del orquestador no se adivina
        rc, out = correr(orq, 'estado')
        caso('M-107: estado sin modulo guardado FRENA antes de leer nada', rc == 1 and 'módulo' in out, out)
        caso('M-107: y no creo fichas en ningun modulo', not os.path.exists(os.path.join(orq, 'cerebro-digital', 'sintel', 'proyectos')))
        rc, out = correr(orq, 'estado', '--modulo', 'modulo-ejemplo')
        caso('M-107: --modulo modulo-ejemplo FRENA y no crea nada en la plantilla',
             rc == 1 and not os.path.exists(os.path.join(orq, 'cerebro-digital', 'modulo-ejemplo', 'proyectos')), out)
        rc, out = correr(orq, 'estado', '--modulo', 'configuracion-ia')
        rc_q4, out_q4 = correr(orq, 'estado', '--alias', 'reproductor', '--json', '--sin-fichas')
        caso('Q4: el estado nombra las secciones de la plantilla que no se cuentan',
             'seguridad' in json.loads(out_q4[out_q4.index('['):])[0].get('excluidas', []), out_q4)
        caso('M-107: --modulo configuracion-ia FRENA', rc == 1 and not os.path.exists(os.path.join(orq, 'cerebro-digital', 'configuracion-ia', 'proyectos')), out)
        rc, out = correr(orq, 'estado', '--modulo', 'nadie')
        caso('M-107: --modulo que no existe FRENA', rc == 1, out)
        caso('M-107: ningun FRENA de modulo guardo nada en el registro',
             'modulo_orquestador' not in open(reg, encoding='utf-8').read())

        # --- estado
        rc, out = correr(orq, 'estado', '--modulo', 'sintel', '--json')
        try:
            est = {e['alias']: e for e in json.loads(out[out.index('['):])}
        except ValueError:
            est = {}
        r = est.get('reproductor', {})
        caso('estado da 0 con todo legible', rc == 0, out)
        caso('M-107: el modulo del orquestador quedo guardado en el registro',
             json.load(open(reg, encoding='utf-8')).get('modulo_orquestador') == 'sintel')
        caso('M-107: sin --modulo, estado (que escribe) usa el guardado (sintel)', correr(orq, 'estado')[0] == 0)
        t = r.get('tablero') or {}
        caso('tablero: 4 tarjetas, 2 bloqueadas, conteo por columna (la tarjeta de la plantilla no cuenta)',
             t.get('total') == 4 and t.get('bloqueadas') == 2 and t.get('por_estado', {}).get('Bloqueado') == 2, t)
        caso('log: las ultimas entradas, la mas nueva primero', (r.get('log') or [''])[0].startswith('2026-12-02'), r.get('log'))
        caso('M-107: decisiones: tres del modulo; la DEC-900 de la plantilla no cuenta',
             len(r.get('decisiones') or []) == 3 and 'DEC-900' not in json.dumps(r.get('decisiones')), r.get('decisiones'))
        caso('M-107: el modulo se detecta (sin --modulo-seguido) y se dice que no esta fijado',
             r.get('modulos') == ['mod'] and r.get('modulos_fijados') is False, r.get('modulos'))
        caso('titulo de log con un email real: marcador', '<dato-sensible>' in (r.get('log') or []) and
             not any('juan' in x for x in (r.get('log') or [])), r.get('log'))
        caso('titulo de decision con una clave: marcador', ['DEC-003', '<dato-sensible>'] in [list(d) for d in (r.get('decisiones') or [])], r.get('decisiones'))
        caso('infraestructura: la ficha con su estado', (r.get('infraestructura') or [{}])[0].get('estado') == 'F-Draft', r.get('infraestructura'))
        g = r.get('git') or {}
        caso('git: rama y ultimo commit', g.get('rama') == 'principal' and (g.get('commit') or {}).get('asunto') == 'feat: primero', g)
        caso('sin git: SIN DATOS de esa parte, no fatal', est.get('otro', {}).get('git') is None and 'sin_datos' not in est.get('otro', {}))
        c = r.get('conocimiento') or {}
        caso('M-107: nunca curado: solo las 3 fichas del modulo cuentan (no el log, index ni la plantilla) y pasa el umbral 3',
             c.get('pendientes') == 3 and c.get('para_curar') is True and not c.get('a_recalcular'), c)
        fdir = os.path.join(orq, 'cerebro-digital', 'sintel', 'proyectos')
        fr = os.path.join(fdir, 'reproductor-estado.md')
        caso('la ficha generada queda en el orquestador (en el modulo guardado)', os.path.isfile(fr))
        texto = open(fr, encoding='utf-8').read() if os.path.isfile(fr) else ''
        caso('la ficha tiene frontmatter, wikilink y la marca de generada',
             texto.startswith('---\nid: reproductor-estado') and '[[portafolio-proyectos]]' in texto and 'no editar' in texto)
        caso('la ficha no copia secretos ni datos de personas',
             'CLAVE_SECRETA' not in texto and 'Juan Perez' not in texto and '12345678' not in texto
             and 'juan.perez' not in texto and 'Sup3rS3creto' not in texto)
        caso('la ficha marca PARA CURAR', 'PARA CURAR' in texto)
        caso('M-107: la ficha dice que el modulo es detectado', '`mod`' in texto and 'detectados' in texto)
        idx = os.path.join(fdir, 'portafolio-proyectos.md')
        caso('el indice enlaza las dos fichas', os.path.isfile(idx) and '[[reproductor-estado]]' in open(idx, encoding='utf-8').read()
             and '[[otro-estado]]' in open(idx, encoding='utf-8').read())
        lg = open(log_orq, encoding='utf-8').read()
        caso('log.md del orquestador: una entrada firmada por el script', lg.count('Validado por: bin/portafolio.py') == 1, lg)
        with open(fr, 'rb') as h:
            b1 = h.read()
        correr(orq, 'estado', '--alias', 'reproductor')
        with open(fr, 'rb') as h:
            caso('determinista: dos corridas dan la misma ficha', h.read() == b1)
        caso('sin cambios no se firma otra vez el log', open(log_orq, encoding='utf-8').read() == lg)
        caso('no se escribio nada en el proyecto seguido', foto(repro) == foto_repro)

        # --- Q2: --sin-fichas no escribe nada en el orquestador (hash de todo el arbol)
        antes_sf = foto(orq)
        correr(orq, 'estado', '--sin-fichas', '--json')
        caso('Q2: estado --sin-fichas no cambia ni un archivo del orquestador', foto(orq) == antes_sf)

        # --- umbral
        rc, out = correr(orq, 'estado', '--alias', 'reproductor', '--json', '--sin-fichas')
        hid = json.loads(out[out.index('['):])[0]['huella_id']
        rc, out = correr(orq, 'curado', '--alias', 'reproductor')
        caso('curado sin --huella FRENA', rc == 1, out)
        extra = os.path.join(repro, 'cerebro-digital', 'mod', 'funcional', 'tardia.md')
        escribir(extra, '# llego despues de mostrar\n')
        rc, out = correr(orq, 'curado', '--alias', 'reproductor', '--huella', hid)
        caso('curado con la huella mostrada pero el proyecto cambio: FRENA', rc == 1, out)
        caso('y no se escribio el archivo de huellas', not os.path.exists(os.path.join(orq, 'cerebro-digital', 'configuracion-ia', 'portafolio-huellas.json')))
        os.remove(extra)
        rc, out = correr(orq, 'curado', '--alias', 'reproductor', '--huella', hid)
        caso('curado con la huella aprobada y sin cambios actualiza', rc == 0, out)
        caso('las huellas van a portafolio-huellas.json, no al registro',
             os.path.isfile(os.path.join(orq, 'cerebro-digital', 'configuracion-ia', 'portafolio-huellas.json'))
             and 'huella' not in open(reg, encoding='utf-8').read())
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
        escribir(os.path.join(cd, 'arquitectura', 'decisiones.md'), '## DEC-001 — Primera\n## DEC-002 — Segunda\n## DEC-003 — x\n## DEC-004 — Cuarta\n')
        rc, out = correr(orq, 'estado', '--alias', 'reproductor', '--json')
        r = json.loads(out[out.index('['):])[0]
        caso('una decision nueva desde la curacion', [d[0] for d in r['decisiones_nuevas']] == ['DEC-004'], r['decisiones_nuevas'])

        # --- M-107 (1): los modulos fijados mandan; un modulo que no se registro no cuenta
        conmod = proyecto_falso(base, 'conmod', git=False, extra_modulo='extra')
        rc, out = correr(orq, 'agregar', '--alias', 'conmod', '--ruta', conmod, '--modulo-seguido', 'mod')
        caso('M-107: agregar con --modulo-seguido mod da 0', rc == 0, out)
        rc, out = correr(orq, 'estado', '--alias', 'conmod', '--json')
        e = json.loads(out[out.index('['):])[0]
        cm = e.get('conocimiento') or {}
        caso('M-107: con modulos fijados, el modulo extra (no registrado) no cuenta en la huella ni en las decisiones',
             e.get('modulos') == ['mod'] and e.get('modulos_fijados') is True and not any('extra' in x for x in cm.get('nuevas', []))
             and 'DEC-500' not in json.dumps(e.get('decisiones')), e)
        reg_c = json.load(open(reg, encoding='utf-8'))
        for x in reg_c['proyectos']:
            if x['alias'] == 'conmod':
                x['modulos'] = ['noexiste']
        escribir(reg, json.dumps(reg_c))
        rc, out = correr(orq, 'estado', '--alias', 'conmod')
        caso('M-107: un modulo fijado que ya no existe da SIN DATOS (2) y lo dice', rc == 2 and 'no existe' in out, out)
        correr(orq, 'quitar', '--alias', 'conmod')

        # --- M-107 (1): huella de M-106 («a recalcular»), sin romper
        vieja = proyecto_falso(base, 'vieja', git=False)
        rc, out = correr(orq, 'agregar', '--alias', 'vieja', '--ruta', vieja, '--umbral', '3')
        hs_path = os.path.join(orq, 'cerebro-digital', 'configuracion-ia', 'portafolio-huellas.json')
        hs = json.load(open(hs_path, encoding='utf-8'))
        hs['vieja'] = {'huella': {'cerebro-digital/log.md': 'a' * 64, 'cerebro-digital/mod/x.md': 'b' * 64},
                       'curado': '2026-12-01', 'decisiones_curadas': ['DEC-001']}
        escribir(hs_path, json.dumps(hs))
        rc, out = correr(orq, 'estado', '--alias', 'vieja', '--json')
        ev = json.loads(out[out.index('['):])[0]
        cv = ev.get('conocimiento') or {}
        caso('M-107: una huella de M-106 es «a recalcular»: no se compara ni cuenta como curada',
             rc == 0 and cv.get('a_recalcular') is True and cv.get('curado') is None and cv.get('curado_anterior') == '2026-12-01'
             and cv.get('pendientes') == 3 and len(ev.get('decisiones_nuevas') or []) == 3, out)
        caso('M-107: una huella a recalcular no es PARA CURAR (en el JSON)', ev.get('conocimiento', {}).get('para_curar') is False, ev.get('conocimiento'))
        rc, out = correr(orq, 'estado', '--alias', 'vieja')
        caso('M-107: la tabla dice A RECALCULAR y no PARA CURAR por error', 'A RECALCULAR' in out, out)
        rc, out = correr(orq, 'listar')
        caso('M-107: listar no muestra como curada una huella de M-106', rc == 0 and 'a recalcular' in out and '2026-12-01' not in out, out)
        fv = os.path.join(fdir, 'vieja-estado.md')
        tv = open(fv, encoding='utf-8').read() if os.path.isfile(fv) else ''
        caso('M-107: la ficha dice que la huella es a recalcular', 'Huella a recalcular' in tv, tv)
        caso('M-107: y la ficha no dice PARA CURAR por una huella a recalcular', 'A RECALCULAR' in tv and 'PARA CURAR' not in tv)
        rc, out = correr(orq, 'curado', '--alias', 'vieja', '--huella', ev['huella_id'])
        caso('M-107: se cura la huella nueva (version 2) con el id mostrado', rc == 0, out)
        hs = json.load(open(hs_path, encoding='utf-8'))
        caso('M-107: la huella nueva queda con version 2 y sus modulos', hs['vieja'].get('version') == 2 and hs['vieja'].get('modulos') == ['mod'], hs.get('vieja'))
        rc, out = correr(orq, 'estado', '--alias', 'vieja', '--json')
        cv = json.loads(out[out.index('['):])[0]['conocimiento']
        caso('M-107: despues de curar la version nueva, ya no es a recalcular y no hay pendientes',
             cv.get('a_recalcular') is False and cv.get('pendientes') == 0, cv)
        correr(orq, 'quitar', '--alias', 'vieja')

        rc, out = correr(orq, 'listar', '--umbral', 'abc')
        caso('M-107: un uso incorrecto sale con FRENA (1), no con SIN DATOS (2)', rc == 1 and 'uso incorrecto' in out, out)

        hs_bueno = open(hs_path, encoding='utf-8').read()
        escribir(hs_path, '{roto')
        rc, out = correr(orq, 'estado', '--alias', 'reproductor')
        caso('M-107: un archivo de huellas dañado: estado da SIN DATOS (2), no PARA CURAR', rc == 2 and 'SIN DATOS' in out and 'PARA CURAR' not in out, out)
        rc, out = correr(orq, 'curado', '--alias', 'reproductor', '--huella', 'x')
        caso('M-107: y curado no lo reescribe', rc == 2 and open(hs_path, encoding='utf-8').read() == '{roto', out)
        escribir(hs_path, hs_bueno)

        nombres = proyecto_falso(base, 'nombres', git=False)
        escribir(os.path.join(nombres, 'cerebro-digital', 'Mi Modulo', 'ficha.md'), '# Mi modulo\n')
        rc, out = correr(orq, 'agregar', '--alias', 'nombres', '--ruta', nombres, '--modulo-seguido', 'Mi Modulo')
        rc2, out2 = correr(orq, 'estado', '--alias', 'nombres', '--json')
        en = json.loads(out2[out2.index('['):])[0] if rc2 in (0, 2) else {}
        caso('M-107: un modulo con mayusculas y espacios se puede fijar y se cuenta', rc == 0 and en.get('modulos') == ['Mi Modulo'], out + out2)
        correr(orq, 'quitar', '--alias', 'nombres')

        # --- Q1: una juntura en configuracion-ia (directorio del camino del registro): FRENA, nada se escribe afuera
        if os.name == 'nt':
            orq4 = os.path.join(base, 'orq4')
            os.makedirs(os.path.join(orq4, 'cerebro-digital', 'sintel', 'arquitectura'))
            externo = os.path.join(base, 'externo-cfg')
            os.makedirs(externo)
            if juntura(os.path.join(orq4, 'cerebro-digital', 'configuracion-ia'), externo):
                antes_x = foto(externo)
                rc, out = correr(orq4, 'agregar', '--alias', 'reproductor', '--ruta', repro)
                caso('Q1: un registro cuyo camino pasa por una juntura FRENA y no se escribe afuera',
                     rc == 1 and 'juntura' in out and foto(externo) == antes_x and not os.path.exists(os.path.join(externo, 'portafolio.json')), out)
                os.rmdir(os.path.join(orq4, 'cerebro-digital', 'configuracion-ia'))
            else:
                no_corrido('Q1: juntura en configuracion-ia')

        # --- S3: listar con un proyecto roto: SIN DATOS y salida 2
        mv = proyecto_falso(base, 'mv', git=False)
        correr(orq, 'agregar', '--alias', 'mv', '--ruta', mv)
        rc, out = correr(orq, 'estado', '--alias', 'mv', '--json', '--sin-fichas')
        idm = json.loads(out[out.index('['):])[0]['huella_id']
        correr(orq, 'curado', '--alias', 'mv', '--huella', idm)
        shutil.rmtree(os.path.join(mv, 'cerebro-digital'))
        rc, out = correr(orq, 'listar')
        caso('M-107: listar da SIN DATOS (2) para un proyecto cuyo cerebro se perdio', rc == 2 and 'SIN DATOS' in out, out)
        correr(orq, 'quitar', '--alias', 'mv')

        # --- ruta rota
        shutil.rmtree(otro)
        rc, out = correr(orq, 'estado')
        caso('una ruta rota da SIN DATOS (2), sin traza', rc == 2 and 'Traceback' not in out and 'otro: SIN DATOS' in out, out)
        caso('el otro proyecto igual se informa', 'reproductor:' in out, out)
        fo = os.path.join(fdir, 'otro-estado.md')
        caso('la ficha del roto dice SIN DATOS', os.path.isfile(fo) and 'SIN DATOS' in open(fo, encoding='utf-8').read())
        rc, out = correr(orq, 'curado', '--alias', 'otro', '--huella', 'x')
        caso('curar un roto da SIN DATOS y no toca la huella', rc == 2, out)

        # --- quitar
        rc, out = correr(orq, 'quitar', '--alias', 'otro')
        caso('quitar da 0', rc == 0, out)
        rc, out = correr(orq, 'quitar', '--alias', 'otro')
        caso('quitar uno que no esta: SIN DATOS', rc == 2, out)
        rc, out = correr(orq, 'estado', '--alias', 'nadie')
        caso('estado de un alias que no esta: SIN DATOS', rc == 2, out)

        # --- asunto de commit sensible
        sens = proyecto_falso(base, 'sens', asunto='fix: clave de juan.perez@empresa.com.ar')
        correr(orq, 'agregar', '--alias', 'sens', '--ruta', sens)
        rc, out = correr(orq, 'estado', '--alias', 'sens', '--json')
        g = json.loads(out[out.index('['):])[0].get('git') or {}
        caso('asunto del commit con un email real: marcador', (g.get('commit') or {}).get('asunto') == '<dato-sensible>', g)
        correr(orq, 'quitar', '--alias', 'sens')

        # --- una subcarpeta que no se puede listar (error de os.walk): ilegible, no borrada
        real_walk = os.walk
        sub_mod = os.path.join(base, 'sub-error', 'cerebro-digital', 'mod')
        escribir(os.path.join(sub_mod, 'a.md'), '# a\n')
        def walk_con_error(top, topdown=True, onerror=None, followlinks=False):
            if os.path.normcase(os.path.abspath(top)) == os.path.normcase(os.path.abspath(sub_mod)):
                if onerror:
                    onerror(PermissionError(13, 'denegado', os.path.join(top, 'sub')))
                yield top, [], ['a.md']
            else:
                yield from real_walk(top, topdown=topdown, onerror=onerror, followlinks=followlinks)
        pfw = cargar_pf()
        with unittest.mock.patch('os.walk', walk_con_error):
            ilg = []
            hw = pfw.huella(os.path.join(base, 'sub-error'), ['mod'], ilg)
        caso('M-107: una subcarpeta que no se puede listar queda como ilegible (SIN DATOS)',
             any(x.startswith('cerebro-digital/mod/sub') for x in ilg), ilg)
        antes_w = {'cerebro-digital/mod/sub/d.md': 'x' * 64}
        nw, cw, bw = pfw.comparar(antes_w, hw or {}, ilg)
        caso('M-107: y lo que estaba dentro de esa subcarpeta no cuenta como borrado', bw == [], bw)

        # --- symlinks simulados (no piden permiso): log, tablero y escritura de fichas
        pl = proyecto_falso(base, 'lg-simulado', git=False)
        foto_pl_inicial = foto(pl)
        pfl = cargar_pf()
        with con_enlace_simulado(os.path.join(pl, 'cerebro-digital', 'log.md')):
            lg_s = pfl.leer_log(pl)
        caso('M-107: un log.md que es symlink (simulado) no se sigue: SIN DATOS del log', isinstance(lg_s, dict) and 'sin_datos' in lg_s, lg_s)
        with con_enlace_simulado(os.path.join(pl, 'cerebro-digital', 'mod', 'backlog', 'tablero.json')):
            tb_s = pfl.leer_tablero(pl, ['mod'], pfl._tablero_local())
        caso('M-107: un tablero.json que es symlink (simulado) da SIN DATOS del tablero', isinstance(tb_s, dict) and 'sin_datos' in tb_s, tb_s)
        fs = os.path.join(base, 'ficha-simulada.md')
        with con_enlace_simulado(fs):
            try:
                pfl.escribir(fs, '# x\n')
                escribio = True
            except OSError:
                escribio = False
        caso('M-107: una ficha no se escribe a traves de un symlink (simulado)', not escribio)

        # --- symlinks
        enlazado = proyecto_falso(base, 'enlazado', git=False)
        afuera = os.path.join(base, 'afuera.md')
        escribir(afuera, '## 2026-12-03 (Titulo de afuera)\n')
        lg_e = os.path.join(enlazado, 'cerebro-digital', 'log.md')
        os.remove(lg_e)
        try:
            os.symlink(afuera, lg_e)
            hay_symlink = True
        except (OSError, NotImplementedError):
            hay_symlink = False
        if hay_symlink:
            correr(orq, 'agregar', '--alias', 'enlazado', '--ruta', enlazado)
            rc, out = correr(orq, 'estado', '--alias', 'enlazado', '--json')
            e = json.loads(out[out.index('['):])[0]
            caso('un log.md que es symlink no se sigue', isinstance(e.get('log'), dict) and 'afuera' not in out, e.get('log'))
            correr(orq, 'quitar', '--alias', 'enlazado')
        else:   # no se pudo crear el symlink real: se cuenta como no corrido; el caso simulado cubre la misma logica
            NO_CORRIDOS.append('symlink real de log.md (sin permiso de symlink en este equipo)')
            print('  -- no corrido: symlink real de log.md (sin permiso de symlink); el caso simulado de arriba cubre la misma logica')

        # --- M-107 (2): deteccion de junturas, sin depender de os.path.isjunction (3.12+)
        pf = cargar_pf()
        raiz_repo = os.path.dirname(AQUI)
        # Esta guarda sólo aplica al template. PLANTILLA es la lista de SUS secciones; en un proyecto instanciado, sus
        # módulos de negocio (sintel, reproductor...) no lo son y la lista no tiene nada que decir de ellos. Se distingue
        # el template por «{{PROYECTO}}» en AGENTS.md: el proyecto lo reemplazó (o no tiene AGENTS.md). Sin esa marca, no corre.
        agents = os.path.join(raiz_repo, 'AGENTS.md')
        es_template = False
        if os.path.isfile(agents):
            with open(agents, encoding='utf-8') as fh:
                es_template = '{{PROYECTO}}' in fh.read()
        if es_template:
            secciones = sorted(x for x in os.listdir(os.path.join(raiz_repo, 'cerebro-digital'))
                               if os.path.isdir(os.path.join(raiz_repo, 'cerebro-digital', x)) and not x.startswith('.'))
            caso('M-107: toda seccion del template de este repo esta en PLANTILLA (una nueva se suma a la lista)',
                 all(x in pf.PLANTILLA for x in secciones), [x for x in secciones if x not in pf.PLANTILLA])
        else:
            NO_CORRIDOS.append('guarda de secciones de PLANTILLA (no es el template: sin «{{PROYECTO}}» en AGENTS.md)')
            print('  -- no corrido: guarda de secciones de PLANTILLA (el repo es un proyecto, no el template)')
        normal = os.path.join(base, 'carpeta-normal')
        os.makedirs(normal)
        archivo = os.path.join(normal, 'a.md')
        escribir(archivo, '# a\n')
        caso('M-107: una carpeta y un archivo normales no son enlaces', not pf.enlace(normal) and not pf.enlace(archivo))
        caso('M-107: la capacidad de detectar enlaces en este Python: sin motivo de FRENA', pf.capacidad_enlaces() is None, pf.capacidad_enlaces())
        if os.name == 'nt':
            jj = os.path.join(base, 'jj-real-juntura')
            real_j = os.path.join(base, 'destino-juntura')
            os.makedirs(real_j)
            if juntura(jj, real_j):
                caso('M-107: una juntura se detecta (ruta general de cada Python)', pf.enlace(jj))
                caso('M-107: una juntura se detecta SIN os.path.isjunction (ruta de Python 3.11)',
                     sin_isjunction(lambda: pf.enlace(jj)) is True)
                caso('M-107: sin isjunction, una carpeta normal sigue sin ser enlace', sin_isjunction(lambda: pf.enlace(normal)) is False)
                os.rmdir(jj)
            else:
                no_corrido('M-107: juntura detectada')
            with con_lstat(normal, 0x410, 0x9000001A):   # marcador de la nube (OneDrive): NO es enlace
                caso('M-107: un marcador de la nube (OneDrive) no es un enlace', pf.enlace(normal) is False)
            with con_lstat(normal, 0x410, 0xA0000003):   # juntura de montaje
                caso('M-107: un punto de reanalisis de juntura (etiqueta 0xA0000003) es enlace', pf.enlace(normal) is True)
            with con_lstat(normal, 0x410, 0x80000013):   # etiqueta desconocida: falla cerrado
                caso('M-107: una etiqueta de reanalisis desconocida cuenta como enlace (falla cerrado)', pf.enlace(normal) is True)
            with con_lstat(normal, 0x410, 0x9000101A):   # otra variante de la nube
                caso('M-107: otra variante de la etiqueta de la nube no es enlace', pf.enlace(normal) is False)
            with con_lstat(normal, 0x10, 0):             # sin punto de reanalisis
                caso('M-107: sin el bit de punto de reanalisis, no es enlace', pf.enlace(normal) is False)
            falso_sin_etiqueta = types.SimpleNamespace(st_mode=modo_stat.S_IFDIR | 0o755, st_file_attributes=0x10)
            with unittest.mock.patch.object(os, 'lstat', lambda p, *a, **k: falso_sin_etiqueta):
                caso('M-107: un Python que no informa el punto de reanalisis FRENA (capacidad)',
                     isinstance(pf.capacidad_enlaces(), str) and 'reanalisis' in pf.capacidad_enlaces())
        else:
            print('  -- deteccion de junturas por etiqueta de Windows: no aplica fuera de Windows')

        # --- juntura dentro de un modulo (C: columnas y archivos sensibles)
        cc = proyecto_falso(base, 'columnas', git=False)
        b = os.path.join(cc, 'cerebro-digital', 'mod', 'backlog')
        cfg = json.load(open(os.path.join(b, 'tablero.json'), encoding='utf-8'))
        cfg['columnas'].insert(2, {'nombre': 'Espera 30123456', 'grupo': 'en_curso'})
        escribir(os.path.join(b, 'tablero.json'), json.dumps(cfg))
        tarjeta(b, 7, 'Espera 30123456')
        escribir(os.path.join(cc, 'cerebro-digital', 'mod', 'funcional', 'juan.perez@empresa.com.ar.md'), '# x\n')
        escribir(os.path.join(cc, 'cerebro-digital', 'mod', 'arquitectura', 'infraestructura.md'),
                 '---\nestado: token=abcdef123456\nlast_updated: 2026-12-01\n---\n')
        correr(orq, 'agregar', '--alias', 'columnas', '--ruta', cc)
        correr(orq, 'estado', '--alias', 'columnas')
        fc = open(os.path.join(fdir, 'columnas-estado.md'), encoding='utf-8').read()
        caso('C: columna, nombre de archivo y estado de infraestructura sensibles: marcador',
             '30123456' not in fc and 'juan.perez' not in fc and 'abcdef123456' not in fc and '<dato-sensible>' in fc, fc)

        # --- D: decisiones.md de mas de 2 MB: SIN DATOS explicito
        escribir(os.path.join(cc, 'cerebro-digital', 'mod', 'arquitectura', 'decisiones.md'), '## DEC-001 — x\n' + 'a' * (2 * 1024 * 1024 + 10))
        rc, out = correr(orq, 'estado', '--alias', 'columnas', '--json')
        e = json.loads(out[out.index('['):])[0]
        fc = open(os.path.join(fdir, 'columnas-estado.md'), encoding='utf-8').read()
        caso('D: decisiones.md de mas de 2 MB: SIN DATOS explicito en el JSON y en la ficha',
             e.get('decisiones_ilegibles') and 'SIN DATOS: no se pudieron leer' in fc, e.get('decisiones_ilegibles'))
        rc, out = correr(orq, 'curado', '--alias', 'columnas', '--huella', e['huella_id'])
        caso('D: curado con decisiones ilegibles: SIN DATOS, no avanza', rc == 2, out)

        # --- E: estado --alias con OTRO proyecto roto: la salida es 2
        roto = proyecto_falso(base, 'roto-luego', git=False)
        correr(orq, 'agregar', '--alias', 'rotoluego', '--ruta', roto)
        shutil.rmtree(roto)
        rc, out = correr(orq, 'estado', '--alias', 'reproductor')
        caso('E: estado --alias x con otro proyecto en SIN DATOS: salida 2 y lo nombra', rc == 2 and 'rotoluego' in out, out)
        rc, out = correr(orq, 'estado', '--alias', 'reproductor', '--sin-fichas')
        caso('E: y con --sin-fichas tambien: salida 2', rc == 2 and 'rotoluego' in out, out)
        correr(orq, 'quitar', '--alias', 'rotoluego')
        correr(orq, 'quitar', '--alias', 'columnas')

        # --- A: cerebro-digital/ o un backlog enlazados (juntura)
        def montar(destino, origen):
            return juntura(destino, origen)
        real = proyecto_falso(base, 'cerebro-real', git=False)
        envuelto = os.path.join(base, 'envuelto')
        os.makedirs(envuelto)
        if montar(os.path.join(envuelto, 'cerebro-digital'), os.path.join(real, 'cerebro-digital')):
            rc_a, out_a = correr(orq, 'agregar', '--alias', 'envuelto', '--ruta', envuelto)
            caso('A: el alta de un proyecto cuyo cerebro-digital/ es juntura FRENA (1), no dice OK', rc_a == 1 and 'juntura' in out_a, out_a)
            caso('A: y no entra al registro', 'envuelto' not in open(reg, encoding='utf-8').read())
            os.rmdir(os.path.join(envuelto, 'cerebro-digital'))
        else:
            no_corrido('A: cerebro-digital/ juntura')
        if os.name == 'nt':
            jl = proyecto_falso(base, 'jl', git=False)
            correr(orq, 'agregar', '--alias', 'jl', '--ruta', jl)
            shutil.rmtree(os.path.join(jl, 'cerebro-digital'))
            if juntura(os.path.join(jl, 'cerebro-digital'), os.path.join(real, 'cerebro-digital')):
                rc, out = correr(orq, 'listar')
                caso('A6: listar de un proyecto cuyo cerebro-digital/ es juntura da SIN DATOS (2), no «nunca»',
                     rc == 2 and 'SIN DATOS' in out and 'nunca' not in out, out)
                os.rmdir(os.path.join(jl, 'cerebro-digital'))
            else:
                no_corrido('A6: listar con cerebro-digital/ juntura')
            correr(orq, 'quitar', '--alias', 'jl')
            jr = os.path.join(base, 'jr-proyecto')
            if juntura(jr, real):
                rc, out = correr(orq, 'agregar', '--alias', 'jr', '--ruta', jr)
                caso('B: el alta con la carpeta del proyecto como juntura FRENA (1)', rc == 1 and 'juntura' in out, out)
                os.rmdir(jr)
            else:
                no_corrido('B: carpeta del proyecto como juntura')
        conbl = proyecto_falso(base, 'con-backlog-enlazado', git=False)
        fuera_bl = os.path.join(real, 'cerebro-digital', 'mod', 'backlog')
        dest_bl = os.path.join(conbl, 'cerebro-digital', 'otro', 'backlog')
        os.makedirs(os.path.dirname(dest_bl), exist_ok=True)
        if montar(dest_bl, fuera_bl):
            correr(orq, 'agregar', '--alias', 'conbl', '--ruta', conbl)
            rc, out = correr(orq, 'estado', '--alias', 'conbl', '--json')
            e = json.loads(out[out.index('['):])[0]
            caso('A: un backlog que es juntura: el tablero da SIN DATOS, no se cuenta', 'sin_datos' in (e.get('tablero') or {}), e.get('tablero'))
            correr(orq, 'quitar', '--alias', 'conbl')
            os.rmdir(dest_bl)
        else:
            no_corrido('A: backlog juntura')

        # --- juntura hacia afuera dentro de un modulo: no se sigue (decisiones, infraestructura ni huella)
        jun = proyecto_falso(base, 'juntura', git=False)
        fuera = os.path.join(base, 'fuera-arq')
        escribir(os.path.join(fuera, 'decisiones.md'), '## DEC-099 — De afuera\n')
        escribir(os.path.join(fuera, 'infraestructura.md'), '---\nestado: AFUERA\n---\n')
        destino = os.path.join(jun, 'cerebro-digital', 'mod2', 'arquitectura')
        os.makedirs(os.path.dirname(destino))
        if montar(destino, fuera):
            correr(orq, 'agregar', '--alias', 'juntura', '--ruta', jun)
            rc, out = correr(orq, 'estado', '--alias', 'juntura', '--json')
            caso('una juntura hacia afuera no se sigue (decisiones, infraestructura ni huella)',
                 'DEC-099' not in out and 'AFUERA' not in out and 'fuera-arq' not in out, out)
            correr(orq, 'quitar', '--alias', 'juntura')
            os.rmdir(destino)
        else:
            no_corrido('juntura hacia afuera')

        # --- juntura DENTRO de un modulo (M-107, auditoria): visible como ilegible; no se lee; no se cura
        if os.name == 'nt':
            ext = proyecto_falso(base, 'ext', git=False)
            fuera_ext = os.path.join(base, 'fuera-ext')
            escribir(os.path.join(fuera_ext, 'x.md'), '# fuera\n')
            os.makedirs(os.path.join(ext, 'cerebro-digital', 'extra'))
            if juntura(os.path.join(ext, 'cerebro-digital', 'extra', 'juntura'), fuera_ext):
                correr(orq, 'agregar', '--alias', 'ext', '--ruta', ext)
                rc, out = correr(orq, 'estado', '--alias', 'ext', '--json')
                e = json.loads(out[out.index('['):])[0]
                cx = e.get('conocimiento') or {}
                caso('M-107: una juntura dentro de un modulo queda como ilegible (SIN DATOS visible)',
                     any('extra/juntura/' in x for x in cx.get('ilegibles', [])), cx.get('ilegibles'))
                caso('M-107: y no se leen ni se cuentan los archivos de afuera',
                     not any(k.startswith('cerebro-digital/extra/juntura') for k in cx.get('nuevas', []) + cx.get('cambiadas', [])), cx)
                rc, out = correr(orq, 'curado', '--alias', 'ext', '--huella', e['huella_id'])
                caso('M-107: con una juntura dentro de un modulo, curado da SIN DATOS (2) y no avanza', rc == 2, out)
                correr(orq, 'quitar', '--alias', 'ext')
                os.rmdir(os.path.join(ext, 'cerebro-digital', 'extra', 'juntura'))
            else:
                no_corrido('M-107: juntura dentro de un modulo')

        # --- Q3: si este Python no puede detectar enlaces, main() FRENA antes de leer (de punta a punta, en proceso)
        import contextlib
        pfm = cargar_pf()
        salida = io.StringIO()
        with unittest.mock.patch.object(pfm, 'capacidad_enlaces', lambda: 'motivo de prueba'), \
                unittest.mock.patch.object(sys, 'argv', ['portafolio.py', 'estado', '--raiz', orq]), \
                contextlib.redirect_stdout(salida):
            rc_m = pfm.main()
        caso('Q3: sin capacidad de detectar enlaces, main() FRENA (1) antes de leer proyectos',
             rc_m == 1 and 'no se pueden detectar' in salida.getvalue(), salida.getvalue())

        # --- B: anidados y realpath al leer el registro
        p1 = proyecto_falso(base, 'p1', git=False)
        os.makedirs(os.path.join(p1, 'sub', 'cerebro-digital'))
        bueno_b = open(reg, encoding='utf-8').read()
        escribir(reg, json.dumps({'umbral_por_defecto': 10, 'proyectos': [{'alias': 'a', 'ruta': p1}, {'alias': 'b', 'ruta': os.path.join(p1, 'sub')}]}))
        rc, out = correr(orq, 'estado')
        caso('B: registro a mano con a=p1 y b=p1/sub FRENA al leer', rc == 1 and 'anidados' in out, out)
        alias_p1 = os.path.join(base, 'alias-p1')
        if montar(alias_p1, p1):
            escribir(reg, json.dumps({'umbral_por_defecto': 10, 'proyectos': [{'alias': 'a', 'ruta': alias_p1}]}))
            rc, out = correr(orq, 'listar')
            caso('B: una ruta del registro que pasa por una juntura FRENA al leer', rc == 1, out)
            escribir(reg, json.dumps({'umbral_por_defecto': 10, 'proyectos': [{'alias': 'a', 'ruta': p1}, {'alias': 'b', 'ruta': alias_p1}]}))
            rc, out = correr(orq, 'listar')
            caso('B: el mismo proyecto por la ruta real y por una juntura FRENA', rc == 1, out)
            os.rmdir(alias_p1)
        else:
            no_corrido('B: juntura en la ruta del registro')
        escribir(reg, bueno_b)

        # --- auditoria final: un caso por hallazgo
        if os.name == 'nt':
            fin = proyecto_falso(base, 'final', git=False)
            arq = os.path.join(fin, 'cerebro-digital', 'mod', 'arquitectura')
            otra = os.path.join(base, 'arq-ajena')
            escribir(os.path.join(otra, 'decisiones.md'), '## DEC-077 — Ajena\n')
            escribir(os.path.join(otra, 'infraestructura.md'), '---\nestado: AJENA\n---\n')
            shutil.rmtree(arq)
            ok_j = montar(arq, otra)
            fuera_t = os.path.join(base, 'tarjeta-ajena')
            escribir(os.path.join(fuera_t, '50-x.md'), '---\nid: 50\ntipo: Historia\nestado: Active\ntitulo: "ajena"\n---\n')
            ok_t = montar(os.path.join(fin, 'cerebro-digital', 'mod', 'backlog', '50-x.md'), fuera_t)
            if ok_j:
                correr(orq, 'agregar', '--alias', 'final', '--ruta', fin)
                rc, out = correr(orq, 'estado', '--alias', 'final', '--json')
                e = json.loads(out[out.index('['):])[0]
                ff = open(os.path.join(fdir, 'final-estado.md'), encoding='utf-8').read()
                caso('final 1: decisiones.md bajo una carpeta juntura va a ilegibles (SIN DATOS), no «Sin ...»',
                     e.get('decisiones_ilegibles') and 'DEC-077' not in out and 'SIN DATOS: no se pudieron leer' in ff, e.get('decisiones_ilegibles'))
                caso('final 1: infraestructura.md bajo una juntura: SIN DATOS en la ficha',
                     any('sin_datos' in x for x in e.get('infraestructura') or []) and 'AJENA' not in out, e.get('infraestructura'))
                if ok_t:
                    caso('final 4: una tarjeta enlazada no se lee y cuenta como SIN DATOS del tablero',
                         (e.get('tablero') or {}).get('enlazadas_sin_datos') == 1 and (e.get('tablero') or {}).get('total') == 4, e.get('tablero'))
                else:
                    no_corrido('final 4: tarjeta enlazada')
                correr(orq, 'quitar', '--alias', 'final')
                os.rmdir(arq)
            else:
                no_corrido('final 1: decisiones bajo juntura')
            # 3: infraestructura ilegible (> 2 MB)
            ileg = proyecto_falso(base, 'infra-grande', git=False)
            escribir(os.path.join(ileg, 'cerebro-digital', 'mod', 'arquitectura', 'infraestructura.md'), 'x' * (2 * 1024 * 1024 + 10))
            correr(orq, 'agregar', '--alias', 'infragrande', '--ruta', ileg)
            rc, out = correr(orq, 'estado', '--alias', 'infragrande', '--json')
            e = json.loads(out[out.index('['):])[0]
            caso('final 3: infraestructura.md ilegible: SIN DATOS explicito, no «?»',
                 any('sin_datos' in x for x in e.get('infraestructura') or []), e.get('infraestructura'))
            correr(orq, 'quitar', '--alias', 'infragrande')
            # 5: la carpeta de fichas del orquestador es juntura (M-107: con --modulo explicito)
            orq2 = os.path.join(base, 'orq2')
            os.makedirs(os.path.join(orq2, 'cerebro-digital', 'm', 'arquitectura'))
            ajena = os.path.join(base, 'fichas-ajenas')
            os.makedirs(ajena)
            if montar(os.path.join(orq2, 'cerebro-digital', 'm', 'proyectos'), ajena):
                correr(orq2, 'agregar', '--alias', 'reproductor', '--ruta', repro)
                rc, out = correr(orq2, 'estado', '--modulo', 'm')
                caso('final 5: proyectos/ del orquestador es juntura: FRENA sin escribir', rc == 1 and not os.listdir(ajena), out)
                os.rmdir(os.path.join(orq2, 'cerebro-digital', 'm', 'proyectos'))
            else:
                no_corrido('final 5: carpeta de fichas juntura')
        # 2: ruta relativa escrita a mano
        bueno_f = open(reg, encoding='utf-8').read()
        escribir(reg, json.dumps({'umbral_por_defecto': 10, 'proyectos': [{'alias': 'rel', 'ruta': 'algo/relativo'}]}))
        rc, out = correr(orq, 'listar')
        caso('final 2: ruta relativa en el registro FRENA al leer', rc == 1 and 'absoluta' in out, out)
        escribir(reg, bueno_f)

        # --- registro editado a mano: se revalida al leer
        bueno = open(reg, encoding='utf-8').read()
        for nombre, mal in (('alias invalido', {'alias': 'Mal Alias', 'ruta': repro}),
                            ('ruta dentro del orquestador', {'alias': 'adentro', 'ruta': os.path.join(orq, 'x')}),
                            ('ruta de red', {'alias': 'red', 'ruta': r'\\srv\x'}),
                            ('umbral 0', {'alias': 'u0', 'ruta': repro, 'umbral': 0}),
                            ('umbral no entero', {'alias': 'u1', 'ruta': repro, 'umbral': '10'}),
                            ('M-107: modulos repetidos', {'alias': 'm1', 'ruta': repro, 'modulos': ['mod', 'mod']}),
                            ('M-107: un modulo de la plantilla', {'alias': 'm2', 'ruta': repro, 'modulos': ['modulo-ejemplo']})):
            escribir(reg, json.dumps({'umbral_por_defecto': 10, 'proyectos': [mal]}))
            rc, out = correr(orq, 'estado')
            caso('registro con %s FRENA al leer' % nombre, rc == 1 and 'Traceback' not in out, out)
        escribir(reg, json.dumps({'umbral_por_defecto': -1, 'proyectos': []}))
        rc, out = correr(orq, 'listar')
        caso('umbral por defecto <= 0 FRENA al leer', rc == 1, out)
        escribir(reg, json.dumps({'umbral_por_defecto': 10, 'modulo_orquestador': 'modulo-ejemplo', 'proyectos': []}))
        rc, out = correr(orq, 'listar')
        caso('M-107: un modulo_orquestador de la plantilla en el registro FRENA al leer', rc == 1 and 'modulo_orquestador' in out, out)
        escribir(reg, bueno)

        # --- registro roto
        escribir(reg, '{roto')
        rc, out = correr(orq, 'listar')
        caso('registro roto FRENA sin traza', rc == 1 and 'Traceback' not in out, out)
        escribir(reg, bueno)

        # --- M-107 (3): sin modulo guardado, estado no escribe nada (orquestador limpio)
        sin_mod = os.path.join(base, 'orq-sin-modulo')
        os.makedirs(os.path.join(sin_mod, 'cerebro-digital', 'sintel', 'arquitectura'))
        os.makedirs(os.path.join(sin_mod, 'cerebro-digital', 'modulo-ejemplo', 'arquitectura'))
        correr(sin_mod, 'agregar', '--alias', 'reproductor', '--ruta', repro)
        rc, out = correr(sin_mod, 'estado')
        caso('M-107: orquestador sin modulo guardado: estado FRENA y no crea proyectos/ en ningun modulo',
             rc == 1 and not os.path.exists(os.path.join(sin_mod, 'cerebro-digital', 'sintel', 'proyectos'))
             and not os.path.exists(os.path.join(sin_mod, 'cerebro-digital', 'modulo-ejemplo', 'proyectos')), out)
        rc, out = correr(sin_mod, 'estado', '--modulo', 'sintel')
        caso('M-107: con --modulo sintel una vez, las fichas van a sintel', rc == 0 and os.path.isfile(
            os.path.join(sin_mod, 'cerebro-digital', 'sintel', 'proyectos', 'reproductor-estado.md')), out)
        rc, out = correr(sin_mod, 'estado')
        caso('M-107: y la siguiente corrida, sin --modulo, usa el guardado', rc == 0, out)

        lt = proyecto_falso(base, 'logt', git=False)
        correr(orq, 'agregar', '--alias', 'logt', '--ruta', lt)
        escribir(log_orq, open(log_orq, encoding='utf-8').read() + '\n## 2026-12-02 (Segunda)\n- copia del template\n')
        rc, out = correr(orq, 'estado', '--alias', 'logt', '--json')
        el = json.loads(out[out.index('['):])[0]
        caso('M-107: una entrada del log idéntica a una del orquestador (plantilla) no cuenta como del proyecto',
             '2026-12-02 (Segunda)' not in (el.get('log') or []) and '2026-12-01 (Arranque)' in (el.get('log') or []), el.get('log'))
        correr(orq, 'quitar', '--alias', 'logt')

        # --- Q5: el proyecto lg-simulado no se toco (hash de todo su arbol)
        caso('Q5: el proyecto lg-simulado no cambio (hash de todo el arbol)', foto(pl) == foto_pl_inicial)

        # --- S5: el --json no muestra un token que venga en el estado de la infraestructura
        inf = proyecto_falso(base, 'inf', git=False)
        escribir(os.path.join(inf, 'cerebro-digital', 'mod', 'arquitectura', 'infraestructura.md'),
                 '---\nestado: ghp_abcdefghijklmnopqrstuvwxyz0123456789ABCD\nlast_updated: 2026-12-01\n---\n')
        correr(orq, 'agregar', '--alias', 'inf', '--ruta', inf)
        rc, out = correr(orq, 'estado', '--alias', 'inf', '--json', '--sin-fichas')
        caso('M-107: el --json no muestra un token de la infraestructura (ni un trozo)', 'ghp_abcdef' not in out and 'ABCD' not in out, out)
        correr(orq, 'quitar', '--alias', 'inf')

        sens2 = proyecto_falso(base, 'sens2', git=False)
        escribir(os.path.join(sens2, 'cerebro-digital', 'mod', 'funcional', 'juan.perez@empresa.com.ar.md'), '# x\n')
        escribir(os.path.join(sens2, 'cerebro-digital', 'mod', 'juan.perez@empresa.com.ar', 'x.md'), '# y\n')
        escribir(os.path.join(sens2, 'cerebro-digital', 'mod', 'AccountKey=ABCDEFGHIJKLMNOPQRSTUV', 'abcdefghijklmnopqrstuv.md'), '# z')
        escribir(os.path.join(sens2, 'cerebro-digital', 'mod', 'ABCDEFGHIJKLMNOPQRS7UV', 'abcdefghijklmnopqrs9uv.md'), '# w')
        escribir(os.path.join(sens2, 'cerebro-digital', 'mod', 'ProcesoDeFacturacionElectronicaParaClientesCorporativos', 'paso-uno.md'), '# v')
        correr(orq, 'agregar', '--alias', 'sens2', '--ruta', sens2)
        rc, out = correr(orq, 'estado', '--alias', 'sens2', '--json', '--sin-fichas')
        caso('M-107: el --json no muestra un nombre de archivo con un email real', 'juan.perez' not in out and '<dato-sensible>' in out, out)
        caso('M-107: una clave partida entre carpetas (con barra) no deja ver ningun trozo', 'ABCDEFGHIJ' not in out and 'abcdefghijklmnopqrs' not in out, out)
        caso('M-107: un nombre de carpeta largo y sin digitos (CamelCase) sigue visible (no es clave)', 'ProcesoDeFacturacionElectronicaParaClientesCorporativos' in out, out)
        correr(orq, 'quitar', '--alias', 'sens2')

        # --- portafolio vacio
        vacio = os.path.join(base, 'vacio')
        os.makedirs(os.path.join(vacio, 'cerebro-digital', 'm', 'arquitectura'))
        rc, out = correr(vacio, 'estado', '--modulo', 'm')
        caso('portafolio vacio: SIN DATOS', rc == 2, out)

        # el proyecto seguido sigue sin nada escrito por el script (solo lo que la prueba cambio a mano)
        ajenos = [k for k in foto(repro) if 'portafolio' in k or k.endswith('-estado.md')]
        caso('nada del portafolio aparece en el proyecto seguido', not ajenos, ajenos)
    finally:
        shutil.rmtree(base, ignore_errors=True)

    fallas = [n for n, ok, _ in ESPERADOS if not ok]
    print('\n%d casos, %d fallas; no corrieron (ver arriba): %d' % (len(ESPERADOS), len(fallas), len(NO_CORRIDOS)))
    print('FALLA' if fallas else 'OK')
    return 1 if fallas else 0


if __name__ == '__main__':
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.exit(main())
