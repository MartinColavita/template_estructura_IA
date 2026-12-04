#!/usr/bin/env python3
"""Portafolio (M-106): un proyecto ORQUESTADOR sigue a otros proyectos independientes LEYENDOLOS, nunca escribiendo en ellos.

    python -I bin/portafolio.py agregar --alias reproductor --ruta <carpeta del proyecto> [--umbral 10]
    python -I bin/portafolio.py quitar --alias reproductor
    python -I bin/portafolio.py listar [--json]
    python -I bin/portafolio.py estado [--alias reproductor] [--json] [--sin-fichas]
    python -I bin/portafolio.py curado --alias reproductor --huella <huella_id que dio estado --json>
    Opciones comunes: [--raiz <orquestador>] (por defecto, este repositorio) [--modulo <modulo del orquestador>]

Tres estados, nunca dos:  0 = OK   1 = FRENA (una barrera; se dice cual)   2 = SIN DATOS (un proyecto no se pudo leer)
`estado --alias x` relee todos para armar el indice: si OTRO proyecto da SIN DATOS, la salida tambien es 2 (se dice cual).
Un log.md o un decisiones.md ilegible, de mas de 2 MB o enlazado es SIN DATOS explicito en la ficha, nunca "no tiene".
cerebro-digital/ o un backlog que es symlink o juntura: SIN DATOS (del proyecto o de su tablero), no se sigue.

POR QUE EXISTE. Un proyecto que coordina a otros (un orquestador) necesita saber como esta cada uno -tablero, ultimos
cambios del Cerebro, decisiones, infraestructura, rama- sin abrirlos uno por uno y SIN tocarlos: los proyectos seguidos
no saben que existen. Esto lo hace un script, determinista y sin modelo, siempre igual.

QUE HACE
- agregar / quitar / listar: el registro VERSIONADO en cerebro-digital/configuracion-ia/portafolio.json del orquestador
  (alias, ruta real y umbral). La ruta tiene que existir, tener cerebro-digital/, no ser de red, no ser el orquestador
  ni estar adentro de el o contenerlo, ni estar anidada con otro proyecto del portafolio. Al leer el registro se
  revalidan alias, ruta y umbral: uno que no vale FRENA. Las huellas (estado local, con hashes) van aparte, en
  portafolio-huellas.json, que no se versiona (.gitignore).
- estado: lee cada proyecto (SOLO LECTURA): su tablero local (cerebro-digital/*/backlog/, conteo por estado con las
  columnas de su tablero.json y las bloqueadas -columna con pide_motivo-), las ultimas entradas de su log.md (solo los
  titulos), sus decisiones (solo "DEC-nnn - titulo"; nuevas = las que no estaban en la ultima curacion), la ficha de
  infraestructura (solo si existe, su estado y fecha; nunca el contenido) y la rama y el ultimo commit (git local, sin
  red). Escribe en el ORQUESTADOR una ficha generada por proyecto, cerebro-digital/<modulo>/proyectos/<alias>-estado.md,
  y el indice proyectos/portafolio-proyectos.md, con frontmatter, wikilinks y la marca "generada, no editar"; si alguna
  cambio, agrega una linea firmada por el script en cerebro-digital/log.md del orquestador. Es la EXCEPCION acotada de
  AGENTS.md: fichas de estado generadas, sin conocimiento de negocio; el conocimiento pasa por cerebro-curator.
- UMBRAL DE CONOCIMIENTO: la huella (sha256 por archivo .md del cerebro-digital/ del proyecto, sin backlog/) se guarda
  en el registro con `curado`. `estado` cuenta las fichas nuevas, cambiadas y borradas desde entonces y, si llegan al
  umbral (10 por defecto, --umbral al agregar), marca el proyecto "para curar". `estado --json` da un huella_id (la
  huella y las decisiones vistas); `curado --huella <id>` guarda la huella solo si el proyecto sigue igual que cuando
  se mostro (si cambio, FRENA: se volveria curado algo que nadie vio). Lo corre la skill portafolio despues de que la
  persona aprueba y el curador resume. Un archivo que no se puede leer es SIN DATOS de ese archivo, nunca "borrado".

QUE NO HACE. Nunca escribe fuera del orquestador (ni un archivo en el proyecto seguido: git se corre con
GIT_OPTIONAL_LOCKS=0 y sin red; no sigue symlinks). No copia el cuerpo de ninguna ficha ni titulos de tarjetas: solo
conteos, nombres de archivo, fechas, y los titulos del log, de las decisiones, la rama y el asunto del ultimo commit,
que pasan por los detectores de bin/auditoria (secretos.py y phi.py): lo que da positivo se reemplaza por
<dato-sensible>. Esos detectores son heuristicos (no ven un nombre propio ni una direccion): lo que el proyecto
escriba en esos titulos se revisa como cualquier texto versionado. Una ruta que no existe o no se puede leer es SIN DATOS de ese proyecto, nunca un error fatal. No cura nada:
curar es de cerebro-curator, con el "si" de la persona. Solo biblioteca estandar.
"""

import argparse
import datetime
import glob
import hashlib
import importlib.util
import json
import os
import re
import subprocess
import sys

