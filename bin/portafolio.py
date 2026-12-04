#!/usr/bin/env python3
"""Portafolio (M-106; correcciones M-107): un proyecto ORQUESTADOR sigue a otros proyectos independientes LEYENDOLOS, nunca escribiendo en ellos.

    python -I bin/portafolio.py agregar --alias reproductor --ruta <carpeta del proyecto> [--umbral 10] [--modulo-seguido reproductor]
    python -I bin/portafolio.py quitar --alias reproductor
    python -I bin/portafolio.py listar [--json]
    python -I bin/portafolio.py estado [--alias reproductor] [--json] [--sin-fichas] [--modulo <modulo del orquestador>]
    python -I bin/portafolio.py curado --alias reproductor --huella <huella_id que dio estado --json>
    Opciones comunes: [--raiz <orquestador>] (por defecto, este repositorio)

Tres estados, nunca dos:  0 = OK   1 = FRENA (una barrera; se dice cual)   2 = SIN DATOS (un proyecto no se pudo leer)
`estado --alias x` relee todos para armar el indice: si OTRO proyecto da SIN DATOS, la salida tambien es 2 (se dice cual).
Un log.md o un decisiones.md ilegible, de mas de 2 MB o enlazado es SIN DATOS explicito en la ficha, nunca "no tiene".
cerebro-digital/ o un backlog que es symlink o juntura: SIN DATOS (del proyecto o de su tablero), no se sigue.

POR QUE EXISTE. Un proyecto que coordina a otros (un orquestador) necesita saber como esta cada uno -tablero, ultimos
cambios del Cerebro, decisiones, infraestructura, rama- sin abrirlos uno por uno y SIN tocarlos: los proyectos seguidos
no saben que existen. Esto lo hace un script, determinista y sin modelo, siempre igual.

QUE HACE
- agregar / quitar / listar: el registro VERSIONADO en cerebro-digital/configuracion-ia/portafolio.json del orquestador
  (alias, ruta real, umbral y, si se fijan, los modulos de negocio). La ruta tiene que existir, tener cerebro-digital/,
  no ser de red, no ser el orquestador ni estar adentro de el o contenerlo, ni estar anidada con otro proyecto del
  portafolio. Al leer el registro se revalidan alias, ruta, umbral, modulos y el modulo del orquestador: uno que no vale
  FRENA. Las huellas (estado local, con hashes) van aparte, en portafolio-huellas.json, que no se versiona (.gitignore).
- MODULOS DE NEGOCIO (M-107): sólo cuenta el conocimiento del proyecto seguido, no la plantilla. Son los modulos de
  negocio: las carpetas de cerebro-digital/ con al menos un .md, sin las secciones transversales y de ejemplo del template
  (arquitectura/, configuracion-ia/, conocimiento/, desarrollo/, devops/, diseno/, modernizacion/, modulo-ejemplo/,
  networking/, qa/, seguridad/, tickets/) ni las ocultas. Los nombres se comparan sin distinguir mayusculas ni espacios o
  puntos en los extremos. Las secciones que no se cuentan se nombran en la ficha y en el alta. Si el registro los fija (agregar --modulo-seguido, repetible), mandan; si no, se
  detectan en cada corrida. Sin ningun modulo, el proyecto es SIN DATOS (no 0). El tablero, las decisiones, la
  infraestructura y la huella se leen SOLO de esos modulos; el log.md del proyecto se lee entero (se dice en la ficha).
- estado: lee cada proyecto (SOLO LECTURA): su tablero local (backlog/ de cada modulo, conteo por estado con las
  columnas de su tablero.json y las bloqueadas -columna con pide_motivo-), las ultimas entradas de su log.md (solo los
  titulos), sus decisiones (solo "DEC-nnn - titulo"; nuevas = las que no estaban en la ultima curacion), la ficha de
  infraestructura (solo si existe, su estado y fecha; nunca el contenido) y la rama y el ultimo commit (git local, sin
  red). Escribe en el ORQUESTADOR una ficha generada por proyecto, cerebro-digital/<modulo>/proyectos/<alias>-estado.md,
  y el indice proyectos/portafolio-proyectos.md, con frontmatter, wikilinks y la marca "generada, no editar"; si alguna
  cambio, agrega una linea firmada por el script en cerebro-digital/log.md del orquestador. Es la EXCEPCION acotada de
  AGENTS.md: fichas de estado generadas, sin conocimiento de negocio; el conocimiento pasa por cerebro-curator.
- MODULO DEL ORQUESTADOR: las fichas van a cerebro-digital/<modulo>/proyectos/. El modulo se guarda en el registro
  (`modulo_orquestador`) con --modulo en agregar o estado. Sin modulo guardado (ni --modulo), un estado que ESCRIBE
  fichas FRENA antes de leer nada: nunca adivina (con --sin-fichas no escribe y no lo necesita).
  cerebro-digital/modulo-ejemplo/ y configuracion-ia/ nunca reciben fichas.
- UMBRAL DE CONOCIMIENTO: la huella (sha256 por archivo .md de los modulos de negocio, sin backlog/) se guarda en el
  registro con `curado`, junto con su version (2) y los modulos. `estado` cuenta las fichas nuevas, cambiadas y borradas
  desde entonces y, si llegan al umbral (10 por defecto, --umbral al agregar), marca el proyecto "para curar". Una
  huella de otra version o de otros modulos (la de M-106 contaba todo el cerebro) es "a recalcular": no se compara, el
  conteo arranca de cero y la fecha de la curacion anterior se muestra, pero no cuenta como curacion. `estado --json`
  da un huella_id (la huella y las decisiones vistas); `curado --huella <id>` guarda la huella solo si el proyecto sigue
  igual que cuando se mostro (si cambio, FRENA: se volveria curado algo que nadie vio). Lo corre la skill portafolio
  despues de que la persona aprueba y el curador resume. Un archivo que no se puede leer es SIN DATOS de ese archivo,
  nunca "borrado".
- JUNTURAS (M-107): un symlink o una juntura de Windows no se sigue. Funciona en Python 3.11 y en 3.12+: en Windows, un
  punto de reanalisis cuya etiqueta NO es la de la nube (OneDrive marca sus archivos asi y no son enlaces) cuenta como
  enlace; una etiqueta desconocida tambien (falla cerrado). Si el Python no informa el punto de reanalisis, FRENA antes
  de leer ningun proyecto.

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
ALIAS = re.compile(r'^[a-z0-9][a-z0-9_-]{0,39}\Z')
UMBRAL = 10
ULTIMAS_LOG = 5
TOPE_ARCHIVOS = 5000
TOPE_BYTES = 2 * 1024 * 1024        # por archivo que se hashea o se lee
MARCA = 'Ficha GENERADA por bin/portafolio.py: no editar a mano (se pisa). Fuente: el proyecto seguido, sólo leído.'
PLANTILLA = ('arquitectura', 'configuracion-ia', 'conocimiento', 'desarrollo', 'devops', 'diseno', 'modernizacion',
             'modulo-ejemplo', 'networking', 'qa', 'seguridad', 'tickets')   # secciones transversales y ejemplo del template: no son del proyecto
HUELLA_VERSION = 2    # M-107: la huella cuenta sólo los módulos de negocio; sin esta versión (o con otros módulos) es «a recalcular»
ATRIBUTO_PUNTO_REANALISIS = 0x400          # FILE_ATTRIBUTE_REPARSE_POINT
ETIQUETA_NUBE = 0x9000001A                 # marcadores de la nube (OneDrive): no son enlaces; el resto de los puntos, sí
MASCARA_VARIANTE_NUBE = 0x0000F000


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


def _nombre_plantilla(m):
    """El nombre tal como lo resuelve Windows: sin espacios ni puntos en los extremos, en minusculas."""
    return str(m).strip().rstrip('. ').lower()


def modulo_valido(m):
    """Un nombre de carpeta de negocio: alias válido y no de la plantilla (sin distinguir mayusculas)."""
    return isinstance(m, str) and bool(ALIAS.match(m)) and _nombre_plantilla(m) not in PLANTILLA


def nombre_negocio_valido(m):
    """Un nombre de carpeta de negocio: no vacio, sin separadores, sin ocultos ni espacios o puntos en los extremos, y no de la plantilla."""
    return (isinstance(m, str) and bool(m.strip()) and m == m.strip().rstrip('. ') and not m.startswith('.')
            and len(m) <= 80 and not re.search(r'[\\/:*?"<>|]', m) and _nombre_plantilla(m) not in PLANTILLA)


def lista_de_modulos(ms):
    return isinstance(ms, list) and len(ms) > 0 and len(set(ms)) == len(ms) and all(nombre_negocio_valido(m) for m in ms)


def cargar_registro(raiz):
    """El registro, revalidado entero (alias, ruta, umbral, modulos y modulo del orquestador). ValueError con el motivo si algo no vale."""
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
    if r.get('modulo_orquestador') is not None and not modulo_valido(r['modulo_orquestador']):
        raise ValueError('modulo_orquestador no vale (%r): tiene que ser una carpeta del orquestador que no sea de la plantilla'
                         % (r['modulo_orquestador'],))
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
        if x.get('modulos') is not None and not lista_de_modulos(x['modulos']):
            raise ValueError('%s: modulos tiene que ser una lista de carpetas de negocio, sin repetir y sin las de la plantilla' % x['alias'])
        if os.path.exists(ruta) and os.path.normcase(os.path.realpath(ruta)) != os.path.normcase(os.path.abspath(ruta)):
            raise ValueError('%s: la ruta pasa por un symlink o una juntura (se guarda la ruta real)' % x['alias'])
    ps = r['proyectos']
    for i in range(len(ps)):
        for j in range(i + 1, len(ps)):
            if dentro(ps[i]['ruta'], ps[j]['ruta']) or dentro(ps[j]['ruta'], ps[i]['ruta']):
                raise ValueError('%s y %s estan anidados (uno adentro del otro)' % (ps[i]['alias'], ps[j]['alias']))
    return r


class ErrorEscritura(OSError):
    """Un destino del orquestador que es un enlace, o pasa por uno: no se escribe, y se frena con el motivo."""


def _destino_seguro(p, raiz):
    if con_symlink(p, raiz):
        raise ErrorEscritura('%s (o una carpeta de su camino) es un symlink o una juntura: no se escribe a traves de ella'
                             % os.path.relpath(p, raiz))


def _guardar_json(p, datos):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    texto = json.dumps(datos, ensure_ascii=False, indent=2, sort_keys=True) + '\n'
    tmp = p + '.tmp-%d' % os.getpid()
    if enlace(tmp):
        raise ErrorEscritura('%s es un symlink o una juntura: no se escribe a traves de el' % os.path.basename(tmp))
    if os.path.exists(tmp):
        os.remove(tmp)
    with open(tmp, 'x', encoding='utf-8', newline='\n') as h:
        h.write(texto)
    os.replace(tmp, p)


def guardar_registro(raiz, reg):
    _destino_seguro(ruta_registro(raiz), raiz)
    out = {'umbral_por_defecto': reg['umbral_por_defecto'],
           'proyectos': [dict((k, x[k]) for k in ('alias', 'ruta', 'umbral', 'agregado', 'modulos') if k in x) for x in reg['proyectos']]}
    if reg.get('modulo_orquestador'):
        out['modulo_orquestador'] = reg['modulo_orquestador']
    _guardar_json(ruta_registro(raiz), out)


def cargar_huellas(raiz):
    """{alias: {'huella', 'curado', 'decisiones_curadas', 'version', 'modulos'}} (estado local). Roto o ausente: vacio (nunca curado)."""
    try:
        with open(os.path.join(raiz, HUELLAS), encoding='utf-8-sig') as h:
            d = json.load(h)
        return {k: v for k, v in d.items() if isinstance(v, dict)} if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def huellas_motivo(raiz):
    """None si no hay archivo de huellas o se lee; si existe y no vale, el motivo (SIN DATOS: no se toma como vacio)."""
    p = os.path.join(raiz, HUELLAS)
    if not os.path.lexists(p):
        return None
    try:
        with open(p, encoding='utf-8-sig') as h:
            d = json.load(h)
    except (OSError, ValueError) as e:
        return 'no se puede leer (%s)' % type(e).__name__
    return None if isinstance(d, dict) else 'no es un objeto JSON'


def guardar_huellas(raiz, d):
    _destino_seguro(os.path.join(raiz, HUELLAS), raiz)
    _guardar_json(os.path.join(raiz, HUELLAS), d)


def buscar(reg, alias):
    for x in reg['proyectos']:
        if x.get('alias') == alias:
            return x
    return None


def dentro(hijo, padre):
    hijo, padre = os.path.normcase(os.path.realpath(hijo)), os.path.normcase(os.path.realpath(padre))
    return hijo == padre or hijo.startswith(padre.rstrip(os.sep) + os.sep)


# ------------------------------------------------------------------------------------------------ enlaces (M-107)
def capacidad_enlaces():
    """None si este Python puede detectar las junturas de Windows; si no, el motivo (se frena antes de leer nada)."""
    if os.name != 'nt':
        return None
    try:
        st = os.lstat(AQUI)
    except OSError as e:
        return 'no se puede leer la carpeta del script (%s)' % type(e).__name__
    if not hasattr(st, 'st_file_attributes') or not hasattr(st, 'st_reparse_tag'):
        return 'Python %s no informa el punto de reanalisis; usar 3.11 o mas nuevo' % '.'.join(map(str, sys.version_info[:2]))
    return None


def enlace(p):
    """Un symlink o una juntura de Windows: no se sigue. Sin os.path.isjunction (3.12+): en Windows, un punto de
    reanalisis cuya etiqueta NO es la de la nube (OneDrive marca sus archivos asi y no son enlaces)."""
    if os.path.islink(p):
        return True
    if hasattr(os.path, 'isjunction') and os.path.isjunction(p):   # 3.12+: la detección directa
        return True
    if os.name != 'nt':
        return False
    try:
        st = os.lstat(p)
    except (FileNotFoundError, NotADirectoryError):
        return False
    except OSError:
        return True   # no se puede mirar: falla cerrado
    if not getattr(st, 'st_file_attributes', 0) & ATRIBUTO_PUNTO_REANALISIS:
        return False
    etiqueta = (getattr(st, 'st_reparse_tag', 0) or 0) & 0xFFFFFFFF
    return (etiqueta & ~MASCARA_VARIANTE_NUBE) != ETIQUETA_NUBE   # las variantes de la nube usan los bits 12 a 15


def con_symlink(p, ruta):
    """True si el archivo o alguna carpeta entre el y el proyecto es un symlink o una juntura (no se sigue)."""
    tope = os.path.normcase(os.path.abspath(ruta))
    while os.path.normcase(os.path.abspath(p)) != tope and os.path.dirname(p) != p:
        if enlace(p):
            return True
        p = os.path.dirname(p)
    return False


# ------------------------------------------------------------------------------------------------ alcance (M-107)
def _es_modulo(p):
    """True si la carpeta tiene un .md, o un enlace o una carpeta que no se puede listar (cuenta, para que el SIN DATOS se vea)."""
    errores = []
    for d, dirs, archivos in os.walk(p, onerror=errores.append):
        if errores or any(a.endswith('.md') for a in archivos):
            return True
        if any(enlace(os.path.join(d, x)) for x in dirs):
            return True
        dirs[:] = [x for x in dirs if not x.startswith('.')]
    return False


def modulos_de(ruta, registrados=None):
    """Los modulos de negocio que se siguen. Si el registro los fija, mandan. Si no, las carpetas de cerebro-digital/ con
    al menos un .md, sin la plantilla (configuracion-ia/, modulo-ejemplo/) ni las ocultas; un enlace cuenta (y da SIN DATOS
    despues, nunca se calla). Lista ordenada."""
    if registrados:
        return sorted(registrados)
    base = os.path.join(ruta, 'cerebro-digital')
    out = []
    for n in sorted(os.listdir(base)):
        p = os.path.join(base, n)
        if _nombre_plantilla(n) in PLANTILLA or n.startswith('.') or not os.path.isdir(p):
            continue
        if enlace(p) or _es_modulo(p):
            out.append(n)
    return out


def secciones_excluidas(ruta):
    """Las secciones de la plantilla que el proyecto tiene con algun .md: no se cuentan (su nombre esta reservado)."""
    base = os.path.join(ruta, 'cerebro-digital')
    try:
        nombres = sorted(os.listdir(base))
    except OSError:
        return []
    return [n for n in nombres if _nombre_plantilla(n) in PLANTILLA and os.path.isdir(os.path.join(base, n)) and _es_modulo(os.path.join(base, n))]


def alcance(ruta, registrados=None):
    """(modulos, motivo): motivo = por qué no se puede seguir el conocimiento (SIN DATOS), o None."""
    if enlace(os.path.join(ruta, 'cerebro-digital')):
        return [], 'cerebro-digital/ es un symlink o una juntura: no se sigue'
    try:
        mods = modulos_de(ruta, registrados)
    except OSError as ex:
        return [], 'no se pudo listar cerebro-digital/ (%s)' % type(ex).__name__
    if not mods:
        excl = secciones_excluidas(ruta)
        return [], ('no tiene módulo de negocio en cerebro-digital/: sólo hay secciones de la plantilla (%s). Si una es tu módulo, '
                    'su nombre está reservado (decisión abierta)' % (', '.join(excl) or 'ninguna'))
    for m in mods:
        d = os.path.join(ruta, 'cerebro-digital', m)
        if not os.path.isdir(d):
            return [], 'el módulo %s no existe en el proyecto' % titulo_seguro(m, 60)
        if enlace(d):
            return [], 'el módulo %s es un symlink o una juntura: no se sigue' % titulo_seguro(m, 60)
    return mods, None


# ------------------------------------------------------------------------------------------------ lectura (solo)
def huella(ruta, mods, ilegibles=None):
    """{ruta relativa: sha256} de cada .md de los modulos de negocio (cerebro-digital/<modulo>/), sin backlog/ ni enlaces,
    con el hash del archivo entero (por bloques). Un archivo que no se lee, o un enlace, va a `ilegibles` (SIN DATOS de
    ese archivo), no a la huella. None si no se puede tomar (un modulo que no existe o es enlace, o pasa del tope)."""
    ilegibles = [] if ilegibles is None else ilegibles
    out = {}
    for m in mods:
        base = os.path.join(ruta, 'cerebro-digital', m)
        if not os.path.isdir(base) or enlace(base):
            return None
        def _sin_listar(e, d=None):   # una carpeta que no se puede listar: SIN DATOS de esa parte, no «borrada»
            ilegibles.append(os.path.relpath(str(getattr(e, 'filename', None) or base), ruta).replace('\\', '/') + '/')
        for d, dirs, archivos in os.walk(base, onerror=_sin_listar):
            enlazadas = [x for x in dirs if enlace(os.path.join(d, x))]
            for x in enlazadas:   # una carpeta enlazada no se sigue: SIN DATOS de esa parte, no se calla
                ilegibles.append(os.path.relpath(os.path.join(d, x), ruta).replace('\\', '/') + '/')
            dirs[:] = sorted(x for x in dirs if x != 'backlog' and not x.startswith('.') and x not in enlazadas)
            for a in sorted(archivos):
                if not a.endswith('.md'):
                    continue
                p = os.path.join(d, a)
                rel = os.path.relpath(p, ruta).replace('\\', '/')
                if enlace(p):
                    ilegibles.append(rel)
                    continue
                if len(out) >= TOPE_ARCHIVOS:
                    return None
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

    def ilegible(k):   # un archivo ilegible, o dentro de una carpeta enlazada (termina en /), no cuenta como borrado
        return k in ilegibles or any(i.endswith('/') and k.startswith(i) for i in ilegibles)
    nuevas = sorted(k for k in ahora if k not in antes)
    cambiadas = sorted(k for k in ahora if k in antes and antes[k] != ahora[k])
    borradas = sorted(k for k in antes if k not in ahora and not ilegible(k))
    return nuevas, cambiadas, borradas


def leer_tablero(ruta, mods, tl):
    """Conteo por estado de cada backlog local de los modulos. None si no tiene ninguno; {'sin_datos': motivo} si falla."""
    backlogs = sorted(b for b in (os.path.join(ruta, 'cerebro-digital', m, 'backlog') for m in mods) if os.path.isdir(b))
    if not backlogs:
        return None
    if any(con_symlink(b, ruta) for b in backlogs):
        return {'sin_datos': 'un backlog (o su carpeta) es un symlink o una juntura: no se sigue'}
    if tl is None:
        return {'sin_datos': 'no se pudo cargar bin/tablero-local.py'}
    total, por_estado, por_grupo, bloqueadas, enlazadas = 0, {}, {}, 0, 0
    try:
        for b in backlogs:
            tj = os.path.join(b, 'tablero.json')
            if enlace(tj):
                return {'sin_datos': 'el tablero.json del backlog es un symlink o una juntura: no se sigue'}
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


def titulos_log(p):
    """Los titulos (sin tratar) de un log.md; set() si no hay o no se lee. Sirve para descontar lo copiado del template."""
    try:
        return set(m.group(1).strip() for m in re.finditer(r'^## (.+)$', leer(p), re.M))
    except OSError:
        return set()


def leer_log(ruta, de_la_plantilla=frozenset()):
    """Los ultimos titulos del log; None si no hay log.md; {'sin_datos': motivo} si es enlace, ilegible o > 2 MB.
    Las entradas identicas a las del log del orquestador (la plantilla) no cuentan como del proyecto."""
    p = os.path.join(ruta, 'cerebro-digital', 'log.md')
    if not os.path.lexists(p):
        return None
    if con_symlink(p, ruta):
        return {'sin_datos': 'log.md es un symlink o una juntura: no se sigue'}
    try:
        t = leer(p)
    except OSError as ex:
        return {'sin_datos': 'log.md no se pudo leer (%s)' % type(ex).__name__}
    titulos = [titulo_seguro(m.group(1)) for m in re.finditer(r'^## (.+)$', t, re.M) if m.group(1).strip() not in de_la_plantilla]
    return titulos[-ULTIMAS_LOG:][::-1]


def leer_decisiones(ruta, mods, ilegibles=None):
    """[(DEC-nnn, titulo)] de los decisiones.md de los modulos. None si no hay ninguno. Uno ilegible o > 2 MB va a
    `ilegibles` (SIN DATOS de ese archivo, se muestra), nunca se calla."""
    ilegibles = [] if ilegibles is None else ilegibles
    archivos = [p for p in (os.path.join(ruta, 'cerebro-digital', m, 'arquitectura', 'decisiones.md') for m in mods) if os.path.lexists(p)]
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


def leer_infra(ruta, mods):
    """Solo existencia, estado y fecha de la ficha de infraestructura de cada modulo (el contenido puede traer secretos: no se lee)."""
    out = []
    for p in [os.path.join(ruta, 'cerebro-digital', m, 'arquitectura', 'infraestructura.md') for m in mods]:
        if not os.path.lexists(p):
            continue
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
                estado = una_linea(e.group(1), 10 ** 6) if e else '?'
                fecha = una_linea(f.group(1), 10 ** 6) if f else '?'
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


def estado_de(p, umbral_def, tl, hu=None, de_la_plantilla=frozenset()):
    ruta = p.get('ruta', '')
    e = {'alias': p['alias'], 'ruta': ruta}
    if not ruta or es_red(ruta) or not os.path.isdir(ruta) or not os.path.isdir(os.path.join(ruta, 'cerebro-digital')):
        e['sin_datos'] = 'la ruta no existe, es de red o no tiene cerebro-digital/'
        return e
    if enlace(os.path.join(ruta, 'cerebro-digital')):
        e['sin_datos'] = 'cerebro-digital/ es un symlink o una juntura: no se sigue'
        return e
    mods, motivo = alcance(ruta, p.get('modulos'))
    if motivo:
        e['sin_datos'] = motivo
        return e
    e['modulos'] = mods
    e['modulos_fijados'] = bool(p.get('modulos'))
    e['excluidas'] = secciones_excluidas(ruta)
    ilegibles = []
    ahora = huella(ruta, mods, ilegibles)
    hu = hu or {}
    if ahora is None:
        e['sin_datos'] = 'no se pudo tomar la huella del cerebro (pasa de %d archivos, o no se lee)' % TOPE_ARCHIVOS
        return e
    vigente = hu.get('version') == HUELLA_VERSION and hu.get('modulos') == mods
    a_recalcular = 'huella' in hu and not vigente     # una huella vieja: no se compara, el conteo arranca de cero
    nuevas, cambiadas, borradas = comparar(hu.get('huella') if vigente else None, ahora, ilegibles)
    umbral = int(p.get('umbral') or umbral_def)
    pendientes = len(nuevas) + len(cambiadas) + len(borradas)
    decs_ilegibles = []
    decs = leer_decisiones(ruta, mods, decs_ilegibles)
    vistas = set(hu.get('decisiones_curadas') or []) if vigente else set()
    e.update({
        'tablero': leer_tablero(ruta, mods, tl),
        'log': leer_log(ruta, de_la_plantilla),
        'decisiones': decs,
        'decisiones_ilegibles': decs_ilegibles,
        'decisiones_nuevas': [d for d in (decs or []) if d[0] not in vistas],
        'infraestructura': leer_infra(ruta, mods),
        'git': leer_git(ruta),
        'huella_id': id_huella(ahora, [d[0] for d in (decs or [])]),
        'conocimiento': {'curado': hu.get('curado') if vigente else None,
                         'a_recalcular': a_recalcular,
                         'curado_anterior': hu.get('curado') if a_recalcular else None,
                         'ilegibles': sorted(ilegibles), 'nuevas': nuevas, 'cambiadas': cambiadas,
                         'borradas': borradas, 'pendientes': pendientes, 'umbral': umbral,
                         'para_curar': (not a_recalcular) and pendientes >= umbral},
    })
    return e


# ------------------------------------------------------------------------------------------------ fichas (orquestador)
def modulo_destino(raiz, reg, pedido):
    """La carpeta cerebro-digital/<modulo>/ del orquestador donde van las fichas: el --modulo, o el guardado en el registro.
    (carpeta, None) o (None, motivo de FRENA). Nunca adivina ni escribe en la plantilla."""
    m = pedido or reg.get('modulo_orquestador')
    if not m:
        return None, ('FRENA: no se sabe en qué módulo del orquestador escribir las fichas. Pasá --modulo <módulo> una vez '
                      '(queda guardado en el registro).')
    if not modulo_valido(m):
        return None, 'FRENA: %s no es un módulo del orquestador que reciba fichas (modulo-ejemplo y configuracion-ia son de la plantilla).' % titulo_seguro(m, 60)
    d = os.path.join(raiz, 'cerebro-digital', m)
    if not os.path.isdir(d) or enlace(d):
        return None, 'FRENA: el módulo %s no existe en el orquestador o es un symlink o una juntura.' % m
    return d, None


def ruta_segura(x, tope=400):
    """Una ruta relativa del proyecto: primero la ruta entera (un secreto puede cruzar una barra), y despues cada componente
    (un email en el nombre de una carpeta tambien cuenta)."""
    s = str(x)
    if sensible(s) or any('/' in m and re.search(r'[0-9]', m) for m in re.findall(r'[A-Za-z0-9+/]{40,}', s)):   # clave tipo base64 que cruza una barra (con digitos)
        return SENSIBLE
    return '/'.join(titulo_seguro(c, tope) for c in s.split('/'))


def _infra_segura(x):
    y = dict(x)
    if 'ficha' in y:
        y['ficha'] = ruta_segura(y['ficha'], 200)
    for k in ('estado', 'fecha'):
        if k in y:
            y[k] = titulo_seguro(y[k], 30)
    return y


def para_mostrar(e):
    """La copia de un estado que se imprime con --json: nombres de archivo, de columna y de carpeta pasan por los detectores."""
    if 'sin_datos' in e:
        return e
    out = dict(e)
    c = dict(e['conocimiento'])
    for k in ('nuevas', 'cambiadas', 'borradas', 'ilegibles'):
        c[k] = [ruta_segura(x, 400) for x in c[k]]
    out['conocimiento'] = c
    if e.get('tablero') and 'sin_datos' not in e['tablero']:
        tb = dict(e['tablero'])
        tb['por_estado'] = {titulo_seguro(k, 60): v for k, v in tb['por_estado'].items()}
        tb['por_grupo'] = {titulo_seguro(k, 60): v for k, v in tb['por_grupo'].items()}
        tb['backlogs'] = [ruta_segura(x, 200) for x in tb['backlogs']]
        out['tablero'] = tb
    out['infraestructura'] = [_infra_segura(x) for x in e['infraestructura']]
    out['decisiones_ilegibles'] = [ruta_segura(x, 300) for x in e.get('decisiones_ilegibles', [])]
    out['modulos'] = [titulo_seguro(m, 80) for m in e.get('modulos', [])]
    return out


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
    origen = 'fijados en el registro' if e.get('modulos_fijados') else 'detectados: carpetas de cerebro-digital/ con .md, sin la plantilla'
    L += ['## Conocimiento (umbral de curación)', '',
          '- Módulos de negocio seguidos: %s (%s)' % (', '.join('`%s`' % titulo_seguro(m, 60) for m in e['modulos']), origen),
          '- Secciones de la plantilla que NO se cuentan (nombre reservado): %s' % (', '.join('`%s`' % x for x in e.get('excluidas', [])) or 'ninguna'),
          '- Última curación: %s' % (c['curado'] or 'nunca')]
    if c['a_recalcular']:
        L.append('- **Huella a recalcular**: es de otra versión o de otro alcance (la de M-106 contaba todo el cerebro); no se compara. '
                 'Su curación anterior (%s) no cuenta para estos módulos.' % (c['curado_anterior'] or 'nunca'))
    L += ['- Fichas nuevas: %d · cambiadas: %d · borradas: %d (umbral: %d)' % (len(c['nuevas']), len(c['cambiadas']), len(c['borradas']), c['umbral']),
          '- Ilegibles (SIN DATOS, no cuentan como borradas): %d' % len(c['ilegibles']),
          '- **%s**' % ('A RECALCULAR: se cura de nuevo con el huella_id de estado (la huella vieja no cuenta)' if c['a_recalcular'] else
                       ('PARA CURAR: se pasa a la skill `portafolio`, que pide el «sí» y delega en `cerebro-curator`' if c['para_curar'] else 'Bajo el umbral: nada para curar todavía')), '']
    for rot, lista in (('Ilegibles', c['ilegibles']), ('Nuevas', c['nuevas']), ('Cambiadas', c['cambiadas']), ('Borradas', c['borradas'])):
        if lista:
            L.append('%s: %s%s' % (rot, ', '.join('`%s`' % ruta_segura(x) for x in lista[:20]), ' (y %d más)' % (len(lista) - 20) if len(lista) > 20 else ''))
    L += ['', '## Tablero', '']
    t = e['tablero']
    if t is None:
        L.append('Sin tablero local (`cerebro-digital/<modulo>/backlog/` de los módulos seguidos): el tablero del proyecto, si tiene, está en otra herramienta.')
    elif 'sin_datos' in t:
        L.append('SIN DATOS: %s.' % t['sin_datos'])
    else:
        L += ['- Tarjetas: %d · bloqueadas: %d' % (t['total'], t['bloqueadas'])]
        if t.get('enlazadas_sin_datos'):
            L.append('- SIN DATOS: %d tarjeta(s) enlazada(s) (symlink o juntura) no se leyeron ni se cuentan' % t['enlazadas_sin_datos'])
        L += ['', '| Estado | Tarjetas |', '|---|---|']
        L += ['| %s | %d |' % (titulo_seguro(k, 40), v) for k, v in t['por_estado'].items()]
        L += ['', 'Por grupo: %s' % (', '.join('%s %d' % kv for kv in t['por_grupo'].items()) or 'ninguna')]
    L += ['', '## Últimas entradas del log (sin las copiadas del template, idénticas a las del log del orquestador)', '']
    if isinstance(e['log'], dict):
        L.append('SIN DATOS: %s.' % e['log']['sin_datos'])
    else:
        L += ['- %s' % x for x in e['log']] if e['log'] else ['Sin entradas: no tiene `cerebro-digital/log.md` o está vacío.']
    L += ['', '## Decisiones', '']
    if e.get('decisiones_ilegibles'):
        L.append('SIN DATOS: no se pudieron leer %s (ilegibles o de más de 2 MB).' % ', '.join('`%s`' % ruta_segura(x) for x in e['decisiones_ilegibles']))
    if e['decisiones'] is None:
        L.append('Sin `arquitectura/decisiones.md` en los módulos seguidos.')
    else:
        L.append('- Total: %d · nuevas desde la última curación: %d' % (len(e['decisiones']), len(e['decisiones_nuevas'])))
        L += ['- %s — %s (nueva)' % d for d in e['decisiones_nuevas']]
    L += ['', '## Infraestructura', '']
    L += [('- `%s` — SIN DATOS: %s' % (titulo_seguro(x['ficha']), x['sin_datos'])) if 'sin_datos' in x else
          '- `%s` — estado %s, actualizada %s (el contenido no se copia)' % (titulo_seguro(x['ficha']), titulo_seguro(x['estado'], 30), titulo_seguro(x['fecha'], 30))
          for x in e['infraestructura']] \
        or ['Sin ficha `arquitectura/infraestructura.md` en los módulos seguidos.']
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
        if c['a_recalcular']:
            conoc = 'A RECALCULAR (%d de %d)' % (c['pendientes'], c['umbral'])
        else:
            conoc = ('PARA CURAR (%d de %d)' if c['para_curar'] else '%d de %d') % (c['pendientes'], c['umbral'])
        L.append('| `%s` | [[%s-estado]] | %s | %s | %s |' % (e['alias'], e['alias'], tt, tb, conoc))
    return '\n'.join(L) + '\n'


def _sin_fecha(t):
    return re.sub(r'^last_updated: .*$', '', t, count=1, flags=re.M)


def escribir(p, texto):
    """Escribe la ficha generada solo si cambio (sin contar la fecha). True si la escribio. Un enlace no se escribe."""
    if enlace(p):   # sin lexists: un enlace se detecta aunque el destino no exista
        raise ErrorEscritura('%s es un symlink o una juntura: no se escribe a traves de el' % os.path.basename(p))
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
    _destino_seguro(p, raiz)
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

    if a.accion in ('estado', 'listar', 'curado', 'quitar'):
        m_h = huellas_motivo(raiz)
        if m_h:
            print('SIN DATOS: %s %s. No se muestra ni se cura el conocimiento hasta arreglarlo a mano (no se reescribe).' % (HUELLAS, m_h))
            return SIN_DATOS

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
        if a.modulo:
            _, motivo = modulo_destino(raiz, reg, a.modulo)
            if motivo:
                print(motivo)
                return FRENA
        if enlace(os.path.abspath(a.ruta)):
            print('FRENA: la carpeta del proyecto es un symlink o una juntura: no se sigue.')
            return FRENA
        ruta = os.path.realpath(os.path.abspath(a.ruta))
        if not os.path.isdir(os.path.join(ruta, 'cerebro-digital')):
            print('FRENA: %s no existe o no tiene cerebro-digital/.' % ruta)
            return FRENA
        if enlace(os.path.join(ruta, 'cerebro-digital')) or enlace(ruta):
            print('FRENA: cerebro-digital/ (o la carpeta del proyecto) es un symlink o una juntura: no se sigue.')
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
        pedidos = a.modulo_seguido or []
        if pedidos:
            if not lista_de_modulos(pedidos) or len(set(pedidos)) != len(pedidos):
                print('FRENA: --modulo-seguido tiene que ser el nombre de una carpeta de negocio, sin repetir. No pueden llamarse como una seccion de la plantilla (arquitectura, configuracion-ia, conocimiento, desarrollo, devops, diseno, modernizacion, modulo-ejemplo, networking, qa, seguridad, tickets).')
                return FRENA
            for m in pedidos:
                if not os.path.isdir(os.path.join(ruta, 'cerebro-digital', m)):
                    print('FRENA: el módulo %s no existe en %s.' % (titulo_seguro(m, 60), os.path.join(ruta, 'cerebro-digital')))
                    return FRENA
        mods, motivo = alcance(ruta, sorted(pedidos) if pedidos else None)
        if motivo:
            print('FRENA: %s no se puede seguir: %s.' % (ruta, motivo))
            return FRENA
        nuevo = {'alias': a.alias, 'ruta': ruta, 'agregado': hoy()}
        if a.umbral is not None:
            nuevo['umbral'] = a.umbral
        if pedidos:
            nuevo['modulos'] = sorted(pedidos)
        reg['proyectos'].append(nuevo)
        reg['proyectos'].sort(key=lambda x: x['alias'])
        if a.modulo:
            reg['modulo_orquestador'] = a.modulo
        guardar_registro(raiz, reg)
        print('OK: %s agregado al portafolio (%s). Módulos de negocio: %s (%s). Secciones de la plantilla que NO se cuentan: %s. '
              'Nunca se curó: el primer `estado` cuenta todo ese conocimiento como nuevo.'
              % (a.alias, ruta, ', '.join(titulo_seguro(m, 60) for m in mods), 'fijados' if pedidos else 'detectados',
                 ', '.join(secciones_excluidas(ruta)) or 'ninguna'))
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
        filas = []
        for x in reg['proyectos']:
            ruta = x.get('ruta', '')
            mods, motivo = alcance(ruta, x.get('modulos')) if os.path.isdir(ruta) else ([], 'la ruta no existe')
            hu = hs.get(x['alias']) or {}
            vigente = not motivo and hu.get('version') == HUELLA_VERSION and hu.get('modulos') == mods
            filas.append({'alias': x['alias'], 'ruta': ruta, 'curado': hu.get('curado') if vigente else None,
                          'a_recalcular': 'huella' in hu and not vigente, 'sin_datos': motivo,
                          'umbral': int(x.get('umbral') or reg['umbral_por_defecto'])})
        if a.json:
            print(json.dumps(filas, ensure_ascii=False, indent=2))
        else:
            for f in filas:
                if f['sin_datos']:
                    estado_txt = 'SIN DATOS (%s)' % f['sin_datos']
                else:
                    estado_txt = f['curado'] or ('a recalcular' if f['a_recalcular'] else 'nunca')
                print('%s\t%s\tcurado: %s\tumbral: %d' % (f['alias'], f['ruta'], estado_txt, f['umbral']))
            if not filas:
                print('Portafolio vacío.')
        return SIN_DATOS if any(f['sin_datos'] for f in filas) else OK

    if a.accion == 'curado':
        x = buscar(reg, a.alias)
        if not x:
            print('SIN DATOS: %s no está en el portafolio.' % a.alias)
            return SIN_DATOS
        if not a.huella:
            print('FRENA: falta --huella <huella_id> (el que mostró estado --json y la persona aprobó).')
            return FRENA
        ruta = x['ruta']
        mods, motivo = alcance(ruta, x.get('modulos')) if os.path.isdir(ruta) else ([], 'la ruta no existe')
        if motivo:
            print('SIN DATOS: %s: %s. La huella no se actualizó.' % (a.alias, motivo))
            return SIN_DATOS
        ilegibles = []
        h = huella(ruta, mods, ilegibles)
        if h is None or ilegibles:
            print('SIN DATOS: no se pudo leer entero el cerebro de %s; la huella no se actualizó.' % a.alias)
            return SIN_DATOS
        decs_ileg = []
        decs = [d[0] for d in (leer_decisiones(ruta, mods, decs_ileg) or [])]
        if decs_ileg:
            print('SIN DATOS: no se pudieron leer las decisiones de %s; la huella no se actualizó.' % a.alias)
            return SIN_DATOS
        if id_huella(h, decs) != a.huella:
            print('FRENA: %s cambió desde el estado que se aprobó (huella %s, ahora %s). Se corre estado de nuevo, se '
                  'muestra y se cura lo nuevo; la huella no se actualizó.' % (a.alias, a.huella, id_huella(h, decs)))
            return FRENA
        hs = cargar_huellas(raiz)
        hs[a.alias] = {'huella': h, 'curado': hoy(), 'decisiones_curadas': decs, 'version': HUELLA_VERSION, 'modulos': mods}
        guardar_huellas(raiz, hs)
        print('OK: huella de %s actualizada (%d fichas de %s, %d decisiones).' % (a.alias, len(h), ', '.join(titulo_seguro(m, 60) for m in mods), len(decs)))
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
    if not a.sin_fichas:
        # el modulo del orquestador se resuelve ANTES de leer nada: sin modulo, no se escribe ni se adivina
        destino, motivo = modulo_destino(raiz, reg, a.modulo)
        if motivo:
            print(motivo)
            return FRENA
        if a.modulo and reg.get('modulo_orquestador') != a.modulo:
            if con_symlink(os.path.join(destino, 'proyectos'), raiz):
                print('FRENA: %s (o una carpeta de su camino) es un symlink o una juntura: no se escribe nada.'
                      % os.path.relpath(os.path.join(destino, 'proyectos'), raiz))
                return FRENA
            reg['modulo_orquestador'] = a.modulo
            guardar_registro(raiz, reg)
            if not a.json:
                print('OK: módulo del orquestador guardado en el registro: %s.' % a.modulo)
    tl = _tablero_local()
    hs = cargar_huellas(raiz)
    plantilla_log = titulos_log(os.path.join(raiz, 'cerebro-digital', 'log.md'))
    estados = [estado_de(p, reg['umbral_por_defecto'], tl, hs.get(p['alias']), plantilla_log) for p in proys]
    # E: con --alias el indice (y el aviso de otros SIN DATOS) se arma releyendo todos; vale tambien con --sin-fichas
    todos = estados if not a.alias else [estado_de(p, reg['umbral_por_defecto'], tl, hs.get(p['alias']), plantilla_log) for p in reg['proyectos']]
    otros_sin_datos = []
    if any('sin_datos' in x for x in todos):
        pedidos = set(x['alias'] for x in estados)
        otros_sin_datos = [x['alias'] for x in todos if 'sin_datos' in x and x['alias'] not in pedidos]
    if not a.sin_fichas:
        carpeta = os.path.join(destino, 'proyectos')
        if con_symlink(carpeta, raiz):
            print('FRENA: %s (o una carpeta de su camino) es un symlink o una juntura: no se escribe nada.' % os.path.relpath(carpeta, raiz))
            return FRENA
        cambiadas = []
        try:
            for e in estados:
                if escribir(os.path.join(carpeta, '%s-estado.md' % e['alias']), ficha(e)):
                    cambiadas.append('%s-estado.md' % e['alias'])
            if escribir(os.path.join(carpeta, 'portafolio-proyectos.md'), indice(todos)):
                cambiadas.append('portafolio-proyectos.md')
            firmar_log(raiz, cambiadas)
        except OSError as ex:
            print('FRENA: no se escribieron las fichas (%s).' % ex)
            return FRENA
    if a.json:
        print(json.dumps([para_mostrar(e) for e in estados], ensure_ascii=False, indent=2))
    else:
        for e in estados:
            if 'sin_datos' in e:
                print('%s: SIN DATOS (%s)' % (e['alias'], e['sin_datos']))
                continue
            c, t = e['conocimiento'], e['tablero']
            tt = 'sin tablero local' if t is None else ('tablero SIN DATOS' if 'sin_datos' in t else '%d tarjetas, %d bloqueadas' % (t['total'], t['bloqueadas']))
            marca = ' -> A RECALCULAR (huella de otra versión)' if c['a_recalcular'] else (' -> PARA CURAR' if c['para_curar'] else '')
            print('%s: %s; %d decisiones nuevas; conocimiento %d de %d%s' % (
                e['alias'], tt, len(e['decisiones_nuevas']), c['pendientes'], c['umbral'], marca))
    if otros_sin_datos:
        print('SIN DATOS en el indice: %s (otros proyectos del portafolio).' % ', '.join(otros_sin_datos))
        return SIN_DATOS
    return SIN_DATOS if any('sin_datos' in e for e in estados) else OK


class _Uso(argparse.ArgumentParser):
    def error(self, message):   # un uso incorrecto es FRENA (1), no SIN DATOS (2)
        print('FRENA: uso incorrecto (%s). Ver el encabezado de bin/portafolio.py.' % message)
        sys.exit(FRENA)


def main():
    ap = _Uso(description='Portafolio: sigue proyectos leyéndolos, nunca escribiendo en ellos.')
    ap.add_argument('accion', choices=('agregar', 'quitar', 'listar', 'estado', 'curado'))
    ap.add_argument('--alias')
    ap.add_argument('--ruta')
    ap.add_argument('--umbral', type=int)
    ap.add_argument('--huella')
    ap.add_argument('--raiz')
    ap.add_argument('--modulo', help='modulo del orquestador donde van las fichas (se guarda en el registro)')
    ap.add_argument('--modulo-seguido', action='append', dest='modulo_seguido',
                    help='modulo de negocio del proyecto seguido (repetible; con agregar)')
    ap.add_argument('--json', action='store_true')
    ap.add_argument('--sin-fichas', action='store_true')
    a = ap.parse_args()
    if a.accion in ('agregar', 'quitar', 'curado') and not a.alias:
        print('FRENA: falta --alias.')
        return FRENA
    if a.accion == 'agregar' and not a.ruta:
        print('FRENA: falta --ruta.')
        return FRENA
    motivo = capacidad_enlaces()
    if motivo:
        print('FRENA: no se pueden detectar las junturas de Windows con este Python (%s). No se lee ningún proyecto.' % motivo)
        return FRENA
    try:
        return accion(a)
    except ErrorEscritura as e:   # un destino del orquestador es un enlace: FRENA con el motivo, nada se escribe
        print('FRENA: %s' % e)
        return FRENA
    except Exception as e:   # nunca una traza: SIN DATOS con el motivo
        print('SIN DATOS: error inesperado (%s: %s).' % (type(e).__name__, e))
        return SIN_DATOS


if __name__ == '__main__':
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.exit(main())