OK, FRENA, SIN_DATOS = 0, 1, 2
AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
sys.path.insert(0, AQUI)
try:
    from auditoria import phi, secretos  # noqa: E402  los mismos detectores que auditar-tarea y auditar-diff
except Exception:   # sin detectores, falla cerrado: todo titulo se reemplaza por el marcador
    phi = secretos = None
REGISTRO = os.path.join('cerebro-digital', 'configuracion-ia', 'portafolio.json')
HUELLAS = os.path.join('cerebro-digital', 'configuracion-ia', 'portafolio-huellas.json')   # no se versiona
SENSIBLE = '<dato-sensible>'
ALIAS = re.compile(r'^[a-z0-9][a-z0-9_-]{0,39}$')
UMBRAL = 10
ULTIMAS_LOG = 5
TOPE_ARCHIVOS = 5000
TOPE_BYTES = 2 * 1024 * 1024        # por archivo que se hashea o se lee
MARCA = 'Ficha GENERADA por bin/portafolio.py: no editar a mano (se pisa). Fuente: el proyecto seguido, sólo leído.'


def _tablero_local():
    """El modulo bin/tablero-local.py, para leer tarjetas y columnas con las mismas reglas (None si no carga)."""
    try:
        spec = importlib.util.spec_from_file_location('tablero_local', os.path.join(AQUI, 'tablero-local.py'))
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        return m
    except Exception:
        return None


def hoy():
    return datetime.date.today().isoformat()


def es_red(ruta):
    r = ruta.replace('/', '\\')
    return r.startswith('\\\\')


def leer(p):
    with open(p, 'rb') as h:
        b = h.read(TOPE_BYTES + 1)
    if len(b) > TOPE_BYTES:
        raise OSError('pasa de %d bytes' % TOPE_BYTES)
    return b.decode('utf-8-sig', errors='replace')


def una_linea(s, tope=140):
    s = re.sub(r'[\r\n\t|`<>\[\]]+', ' ', str(s)).strip()
    return s if len(s) <= tope else s[:tope - 1] + '…'


def sensible(s):
    """True si el texto trae algo que los detectores de bin/auditoria reconocen como secreto o dato de persona."""
    if phi is None or secretos is None:
        return True
    s = str(s)
    if secretos.formatos(s) or secretos.tapar(s) != s:
        return True
    if any(real for _, real in phi.emails(s)) or phi.cuits(s) or phi.ambiguos(s):
        return True
    return bool(re.search(r'(?i)\b(password|passwd|pwd|secret|token|apikey|api_key|clave)\s*[:=]', s))


def titulo_seguro(s, tope=140):
    """Un titulo del proyecto seguido, en una linea, o el marcador si los detectores dan positivo."""
    s = una_linea(s, 10 ** 6)
    sin_ext = re.sub(r'\.[A-Za-z0-9]{1,5}$', '', s)   # un nombre de archivo: el email no termina en ".md"
    return SENSIBLE if sensible(s) or sensible(sin_ext) or sensible(re.split(r'[\/]', sin_ext)[-1]) else una_linea(s, tope)


def id_huella(h, decisiones):
    """Un hash de la huella y de las decisiones vistas: lo que la persona aprueba es exactamente esto."""
    return hashlib.sha256(json.dumps([sorted(h.items()), sorted(decisiones)]).encode()).hexdigest()[:16]


# ------------------------------------------------------------------------------------------------ registro
def ruta_registro(raiz):
    return os.path.join(raiz, REGISTRO)


def umbral_valido(u):
    return isinstance(u, int) and not isinstance(u, bool) and u >= 1


def cargar_registro(raiz):
    """El registro, revalidado entero (alias, ruta y umbral). ValueError con el motivo si algo no vale."""
    p = ruta_registro(raiz)
    if not os.path.isfile(p):
        return {'umbral_por_defecto': UMBRAL, 'proyectos': []}
    with open(p, encoding='utf-8-sig') as h:
        r = json.load(h)
    if not isinstance(r, dict) or not isinstance(r.get('proyectos'), list):
        raise ValueError('portafolio.json sin la lista "proyectos"')
    r.setdefault('umbral_por_defecto', UMBRAL)
    if not umbral_valido(r['umbral_por_defecto']):
        raise ValueError('umbral_por_defecto tiene que ser un entero de 1 o mas (es %r)' % (r['umbral_por_defecto'],))
    vistos = set()
    for x in r['proyectos']:
        if not isinstance(x, dict) or not isinstance(x.get('alias'), str) or not ALIAS.match(x['alias']):
            raise ValueError('un proyecto con alias invalido (%r)' % (x.get('alias') if isinstance(x, dict) else x,))
        if x['alias'] in vistos:
            raise ValueError('el alias %s esta repetido' % x['alias'])
        vistos.add(x['alias'])
        ruta = x.get('ruta')
        if not isinstance(ruta, str) or not ruta or es_red(ruta):
            raise ValueError('%s: la ruta falta o es de red' % x['alias'])
        if not os.path.isabs(ruta):
            raise ValueError('%s: la ruta tiene que ser absoluta (es %r)' % (x['alias'], ruta))
        if dentro(ruta, raiz) or dentro(raiz, ruta):
            raise ValueError('%s: la ruta es el orquestador, esta adentro o lo contiene' % x['alias'])
        if 'umbral' in x and not umbral_valido(x['umbral']):
            raise ValueError('%s: el umbral tiene que ser un entero de 1 o mas (es %r)' % (x['alias'], x['umbral']))
        if os.path.exists(ruta) and os.path.normcase(os.path.realpath(ruta)) != os.path.normcase(os.path.abspath(ruta)):
            raise ValueError('%s: la ruta pasa por un symlink o una juntura (se guarda la ruta real)' % x['alias'])
    ps = r['proyectos']
    for i in range(len(ps)):
        for j in range(i + 1, len(ps)):
            if dentro(ps[i]['ruta'], ps[j]['ruta']) or dentro(ps[j]['ruta'], ps[i]['ruta']):
                raise ValueError('%s y %s estan anidados (uno adentro del otro)' % (ps[i]['alias'], ps[j]['alias']))
    return r


def _guardar_json(p, datos):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    texto = json.dumps(datos, ensure_ascii=False, indent=2, sort_keys=True) + '\n'
    tmp = p + '.tmp-%d' % os.getpid()
    with open(tmp, 'w', encoding='utf-8', newline='\n') as h:
        h.write(texto)
    os.replace(tmp, p)


def guardar_registro(raiz, reg):
    reg = {'umbral_por_defecto': reg['umbral_por_defecto'],
           'proyectos': [dict((k, x[k]) for k in ('alias', 'ruta', 'umbral', 'agregado') if k in x) for x in reg['proyectos']]}
    _guardar_json(ruta_registro(raiz), reg)


def cargar_huellas(raiz):
    """{alias: {'huella', 'curado', 'decisiones_curadas'}} (estado local). Roto o ausente: vacio (nunca curado)."""
    try:
        with open(os.path.join(raiz, HUELLAS), encoding='utf-8-sig') as h:
            d = json.load(h)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def guardar_huellas(raiz, d):
    _guardar_json(os.path.join(raiz, HUELLAS), d)


def buscar(reg, alias):
    for x in reg['proyectos']:
        if x.get('alias') == alias:
            return x
    return None


def dentro(hijo, padre):
    hijo, padre = os.path.normcase(os.path.realpath(hijo)), os.path.normcase(os.path.realpath(padre))
    return hijo == padre or hijo.startswith(padre.rstrip(os.sep) + os.sep)


# ------------------------------------------------------------------------------------------------ lectura (solo)
def huella(ruta, ilegibles=None):
    """{ruta relativa: sha256} de cada .md de cerebro-digital/ del proyecto, sin backlog/ ni symlinks, con el hash del
    archivo entero (por bloques). Un archivo que no se lee va a `ilegibles` (SIN DATOS de ese archivo), no a la huella.
    None si no se puede tomar."""
    base = os.path.join(ruta, 'cerebro-digital')
    if not os.path.isdir(base) or enlace(base):
        return None
    ilegibles = [] if ilegibles is None else ilegibles
    out = {}
    for d, dirs, archivos in os.walk(base):
        dirs[:] = sorted(x for x in dirs if x != 'backlog' and not x.startswith('.') and not enlace(os.path.join(d, x)))
        for a in sorted(archivos):
            if not a.endswith('.md'):
                continue
            p = os.path.join(d, a)
            if enlace(p):
                continue
            if len(out) >= TOPE_ARCHIVOS:
                return None
            rel = os.path.relpath(p, ruta).replace('\\', '/')
            try:
                s = hashlib.sha256()
                with open(p, 'rb') as h:
                    for bloque in iter(lambda: h.read(1024 * 1024), b''):
                        s.update(bloque)
            except OSError:
                ilegibles.append(rel)
                continue
            out[rel] = s.hexdigest()
    return out


def comparar(antes, ahora, ilegibles=()):
    antes = antes or {}
    nuevas = sorted(k for k in ahora if k not in antes)
    cambiadas = sorted(k for k in ahora if k in antes and antes[k] != ahora[k])
    borradas = sorted(k for k in antes if k not in ahora and k not in ilegibles)
    return nuevas, cambiadas, borradas


def leer_tablero(ruta, tl):
    """Conteo por estado de cada backlog local del proyecto. None si no tiene ninguno; {'sin_datos': motivo} si falla."""
    backlogs = sorted(d for d in glob.glob(os.path.join(ruta, 'cerebro-digital', '*', 'backlog')) if os.path.isdir(d))
    if not backlogs:
        return None
    if any(con_symlink(b, ruta) for b in backlogs):
        return {'sin_datos': 'un backlog (o su carpeta) es un symlink o una juntura: no se sigue'}
    if tl is None:
        return {'sin_datos': 'no se pudo cargar bin/tablero-local.py'}
    total, por_estado, por_grupo, bloqueadas, enlazadas = 0, {}, {}, 0, 0
    try:
        for b in backlogs:
            conf, _ = tl.cargar_config(b)
            textos = {}
            for q in sorted(glob.glob(os.path.join(b, '[0-9]*.md'))):
                if enlace(q):   # una tarjeta enlazada no se lee: cuenta como SIN DATOS del tablero
                    enlazadas += 1
                elif os.path.isfile(q):
                    textos[q] = leer(q)
            for _, (_, d, _) in sorted(tl.items(b, textos).items()):
                est = str(d.get('estado', '') or '?')
                col = tl.columna_o_alias(conf, est)
                nombre = col['nombre'] if col else est
                grupo = tl.grupo_de(conf, est)
                total += 1
                por_estado[nombre] = por_estado.get(nombre, 0) + 1
                por_grupo[grupo] = por_grupo.get(grupo, 0) + 1
                if col and col.get('pide_motivo'):
                    bloqueadas += 1
    except Exception as e:
        return {'sin_datos': 'no se pudo leer el tablero (%s)' % type(e).__name__}
    return {'total': total, 'por_estado': dict(sorted(por_estado.items())), 'por_grupo': dict(sorted(por_grupo.items())),
            'bloqueadas': bloqueadas, 'enlazadas_sin_datos': enlazadas, 'backlogs': [os.path.relpath(b, ruta).replace('\\', '/') for b in backlogs]}


def enlace(p):
    """Un symlink o una juntura de Windows: no se sigue."""
    return os.path.islink(p) or bool(getattr(os.path, "isjunction", lambda x: False)(p))


def con_symlink(p, ruta):
    """True si el archivo o alguna carpeta entre el y el proyecto es un symlink o una juntura (no se sigue)."""
    tope = os.path.normcase(os.path.abspath(ruta))
    while os.path.normcase(os.path.abspath(p)) != tope and os.path.dirname(p) != p:
        if enlace(p):
            return True
        p = os.path.dirname(p)
    return False


def leer_log(ruta):
    """Los ultimos titulos del log; None si no hay log.md; {'sin_datos': motivo} si es enlace, ilegible o > 2 MB."""
    p = os.path.join(ruta, 'cerebro-digital', 'log.md')
    if not os.path.lexists(p):
        return None
    if con_symlink(p, ruta):
        return {'sin_datos': 'log.md es un symlink o una juntura: no se sigue'}
    try:
        t = leer(p)
    except OSError as ex:
        return {'sin_datos': 'log.md no se pudo leer (%s)' % titulo_seguro(ex, 80)}
    titulos = [titulo_seguro(m.group(1)) for m in re.finditer(r'^## (.+)$', t, re.M)]
    return titulos[-ULTIMAS_LOG:][::-1]


def leer_decisiones(ruta, ilegibles=None):
    """[(DEC-nnn, titulo)] de todos los decisiones.md del proyecto. None si no hay ninguno. Uno ilegible o > 2 MB va a
    `ilegibles` (SIN DATOS de ese archivo, se muestra), nunca se calla."""
    ilegibles = [] if ilegibles is None else ilegibles
    archivos = sorted(glob.glob(os.path.join(ruta, 'cerebro-digital', '*', 'arquitectura', 'decisiones.md')))
    if not archivos:
        return None
    out, vistos = [], set()
    for p in archivos:
        if con_symlink(p, ruta):   # enlazado o con una carpeta enlazada: SIN DATOS de ese archivo, no se sigue
            ilegibles.append(os.path.relpath(p, ruta).replace('\\', '/'))
            continue
        try:
            t = leer(p)
        except OSError:
            ilegibles.append(os.path.relpath(p, ruta).replace('\\', '/'))
            continue
        for m in re.finditer(r'^## (DEC-\d{3,})\s*[—–-]+\s*(.+)$', t, re.M):
            if m.group(1) not in vistos:
                vistos.add(m.group(1))
                out.append((m.group(1), titulo_seguro(m.group(2))))
    return out


def leer_infra(ruta):
    """Solo existencia, estado y fecha de la ficha de infraestructura (el contenido puede traer secretos: no se lee)."""
    out = []
    for p in sorted(glob.glob(os.path.join(ruta, 'cerebro-digital', '*', 'arquitectura', 'infraestructura.md'))):
        rel = os.path.relpath(p, ruta).replace('\\', '/')
        if con_symlink(p, ruta):
            out.append({'ficha': rel, 'sin_datos': 'es un symlink o una juntura (o su carpeta): no se sigue'})
            continue
        estado = fecha = '?'
        try:
            t = leer(p)
            m = re.match(r'---\n(.*?)\n---', t.replace('\r\n', '\n'), re.S)
            if m:
                e = re.search(r'^estado:\s*(\S+)', m.group(1), re.M)
                f = re.search(r'^last_updated:\s*(\S+)', m.group(1), re.M)
                estado = una_linea(e.group(1), 30) if e else '?'
                fecha = una_linea(f.group(1), 30) if f else '?'
        except OSError:
            out.append({'ficha': rel, 'sin_datos': 'no se pudo leer (ilegible o de mas de 2 MB)'})
            continue
        out.append({'ficha': rel, 'estado': estado, 'fecha': fecha})
    return out


def leer_git(ruta):
    """Rama y ultimo commit, sin red y sin tomar candados en el repo seguido. None si no es un repo o no hay git."""
    env = dict(os.environ, GIT_OPTIONAL_LOCKS='0', GIT_TERMINAL_PROMPT='0')

    def g(*args):
        r = subprocess.run(['git', '-C', ruta] + list(args), capture_output=True, text=True, encoding='utf-8',
                           errors='replace', env=env, timeout=20)
        return r.stdout.strip() if r.returncode == 0 else None
    try:
        if g('rev-parse', '--is-inside-work-tree') != 'true':
            return None
        rama = g('rev-parse', '--abbrev-ref', 'HEAD') or '?'
        ult = g('log', '-1', '--format=%h%x09%cs%x09%s')
        if not ult:
            return {'rama': rama, 'commit': None}
        h, f, s = (ult.split('\t') + ['', '', ''])[:3]
        return {'rama': titulo_seguro(rama, 80), 'commit': {'hash': h, 'fecha': f, 'asunto': titulo_seguro(s, 100)}}
    except (OSError, subprocess.SubprocessError):
        return None


def estado_de(p, umbral_def, tl, hu=None):
    ruta = p.get('ruta', '')
    e = {'alias': p['alias'], 'ruta': ruta}
    if not ruta or es_red(ruta) or not os.path.isdir(ruta) or not os.path.isdir(os.path.join(ruta, 'cerebro-digital')):
        e['sin_datos'] = 'la ruta no existe, es de red o no tiene cerebro-digital/'
        return e
    if enlace(os.path.join(ruta, 'cerebro-digital')):
        e['sin_datos'] = 'cerebro-digital/ es un symlink o una juntura: no se sigue'
        return e
    ilegibles = []
    ahora = huella(ruta, ilegibles)
    hu = hu or {}
    if ahora is None:
        e['sin_datos'] = 'no se pudo tomar la huella del cerebro (pasa de %d archivos o no se lee)' % TOPE_ARCHIVOS
        return e
    nuevas, cambiadas, borradas = comparar(hu.get('huella'), ahora, ilegibles)
    umbral = int(p.get('umbral') or umbral_def)
    pendientes = len(nuevas) + len(cambiadas) + len(borradas)
    decs_ilegibles = []
    decs = leer_decisiones(ruta, decs_ilegibles)
    vistas = set(hu.get('decisiones_curadas') or [])
    e.update({
        'tablero': leer_tablero(ruta, tl),
        'log': leer_log(ruta),
        'decisiones': decs,
        'decisiones_ilegibles': decs_ilegibles,
        'decisiones_nuevas': [d for d in (decs or []) if d[0] not in vistas],
        'infraestructura': leer_infra(ruta),
        'git': leer_git(ruta),
        'huella_id': id_huella(ahora, [d[0] for d in (decs or [])]),
        'conocimiento': {'curado': hu.get('curado') or None, 'ilegibles': sorted(ilegibles), 'nuevas': nuevas, 'cambiadas': cambiadas,
                         'borradas': borradas, 'pendientes': pendientes, 'umbral': umbral,
                         'para_curar': pendientes >= umbral},
    })
    return e


# ------------------------------------------------------------------------------------------------ fichas (orquestador)
def modulo_orquestador(raiz, modulo):
    if modulo:
        d = os.path.join(raiz, 'cerebro-digital', modulo)
        return d if ALIAS.match(modulo) and os.path.isdir(d) else None
    mods = sorted(os.path.dirname(d) for d in glob.glob(os.path.join(raiz, 'cerebro-digital', '*', 'arquitectura')) if os.path.isdir(d))
    return mods[0] if len(mods) == 1 else None


def ficha(e):
    a = e['alias']
    L = ['---', 'id: %s-estado' % a, 'tipo: reporte', 'estado: F-Draft', 'modulo: portafolio',
         'title: "Estado del proyecto %s (generada)"' % a,
         'description: Ficha generada por bin/portafolio.py leyendo el proyecto seguido; no se edita a mano.',
         'tags: [portafolio, generada, %s]' % a, 'last_updated: %s' % hoy(), 'author: "bin/portafolio.py"', '---', '',
         '# Proyecto `%s` — estado' % a, '', '> %s' % MARCA, '', 'Índice del portafolio: [[portafolio-proyectos]].', '']
    if 'sin_datos' in e:
        L += ['**SIN DATOS**: %s. Nada se leyó del proyecto.' % e['sin_datos'], '']
        return '\n'.join(L)
    c = e['conocimiento']
    L += ['## Conocimiento (umbral de curación)', '',
          '- Última curación: %s' % (c['curado'] or 'nunca'),
          '- Fichas nuevas: %d · cambiadas: %d · borradas: %d (umbral: %d)' % (len(c['nuevas']), len(c['cambiadas']), len(c['borradas']), c['umbral']),
          '- Ilegibles (SIN DATOS, no cuentan como borradas): %d' % len(c['ilegibles']),
          '- **%s**' % ('PARA CURAR: se pasa a la skill `portafolio`, que pide el «sí» y delega en `cerebro-curator`' if c['para_curar'] else 'Bajo el umbral: nada para curar todavía'), '']
    for rot, lista in (('Ilegibles', c['ilegibles']), ('Nuevas', c['nuevas']), ('Cambiadas', c['cambiadas']), ('Borradas', c['borradas'])):
        if lista:
            L.append('%s: %s%s' % (rot, ', '.join('`%s`' % titulo_seguro(x) for x in lista[:20]), ' (y %d más)' % (len(lista) - 20) if len(lista) > 20 else ''))
    L += ['', '## Tablero', '']
    t = e['tablero']
    if t is None:
        L.append('Sin tablero local (`cerebro-digital/*/backlog/`): el tablero del proyecto, si tiene, está en otra herramienta.')
    elif 'sin_datos' in t:
        L.append('SIN DATOS: %s.' % t['sin_datos'])
    else:
        L += ['- Tarjetas: %d · bloqueadas: %d' % (t['total'], t['bloqueadas'])]
        if t.get('enlazadas_sin_datos'):
            L.append('- SIN DATOS: %d tarjeta(s) enlazada(s) (symlink o juntura) no se leyeron ni se cuentan' % t['enlazadas_sin_datos'])
        L += ['', '| Estado | Tarjetas |', '|---|---|']
        L += ['| %s | %d |' % (titulo_seguro(k, 40), v) for k, v in t['por_estado'].items()]
        L += ['', 'Por grupo: %s' % (', '.join('%s %d' % kv for kv in t['por_grupo'].items()) or 'ninguna')]
    L += ['', '## Últimas entradas del log', '']
    if isinstance(e['log'], dict):
        L.append('SIN DATOS: %s.' % e['log']['sin_datos'])
    else:
        L += ['- %s' % x for x in e['log']] if e['log'] else ['Sin entradas: no tiene `cerebro-digital/log.md` o está vacío.']
    L += ['', '## Decisiones', '']
    if e.get('decisiones_ilegibles'):
        L.append('SIN DATOS: no se pudieron leer %s (ilegibles o de más de 2 MB).' % ', '.join('`%s`' % titulo_seguro(x) for x in e['decisiones_ilegibles']))
    if e['decisiones'] is None:
        L.append('Sin `arquitectura/decisiones.md`.')
    else:
        L.append('- Total: %d · nuevas desde la última curación: %d' % (len(e['decisiones']), len(e['decisiones_nuevas'])))
        L += ['- %s — %s (nueva)' % d for d in e['decisiones_nuevas']]
    L += ['', '## Infraestructura', '']
    L += [('- `%s` — SIN DATOS: %s' % (titulo_seguro(x['ficha']), x['sin_datos'])) if 'sin_datos' in x else
          '- `%s` — estado %s, actualizada %s (el contenido no se copia)' % (titulo_seguro(x['ficha']), titulo_seguro(x['estado'], 30), titulo_seguro(x['fecha'], 30))
          for x in e['infraestructura']] \
        or ['Sin ficha `arquitectura/infraestructura.md`.']
    L += ['', '## Código (git local, sin red)', '']
    g = e['git']
    if g is None:
        L.append('SIN DATOS: no es un repositorio git o git no está disponible.')
    else:
        L.append('- Rama: `%s`' % g['rama'])
        L.append('- Último commit: %s' % ('`%(hash)s` %(fecha)s — %(asunto)s' % g['commit'] if g['commit'] else 'ninguno'))
    return '\n'.join(L) + '\n'


def indice(estados):
    L = ['---', 'id: portafolio-proyectos', 'tipo: reporte', 'estado: F-Draft', 'modulo: portafolio',
         'title: "Portafolio de proyectos seguidos (generada)"',
         'description: Índice generado por bin/portafolio.py de los proyectos que este orquestador sigue leyéndolos.',
         'tags: [portafolio, generada]', 'last_updated: %s' % hoy(), 'author: "bin/portafolio.py"', '---', '',
         '# Portafolio de proyectos', '', '> %s' % MARCA, '', '| Proyecto | Ficha | Tarjetas | Bloqueadas | Conocimiento |', '|---|---|---|---|---|']
    for e in estados:
        if 'sin_datos' in e:
            L.append('| `%s` | [[%s-estado]] | SIN DATOS | SIN DATOS | SIN DATOS |' % (e['alias'], e['alias']))
            continue
        t, c = e['tablero'], e['conocimiento']
        tt = '—' if t is None else ('SIN DATOS' if 'sin_datos' in t else str(t['total']))
        tb = '—' if t is None else ('SIN DATOS' if 'sin_datos' in t else str(t['bloqueadas']))
        L.append('| `%s` | [[%s-estado]] | %s | %s | %s |' % (e['alias'], e['alias'], tt, tb,
                 ('PARA CURAR (%d de %d)' if c['para_curar'] else '%d de %d') % (c['pendientes'], c['umbral'])))
    return '\n'.join(L) + '\n'


def _sin_fecha(t):
    return re.sub(r'^last_updated: .*$', '', t, count=1, flags=re.M)


def escribir(p, texto):
    """Escribe la ficha generada solo si cambio (sin contar la fecha). True si la escribio."""
    try:
        with open(p, encoding='utf-8') as h:
            if _sin_fecha(h.read()) == _sin_fecha(texto):
                return False
    except OSError:
        pass
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8', newline='\n') as h:
        h.write(texto)
    return True


def firmar_log(raiz, cambiadas):
    """Una entrada en el log.md del orquestador, firmada por el script (excepcion de AGENTS.md). Sin log.md, no se crea."""
    p = os.path.join(raiz, 'cerebro-digital', 'log.md')
    if not cambiadas or not os.path.isfile(p):
        return
    with open(p, 'rb') as h:
        fin = h.read()[-1:]
    with open(p, 'a', encoding='utf-8', newline='\n') as h:
        h.write(('' if fin in (b'\n', b'') else '\n') + '\n## %s (Portafolio: fichas de estado regeneradas)\n- %s\n'
                '- Validado por: bin/portafolio.py (fichas generadas, sin conocimiento de negocio; excepcion de AGENTS.md)\n'
                % (hoy(), ', '.join('`%s`' % x for x in cambiadas)))


# ------------------------------------------------------------------------------------------------ acciones
def accion(a):
    raiz = os.path.abspath(a.raiz or RAIZ)
    try:
        reg = cargar_registro(raiz)
    except (OSError, ValueError) as e:
        print('FRENA: el registro %s no se puede leer (%s). Se arregla a mano o con git.' % (REGISTRO, e))
        return FRENA

    if a.accion == 'agregar':
        if not ALIAS.match(a.alias or ''):
            print('FRENA: alias inválido (minúsculas, dígitos, - y _, hasta 40).')
            return FRENA
        if buscar(reg, a.alias):
            print('FRENA: el alias %s ya está en el portafolio.' % a.alias)
            return FRENA
        if es_red(a.ruta):
            print('FRENA: la ruta es de red; el portafolio sólo lee carpetas locales.')
            return FRENA
        ruta = os.path.realpath(os.path.abspath(a.ruta))
        if not os.path.isdir(os.path.join(ruta, 'cerebro-digital')):
            print('FRENA: %s no existe o no tiene cerebro-digital/.' % ruta)
            return FRENA
        if dentro(ruta, raiz) or dentro(raiz, ruta):
            print('FRENA: la ruta es el orquestador, está adentro o lo contiene.')
            return FRENA
        if any(dentro(ruta, x['ruta']) or dentro(x['ruta'], ruta) for x in reg['proyectos']):
            print('FRENA: esa carpeta ya está en el portafolio, o está anidada con otro proyecto (una adentro de la otra).')
            return FRENA
        if a.umbral is not None and a.umbral < 1:
            print('FRENA: el umbral tiene que ser 1 o más.')
            return FRENA
        nuevo = {'alias': a.alias, 'ruta': ruta, 'agregado': hoy()}
        if a.umbral is not None:
            nuevo['umbral'] = a.umbral
        reg['proyectos'].append(nuevo)
        reg['proyectos'].sort(key=lambda x: x['alias'])
        guardar_registro(raiz, reg)
        print('OK: %s agregado al portafolio (%s). Nunca se curó: el primer `estado` cuenta todo su cerebro como nuevo.' % (a.alias, ruta))
        return OK

    if a.accion == 'quitar':
        x = buscar(reg, a.alias)
        if not x:
            print('SIN DATOS: %s no está en el portafolio.' % a.alias)
            return SIN_DATOS
        reg['proyectos'].remove(x)
        guardar_registro(raiz, reg)
        hs = cargar_huellas(raiz)
        if hs.pop(a.alias, None) is not None:
            guardar_huellas(raiz, hs)
        print('OK: %s sacado del portafolio. Su ficha generada queda en el orquestador hasta que se borre a mano; el proyecto no se tocó.' % a.alias)
        return OK

    if a.accion == 'listar':
        hs = cargar_huellas(raiz)
        filas = [{'alias': x['alias'], 'ruta': x.get('ruta', ''), 'curado': (hs.get(x['alias']) or {}).get('curado') or None,
                  'umbral': int(x.get('umbral') or reg['umbral_por_defecto'])} for x in reg['proyectos']]
        if a.json:
            print(json.dumps(filas, ensure_ascii=False, indent=2))
        else:
            print('\n'.join('%(alias)s\t%(ruta)s\tcurado: %(curado)s\tumbral: %(umbral)s' % f for f in filas) or 'Portafolio vacío.')
        return OK

    if a.accion == 'curado':
        x = buscar(reg, a.alias)
        if not x:
            print('SIN DATOS: %s no está en el portafolio.' % a.alias)
            return SIN_DATOS
        if not a.huella:
            print('FRENA: falta --huella <huella_id> (el que mostró estado --json y la persona aprobó).')
            return FRENA
        ruta = x['ruta']
        ilegibles = []
        h = huella(ruta, ilegibles) if os.path.isdir(ruta) else None
        if h is None or ilegibles:
            print('SIN DATOS: no se pudo leer entero el cerebro de %s; la huella no se actualizó.' % a.alias)
            return SIN_DATOS
        decs_ileg = []
        decs = [d[0] for d in (leer_decisiones(ruta, decs_ileg) or [])]
        if decs_ileg:
            print('SIN DATOS: no se pudieron leer las decisiones de %s; la huella no se actualizó.' % a.alias)
            return SIN_DATOS
        if id_huella(h, decs) != a.huella:
            print('FRENA: %s cambió desde el estado que se aprobó (huella %s, ahora %s). Se corre estado de nuevo, se '
                  'muestra y se cura lo nuevo; la huella no se actualizó.' % (a.alias, a.huella, id_huella(h, decs)))
            return FRENA
        hs = cargar_huellas(raiz)
        hs[a.alias] = {'huella': h, 'curado': hoy(), 'decisiones_curadas': decs}
        guardar_huellas(raiz, hs)
        print('OK: huella de %s actualizada (%d fichas, %d decisiones).' % (a.alias, len(h), len(decs)))
        return OK

    # estado
    proys = reg['proyectos']
    if a.alias:
        x = buscar(reg, a.alias)
        if not x:
            print('SIN DATOS: %s no está en el portafolio.' % a.alias)
            return SIN_DATOS
        proys = [x]
    if not proys:
        print('SIN DATOS: el portafolio está vacío (agregar --alias --ruta).')
        return SIN_DATOS
    tl = _tablero_local()
    hs = cargar_huellas(raiz)
    todos, otros_sin_datos = [], []
    estados = [estado_de(p, reg['umbral_por_defecto'], tl, hs.get(p['alias'])) for p in proys]
    if not a.sin_fichas:
        mod = modulo_orquestador(raiz, a.modulo)
        if not mod:
            print('FRENA: no se sabe en qué módulo del orquestador escribir las fichas (--modulo).')
            return FRENA
        carpeta = os.path.join(mod, 'proyectos')
        if con_symlink(carpeta, raiz):
            print('FRENA: %s (o una carpeta de su camino) es un symlink o una juntura: no se escribe nada.' % os.path.relpath(carpeta, raiz))
            return FRENA
        cambiadas = []
        for e in estados:
            if escribir(os.path.join(carpeta, '%s-estado.md' % e['alias']), ficha(e)):
                cambiadas.append('%s-estado.md' % e['alias'])
        # E: con --alias el indice se arma releyendo todos (lo mas simple); si otro da SIN DATOS, la salida es 2 igual
        todos = estados if not a.alias else [estado_de(p, reg['umbral_por_defecto'], tl, hs.get(p['alias'])) for p in reg['proyectos']]
        if any('sin_datos' in x for x in todos):
            pedidos = set(x['alias'] for x in estados)
            otros_sin_datos = [x['alias'] for x in todos if 'sin_datos' in x and x['alias'] not in pedidos]
        if escribir(os.path.join(carpeta, 'portafolio-proyectos.md'), indice(todos)):
            cambiadas.append('portafolio-proyectos.md')
        firmar_log(raiz, cambiadas)
    if a.json:
        print(json.dumps(estados, ensure_ascii=False, indent=2))
    else:
        for e in estados:
            if 'sin_datos' in e:
                print('%s: SIN DATOS (%s)' % (e['alias'], e['sin_datos']))
                continue
            c, t = e['conocimiento'], e['tablero']
            tt = 'sin tablero local' if t is None else ('tablero SIN DATOS' if 'sin_datos' in t else '%d tarjetas, %d bloqueadas' % (t['total'], t['bloqueadas']))
            print('%s: %s; %d decisiones nuevas; conocimiento %d de %d%s' % (
                e['alias'], tt, len(e['decisiones_nuevas']), c['pendientes'], c['umbral'], ' -> PARA CURAR' if c['para_curar'] else ''))
    if otros_sin_datos:
        print('SIN DATOS en el indice: %s (otros proyectos del portafolio).' % ', '.join(otros_sin_datos))
        return SIN_DATOS
    return SIN_DATOS if any('sin_datos' in e for e in estados) else OK


def main():
    ap = argparse.ArgumentParser(description='Portafolio: sigue proyectos leyéndolos, nunca escribiendo en ellos.')
    ap.add_argument('accion', choices=('agregar', 'quitar', 'listar', 'estado', 'curado'))
    ap.add_argument('--alias')
    ap.add_argument('--ruta')
    ap.add_argument('--umbral', type=int)
    ap.add_argument('--huella')
    ap.add_argument('--raiz')
    ap.add_argument('--modulo')
    ap.add_argument('--json', action='store_true')
    ap.add_argument('--sin-fichas', action='store_true')
    a = ap.parse_args()
    if a.accion in ('agregar', 'quitar', 'curado') and not a.alias:
        print('FRENA: falta --alias.')
        return FRENA
    if a.accion == 'agregar' and not a.ruta:
        print('FRENA: falta --ruta.')
        return FRENA
    try:
        return accion(a)
    except Exception as e:   # nunca una traza: SIN DATOS con el motivo
        print('SIN DATOS: error inesperado (%s: %s).' % (type(e).__name__, e))
        return SIN_DATOS


if __name__ == '__main__':
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.exit(main())
