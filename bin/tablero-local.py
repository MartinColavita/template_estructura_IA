#!/usr/bin/env python3
"""Tablero LOCAL: el backlog como archivos markdown en el Cerebro, sin MCP ni servidor. Para trabajar solo.

    python bin/tablero-local.py crear --tipo Historia --titulo "..." [--padre 3] [--etiqueta reservas] [--cuerpo archivo.md] [--asignado yo]
    python bin/tablero-local.py listar [--tipo Tarea] [--estado New] [--asignado yo] [--json]
    python bin/tablero-local.py ver 12 [--json]
    python bin/tablero-local.py tomar 12 --quien yo   (asigna y pasa a Active; frena si ya es de otro y no esta en New.
        "ejecuta" es una ETIQUETA para filtrar: el script no frena por ella; que un agente no tome lo de una persona es
        convencion de las skills -consultar-backlog, tomar-tarea, desarrollar-asignadas-; la barrera real, M-104.
        --como se acepta por compatibilidad y no tiene efecto)
    python bin/tablero-local.py estado 12 Active|Resolved|Closed|Removed [--confirmado]   (Closed/Removed exigen --confirmado; Resolved tambien, salvo una Tarea con DEC-005 firmada)
    python bin/tablero-local.py comentar 12 --texto "..." | --desde archivo.md|- [--autor yo]   (el comentario conserva sus
        lineas: la primera va en el item y las siguientes, indentadas debajo; `ver` lo muestra igual)
    python bin/tablero-local.py vincular 12 15 [--relacion Related|Parent|Depends]   (Parent frena si es la misma tarjeta o un
        ciclo; Depends = "la 12 depende de la 15": se guarda en la 12 como depende_de, sin tocar la 15; frena si es la misma
        tarjeta o un ciclo; `ver --json` la da en campos.depende_de)
    python bin/tablero-local.py buscar "texto" [--etiqueta x] [--abiertos] [--json]       (deduplicacion por objetivo)
    python bin/tablero-local.py editar 12 --campo titulo|etiqueta|iteracion|asignado|puntos --valor "..." [--confirmado]   (puntos: 1,2,3,5,8,13,20;
        vaciar un campo con valor exige --confirmado)
    python bin/tablero-local.py cuerpo 12 --desde archivo.md|- [--confirmado]   (la descripcion; pisar texto ya escrito
        exige --confirmado; "## Comentarios" no se pisa nunca)
    python bin/tablero-local.py adjuntar 12 --desde captura.png|- [--nombre "x.png"]   (png, jpg, gif, webp o pdf,
        por sus primeros bytes; hasta 5 MB; a backlog/adjuntos/12/, nombre saneado, sin pisar; borrar, no)
    python bin/tablero-local.py config ver|iniciar [--json]                          (M-100: backlog/tablero.json)
    python bin/tablero-local.py config columna-agregar --nombre X --grupo inicial|en_curso|terminal|eliminado [--pide-motivo] [--posicion N]
    python bin/tablero-local.py config columna-renombrar --nombre X --nuevo Y [--confirmado]   (mueve sus tarjetas)
    python bin/tablero-local.py config columna-mover --nombre X --posicion N | columna-grupo --nombre X --grupo g [--confirmado]
    python bin/tablero-local.py config columna-sacar --nombre X [--mover-a Y --confirmado]   (con tarjetas exige los dos)
    python bin/tablero-local.py config nombre --valor "..." | logo --desde img|- | logo --quitar   (PNG/JPEG/WebP por sus bytes, <= 1 MB)
    COLUMNAS (M-100): cada estado tiene su GRUPO y toda barrera mira el grupo: terminal y eliminado exigen --confirmado
    (salvo la columna con cierre_desatendido -Resolved- para una Tarea con DEC-005); una con pide_motivo (Bloqueado)
    exige --motivo y lo deja como comentario; abiertos = inicial o en curso; listar/ver --json dan el "equivalente"
    de Azure por grupo (New, Active, Closed, Removed): un nombre propio nunca se manda tal cual. Sin tablero.json o
    con uno roto: los cinco de siempre, con aviso.
    PROYECTOS (M-103): config proyecto-agregar --nombre X --color C | proyecto-renombrar --nombre X --nuevo Y [--confirmado]
    | proyecto-color --nombre X --color C | proyecto-sacar --nombre X [--mover-a P | --sin-proyecto] [--confirmado].
    Color: un nombre de PALETA (nunca un valor CSS). crear --proyecto X; editar --campo proyecto; listar --proyecto X.
    QUIEN LO HACE (M-103 A): crear --ejecuta <id>; editar --campo ejecuta; listar --ejecuta <id> | --solo-agentes |
    --solo-personas; config ejecutor-agregar --id agente-x --rotulo "..." | ejecutor-rotulo | ejecutor-sacar --id X
    [--mover-a Y | --sin-ejecutor] [--confirmado]. `ejecuta` es una ETIQUETA para filtrar; que un agente no toque lo de una persona es convencion de las skills (M-104).
    VINCULADOS (M-103 B): config vinculado-agregar --nombre tablero-a --ruta <otra carpeta backlog> | vinculado-sacar;
    vincular-externo 12 tablero-a#9 ; desvincular-externo 12 tablero-a#9 --confirmado. El otro tablero SOLO SE LEE.
    crear ... --plantilla : el cuerpo nace con la plantilla del tipo de tablero/plantillas/ (sin las lineas de ayuda);
    crear --tipo Tarea ... --plantilla punta-a-punta : con el esqueleto Markdown de tarea-punta-a-punta.md
    (un valor que empieza con "-" va pegado: --titulo=-algo)
    (un salto de linea en un campo del encabezado, en --quien o en --autor: FRENA sin escribir nada)

Tres estados, nunca dos:  0 = hecho   1 = FRENA (una barrera; se dice cual)   2 = SIN DATOS (no hay tablero o no existe el item)

POR QUE EXISTE. El template nacio con Azure DevOps por MCP. Para un desarrollo personal, o un equipo chico sin
tablero, el mismo pipeline (redactar -> cargar -> tomar -> comentar -> cerrar) funciona sobre archivos: un
work item por archivo en cerebro-digital/<modulo>/backlog/, con frontmatter y un #ID secuencial. Se versiona,
se busca con grep, no gasta tokens y se exporta a cualquier tablero despues. Las skills del pipeline aplican
los MISMOS GATEs (tablero autorizado, dedup, confirmacion, nivel, borrado, tarjeta congelada); este script
solo ejecuta lo que la skill ya confirmo, y pone dos barreras mecanicas: tomar una tarjeta de otro y cerrar
o borrar sin --confirmado.

QUE NO HACE. No decide el tipo, no redacta, no busca duplicados por su cuenta (buscar es la herramienta; el
veredicto es de la skill), no toca otro tablero. Solo biblioteca estandar.
"""

import argparse
import datetime
import glob
import json
import os
import re
import sys

OK, FRENA, SIN_DATOS = 0, 1, 2
TIPOS = ('Epica', 'Feature', 'Historia', 'Tarea', 'Bug', 'Habilitador')
# Los cinco de siempre: los nombres canonicos (los de Azure). Las columnas de un proyecto salen de backlog/tablero.json
# (M-100); cada una tiene su GRUPO y TODA barrera mira el grupo, nunca el nombre.
ESTADOS = ('New', 'Active', 'Resolved', 'Closed', 'Removed')
GRUPOS = ('inicial', 'en_curso', 'terminal', 'eliminado')
EQUIVALENTE = {'inicial': 'New', 'en_curso': 'Active', 'terminal': 'Closed', 'eliminado': 'Removed'}   # pase a Azure
CONFIG = 'tablero.json'
TOPE_LOGO = 1024 * 1024
# Auditoria M-100 (A1, B3): solo letras latinas (con tildes y enie), digitos, un espacio simple entre palabras y - _ .;
# sin espacios al borde (el lector del encabezado los recorta y "Closed " se volveria Closed).
_LETRA = 'A-Za-z0-9ÁÉÍÓÚÜÑáéíóúüñ'
NOMBRE_COLUMNA = re.compile(r'^[%s](?:[%s_.-]| (?=[%s_.-])){0,39}$' % (_LETRA, _LETRA, _LETRA))   # el espacio, solo entre caracteres
TOPE_COLUMNAS = 20
TOPE_CONFIG = 256 * 1024
# M-103: proyectos con color. El color es un NOMBRE de esta paleta fija (la pantalla lo traduce a una clase CSS con su
# valor para cada tema); nunca un valor CSS libre. Los nombres de proyecto pasan por la misma validacion y
# normalizacion que las columnas (premortem M-103, causas 2 y 5).
PALETA = ('azul', 'verde', 'naranja', 'violeta', 'rojo', 'turquesa', 'rosa', 'amarillo', 'gris')
TOPE_PROYECTOS = 30
# M-103 A: QUIEN LO HACE. Campo `ejecuta` de la tarjeta, con un id de esta lista (configurable en tablero.json como
# "ejecutores"). El id empieza con "persona" o con "agente": eso, y solo eso, separa lo que hace una persona de lo que
# hace un agente (--solo-personas / --solo-agentes). Un agente que toma trabajo filtra por --ejecuta agente-<funcion>
# y no toca lo de una persona: CONVENCION de las skills, no barrera (el script no sabe quien lo invoca; ver M-104).
EJECUTORES_DE_FABRICA = (('persona', 'Humano'), ('agente-desarrollo', 'Agente desarrollo'), ('agente-qa', 'Agente QA'),
                         ('agente-arquitectura', 'Agente arquitectura'), ('agente-despliegue', 'Agente despliegue'),
                         ('agente-seguridad', 'Agente seguridad'), ('agente-operacion', 'Agente operacion'),
                         ('agente-documentacion', 'Agente documentacion'))
ID_EJECUTOR = re.compile(r'^(persona|agente)(-[a-z0-9]{1,20}){0,3}$')
TOPE_EJECUTORES = 30
# M-103 B: tableros vinculados. El paraguas SOLO LEE los otros backlogs (nunca escribe ahi).
NOMBRE_VINCULADO = re.compile(r'^[a-z0-9][a-z0-9_-]{0,39}$')
REF_EXTERNA = re.compile(r'^([a-z0-9][a-z0-9_-]{0,39})#([1-9][0-9]{0,8})$')
TOPE_VINCULADOS = 20
TOPE_ARCHIVOS_VINCULADO = 5000             # B7: un backlog vinculado mas grande da SIN DATOS (no se lee)
TOPE_BYTES_VINCULADO = 50 * 1024 * 1024
TOPE_BYTES_PEDIDO = 50 * 1024 * 1024       # 2da auditoria B4: sumados entre todos los vinculados de un pedido
EQUIVALENTES_VALIDOS = {'inicial': ('New',), 'en_curso': ('Active',), 'terminal': ('Resolved', 'Closed'), 'eliminado': ('Removed',)}
GRUPO_DE_FABRICA = {'new': 'inicial', 'active': 'en_curso', 'resolved': 'terminal', 'closed': 'terminal', 'removed': 'eliminado'}


def nfc(n):
    """B6: un nombre en NFD (macOS) pasa a NFC antes de validarlo y de guardarlo."""
    import unicodedata
    return unicodedata.normalize('NFC', n) if isinstance(n, str) else n


def motivo_valido(m):
    """B3: un motivo tiene que tener al menos una letra o un numero (no solo espacios ni caracteres invisibles)."""
    return bool(re.search(r'[^\W_]', m or ''))


def normalizar(n):
    """Para comparar nombres: NFKC + casefold + espacios colapsados."""
    import unicodedata
    return re.sub(r'\s+', ' ', unicodedata.normalize('NFKC', str(n or ''))).strip().casefold()
AVISO_FOTO = ('Aviso: el logo es la imagen del proyecto; no subas fotos de personas (se versiona con el backlog y '
              'se ve en el tablero).')


def ejecutores_de_fabrica():
    return [{'id': i, 'rotulo': r} for i, r in EJECUTORES_DE_FABRICA]


def config_de_siempre():
    """Los cinco estados de siempre (sin archivo de configuracion o con uno roto)."""
    return {'nombre': '', 'logo': '', 'proyectos': [], 'ejecutores': ejecutores_de_fabrica(), 'tableros_vinculados': [], 'columnas': [
        {'nombre': 'New', 'grupo': 'inicial'}, {'nombre': 'Active', 'grupo': 'en_curso'},
        {'nombre': 'Resolved', 'grupo': 'terminal', 'cierre_desatendido': True, 'equivalente': 'Resolved'},
        {'nombre': 'Closed', 'grupo': 'terminal'},
        {'nombre': 'Removed', 'grupo': 'eliminado'}]}


def config_de_fabrica():
    """La que escribe la primera configuracion: los cinco de siempre mas Bloqueado (en curso, con motivo)."""
    c = config_de_siempre()
    c['columnas'].insert(2, {'nombre': 'Bloqueado', 'grupo': 'en_curso', 'pide_motivo': True})
    return c


def problema_nombre_columna(n, que='de la columna'):
    if not isinstance(n, str) or not n.strip():
        return 'el nombre %s esta vacio' % que
    if '\n' in n or '\r' in n:
        return 'el nombre %s trae un salto de linea' % que
    if not NOMBRE_COLUMNA.fullmatch(n):
        return ('el nombre "%s" no vale: hasta 40 caracteres, empieza con letra o numero, solo letras latinas (con '
                'tildes), numeros, un espacio entre palabras y - _ . (sin espacios al borde)' % n[:60])
    return ''


def problema_nombre_proyecto(n):
    """M-103: la misma regla que una columna (reutilizada, no copiada)."""
    return problema_nombre_columna(n, 'del proyecto')


def problema_color(c):
    if not isinstance(c, str) or c not in PALETA:
        return 'el color "%s" no es de la paleta (%s)' % (str(c)[:40], ', '.join(PALETA))
    return ''


def proyecto(c, nombre):
    """El proyecto por su nombre exacto o, si no, por el nombre normalizado (como columna())."""
    for x in c.get('proyectos', []):
        if x['nombre'] == nombre:
            return x
    n = normalizar(nombre)
    for x in c.get('proyectos', []):
        if normalizar(x['nombre']) == n:
            return x
    return None


def problema_id_ejecutor(i):
    if not isinstance(i, str) or not ID_EJECUTOR.fullmatch(i):
        return ('el id de ejecutor "%s" no vale: "persona" o "agente", y despues hasta tres partes -minusculas-o-numeros '
                '(p. ej. agente-desarrollo, persona-diseno)' % str(i)[:40])
    cola = ' '.join(i.split('-')[1:])   # la cola no contradice el prefijo (siglas juntas, como en los rotulos)
    if dice_contrario(tipo_ejecutor(i), cola):
        return 'el id "%s" empieza con %s pero su cola dice lo contrario' % (i, tipo_ejecutor(i))
    return ''


# Palabras que delatan el tipo contrario. AYUDA contra errores de tipeo o de criterio, no una barrera: quien quiera
# enganar al rotulo puede; que un agente no tome lo de una persona es convencion de las skills (M-104).
DE_AGENTE_LARGAS = ('agent', 'robot', 'asistente', 'bot', 'copilot', 'gpt', 'llm')   # tambien dentro de una palabra
DE_AGENTE_CORTAS = ('ia', 'ias', 'ai', 'ais')                                        # solo como palabra o sigla
DE_PERSONA_LARGAS = ('human', 'persona')
DE_PERSONA_CORTAS = ('yo',)


def _plano(s):
    import unicodedata
    return ''.join(ch for ch in unicodedata.normalize('NFD', normalizar(s)) if not unicodedata.combining(ch))


def dice_contrario(tipo, texto):
    """True si el texto (sin tildes, con las siglas juntas: B.O.T, I.A., i-a) dice el tipo contrario a `tipo`."""
    t = _plano(texto)
    siglas = re.sub(r'\b([^\W_])[.\-_\s]+(?=[^\W_]\b)', r'\1', t)
    palabras = set(re.findall(r'[^\W_]+', t)) | set(re.findall(r'[^\W_]+', siglas))
    junto = re.sub(r'[\W_]+', '', t)
    largas, cortas = ((DE_AGENTE_LARGAS, DE_AGENTE_CORTAS) if tipo == 'persona' else
                      (DE_PERSONA_LARGAS, DE_PERSONA_CORTAS) if tipo == 'agente' else ((), ()))
    return any(p in junto for p in largas) or bool(palabras & set(cortas))


def problema_rotulo(ejs, id_, rotulo):
    """B4: el rotulo vale como nombre, es unico (normalizado) y no contradice el tipo: una persona no se rotula
    'agente' y un agente no se rotula 'humano', 'persona' ni 'yo'."""
    p = problema_nombre_columna(rotulo, 'del ejecutor')
    if p:
        return p
    # sin tildes ni puntuacion para comparar ("Desarrollo." = "Desarrollo", "Agénte" = "Agente")
    junto = lambda s: re.sub(r'[\W_]+', '', _plano(s))
    if any(junto(x['rotulo']) == junto(rotulo) and x['id'] != id_ for x in ejs):
        return 'ya hay un ejecutor con el rotulo "%s" (sin distinguir mayusculas, tildes ni puntuacion)' % rotulo
    if dice_contrario(tipo_ejecutor(id_), rotulo):
        return 'el rotulo "%s" dice lo contrario de "%s" (%s)' % (rotulo, id_, tipo_ejecutor(id_))
    return ''


def ejecutor(c, valor):
    """El ejecutor por su id (sin distinguir mayusculas ni espacios), o None."""
    n = normalizar(valor)
    for x in c.get('ejecutores', []):
        if normalizar(x['id']) == n:
            return x
    return None


def tipo_ejecutor(i):
    """'persona' o 'agente' por el prefijo del id ('' si no tiene)."""
    return i.split('-', 1)[0] if isinstance(i, str) and ID_EJECUTOR.fullmatch(i) else ''


def quien_de(c, valor):
    """(id canonico, tipo, rotulo) del `ejecuta` de una tarjeta. Uno que la lista no tiene (escrito a mano): tipo
    'desconocido' (B6: nunca se muestra como persona ni como agente)."""
    if not valor:
        return '', '', ''
    x = ejecutor(c, valor)
    if not x:
        return valor, 'desconocido', ''
    return x['id'], tipo_ejecutor(x['id']), x['rotulo']


def proyecto_canonico(c, valor):
    """B5: el nombre canonico del proyecto (el de la configuracion) o el valor tal cual si no lo tiene."""
    x = proyecto(c, valor) if valor else None
    return x['nombre'] if x else (valor or '')


def _tipo_unidad_windows(letra):
    """GetDriveTypeW de 'X:\\' (4 = DRIVE_REMOTE); 0 si no es Windows o no se puede saber."""
    if os.name != 'nt':
        return 0
    try:
        import ctypes
        return ctypes.windll.kernel32.GetDriveTypeW('%s:\\' % letra)
    except (AttributeError, OSError, ValueError):
        return 0


def reparse_redirige(st):
    """True si el lstat es un punto de reanalisis que redirige a otro nombre (bit de name surrogate)."""
    tag = getattr(st, 'st_reparse_tag', 0)
    # ronda 4: ademas, una lista negra explicita: DFS (0x8000000A) y DFSR (0x80000012) llevan a la red
    return bool(tag & 0x20000000) or tag in (0x8000000A, 0x80000012)


def es_ruta_de_red(ruta, tipo_unidad=None):
    """'' si la ruta es local; si no, el motivo. Se mira SIN resolverla (resolver una ruta de red ya abre SMB): prefijos
    \\\\, //, \\??\\ y /??/ (UNC, dispositivo, NT), una unidad de red (GetDriveTypeW = DRIVE_REMOTE) y componentes que son
    puntos de reanalisis (symlink o junction: pueden llevar a la red)."""
    r = str(ruta).replace('/', '\\')
    if r.startswith('\\\\') or r.startswith('\\??\\'):
        return 'es una ruta de red o de dispositivo (UNC, \\\\?\\, \\??\\): no se lee'
    m = re.match(r'^([A-Za-z]):', r)
    if m and (tipo_unidad or _tipo_unidad_windows)(m.group(1).upper()) == 4:
        return 'la unidad %s: es de red: no se lee' % m.group(1).upper()
    if tipo_unidad is None:
        actual = ''
        for parte in [p for p in r.split('\\') if p]:
            # ronda 4: os.path.join (sin doble barra despues de la unidad: "C:\Users", no "C:\\Users")
            actual = os.path.join(actual, parte) if actual else (parte + '\\' if re.fullmatch(r'[A-Za-z]:', parte) else parte)
            if parte in ('.', '..') or not os.path.isabs(actual):
                continue
            try:
                st = os.lstat(actual)
            except OSError:
                break
            # todo tag con el bit de NAME SURROGATE (0x20000000: symlink, junction y otros que redirigen); las carpetas
            # de OneDrive (0x9000xxxx, sin ese bit) son locales y se aceptan (auditoria final B3)
            if os.path.islink(actual) or reparse_redirige(st):
                return 'pasa por un punto de reanalisis (symlink o junction) en %s: no se sigue' % actual
    return ''


def ruta_vinculado(dir_, ruta):
    """(carpeta real, '') o (None, motivo). Una ruta relativa es relativa a la carpeta del backlog paraguas. Solo vale
    una carpeta que existe, se llama backlog y no es el mismo tablero: asi un '..' no puede apuntar a otra cosa."""
    if not isinstance(ruta, str) or not ruta.strip() or len(ruta) > 500 or re.search(r'[\x00-\x1f]', ruta):
        return None, 'la ruta esta vacia, es muy larga o trae caracteres de control'
    # Auditoria M-103 M1: una ruta de red (UNC, \\?\, \\?\UNC\, \\.\ o //host) no se toca NI PARA LEERLA: resolverla
    # abre una conexion SMB (lenta y con posible fuga NTLM desde un tablero.json versionado). Se mira ANTES de realpath.
    for r_ in (ruta, ruta if os.path.isabs(ruta) else os.path.join(dir_, ruta)):
        motivo = es_ruta_de_red(r_)
        if motivo:
            return None, motivo
    p = os.path.realpath(ruta if os.path.isabs(ruta) else os.path.join(dir_, ruta))
    if p.replace('/', '\\').startswith('\\\\'):   # 2da auditoria B1: resuelta, tampoco puede ser de red
        return None, 'resuelve a una ruta de red: no se lee'
    if not os.path.isdir(p):
        return None, 'la carpeta %s no existe' % p
    if os.path.basename(p).lower() != 'backlog':
        return None, '%s no es una carpeta backlog' % p
    if os.path.normcase(p) == os.path.normcase(os.path.realpath(dir_)):
        return None, 'es el mismo tablero'
    return p, ''


def _leer_vinculado(p, cache):
    """(todos, conf) del otro backlog, una vez por pedido (cache) y con tope de archivos y bytes (B7); o un motivo."""
    if cache is not None and p in cache:
        return cache[p]
    todos_ = glob.glob(os.path.join(p, '[0-9]*.md'))
    leidos = cache.get('\0bytes', 0) if cache is not None else 0
    r = None
    if len(todos_) > TOPE_ARCHIVOS_VINCULADO:   # final B6: se cuenta ANTES de filtrar (una carpeta tambien cuenta)
        r = 'pasa el tope de %d tarjetas: no se lee' % TOPE_ARCHIVOS_VINCULADO
    else:
        # final B6: se lee con tope (lo que se lee de verdad, no el tamano anunciado: si un archivo crece, se corta);
        # final B3: un archivo que es punto de reanalisis que redirige (symlink a \\host...) no se abre
        textos, propio = {}, 0
        tope = min(TOPE_BYTES_VINCULADO, TOPE_BYTES_PEDIDO - leidos)
        for f in sorted(todos_):
            try:
                st = os.lstat(f)
            except OSError:
                continue
            if os.path.islink(f) or reparse_redirige(st) or not os.path.isfile(f):
                continue
            with open(f, 'rb') as h:
                datos = h.read(max(0, tope - propio) + 1)
            propio += len(datos)
            if propio > tope:
                r = ('pasa el tope de lectura (%d MB por vinculado, %d MB por pedido entre todos): no se lee'
                     % (TOPE_BYTES_VINCULADO // (1024 * 1024), TOPE_BYTES_PEDIDO // (1024 * 1024)))
                break
            textos[f] = datos.decode('utf-8-sig', 'replace')
        if r is None:
            # ronda 4 MEDIO 3: el tablero.json del vinculado pasa por el mismo control (lstat, symlink, reanalisis que
            # redirige) y cuenta para el tope del pedido
            cj = os.path.join(p, CONFIG)
            try:
                stc = os.lstat(cj)
            except OSError:
                stc = None
            if stc is not None and (os.path.islink(cj) or reparse_redirige(stc)):
                r = 'su %s es un symlink o redirige a otro lado: no se abre' % CONFIG
            elif stc is not None:
                tam_c = min(stc.st_size, TOPE_CONFIG + 1)
                propio += tam_c
                if propio > tope:
                    r = ('pasa el tope de lectura (%d MB por vinculado, %d MB por pedido entre todos): no se lee'
                         % (TOPE_BYTES_VINCULADO // (1024 * 1024), TOPE_BYTES_PEDIDO // (1024 * 1024)))
        if r is None:
            r = (items(p, textos), cargar_config(p)[0])
        if cache is not None:
            cache['\0bytes'] = leidos + propio
    if cache is not None:
        cache[p] = r
    return r


def tarjeta_externa(c, dir_, ref, cache=None):
    """La tarjeta de otro tablero, leida EN VIVO y SOLO LEYENDO: {ref, tablero, id, titulo, estado, grupo, tipo} o, si
    no se puede leer, {ref, sin_datos: motivo}. Nunca escribe ni toma el candado del otro. `cache` (un dict por pedido)
    hace que cada backlog vinculado se lea una sola vez."""
    m = REF_EXTERNA.fullmatch(ref or '')
    if not m:
        return {'ref': ref, 'sin_datos': 'referencia mal formada (tablero#numero)'}
    nombre, n = m.group(1), int(m.group(2))
    v = [x for x in c.get('tableros_vinculados', []) if x['nombre'] == nombre]
    if not v:
        return {'ref': ref, 'tablero': nombre, 'id': n, 'sin_datos': 'el tablero "%s" no esta vinculado en tablero.json' % nombre}
    p, motivo = ruta_vinculado(dir_, v[0]['ruta'])
    if not p:
        return {'ref': ref, 'tablero': nombre, 'id': n, 'sin_datos': motivo}
    try:
        leido = _leer_vinculado(p, cache)
    except (OSError, ValueError) as e:
        return {'ref': ref, 'tablero': nombre, 'id': n, 'sin_datos': 'no se pudo leer (%s)' % type(e).__name__}
    if isinstance(leido, str):
        return {'ref': ref, 'tablero': nombre, 'id': n, 'sin_datos': leido}
    todos, conf_otro = leido
    if n not in todos:
        return {'ref': ref, 'tablero': nombre, 'id': n, 'sin_datos': 'no existe la tarjeta #%d en "%s"' % (n, nombre)}
    d = todos[n][1]
    return {'ref': ref, 'tablero': nombre, 'id': n, 'titulo': d.get('titulo', ''), 'estado': d.get('estado', ''),
            'grupo': grupo_de(conf_otro, d.get('estado', '')), 'tipo': d.get('tipo', '')}


def color_de(c, nombre):
    """El color (nombre de la paleta) del proyecto de una tarjeta; '' si no tiene o si la configuracion no lo tiene."""
    x = proyecto(c, nombre) if nombre else None
    return x['color'] if x and x.get('color') in PALETA else ''


def problema_reservado(nombre, grupo):
    """B3: los cinco de siempre (normalizados) solo pueden estar en su grupo de fabrica."""
    g = GRUPO_DE_FABRICA.get(normalizar(nombre))
    if g and g != grupo:
        return '"%s" es un estado de fabrica del grupo %s: no puede ir en %s' % (nombre, g, grupo)
    return ''


def validar_config(c):
    """'' si la configuracion es valida; si no, el motivo."""
    if not isinstance(c, dict):
        return 'no es un objeto JSON'
    nombre, logo, cols = c.get('nombre', ''), c.get('logo', ''), c.get('columnas')
    if not isinstance(nombre, str) or len(nombre) > 60 or re.search(r'[\x00-\x1f\x7f]', nombre):
        return 'el nombre del tablero no vale (texto de una linea, hasta 60 caracteres)'
    if logo and (not isinstance(logo, str) or not re.fullmatch(r'tablero-logo\.(png|jpg|webp)', logo)):
        return 'el logo no vale (tiene que ser tablero-logo.png, .jpg o .webp, dentro del backlog)'
    if not isinstance(cols, list) or not cols or len(cols) > TOPE_COLUMNAS:
        return 'columnas tiene que ser una lista de 1 a %d columnas' % TOPE_COLUMNAS
    vistos = set()
    for x in cols:
        if not isinstance(x, dict):
            return 'cada columna es un objeto {nombre, grupo}'
        p = problema_nombre_columna(x.get('nombre'))
        if p:
            return p
        if normalizar(x['nombre']) in vistos:
            return 'la columna "%s" esta repetida (sin distinguir mayusculas ni espacios)' % x['nombre']
        vistos.add(normalizar(x['nombre']))
        if x.get('grupo') not in GRUPOS:
            return 'la columna "%s" tiene un grupo que no existe (%s)' % (x['nombre'], ', '.join(GRUPOS))
        p = problema_reservado(x['nombre'], x['grupo'])
        if p:
            return p
        for k in ('pide_motivo', 'cierre_desatendido'):
            if k in x and not isinstance(x[k], bool):
                return '%s de "%s" tiene que ser true o false' % (k, x['nombre'])
        if x.get('cierre_desatendido') and (x['grupo'] != 'terminal' or x.get('equivalente') != 'Resolved'):
            return ('cierre_desatendido va solo en una columna terminal con equivalente Resolved (cerrar como Closed lo '
                    'hace siempre una persona, DEC-005)')
        if x.get('pide_motivo') and x['grupo'] != 'en_curso':
            return 'pide_motivo va solo en una columna en curso ("%s" es %s)' % (x['nombre'], x['grupo'])
        if 'equivalente' in x and x['equivalente'] not in EQUIVALENTES_VALIDOS[x['grupo']]:
            return 'el equivalente de "%s" (%s) no es coherente con su grupo %s (%s)' % (
                x['nombre'], x['equivalente'], x['grupo'], ' o '.join(EQUIVALENTES_VALIDOS[x['grupo']]))
    proys = c.get('proyectos', [])
    if not isinstance(proys, list) or len(proys) > TOPE_PROYECTOS:
        return 'proyectos tiene que ser una lista de hasta %d proyectos' % TOPE_PROYECTOS
    vistos_p = set()
    for x in proys:
        if not isinstance(x, dict) or set(x) - {'nombre', 'color'}:
            return 'cada proyecto es un objeto {nombre, color}'
        p = problema_nombre_proyecto(x.get('nombre')) or problema_color(x.get('color'))
        if p:
            return p
        if normalizar(x['nombre']) in vistos_p:
            return 'el proyecto "%s" esta repetido (sin distinguir mayusculas ni espacios)' % x['nombre']
        vistos_p.add(normalizar(x['nombre']))
    if 'ejecutores' in c:   # M-103 A
        ejs = c['ejecutores']
        if not isinstance(ejs, list) or not ejs or len(ejs) > TOPE_EJECUTORES:
            return 'ejecutores tiene que ser una lista de 1 a %d' % TOPE_EJECUTORES
        vistos_e = set()
        for x in ejs:
            if not isinstance(x, dict) or set(x) - {'id', 'rotulo'}:
                return 'cada ejecutor es un objeto {id, rotulo}'
            p = problema_id_ejecutor(x.get('id')) or (problema_rotulo(ejs, x['id'], x.get('rotulo'))
                                                      if isinstance(x.get('rotulo'), str) else 'el rotulo del ejecutor no vale')
            if p:
                return p
            if x['id'] in vistos_e:
                return 'el ejecutor "%s" esta repetido' % x['id']
            vistos_e.add(x['id'])
        if 'persona' not in vistos_e:
            return 'ejecutores tiene que tener "persona" (lo que hace una persona)'
    vin = c.get('tableros_vinculados', [])   # M-103 B: aca solo la forma; la ruta se resuelve al leer (SIN DATOS)
    if not isinstance(vin, list) or len(vin) > TOPE_VINCULADOS:
        return 'tableros_vinculados tiene que ser una lista de hasta %d' % TOPE_VINCULADOS
    vistos_v = set()
    for x in vin:
        if not isinstance(x, dict) or set(x) - {'nombre', 'ruta'}:
            return 'cada tablero vinculado es un objeto {nombre, ruta}'
        if not isinstance(x.get('nombre'), str) or not NOMBRE_VINCULADO.fullmatch(x['nombre']):
            return 'el nombre de un tablero vinculado va en minusculas, numeros, - o _ (hasta 40, sin espacios)'
        r = x.get('ruta')
        if not isinstance(r, str) or not r.strip() or len(r) > 500 or re.search(r'[\x00-\x1f]', r):
            return 'la ruta del tablero vinculado "%s" no vale' % x['nombre']
        if x['nombre'] in vistos_v:
            return 'el tablero vinculado "%s" esta repetido' % x['nombre']
        vistos_v.add(x['nombre'])
    alias = c.get('alias', {})
    if not isinstance(alias, dict) or len(alias) > 200 or not all(
            isinstance(k, str) and isinstance(v, str) and len(k) <= 80 and len(v) <= 80 for k, v in alias.items()):
        return 'alias tiene que ser un objeto {nombre viejo: nombre nuevo}'
    por_nombre = dict((normalizar(x['nombre']), x) for x in cols)
    for k, v in alias.items():
        if normalizar(v) not in por_nombre:
            return 'el alias "%s" apunta a "%s", que no es una columna' % (k, v)
        if normalizar(k) in por_nombre:
            return 'el alias "%s" es el nombre de una columna actual' % k
        g = GRUPO_DE_FABRICA.get(normalizar(k))
        if g and por_nombre[normalizar(v)]['grupo'] != g:
            return 'el alias "%s" (de fabrica, %s) no puede apuntar a una columna de otro grupo' % (k, g)
    grupos = [x['grupo'] for x in cols]
    if grupos.count('inicial') != 1:
        return 'tiene que haber exactamente un estado inicial (hay %d)' % grupos.count('inicial')
    if not [x for x in cols if x['grupo'] == 'en_curso' and not x.get('pide_motivo')]:
        return 'tiene que haber al menos un estado en curso que no pida motivo (adonde va una tarjeta al tomarla)'
    if 'terminal' not in grupos:
        return 'tiene que haber al menos un estado terminal (si no, no se podria cerrar nada)'
    if sum(1 for x in cols if x.get('cierre_desatendido')) > 1:
        return 'cierre_desatendido va en una sola columna'
    return ''


def cargar_config(dir_):
    """(config, aviso). Sin archivo o con uno roto: los cinco de siempre y un aviso (nunca un tablero sin columnas)."""
    p = os.path.join(dir_, CONFIG)
    if not os.path.isfile(p):
        return config_de_siempre(), ('Sin %s: los cinco estados de siempre. Para columnas propias (Bloqueado viene de '
                                     'fabrica): config iniciar, o el boton Configuracion del tablero visual.' % CONFIG)
    try:
        with open(p, 'rb') as h:
            crudo = h.read(TOPE_CONFIG + 1)
        if len(crudo) > TOPE_CONFIG:
            return config_de_siempre(), '%s pasa de 256 KB: se usan los cinco estados de siempre.' % CONFIG
        c = json.loads(crudo.decode('utf-8-sig'))
    except (OSError, ValueError, RecursionError, MemoryError) as e:   # B1: un JSON hostil no tira el tablero
        return config_de_siempre(), '%s esta roto (%s): se usan los cinco estados de siempre.' % (CONFIG, type(e).__name__)
    motivo = validar_config(c)
    if motivo:
        return config_de_siempre(), '%s no vale (%s): se usan los cinco estados de siempre.' % (CONFIG, motivo)
    c = {'nombre': c.get('nombre', '') or '', 'logo': c.get('logo', '') or '', 'columnas': c['columnas'],
         'alias': c.get('alias', {}) or {}, 'proyectos': c.get('proyectos', []) or [],
         'ejecutores': c.get('ejecutores') or ejecutores_de_fabrica(), 'tableros_vinculados': c.get('tableros_vinculados', []) or []}
    return c, ''


def config_rota(dir_):
    """True si hay un tablero.json que no se puede usar (config no lo pisa: se arregla a mano o se borra)."""
    p = os.path.join(dir_, CONFIG)
    return os.path.isfile(p) and bool(cargar_config(dir_)[1])


def columna(c, nombre):
    """La columna por su nombre exacto o, si no, por el nombre normalizado (A1: "cancelado " es Cancelado)."""
    for x in c['columnas']:
        if x['nombre'] == nombre:
            return x
    n = normalizar(nombre)
    for x in c['columnas']:
        if normalizar(x['nombre']) == n:
            return x
    return None


def columna_o_alias(c, estado):
    """La columna de un estado, siguiendo los alias que dejan renombrar y sacar (M2: una tarjeta que quedo con el
    nombre viejo conserva el grupo de la columna a la que iba)."""
    x, vistos = columna(c, estado), set()
    alias = dict((normalizar(k), v) for k, v in (c.get('alias') or {}).items())
    while not x and normalizar(estado) in alias and normalizar(estado) not in vistos:
        vistos.add(normalizar(estado))
        estado = alias[normalizar(estado)]
        x = columna(c, estado)
    return x


def grupo_de(c, estado):
    """El grupo de un estado. Uno que la configuracion no tiene (huerfano): el de su alias; si no, el de los cinco de
    siempre si es uno de ellos; si no, en curso (sigue abierto: nada se da por cerrado sin que lo diga la configuracion)."""
    x = columna_o_alias(c, estado)
    if x:
        return x['grupo']
    base = columna(config_de_siempre(), estado)
    # M2c: una huerfana que no es de fabrica (p. ej. tablero.json roto por un merge) es DESCONOCIDA: ni abierta ni
    # cerrada, sin equivalente para Azure, y no se escribe sobre ella hasta arreglar la configuracion
    return base['grupo'] if base else 'desconocido'


def equivalente_de(c, estado):
    """El estado de Azure: el equivalente propio de la columna (B6) o, si no tiene, el de su grupo."""
    x = columna_o_alias(c, estado) or columna(config_de_siempre(), estado)
    if x and x.get('equivalente'):
        return x['equivalente']
    return EQUIVALENTE.get(grupo_de(c, estado))   # desconocido: None (el pase a Azure da SIN DATOS)


def modo_equipo(dir_):
    """True si DEC-006 (del modulo del tablero) dice modo equipo: ahi vale la tarjeta congelada (M1)."""
    p = os.path.join(os.path.dirname(dir_), 'arquitectura', 'decisiones.md')
    try:
        with open(p, encoding='utf-8-sig') as h:
            t = h.read()
    except OSError:
        return False
    sec = re.split(r'\r?\n## ', t.split('## DEC-006', 1)[1], maxsplit=1)[0] if '## DEC-006' in t else ''
    return bool(re.search(r'Confirmado al instanciar \([^)]*\): modo equipo', sec))


def proceso_vivo(pid):
    """True si el proceso existe, False si seguro no existe, None si no se puede saber (decide la antiguedad).
    En Windows NO se usa os.kill (con una senal termina el proceso): OpenProcess."""
    if not isinstance(pid, int) or not 1 <= pid <= 2 ** 32 - 1:
        return None
    if pid == os.getpid():
        return True
    if os.name == 'nt':
        import ctypes
        try:
            k = ctypes.WinDLL('kernel32', use_last_error=True)
            k.OpenProcess.restype = ctypes.c_void_p
            h = k.OpenProcess(0x1000, False, ctypes.c_ulong(pid))   # PROCESS_QUERY_LIMITED_INFORMATION
        except (ctypes.ArgumentError, OverflowError, ValueError, OSError):
            return None
        if not h:
            err = ctypes.get_last_error()
            if err == 5:     # ERROR_ACCESS_DENIED: existe, de otro usuario
                return True
            if err == 87:    # ERROR_INVALID_PARAMETER: no existe
                return False
            return None
        try:
            codigo = ctypes.c_ulong()
            k.GetExitCodeProcess(ctypes.c_void_p(h), ctypes.byref(codigo))
            return codigo.value == 259   # STILL_ACTIVE
        finally:
            k.CloseHandle(ctypes.c_void_p(h))
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except (OSError, OverflowError, ValueError):
        return None


class Candado:
    """M3: leer-modificar-escribir la configuracion de a uno (tablero.json.lock con O_EXCL; uno viejo se limpia)."""
    def __init__(self, dir_, espera=20.0, viejo=60.0):
        self.p, self.espera, self.viejo, self.fd = os.path.join(dir_, CONFIG + '.lock'), espera, viejo, None

    def __enter__(self):
        import time
        os.makedirs(os.path.dirname(self.p), exist_ok=True)
        fin = time.time() + self.espera
        while True:
            try:
                self.fd = os.open(self.p, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                os.write(self.fd, str(os.getpid()).encode('ascii'))   # B4: el PID, para saber si sigue vivo
                return self
            except FileExistsError:
                try:
                    with open(self.p, encoding='ascii', errors='replace') as h:
                        pid = h.read(20).strip()
                    edad = time.time() - os.path.getmtime(self.p)
                    invalido = bool(pid) and not (pid.isdigit() and len(pid) <= 10 and int(pid) >= 1)
                    viejo = edad > (5.0 if invalido else self.viejo)   # primero la antiguedad; basura: 5 s (vacio: el tope)
                    muerto = pid.isdigit() and len(pid) <= 10 and proceso_vivo(int(pid)) is False
                    if viejo or muerto:
                        # LIMITE (B2c): el rename a un nombre unico achica la ventana, pero NO la cierra: entre leer
                        # el PID y renombrar, otro puede haber liberado y tomado un candado nuevo, y este lo borraria.
                        # Hace falta que dos procesos limpien el mismo candado muerto en el mismo instante; el peor
                        # caso son dos escrituras de configuracion simultaneas (el riesgo de M3, no un daño nuevo).
                        aparte = '%s.viejo-%d-%d' % (self.p, os.getpid(), int(time.time() * 1000))
                        os.replace(self.p, aparte)
                        os.remove(aparte)
                        continue
                except OSError:
                    pass
                if time.time() > fin:
                    raise RuntimeError('la configuracion esta tomada por otra escritura (%s)' % self.p)
                time.sleep(0.05)

    def __exit__(self, *a):
        os.close(self.fd)
        try:
            os.remove(self.p)
        except OSError:
            pass


def inicial(c):
    return [x['nombre'] for x in c['columnas'] if x['grupo'] == 'inicial'][0]


def en_curso(c):
    """La columna a la que va una tarjeta al tomarla: la primera en curso que no pide motivo."""
    sin = [x for x in c['columnas'] if x['grupo'] == 'en_curso' and not x.get('pide_motivo')]
    return sin[0]['nombre'] if sin else None   # B2: nunca a una que pide motivo


def abierta(c, estado):
    return grupo_de(c, estado) in ('inicial', 'en_curso')


def congelada(c, d):
    """La regla de la tarjeta congelada por grupo: en un sprint y fuera del estado inicial. Si aplica (modo equipo) lo
    decide quien llama."""
    return bool(d.get('iteracion')) and grupo_de(c, d.get('estado', '')) != 'inicial'


def nombre_para(c, canonico):
    """El estado local para un estado canonico (New/Active/Resolved/Closed/Removed) que llega de afuera: el mismo
    nombre si la configuracion lo tiene con ese equivalente; si no, la primera columna con ese equivalente (B5: mirado
    con equivalente_de); si no hay ninguna, None (no se cae en otra: quien llama frena)."""
    if canonico == 'Active':
        return en_curso(c)
    cols = [x for x in c['columnas'] if equivalente_de(c, x['nombre']) == canonico]
    exacto = [x for x in cols if normalizar(x['nombre']) == normalizar(canonico)]
    return (exacto or cols)[0]['nombre'] if cols else None


def huerfanas(c, todos):
    """Estados de tarjetas que la configuracion no resuelve (ni por nombre normalizado ni por alias), en orden."""
    out = []
    for _, d, _ in todos.values():
        e = d.get('estado', '')
        if e and not columna_o_alias(c, e) and e not in out:
            out.append(e)
    return out


def columna_de_tarjeta(c, d):
    """A1b: el nombre canonico de la columna en la que se ve una tarjeta (resuelta por nombre normalizado o alias), o
    su estado tal cual si es huerfana."""
    x = columna_o_alias(c, d.get('estado', ''))
    return x['nombre'] if x else d.get('estado', '')


def guardar_bytes(p, datos):
    tmp = '%s.tmp-%d' % (p, os.getpid())
    try:
        with open(tmp, 'wb') as h:
            h.write(datos)
        os.replace(tmp, p)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def texto_config(c):
    return (json.dumps(c, ensure_ascii=False, indent=2) + '\n').encode('utf-8')


def tipo_logo(datos):
    """png, jpg o webp segun los primeros bytes; nada de SVG ni GIF."""
    ext = tipo_adjunto(datos)
    return ext if ext in ('png', 'jpg', 'webp') else None
PUNTOS = ('1', '2', '3', '5', '8', '13', '20')   # la escala Fibonacci de estimar-story-points
PLANTILLAS = {'Epica': 'epica.md', 'Feature': 'caracteristica.md', 'Historia': 'historia-de-usuario.md', 'Tarea': 'tarea.md',
              'Bug': 'bug.md', 'Habilitador': 'habilitador-tecnico.md'}
COMENTARIOS = '## Comentarios'
TOPE_ADJUNTO = 5 * 1024 * 1024


def tipo_adjunto(datos):
    """La extension segun los primeros bytes (no segun el nombre), o None si no es png, jpg, gif, webp ni pdf."""
    if datos.startswith(b'\x89PNG\r\n\x1a\n'):
        return 'png'
    if datos.startswith(b'\xff\xd8\xff'):
        return 'jpg'
    if datos[:6] in (b'GIF87a', b'GIF89a'):
        return 'gif'
    if datos[:4] == b'RIFF' and datos[8:12] == b'WEBP':
        return 'webp'
    if datos.startswith(b'%PDF-'):
        return 'pdf'
    return None


def nombre_adjunto(nombre, ext):
    """Sin rutas ni '..', solo [A-Za-z0-9._-], hasta 80, con la extension del tipo real."""
    base = re.split(r'[\\/]', nombre or '')[-1]
    base = os.path.splitext(base)[0]
    base = re.sub(r'[^A-Za-z0-9._-]+', '-', slug(base) if base else '').strip('.-_')[:80]
    return '%s.%s' % (base or 'adjunto', ext)
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def hoy():
    return datetime.date.today().isoformat()


def slug(s):
    import unicodedata
    s = unicodedata.normalize('NFKD', s.lower().replace('ñ', 'n'))
    s = ''.join(c for c in s if not unicodedata.combining(c))
    s = re.sub(r'[^a-z0-9]+', '-', s).strip('-')
    return s[:50] or 'item'


def tablero(ruta):
    if ruta:
        return os.path.abspath(ruta)
    modulos = [d for d in glob.glob(os.path.join(RAIZ, 'cerebro-digital', '*', 'arquitectura')) if os.path.isdir(d)]
    if len(modulos) != 1:
        return None
    return os.path.join(os.path.dirname(modulos[0]), 'backlog')


def dec005_firmada(dir_tablero):
    """True si DEC-005 (modo desatendido) esta firmada en el decisiones.md del modulo del tablero: es la autorizacion
    escrita que deja pasar a Resolved sin --confirmado. Sin el archivo, o sin firma, False: se pregunta."""
    p = os.path.join(os.path.dirname(dir_tablero), 'arquitectura', 'decisiones.md')
    try:
        with open(p, encoding='utf-8-sig') as h:
            t = h.read()
    except OSError:
        return False
    if re.search(r'Confirmado al instanciar \([^)]*\): modo equipo', t):
        return False   # la columna del modo solo no vale en un proyecto de equipo (DEC-006)
    seccion = t.split('## DEC-005', 1)[1].split('\n## ', 1)[0] if '## DEC-005' in t else ''
    return '**Confirmado para el modo solo (' in seccion


def _dec006_bloquea(p):
    """None si el archivo no existe o no tiene DEC-006; si no, True cuando bloquea la escritura: el tablero esta sin
    asignar, o la linea de Estado no se reconoce (no se puede saber). El template sin instanciar (su marca
    '<se fija al instanciar>') no bloquea: todavia no hay proyecto que haya decidido nada."""
    try:
        with open(p, encoding='utf-8-sig') as h:
            t = h.read()
    except OSError:
        return None
    if '## DEC-006' not in t:
        return None
    seccion = re.split(r'\r?\n## ', t.split('## DEC-006', 1)[1], maxsplit=1)[0]
    if 'tablero sin asignar (se asigna con `bin/asignar-tablero.py`)' in seccion:
        return True
    if '<se fija al instanciar>' in seccion:
        return False
    return '**Confirmado al instanciar (' not in seccion


def tablero_sin_asignar(dir_tablero):
    """True si no se puede escribir porque DEC-006 dice que el tablero esta sin asignar (M-077), o no se puede saber.
    Primero el decisiones.md del modulo dueno de la carpeta; si la carpeta no esta al lado de uno (otra ruta, una
    subcarpeta), falla cerrado: mira los de todos los modulos de cerebro-digital/ y bloquea si alguno bloquea. Un repo
    sin ningun decisiones.md con DEC-006 (una carpeta temporal, una copia minima) no tiene DEC que mirar: no bloquea."""
    propio = _dec006_bloquea(os.path.join(os.path.dirname(dir_tablero), 'arquitectura', 'decisiones.md'))
    if propio is not None:
        return propio
    return any(_dec006_bloquea(p) for p in glob.glob(os.path.join(RAIZ, 'cerebro-digital', '*', 'arquitectura', 'decisiones.md')))


def plantilla_punta_a_punta():
    """El esqueleto Markdown de la Tarea de punta a punta (tablero/plantillas/tarea-punta-a-punta.md, el bloque
    ```markdown que sigue a "**Tarea de punta a punta (Markdown)**"). '' si no esta."""
    try:
        t = leer(os.path.join(RAIZ, 'tablero', 'plantillas', 'tarea-punta-a-punta.md')).replace('\r\n', '\n')
    except OSError:
        return ''
    m = re.search(r'^\*\*Tarea de punta a punta \(Markdown\)\*\*[^\n]*\n```markdown\n', t, re.M)
    fin = t.find('\n```', m.end()) if m else -1
    return t[m.end():fin].strip() + '\n' if m and fin > 0 else ''


def plantilla(tipo):
    """El bloque rellenable de la plantilla del tipo (tablero/plantillas/): desde '## PLANTILLA' o '## Título sugerido'
    hasta el mapa de campos o el ejemplo, sin frontmatter, sin lineas de ayuda ('>') ni comentarios HTML. '' si no esta."""
    try:
        t = leer(os.path.join(RAIZ, 'tablero', 'plantillas', PLANTILLAS[tipo]))
    except (OSError, KeyError):
        return ''
    m = re.search(r'^## (PLANTILLA[^\n]*|Título sugerido)\n', t, re.M)
    if not m:
        return ''
    t = t[m.end() if m.group(1).startswith('PLANTILLA') else m.start():]
    fin = re.search(r'^## (A qué campo|Ejemplo|Campos de Azure)', t, re.M)
    t = t[:fin.start()] if fin else t
    t = re.sub(r'<!--.*?-->', '', t, flags=re.S)
    t = '\n'.join(l for l in t.split('\n') if not l.lstrip().startswith('>'))
    return re.sub(r'\n{3,}', '\n\n', t).strip() + '\n'


def partir(cuerpo):
    """(descripcion, comentarios): los comentarios van desde la ultima '## Comentarios'."""
    if cuerpo.startswith(COMENTARIOS):
        return '', cuerpo
    i = cuerpo.rfind('\n' + COMENTARIOS)
    if i < 0:
        return cuerpo, ''
    return cuerpo[:i + 1], cuerpo[i + 1:]


def descripcion_vacia(desc, d):
    """True si la descripcion no tiene texto propio: vacia, la de crear sin cuerpo, o la plantilla del tipo tal cual."""
    lineas = desc.strip().split('\n')
    if lineas and re.match(r'^# #\d+ ', lineas[0]):
        lineas = lineas[1:]
    resto = '\n'.join(lineas).strip()
    return resto in ('', '<descripcion>', plantilla(d.get('tipo', '')).strip(), plantilla_punta_a_punta().strip())


def leer(p):
    with open(p, 'r', encoding='utf-8-sig', errors='replace') as h:
        return h.read()


def parsear(texto):
    m = re.match(r'---\n(.*?)\n---\n(.*)', texto, re.S)
    if not m:
        return None, texto
    datos = {}
    for l in m.group(1).split('\n'):
        mm = re.match(r'^([a-z_]+):\s*(.*)$', l)
        if mm:
            v = mm.group(2).strip()
            if v.startswith('[') and v.endswith(']'):
                v = [x.strip() for x in v[1:-1].split(',') if x.strip()]
            elif len(v) >= 2 and v[0] == v[-1] and v[0] in '"\'':
                v = v[1:-1]
            datos[mm.group(1)] = v
    return datos, m.group(2)


def serializar(datos, cuerpo):
    orden = ('id', 'tipo', 'estado', 'titulo', 'padre', 'etiqueta', 'proyecto', 'ejecuta', 'asignado', 'iteracion', 'puntos',
             'creado', 'actualizado', 'relaciones', 'depende_de', 'vinculos_externos')
    lineas = ['---']
    for k in orden:
        v = datos.get(k, '')
        if k in ('puntos', 'proyecto', 'ejecuta', 'vinculos_externos', 'depende_de') and not v:   # M-103: sin proyecto, la linea no se escribe (no ensucia el diff)
            continue
        if isinstance(v, list):
            lineas.append('%s: [%s]' % (k, ', '.join(str(x) for x in v)))
        elif k == 'titulo':
            lineas.append('titulo: "%s"' % str(v).replace('"', "'"))
        else:
            lineas.append('%s: %s' % (k, v))
    lineas.append('---')
    return '\n'.join(lineas) + '\n' + cuerpo.lstrip('\n')


def items(dir_, textos=None):
    """Las tarjetas de una carpeta. `textos` ({ruta: texto}) las da ya leidas (el vinculado, con sus topes)."""
    out = {}
    rutas = sorted(textos) if textos is not None else sorted(glob.glob(os.path.join(dir_, '[0-9]*.md')))
    for p in rutas:
        if textos is None and not os.path.isfile(p):   # M-103 2da auditoria B4: una carpeta "9-x.md" no es una tarjeta
            continue
        datos, cuerpo = parsear(textos[p] if textos is not None else leer(p))
        if datos and isinstance(datos.get('id'), str) and datos['id'].isdigit():
            if not isinstance(datos.get('estado', ''), str):   # B2: un estado escrito como lista queda como texto (huerfano)
                datos['estado'] = '[%s]' % ', '.join(str(x) for x in datos['estado'])
            if not isinstance(datos.get('proyecto', ''), str):   # M-103: idem un proyecto escrito como lista
                datos['proyecto'] = '[%s]' % ', '.join(str(x) for x in datos['proyecto'])
            if not isinstance(datos.get('ejecuta', ''), str):
                datos['ejecuta'] = '[%s]' % ', '.join(str(x) for x in datos['ejecuta'])
            ve = datos.get('vinculos_externos', [])
            datos['vinculos_externos'] = [ve] if isinstance(ve, str) and ve else (ve if isinstance(ve, list) else [])
            dd = datos.get('depende_de', [])
            datos['depende_de'] = [dd] if isinstance(dd, str) and dd else (dd if isinstance(dd, list) else [])
            out[int(datos['id'])] = (p, datos, cuerpo)
    return out


def guardar(p, datos, cuerpo):
    """Arma el texto ANTES de tocar el disco y escribe a un temporal en la misma carpeta + os.replace (atomico): un
    error al codificar o al escribir deja la tarjeta como estaba, nunca vacia."""
    datos = dict(datos, actualizado=hoy())
    texto = serializar(datos, cuerpo).encode('utf-8')
    tmp = '%s.tmp-%d' % (p, os.getpid())
    try:
        with open(tmp, 'wb') as h:
            h.write(texto)
        os.replace(tmp, p)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def depende_de_otra(todos, i, objetivo):
    """True si la tarjeta i depende de objetivo, directa o indirectamente (con tope, por si ya hay un ciclo)."""
    vistos, pendientes = set(), [i]
    while pendientes:
        x = pendientes.pop()
        if x == objetivo:
            return True
        if x in vistos or x not in todos:
            continue
        vistos.add(x)
        pendientes.extend(int(y) for y in todos[x][1].get('depende_de') or [] if str(y).isdigit())
    return False


def desciende_de(todos, i, ancestro):
    """True si i es ancestro o desciende de ancestro, recorriendo padres (con tope, por si ya hay un ciclo)."""
    vistos = set()
    while i and i not in vistos:
        if i == ancestro:
            return True
        vistos.add(i)
        padre = str(todos[i][1].get('padre', '')) if i in todos else ''
        i = int(padre) if padre.isdigit() else 0
    return False


def salida(a, d, texto):
    if getattr(a, 'json', False):
        print(json.dumps(d, ensure_ascii=True, indent=1))
    else:
        print(texto)


def vista_config(conf, aviso, todos):
    # A1b: cada tarjeta se cuenta en la columna RESUELTA (nombre normalizado o alias), no por el texto exacto
    donde = [columna_de_tarjeta(conf, d) for _, d, _ in todos.values()]
    cols = [dict(x, equivalente=x.get('equivalente') or EQUIVALENTE.get(x['grupo']), tarjetas=donde.count(x['nombre']))
            for x in conf['columnas']]
    sueltas = huerfanas(conf, todos)
    extra = [{'nombre': e, 'grupo': grupo_de(conf, e), 'equivalente': equivalente_de(conf, e), 'huerfana': True,
              'tarjetas': donde.count(e)} for e in sueltas]
    if sueltas:
        aviso = ((aviso + ' ') if aviso else '') + ('Hay tarjetas en estados que la configuracion no tiene (%s): se '
                                                    'muestran igual; agregalos o move esas tarjetas.' % ', '.join(sueltas))
    # M-103: cada proyecto con su cantidad de tarjetas; los que las tarjetas nombran y la configuracion no tiene, aparte
    de_tarjeta = [d.get('proyecto', '') for _, d, _ in todos.values() if d.get('proyecto')]
    proys = [dict(x, tarjetas=sum(1 for p in de_tarjeta if normalizar(p) == normalizar(x['nombre'])))
             for x in conf.get('proyectos', [])]
    sueltos = sorted(set(p for p in de_tarjeta if not proyecto(conf, p)))
    if sueltos:
        aviso = ((aviso + ' ') if aviso else '') + ('Hay tarjetas con proyectos que la configuracion no tiene (%s): se '
                                                    'muestran sin color; agregalos o cambiales el proyecto.' % ', '.join(sueltos))
    return {'nombre': conf['nombre'], 'logo': conf['logo'], 'columnas': cols, 'columnas_con_huerfanas': cols + extra,
            'aviso': aviso, 'equivalentes': dict(EQUIVALENTE), 'grupos': list(GRUPOS), 'proyectos': proys,
            'proyectos_huerfanos': sueltos, 'paleta': list(PALETA),
            'ejecutores': [dict(x, tipo=tipo_ejecutor(x['id']),
                                tarjetas=sum(1 for _, d, _ in todos.values() if normalizar(d.get('ejecuta', '')) == normalizar(x['id'])))
                           for x in conf.get('ejecutores') or ejecutores_de_fabrica()],
            'tableros_vinculados': [dict(x, tarjetas=sum(1 for _, d, _ in todos.values()
                                                          if any(str(r).split('#')[0] == x['nombre'] for r in d.get('vinculos_externos') or [])))
                                    for x in conf.get('tableros_vinculados', [])]}


def accion_config(a, dir_, todos, conf, aviso):
    """config ver|iniciar|columna-*|nombre|logo. Toda escritura: se arma entera antes de tocar el disco, con temporal
    + os.replace; sacar o renombrar una columna mueve sus tarjetas en el mismo paso."""
    if a.que == 'ver':
        v = vista_config(conf, aviso, todos)
        texto = ['Tablero: %s' % (v['nombre'] or '(sin nombre)'), 'Logo: %s' % (v['logo'] or '(sin logo)')]
        texto += ['  %-20s %-10s -> %-8s %d tarjeta(s)%s' % (x['nombre'], x['grupo'], x['equivalente'], x['tarjetas'],
                                                            ' (pide motivo)' if x.get('pide_motivo') else '')
                  for x in v['columnas_con_huerfanas']]
        texto += ['Proyectos:' if v['proyectos'] else 'Proyectos: (ninguno)']
        texto += ['  %-30s %-9s %d tarjeta(s)' % (x['nombre'], x['color'], x['tarjetas']) for x in v['proyectos']]
        if v['aviso']:
            texto.append('AVISO: ' + v['aviso'])
        salida(a, v, '\n'.join(texto))
        return OK
    # M3: de a una escritura; dentro del candado se relee todo (la configuracion y las tarjetas)
    with Candado(dir_):
        todos = items(dir_) if os.path.isdir(dir_) else {}
        conf, aviso = cargar_config(dir_)
        return _config_escribir(a, dir_, todos, conf, aviso)


def _config_proyecto(a, nuevo, proys, mover_proy):
    """M-103: config proyecto-agregar|proyecto-renombrar|proyecto-color|proyecto-sacar. Arma el cambio sobre `nuevo`
    (y, en mover_proy, adonde van las tarjetas); None si sigue, FRENA si no. Las barreras sobre las tarjetas (congelada,
    confirmacion) las pone _config_escribir con su invariante."""
    def frena(texto):
        print('FRENA -- %s. No se escribio nada.' % texto)
        return FRENA

    def ubicar_p(nombre):
        return proyecto(nuevo, nombre)

    otros = lambda x: [normalizar(y['nombre']) for y in proys if y is not x]
    if a.que == 'proyecto-agregar':
        p = problema_nombre_proyecto(a.nombre) or problema_color(a.color)
        if p:
            return frena(p)
        if normalizar(a.nombre) in otros(None):
            return frena('ya hay un proyecto "%s" (sin distinguir mayusculas)' % a.nombre)
        if len(proys) >= TOPE_PROYECTOS:
            return frena('ya hay %d proyectos (el tope)' % TOPE_PROYECTOS)
        proys.append({'nombre': a.nombre, 'color': a.color})
        return None
    x = ubicar_p(a.nombre)
    if not x:
        return frena('no hay un proyecto "%s" (%s)' % (a.nombre, ', '.join(y['nombre'] for y in proys) or 'ninguno'))
    if a.que == 'proyecto-color':
        p = problema_color(a.color)
        if p:
            return frena(p)
        x['color'] = a.color
        return None
    if a.que == 'proyecto-renombrar':
        p = problema_nombre_proyecto(a.nuevo)
        if p:
            return frena(p)
        if normalizar(a.nuevo) in otros(x):
            return frena('ya hay un proyecto "%s" (sin distinguir mayusculas)' % a.nuevo)
        mover_proy[normalizar(x['nombre'])] = a.nuevo
        x['nombre'] = a.nuevo
        return None
    # proyecto-sacar
    if a.mover_a and a.sin_proyecto:
        return frena('--mover-a y --sin-proyecto no van juntos: elegi uno')
    if a.mover_a:
        dest = ubicar_p(a.mover_a)
        if not dest or dest is x:
            return frena('--mover-a tiene que ser otro proyecto del tablero (%s)'
                         % (', '.join(y['nombre'] for y in proys if y is not x) or 'no hay otro'))
        mover_proy[normalizar(x['nombre'])] = dest['nombre']
    elif a.sin_proyecto:
        mover_proy[normalizar(x['nombre'])] = ''
    else:
        mover_proy[normalizar(x['nombre'])] = None   # sin destino: se decide abajo si tiene tarjetas
    proys.remove(x)
    return None


def _config_ejecutor(a, nuevo, mover_e):
    """M-103 A: config ejecutor-agregar|ejecutor-rotulo|ejecutor-sacar. Como _config_proyecto."""
    def frena(texto):
        print('FRENA -- %s. No se escribio nada.' % texto)
        return FRENA
    ejs = nuevo.setdefault('ejecutores', ejecutores_de_fabrica())
    if a.que == 'ejecutor-agregar':
        p = problema_id_ejecutor(a.id) or problema_rotulo(ejs, a.id, a.rotulo)
        if p:
            return frena(p)
        if ejecutor(nuevo, a.id):
            return frena('ya hay un ejecutor "%s"' % a.id)
        if len(ejs) >= TOPE_EJECUTORES:
            return frena('ya hay %d ejecutores (el tope)' % TOPE_EJECUTORES)
        ejs.append({'id': a.id, 'rotulo': a.rotulo})
        return None
    x = ejecutor(nuevo, a.id)
    if not x:
        return frena('no hay un ejecutor "%s" (%s)' % (a.id, ', '.join(y['id'] for y in ejs)))
    if a.que == 'ejecutor-rotulo':
        p = problema_rotulo(ejs, x['id'], a.rotulo)
        if p:
            return frena(p)
        x['rotulo'] = a.rotulo
        return None
    # ejecutor-sacar
    if x['id'] == 'persona':
        return frena('"persona" no se saca: siempre hay quien haga lo que no hace un agente')
    if a.mover_a and a.sin_ejecutor:
        return frena('--mover-a y --sin-ejecutor no van juntos: elegi uno')
    if a.mover_a:
        dest = ejecutor(nuevo, a.mover_a)
        if not dest or dest is x:
            return frena('--mover-a tiene que ser otro ejecutor (%s)' % ', '.join(y['id'] for y in ejs if y is not x))
        mover_e[normalizar(x['id'])] = dest['id']
    elif a.sin_ejecutor:
        mover_e[normalizar(x['id'])] = ''
    else:
        mover_e[normalizar(x['id'])] = None
    ejs.remove(x)
    return None


def _config_vinculado(a, nuevo, dir_, todos):
    """M-103 B: config vinculado-agregar|vinculado-sacar. Solo la configuracion del paraguas; el otro backlog no se toca."""
    def frena(texto):
        print('FRENA -- %s. No se escribio nada.' % texto)
        return FRENA
    vin = nuevo.setdefault('tableros_vinculados', [])
    if not NOMBRE_VINCULADO.fullmatch(a.nombre or ''):
        return frena('el nombre del tablero vinculado va en minusculas, numeros, - o _ (hasta 40, sin espacios): es el que '
                     'va antes del # en una referencia (p. ej. tablero-a#9)')
    ya = [x for x in vin if x['nombre'] == a.nombre]
    if a.que == 'vinculado-agregar':
        if ya:
            return frena('ya hay un tablero vinculado "%s"' % a.nombre)
        p, motivo = ruta_vinculado(dir_, a.ruta)
        if not p:
            return frena('la ruta no vale: %s (tiene que ser otra carpeta backlog que exista)' % motivo)
        vin.append({'nombre': a.nombre, 'ruta': a.ruta})
        return None
    if not ya:
        return frena('no hay un tablero vinculado "%s"' % a.nombre)
    usan = [i for i, (_, d, _) in sorted(todos.items()) if any(str(r).split('#')[0] == a.nombre for r in d.get('vinculos_externos') or [])]
    if usan:
        return frena('hay tarjetas vinculadas a "%s" (%s): desvincularlas primero (desvincular-externo)'
                     % (a.nombre, ', '.join('#%d' % i for i in usan)))
    vin.remove(ya[0])
    return None


def _config_escribir(a, dir_, todos, conf, aviso):
    p_conf = os.path.join(dir_, CONFIG)
    if config_rota(dir_):
        print('FRENA -- %s esta roto o no vale (%s). No lo piso: volve a la version anterior con git (git checkout -- '
              'backlog/%s, o resolve el conflicto de merge) o arreglalo a mano; mientras, las tarjetas de columnas propias '
              'quedan sin columna y no se escriben. No se escribio nada.' % (CONFIG, aviso, CONFIG))
        return FRENA
    existe = os.path.isfile(p_conf)
    if a.que == 'iniciar':
        if existe:
            print('FRENA -- ya hay %s. No se escribio nada.' % CONFIG)
            return FRENA
        nuevo = config_de_fabrica()
    else:
        nuevo = json.loads(json.dumps(conf if existe else config_de_fabrica()))
    cols = nuevo['columnas']
    proys = nuevo.setdefault('proyectos', [])
    # M-103: por campo de la tarjeta, valor viejo (normalizado) -> valor nuevo ('' = vaciar; None = sin destino todavia)
    mover_campo = {'proyecto': {}, 'ejecuta': {}}
    mover_proy = mover_campo['proyecto']
    mover = {}   # estado viejo -> estado nuevo, para las tarjetas
    comentario = {}   # estado nuevo que pide motivo -> el motivo (B2)
    nombres = lambda: [normalizar(x['nombre']) for x in cols]
    alias = nuevo.setdefault('alias', {})
    equipo = modo_equipo(dir_)

    def congeladas(ids):
        """M1: en modo equipo, mover o recalificar una congelada no se hace ni con confirmacion."""
        c = [i for i in ids if equipo and congelada(conf, todos[i][1])]
        if c:
            print('FRENA -- la columna tiene tarjetas congeladas (#%s: en un sprint y fuera del inicial, modo equipo): solo '
                  'se comentan; esto las moveria o les cambiaria la barrera. No se escribio nada.' % ', #'.join(map(str, c)))
        return bool(c)

    def apodar(viejo, nuevo_):
        """M2: el nombre viejo queda como alias del nuevo (una tarjeta que no llego a moverse conserva su grupo)."""
        for k in list(alias):
            if normalizar(k) == normalizar(nuevo_):
                del alias[k]
            elif normalizar(alias[k]) == normalizar(viejo):
                alias[k] = nuevo_
        destino = columna(nuevo, nuevo_)
        g = GRUPO_DE_FABRICA.get(normalizar(viejo))
        if normalizar(viejo) != normalizar(nuevo_) and not (g and destino and destino['grupo'] != g):
            alias[viejo] = nuevo_   # un nombre de fabrica solo es alias de una columna de su mismo grupo (B1)

    def ubicar(nombre):
        x = columna(nuevo, nombre)
        if not x:
            print('FRENA -- no hay una columna "%s" (%s). No se escribio nada.' % (nombre, ', '.join(c['nombre'] for c in cols)))
        return x

    def en(nombre):
        """A1b: las tarjetas de esa columna, resueltas contra la configuracion vigente (nombre normalizado o alias)."""
        return [i for i, (_, d, _) in sorted(todos.items()) if columna_de_tarjeta(conf, d) == nombre]

    def antes_despues(texto, antes, despues):
        print('FRENA -- %s exige --confirmado (el "si" despues de ver el ANTES y el DESPUES). No se escribio nada.\n'
              'ANTES:   %s\nDESPUES: %s' % (texto, antes, despues))
        return FRENA

    if a.que == 'columna-agregar':
        p = problema_nombre_columna(a.nombre) or problema_reservado(a.nombre, a.grupo)
        if p or normalizar(a.nombre) in nombres():
            print('FRENA -- %s. No se escribio nada.' % (p or 'ya hay una columna "%s" (sin distinguir mayusculas)' % a.nombre))
            return FRENA
        x = {'nombre': a.nombre, 'grupo': a.grupo}
        base = columna(config_de_siempre(), a.nombre)
        if base and base['grupo'] == a.grupo:   # un nombre de fabrica vuelve con su equivalente y su cierre_desatendido
            x.update((k, base[k]) for k in ('equivalente', 'cierre_desatendido') if k in base)
        if a.pide_motivo:
            x['pide_motivo'] = True
        if a.posicion:
            cols.insert(max(0, min(len(cols), a.posicion - 1)), x)
        else:
            ult = max([i for i, c in enumerate(cols) if c['grupo'] == a.grupo] or [len(cols) - 1])
            cols.insert(ult + 1, x)
    elif a.que == 'columna-renombrar':
        x = ubicar(a.nombre)
        if not x:
            return FRENA
        a.nombre = x['nombre']
        p = problema_nombre_columna(a.nuevo) or problema_reservado(a.nuevo, x['grupo'])
        if p or (normalizar(a.nuevo) in nombres() and normalizar(a.nuevo) != normalizar(a.nombre)):
            print('FRENA -- %s. No se escribio nada.' % (p or 'ya hay una columna "%s" (sin distinguir mayusculas)' % a.nuevo))
            return FRENA
        ids = en(a.nombre)
        if congeladas(ids):
            return FRENA
        if ids and not a.confirmado:
            return antes_despues('renombrar "%s" a "%s" mueve %d tarjeta(s) (#%s)' % (a.nombre, a.nuevo, len(ids), ', #'.join(map(str, ids))),
                                 'columna "%s" con %s' % (a.nombre, ', '.join('#%d' % i for i in ids)),
                                 'columna "%s" con %s' % (a.nuevo, ', '.join('#%d' % i for i in ids)))
        x['nombre'] = a.nuevo
        mover[a.nombre] = a.nuevo
        apodar(a.nombre, a.nuevo)
    elif a.que == 'columna-mover':
        x = ubicar(a.nombre)
        if not x:
            return FRENA
        cols.remove(x)
        cols.insert(max(0, min(len(cols), a.posicion - 1)), x)
    elif a.que == 'columna-grupo':
        x = ubicar(a.nombre)
        if not x:
            return FRENA
        if 'inicial' in (x['grupo'], a.grupo) and x['grupo'] != a.grupo:
            print('FRENA -- el estado inicial es uno solo y no cambia de grupo por aca (renombralo si hace falta). '
                  'No se escribio nada.')
            return FRENA
        ids = en(x['nombre'])
        if x['grupo'] != a.grupo and congeladas(ids):
            return FRENA
        p = problema_reservado(x['nombre'], a.grupo)
        if p:
            print('FRENA -- %s. No se escribio nada.' % p)
            return FRENA
        if ids and x['grupo'] != a.grupo and not a.confirmado:
            return antes_despues('cambiar el grupo de "%s" con %d tarjeta(s) cambia sus barreras' % (a.nombre, len(ids)),
                                 '"%s" en %s' % (a.nombre, x['grupo']), '"%s" en %s' % (a.nombre, a.grupo))
        x['grupo'] = a.grupo
        if a.grupo != 'terminal':
            x.pop('cierre_desatendido', None)
        if a.grupo != 'en_curso':
            x.pop('pide_motivo', None)
        if x.get('equivalente') not in EQUIVALENTES_VALIDOS[a.grupo]:
            x.pop('equivalente', None)
    elif a.que == 'columna-sacar':
        x = ubicar(a.nombre)
        if not x:
            return FRENA
        if x['grupo'] == 'inicial':
            print('FRENA -- "%s" es el estado inicial: siempre hay exactamente uno, no se saca. No se escribio nada.' % a.nombre)
            return FRENA
        ids = en(x['nombre'])
        if congeladas(ids):
            return FRENA
        if ids:
            if not a.mover_a:
                print('FRENA -- "%s" tiene %d tarjeta(s) (#%s): deci adonde van con --mover-a <estado> (y --confirmado). '
                      'No se escribio nada.' % (a.nombre, len(ids), ', #'.join(map(str, ids))))
                return FRENA
            dest = columna(nuevo, a.mover_a)
            if not dest or dest is x:
                print('FRENA -- --mover-a tiene que ser otra columna del tablero (%s). No se escribio nada.'
                      % ', '.join(c['nombre'] for c in cols if c is not x))
                return FRENA
            motivo_mover = re.sub(r'\s+', ' ', a.motivo).strip()
            if dest.get('pide_motivo') and not motivo_valido(motivo_mover):
                print('FRENA -- "%s" pide motivo: pasalo con --motivo "..." (queda comentado en cada tarjeta). No se '
                      'escribio nada.' % dest['nombre'])
                return FRENA
            if not a.confirmado:
                return antes_despues('sacar "%s" mueve %d tarjeta(s) a "%s"' % (x['nombre'], len(ids), dest['nombre']),
                                     '%s en "%s"' % (', '.join('#%d' % i for i in ids), x['nombre']),
                                     '%s en "%s"; la columna "%s" ya no existe' % (', '.join('#%d' % i for i in ids), dest['nombre'], x['nombre']))
            mover[x['nombre']] = dest['nombre']
            apodar(x['nombre'], dest['nombre'])
            if dest.get('pide_motivo'):
                comentario[dest['nombre']] = motivo_mover
        cols.remove(x)
        for k in [k for k, v in alias.items() if normalizar(v) == normalizar(x['nombre'])]:
            del alias[k]   # sin tarjetas que ubicar, el alias que apuntaba a la columna sacada ya no sirve
    elif a.que.startswith('proyecto-'):
        r = _config_proyecto(a, nuevo, proys, mover_proy)
        if r is not None:
            return r
    elif a.que.startswith('ejecutor-'):
        r = _config_ejecutor(a, nuevo, mover_campo['ejecuta'])
        if r is not None:
            return r
    elif a.que.startswith('vinculado-'):
        r = _config_vinculado(a, nuevo, dir_, todos)
        if r is not None:
            return r
    elif a.que == 'nombre':
        v = a.valor.strip()
        if len(v) > 60 or re.search(r'[\x00-\x1f\x7f]', v):
            print('FRENA -- el nombre del tablero es una linea de hasta 60 caracteres. No se escribio nada.')
            return FRENA
        nuevo['nombre'] = v
    elif a.que == 'logo':
        if a.quitar == bool(a.desde):
            print('FRENA -- logo va con --desde <imagen> o con --quitar. No se escribio nada.')
            return FRENA
        if a.quitar:
            viejo = nuevo.get('logo')
            nuevo['logo'] = ''
        else:
            if a.desde == '-':
                datos = sys.stdin.buffer.read(TOPE_LOGO + 1)
            else:
                with open(a.desde, 'rb') as h:
                    datos = h.read(TOPE_LOGO + 1)
            if len(datos) > TOPE_LOGO:
                print('FRENA -- el logo pasa de 1 MB. No se escribio nada.')
                return FRENA
            ext = tipo_logo(datos)
            if not ext:
                print('FRENA -- el logo tiene que ser PNG, JPEG o WebP (se mira el contenido, no la extension; SVG no). '
                      'No se escribio nada.')
                return FRENA
            os.makedirs(dir_, exist_ok=True)
            nombre = 'tablero-logo.%s' % ext
            guardar_bytes(os.path.join(dir_, nombre), datos)
            viejo = nuevo.get('logo') if nuevo.get('logo') != nombre else ''
            nuevo['logo'] = nombre
    motivo = validar_config(nuevo)
    if motivo:
        print('FRENA -- la configuracion quedaria invalida: %s. No se escribio nada.' % motivo)
        return FRENA
    if not nuevo.get('alias'):
        nuevo.pop('alias', None)
    if not nuevo.get('proyectos'):
        nuevo.pop('proyectos', None)
    if not nuevo.get('tableros_vinculados'):
        nuevo.pop('tableros_vinculados', None)
    if nuevo.get('ejecutores') == ejecutores_de_fabrica():
        nuevo.pop('ejecutores', None)   # los de fabrica no se escriben (el archivo queda como estaba)
    # M1c: UNA invariante para toda accion de config: se compara tarjeta por tarjeta la columna y el grupo resueltos
    # antes y despues (asi tambien cuenta una huerfana que una columna nueva o renombrada "adopta")
    tocadas = []
    for i, (p, d, cuerpo) in sorted(todos.items()):
        est = d.get('estado', '')
        antes_col, antes_g = columna_de_tarjeta(conf, d), grupo_de(conf, est)
        est2 = mover.get(antes_col, est)
        despues_col, despues_g = columna_de_tarjeta(nuevo, {'estado': est2}), grupo_de(nuevo, est2)
        renombre = a.que == 'columna-renombrar' and antes_col == a.nombre and despues_col == a.nuevo
        cambia_col = not renombre and (normalizar(despues_col) != normalizar(antes_col) or
                                       (columna_o_alias(conf, est) is None) != (columna_o_alias(nuevo, est2) is None))
        antes_eq, despues_eq = equivalente_de(conf, est), equivalente_de(nuevo, est2)
        if cambia_col or antes_g != despues_g or antes_eq != despues_eq:
            tocadas.append((i, antes_col, antes_g, despues_col, despues_g, cambia_col, antes_eq, despues_eq))
    if congeladas([t[0] for t in tocadas]):
        return FRENA
    # M-103: las tarjetas cuyo proyecto cambia (renombrar o sacar) pasan por las mismas barreras que editar el campo:
    # una congelada en modo equipo no se toca, y cambiar el proyecto de tarjetas exige el "si" con ANTES y DESPUES
    # (A: lo mismo para `ejecuta` al sacar un ejecutor)
    campo_tocadas = {}
    for campo, mov in mover_campo.items():
        campo_tocadas[campo] = [i for i, (_, d, _) in sorted(todos.items())
                                if d.get(campo) and normalizar(d[campo]) in mov]
    proy_tocadas = campo_tocadas['proyecto']
    for campo, tocadas_c in campo_tocadas.items():
        mov = mover_campo[campo]
        cong_p = [i for i in tocadas_c if equipo and congelada(conf, todos[i][1])]
        if cong_p:
            print('FRENA -- hay tarjetas congeladas (#%s: en un sprint y fuera del inicial, modo equipo): solo se comentan; '
                  'esto les cambiaria %s. No se escribio nada.' % (', #'.join(map(str, cong_p)), campo))
            return FRENA
        if tocadas_c and mov[normalizar(todos[tocadas_c[0]][1][campo])] is None:
            print('FRENA -- "%s" tiene %d tarjeta(s) (%s): deci adonde van con --mover-a <destino> o %s (y --confirmado). '
                  'No se escribio nada.' % (getattr(a, 'nombre', None) or getattr(a, 'id', ''), len(tocadas_c),
                                            ', '.join('#%d' % i for i in tocadas_c),
                                            '--sin-proyecto' if campo == 'proyecto' else '--sin-ejecutor'))
            return FRENA
        if tocadas_c and not a.confirmado:
            ids_p = ', '.join('#%d' % i for i in tocadas_c)
            viejo_p = todos[tocadas_c[0]][1][campo]
            nuevo_p = mov[normalizar(viejo_p)] or '(vacio)'
            return antes_despues('%s le cambia %s a %d tarjeta(s) (%s)' % (a.que, campo, len(tocadas_c), ids_p),
                                 '%s con %s "%s"' % (ids_p, campo, viejo_p), '%s con %s "%s"' % (ids_p, campo, nuevo_p))
    if a.que == 'iniciar' and motivo_valido(getattr(a, 'motivo', '')):   # BAJO 1: iniciar comenta como sacar
        for t in tocadas:
            if t[5] and (columna(nuevo, t[3]) or {}).get('pide_motivo'):
                comentario[t[3]] = re.sub(r'\s+', ' ', a.motivo).strip()
    adoptadas = set(t[0] for t in tocadas if t[5] and t[3] in comentario)
    sin_motivo = [t for t in tocadas if t[5] and (columna(nuevo, t[3]) or {}).get('pide_motivo') and t[3] not in comentario]
    if sin_motivo:   # primero: el motivo no se saltea con --confirmado
        print('FRENA -- %s quedaria(n) en una columna que pide motivo sin motivo: movelas con  estado <id> <columna> '
              '--motivo "..."  (o sacando la columna con --motivo; en config iniciar, con --motivo "..." --confirmado). '
              'No se escribio nada.'
              % ', '.join('#%d' % t[0] for t in sin_motivo))
        return FRENA
    delicadas = [t for t in tocadas if (t[2] != t[4] and {t[2], t[4]} & {'terminal', 'eliminado', 'desconocido'}) or
                 (t[6] != t[7] and ({t[6], t[7]} & {'Resolved', 'Closed'} or None in (t[6], t[7])))]   # el equivalente tambien
    if delicadas and not a.confirmado:
        return antes_despues('esto cambia el grupo de %d tarjeta(s) que entran o salen de terminal, eliminado o sin '
                             'columna' % len(delicadas),
                             '; '.join('#%d en %s (%s)' % (t[0], t[1], t[2]) for t in delicadas),
                             '; '.join('#%d en %s (%s)' % (t[0], t[3], t[4]) for t in delicadas))
    # todo armado antes de tocar el disco: las tarjetas que se mueven y la configuracion
    cambios = []
    for i, (p, d, cuerpo) in sorted(todos.items()):
        nd, cambia = dict(d), False
        if columna_de_tarjeta(conf, d) in mover or i in adoptadas:
            destino = mover.get(columna_de_tarjeta(conf, d), d.get('estado', ''))
            if destino in comentario:
                if COMENTARIOS not in cuerpo:
                    cuerpo = cuerpo.rstrip('\n') + '\n\n' + COMENTARIOS + '\n'
                cuerpo = cuerpo.rstrip('\n') + '\n- %s (%s): %s: %s\n' % (hoy(), 'config', destino, comentario[destino][:2000])
            nd['estado'], cambia = destino, True
        for campo, tocadas_c in campo_tocadas.items():   # M-103: en el mismo paso, bajo el mismo candado
            if i in tocadas_c:
                nd[campo], cambia = mover_campo[campo][normalizar(d[campo])], True
        if cambia:
            nd['actualizado'] = hoy()
            cambios.append((p, serializar(nd, cuerpo).encode('utf-8')))
    os.makedirs(dir_, exist_ok=True)
    # M2: primero la configuracion (con el alias viejo -> nuevo) y despues las tarjetas: si una tarjeta no llega a
    # escribirse, queda con el nombre viejo y el alias le da el grupo de la columna a la que iba (no se reabre).
    guardar_bytes(p_conf, texto_config(nuevo))
    for p, datos in cambios:
        guardar_bytes(p, datos)
    if a.que == 'logo' and viejo and re.fullmatch(r'tablero-logo\.(png|jpg|webp)', viejo):
        try:
            os.remove(os.path.join(dir_, viejo))
        except OSError:
            pass
    v = vista_config(nuevo, '', items(dir_))
    v['movidas'] = len(cambios)
    if a.que == 'logo' and not a.quitar:
        v['aviso_foto'] = AVISO_FOTO
    salida(a, v, 'configuracion guardada (%s)%s%s' % (a.que, '; %d tarjeta(s) movida(s)' % len(cambios) if cambios else '',
                                                    ('\n' + AVISO_FOTO) if a.que == 'logo' and not a.quitar else ''))
    return OK


def main():
    import contextlib
    with contextlib.ExitStack() as pila:   # el candado de las escrituras se suelta al salir, pase lo que pase
        return _main(pila)


def _main(pila):
    ap = argparse.ArgumentParser(description='Tablero local en archivos markdown.')
    ap.add_argument('--tablero', default='', help='carpeta del backlog; por defecto cerebro-digital/<modulo>/backlog')
    sub = ap.add_subparsers(dest='accion', required=True)
    c = sub.add_parser('crear'); c.add_argument('--tipo', choices=TIPOS, required=True); c.add_argument('--titulo', required=True)
    c.add_argument('--padre', type=int, default=0); c.add_argument('--etiqueta', default=''); c.add_argument('--cuerpo', default='')
    c.add_argument('--asignado', default=''); c.add_argument('--iteracion', default=''); c.add_argument('--json', action='store_true')
    c.add_argument('--plantilla', nargs='?', const='tipo', default='', choices=('tipo', 'punta-a-punta')); c.add_argument('--proyecto', default=''); c.add_argument('--ejecuta', default='')
    l = sub.add_parser('listar'); l.add_argument('--tipo', default=''); l.add_argument('--estado', default=''); l.add_argument('--asignado', default='')
    l.add_argument('--proyecto', default=''); l.add_argument('--ejecuta', default='')
    l.add_argument('--solo-agentes', action='store_true'); l.add_argument('--solo-personas', action='store_true')
    ve = sub.add_parser('vincular-externo'); ve.add_argument('id', type=int); ve.add_argument('ref'); ve.add_argument('--json', action='store_true')
    de = sub.add_parser('desvincular-externo'); de.add_argument('id', type=int); de.add_argument('ref')
    de.add_argument('--confirmado', action='store_true'); de.add_argument('--json', action='store_true'); l.add_argument('--abiertos', action='store_true'); l.add_argument('--json', action='store_true')
    v = sub.add_parser('ver'); v.add_argument('id', type=int); v.add_argument('--json', action='store_true')
    t = sub.add_parser('tomar'); t.add_argument('id', type=int); t.add_argument('--quien', required=True); t.add_argument('--json', action='store_true')
    t.add_argument('--como', default='')   # compatibilidad: sin efecto (ejecuta es etiqueta; M-104)
    e = sub.add_parser('estado'); e.add_argument('id', type=int); e.add_argument('nuevo'); e.add_argument('--confirmado', action='store_true')
    e.add_argument('--como', default='')   # compatibilidad: sin efecto (ejecuta es etiqueta; M-104)
    e.add_argument('--motivo', default=''); e.add_argument('--autor', default='ia'); e.add_argument('--json', action='store_true')
    cf = sub.add_parser('config'); cfs = cf.add_subparsers(dest='que', required=True)
    x = cfs.add_parser('ver'); x.add_argument('--json', action='store_true')
    x = cfs.add_parser('iniciar'); x.add_argument('--json', action='store_true')
    x.add_argument('--motivo', default=''); x.add_argument('--confirmado', action='store_true')   # si adopta tarjetas en Bloqueado
    x = cfs.add_parser('columna-agregar'); x.add_argument('--nombre', required=True); x.add_argument('--grupo', choices=GRUPOS, required=True)
    x.add_argument('--pide-motivo', action='store_true'); x.add_argument('--posicion', type=int, default=0); x.add_argument('--json', action='store_true')
    x.add_argument('--confirmado', action='store_true')   # M1c: si adopta tarjetas huerfanas que entran a terminal o eliminado
    x = cfs.add_parser('columna-renombrar'); x.add_argument('--nombre', required=True); x.add_argument('--nuevo', required=True)
    x.add_argument('--confirmado', action='store_true'); x.add_argument('--json', action='store_true')
    x = cfs.add_parser('columna-mover'); x.add_argument('--nombre', required=True); x.add_argument('--posicion', type=int, required=True); x.add_argument('--json', action='store_true')
    x = cfs.add_parser('columna-grupo'); x.add_argument('--nombre', required=True); x.add_argument('--grupo', choices=GRUPOS, required=True)
    x.add_argument('--confirmado', action='store_true'); x.add_argument('--json', action='store_true')
    x = cfs.add_parser('columna-sacar'); x.add_argument('--nombre', required=True); x.add_argument('--mover-a', default='')
    x.add_argument('--motivo', default=''); x.add_argument('--confirmado', action='store_true'); x.add_argument('--json', action='store_true')
    # M-103: proyectos con color de la paleta (el color se valida adentro, con un FRENA que dice la paleta)
    x = cfs.add_parser('proyecto-agregar'); x.add_argument('--nombre', required=True); x.add_argument('--color', required=True); x.add_argument('--json', action='store_true')
    x = cfs.add_parser('proyecto-renombrar'); x.add_argument('--nombre', required=True); x.add_argument('--nuevo', required=True)
    x.add_argument('--confirmado', action='store_true'); x.add_argument('--json', action='store_true')
    x = cfs.add_parser('proyecto-color'); x.add_argument('--nombre', required=True); x.add_argument('--color', required=True); x.add_argument('--json', action='store_true')
    x = cfs.add_parser('proyecto-sacar'); x.add_argument('--nombre', required=True); x.add_argument('--mover-a', default='')
    x.add_argument('--sin-proyecto', action='store_true'); x.add_argument('--confirmado', action='store_true'); x.add_argument('--json', action='store_true')
    # M-103 A: ejecutores (quien lo hace)
    x = cfs.add_parser('ejecutor-agregar'); x.add_argument('--id', required=True); x.add_argument('--rotulo', required=True); x.add_argument('--json', action='store_true')
    x = cfs.add_parser('ejecutor-rotulo'); x.add_argument('--id', required=True); x.add_argument('--rotulo', required=True); x.add_argument('--json', action='store_true')
    x = cfs.add_parser('ejecutor-sacar'); x.add_argument('--id', required=True); x.add_argument('--mover-a', default='')
    x.add_argument('--sin-ejecutor', action='store_true'); x.add_argument('--confirmado', action='store_true'); x.add_argument('--json', action='store_true')
    # M-103 B: tableros vinculados (el paraguas solo los lee)
    x = cfs.add_parser('vinculado-agregar'); x.add_argument('--nombre', required=True); x.add_argument('--ruta', required=True); x.add_argument('--json', action='store_true')
    x = cfs.add_parser('vinculado-sacar'); x.add_argument('--nombre', required=True); x.add_argument('--json', action='store_true')
    x = cfs.add_parser('nombre'); x.add_argument('--valor', required=True); x.add_argument('--json', action='store_true')
    x = cfs.add_parser('logo'); x.add_argument('--desde', default=''); x.add_argument('--quitar', action='store_true'); x.add_argument('--json', action='store_true')
    co = sub.add_parser('comentar'); co.add_argument('id', type=int); co.add_argument('--texto', default=None); co.add_argument('--desde', default=None); co.add_argument('--autor', default='ia'); co.add_argument('--json', action='store_true')
    vi = sub.add_parser('vincular'); vi.add_argument('id', type=int); vi.add_argument('otro', type=int); vi.add_argument('--relacion', choices=('Related', 'Parent', 'Depends'), default='Related'); vi.add_argument('--json', action='store_true')
    b = sub.add_parser('buscar'); b.add_argument('texto'); b.add_argument('--etiqueta', default=''); b.add_argument('--abiertos', action='store_true'); b.add_argument('--json', action='store_true')
    ed = sub.add_parser('editar'); ed.add_argument('id', type=int); ed.add_argument('--campo', choices=('titulo', 'etiqueta', 'iteracion', 'asignado', 'puntos', 'proyecto', 'ejecuta'), required=True); ed.add_argument('--valor', required=True); ed.add_argument('--confirmado', action='store_true'); ed.add_argument('--json', action='store_true')
    ed.add_argument('--como', default='')   # compatibilidad: sin efecto (ejecuta es etiqueta; M-104)
    aj = sub.add_parser('adjuntar'); aj.add_argument('id', type=int); aj.add_argument('--desde', required=True); aj.add_argument('--nombre', default=''); aj.add_argument('--json', action='store_true')
    cu = sub.add_parser('cuerpo'); cu.add_argument('id', type=int); cu.add_argument('--desde', required=True); cu.add_argument('--confirmado', action='store_true'); cu.add_argument('--json', action='store_true')
    a = ap.parse_args()
    a.confirmado = getattr(a, 'confirmado', False)   # las acciones de config sin la opcion: nunca confirmadas

    # M-074: el encabezado es clave: valor por linea; un salto en un campo inyectaria una clave (p. ej. estado).
    for campo in ('titulo', 'etiqueta', 'asignado', 'iteracion', 'quien', 'valor', 'autor', 'motivo', 'nombre', 'nuevo', 'mover_a',
                  'proyecto', 'color', 'ejecuta', 'rotulo', 'ruta', 'ref', 'id'):
        v = getattr(a, campo, None)
        if isinstance(v, str) and ('\n' in v or '\r' in v):
            print('FRENA -- --%s trae un salto de linea (\\n o \\r): podria inyectar una clave en el encabezado. '
                  'No se escribio nada; pasalo en una sola linea.' % campo)
            return FRENA

    dir_ = tablero(a.tablero)
    if dir_ is None:
        print('SIN DATOS -- no puedo ubicar el tablero: pasa --tablero <carpeta> (hay cero o varios modulos en cerebro-digital/).')
        return SIN_DATOS
    escribe = a.accion in ('crear', 'tomar', 'estado', 'comentar', 'vincular', 'editar', 'cuerpo', 'adjuntar',
                           'vincular-externo', 'desvincular-externo') or (
        a.accion == 'config' and a.que != 'ver')
    if escribe and tablero_sin_asignar(dir_):
        print('FRENA -- DEC-006 dice que el tablero esta sin asignar: no se escribe en ningun tablero, tampoco en el local. '
              'Se asigna con  python -I bin/asignar-tablero.py --tablero local  (vista previa; escribe con --confirmado). '
              'No se escribio nada.')
        return FRENA
    if a.accion not in ('crear', 'config') and not os.path.isdir(dir_):
        print('SIN DATOS -- no existe el tablero %s (se crea con el primer "crear").' % dir_)
        return SIN_DATOS
    if a.accion in ('config', 'crear', 'listar') or (a.accion == 'editar' and a.campo == 'proyecto'):
        for campo in ('nombre', 'nuevo', 'mover_a', 'proyecto', 'valor'):
            if isinstance(getattr(a, campo, None), str):
                setattr(a, campo, nfc(getattr(a, campo)))   # B6: NFD de macOS -> NFC
    if escribe and a.accion != 'config':
        # B4: las escrituras de tarjetas toman el mismo candado que config (no se pisan con un renombrar/sacar);
        # se lee todo DESPUES de tomarlo. config toma el suyo adentro.
        pila.enter_context(Candado(dir_))
    todos = items(dir_) if os.path.isdir(dir_) else {}
    conf, aviso_conf = cargar_config(dir_)

    if a.accion == 'config':
        return accion_config(a, dir_, todos, conf, aviso_conf)

    if a.accion == 'crear':
        os.makedirs(dir_, exist_ok=True)
        if a.padre and a.padre not in todos:
            print('FRENA -- el padre #%d no existe en el tablero.' % a.padre)
            return FRENA
        proy = ''
        if a.proyecto.strip():   # M-103: solo un proyecto de la configuracion, con su nombre canonico
            x = proyecto(conf, a.proyecto)
            if not x:
                print('FRENA -- no hay un proyecto "%s" en el tablero (%s). No se escribio nada.'
                      % (a.proyecto, ', '.join(y['nombre'] for y in conf.get('proyectos', [])) or 'ninguno'))
                return FRENA
            proy = x['nombre']
        quien = ''
        if a.ejecuta.strip():   # M-103 A: solo un ejecutor de la configuracion, con su id canonico
            x = ejecutor(conf, a.ejecuta)
            if not x:
                print('FRENA -- no hay un ejecutor "%s" (%s). No se escribio nada.'
                      % (a.ejecuta, ', '.join(y['id'] for y in conf.get('ejecutores', []))))
                return FRENA
            quien = x['id']
        nid = (max(todos) + 1) if todos else 1
        cuerpo = leer(a.cuerpo) if a.cuerpo else ''
        if a.plantilla == 'punta-a-punta' and (a.tipo != 'Tarea' or not plantilla_punta_a_punta()):
            print('FRENA -- --plantilla punta-a-punta es de una Tarea y necesita el bloque Markdown de '
                  'tablero/plantillas/tarea-punta-a-punta.md. No se escribio nada.')
            return FRENA
        bloque = plantilla_punta_a_punta() if a.plantilla == 'punta-a-punta' else (plantilla(a.tipo) if a.plantilla else '')
        if not cuerpo.strip() and bloque:
            cuerpo = '# #%d %s\n\n%s' % (nid, a.titulo, bloque)
        if not cuerpo.strip():
            cuerpo = '# #%d %s\n\n<descripcion>\n' % (nid, a.titulo)
        if '## Comentarios' not in cuerpo:
            cuerpo = cuerpo.rstrip('\n') + '\n\n## Comentarios\n'
        datos = {'id': nid, 'tipo': a.tipo, 'estado': inicial(conf), 'titulo': a.titulo, 'padre': a.padre or '', 'etiqueta': a.etiqueta,
                 'proyecto': proy, 'ejecuta': quien, 'asignado': a.asignado, 'iteracion': a.iteracion, 'creado': hoy(), 'actualizado': hoy(), 'relaciones': []}
        p = os.path.join(dir_, '%04d-%s.md' % (nid, slug(a.titulo)))
        guardar(p, datos, cuerpo)
        salida(a, {'id': nid, 'archivo': p}, '#%d creado: %s (%s) -> %s' % (nid, a.titulo, a.tipo, os.path.relpath(p, RAIZ) if p.startswith(RAIZ) else p))
        return OK

    if a.accion == 'listar':
        if a.solo_agentes and a.solo_personas:
            print('FRENA -- --solo-agentes y --solo-personas no van juntos.')
            return FRENA
        if a.ejecuta and not ejecutor(conf, a.ejecuta):   # auditoria final B7: como crear y editar
            print('FRENA -- no hay un ejecutor "%s" (%s).' % (a.ejecuta, ', '.join(y['id'] for y in conf.get('ejecutores', []))))
            return FRENA
        filas = []
        for i, (p, d, _) in sorted(todos.items()):
            if a.tipo and d.get('tipo') != a.tipo:
                continue
            if a.estado and d.get('estado') != a.estado:
                continue
            if a.asignado and d.get('asignado') != a.asignado:
                continue
            if a.abiertos and not abierta(conf, d.get('estado', '')):
                continue
            if a.proyecto and normalizar(d.get('proyecto', '')) != normalizar(a.proyecto):   # M-103
                continue
            quien = d.get('ejecuta', '')
            if a.ejecuta and normalizar(quien) != normalizar(a.ejecuta):   # M-103 A
                continue
            tq = quien_de(conf, quien)[1]   # B6: uno fuera de la lista es desconocido, ni agente ni persona
            if (a.solo_agentes and tq != 'agente') or (a.solo_personas and tq != 'persona'):
                continue
            g = grupo_de(conf, d.get('estado', ''))
            filas.append({'id': i, 'tipo': d.get('tipo'), 'estado': d.get('estado'), 'grupo': g, 'equivalente': equivalente_de(conf, d.get('estado', '')),
                          'asignado': d.get('asignado', ''), 'padre': d.get('padre', ''), 'etiqueta': d.get('etiqueta', ''), 'titulo': d.get('titulo', ''),
                          'proyecto': proyecto_canonico(conf, d.get('proyecto', '')), 'color': color_de(conf, d.get('proyecto', '')),
                          'proyecto_desconocido': bool(d.get('proyecto')) and not proyecto(conf, d.get('proyecto', '')),
                          'ejecuta': quien_de(conf, quien)[0], 'ejecuta_tipo': quien_de(conf, quien)[1],
                          'ejecuta_rotulo': quien_de(conf, quien)[2],
                          'vinculos_externos': d.get('vinculos_externos') or []})
        texto = '\n'.join('#%-4d %-11s %-9s %-12s %s' % (f['id'], f['tipo'], f['estado'], (f['asignado'] or '-')[:12], f['titulo']) for f in filas) or '(sin items)'
        salida(a, filas, texto)
        return OK

    if a.accion == 'buscar':
        q = a.texto.lower()
        filas = []
        for i, (p, d, cuerpo) in sorted(todos.items()):
            if a.etiqueta and d.get('etiqueta') != a.etiqueta:
                continue
            if a.abiertos and not abierta(conf, d.get('estado', '')):
                continue
            texto = (d.get('titulo', '') + '\n' + cuerpo).lower()
            if q in texto:
                filas.append({'id': i, 'tipo': d.get('tipo'), 'estado': d.get('estado'), 'titulo': d.get('titulo', ''), 'etiqueta': d.get('etiqueta', '')})
        salida(a, filas, ('\n'.join('#%d %s [%s] %s' % (f['id'], f['tipo'], f['estado'], f['titulo']) for f in filas) or 'ningun item contiene "%s"' % a.texto))
        return OK

    if a.id not in todos:
        print('SIN DATOS -- no existe el item #%d.' % a.id)
        return SIN_DATOS
    p, d, cuerpo = todos[a.id]

    if a.accion == 'ver':
        g = grupo_de(conf, d.get('estado', ''))
        salida(a, {'id': a.id, 'campos': d, 'cuerpo': cuerpo, 'grupo': g, 'equivalente': equivalente_de(conf, d.get('estado', '')),
                   'proyecto': proyecto_canonico(conf, d.get('proyecto', '')), 'color': color_de(conf, d.get('proyecto', '')),
                   'proyecto_desconocido': bool(d.get('proyecto')) and not proyecto(conf, d.get('proyecto', '')),
                   'ejecuta': quien_de(conf, d.get('ejecuta', ''))[0], 'ejecuta_tipo': quien_de(conf, d.get('ejecuta', ''))[1],
                   'ejecuta_rotulo': quien_de(conf, d.get('ejecuta', ''))[2],
                   # M-103 B: las vinculadas de otros tableros, leidas en vivo y solo leyendo (SIN DATOS si no se puede)
                   'externos': (lambda cache: [tarjeta_externa(conf, dir_, str(r), cache)
                                               for r in d.get('vinculos_externos') or []])({})},
               serializar(d, cuerpo))
        return OK
    # M1: en modo equipo, una tarjeta congelada (en un sprint y fuera del inicial) solo se comenta (AGENTS.md)
    if a.accion == 'vincular' and modo_equipo(dir_) and a.otro in todos:
        # M1b: el padre de una congelada no cambia; una relacion toca a las dos (el hijo se vincula desde el hijo)
        tocadas = [a.id] if a.relacion in ('Parent', 'Depends') else [a.id, a.otro]
        cong = [i for i in tocadas if congelada(conf, todos[i][1])]
        if cong:
            print('FRENA -- #%s esta congelada (en un sprint y fuera del inicial, modo equipo): solo admite comentario. '
                  'No se escribio nada.' % ', #'.join(map(str, cong)))
            return FRENA
    if a.accion in ('tomar', 'estado', 'editar', 'cuerpo', 'vincular', 'adjuntar', 'vincular-externo', 'desvincular-externo') and grupo_de(conf, d.get('estado', '')) == 'desconocido':
        print('FRENA -- #%d esta en "%s", que la configuracion no tiene (%s): no se escribe sobre ella hasta arreglar la '
              'configuracion (git checkout -- backlog/%s, o resolver el conflicto). Comentar si se puede. No se escribio nada.'
              % (a.id, d.get('estado'), aviso_conf or 'columna propia que falta', CONFIG))
        return FRENA
    if a.accion in ('tomar', 'estado', 'editar', 'cuerpo', 'adjuntar', 'vincular-externo', 'desvincular-externo') and \
            modo_equipo(dir_) and congelada(conf, d):   # B3c: adjuntar tambien; M-103 B: sus relaciones externas tambien
        print('FRENA -- #%d esta congelada (en el sprint %s y en %s, modo equipo): solo admite comentario; lo que haya '
              'que cambiar va como comentario y lo aplica una persona. No se escribio nada.' % (a.id, d.get('iteracion'), d.get('estado')))
        return FRENA
    if a.accion == 'tomar':
        if d.get('asignado') and d['asignado'] != a.quien and grupo_de(conf, d.get('estado', '')) != 'inicial':
            print('FRENA -- #%d ya la tiene %s y esta en %s: coordinar, no reasignar.' % (a.id, d['asignado'], d.get('estado')))
            return FRENA
        destino = en_curso(conf)
        if not destino:
            print('FRENA -- no hay una columna en curso que no pida motivo. No se escribio nada.')
            return FRENA
        d['asignado'] = a.quien
        d['estado'] = destino
        guardar(p, d, cuerpo)
        salida(a, {'id': a.id, 'asignado': a.quien, 'estado': destino}, '#%d tomada por %s, estado %s' % (a.id, a.quien, destino))
        return OK
    if a.accion == 'estado':
        col = columna(conf, a.nuevo)
        if not col:
            print('FRENA -- "%s" no es un estado de este tablero (%s). No se escribio nada.'
                  % (a.nuevo, ', '.join(x['nombre'] for x in conf['columnas'])))
            return FRENA
        a.nuevo = col['nombre']   # A1: siempre el nombre canonico de la columna
        g = col['grupo']
        if g == 'eliminado' and not a.confirmado:
            print('FRENA -- pasar #%d a %s es borrar (grupo eliminado): exige --confirmado (el "si" de la persona).' % (a.id, a.nuevo))
            return FRENA
        if g == 'terminal' and not a.confirmado and not (
                col.get('cierre_desatendido') and equivalente_de(conf, col['nombre']) == 'Resolved' and  # M2: nunca Closed
                d.get('tipo') == 'Tarea' and dec005_firmada(dir_)):
            print('FRENA -- pasar #%d a %s es cerrar (grupo terminal): exige --confirmado%s.' % (
                a.id, a.nuevo, ', salvo una Tarea con DEC-005 (modo desatendido) firmada en arquitectura/decisiones.md'
                if col.get('cierre_desatendido') else ' (el "si" de la persona)'))
            return FRENA
        motivo = re.sub(r'\s+', ' ', a.motivo).strip()
        if col.get('pide_motivo') and not motivo_valido(motivo):
            print('FRENA -- pasar #%d a %s exige --motivo "..." (queda como comentario). No se escribio nada.' % (a.id, a.nuevo))
            return FRENA
        anterior = d.get('estado')
        d['estado'] = a.nuevo
        if motivo:
            if COMENTARIOS not in cuerpo:
                cuerpo = cuerpo.rstrip('\n') + '\n\n' + COMENTARIOS + '\n'
            cuerpo = cuerpo.rstrip('\n') + '\n- %s (%s): %s: %s\n' % (hoy(), a.autor, a.nuevo, motivo[:2000])
        guardar(p, d, cuerpo)   # estado y motivo en la misma escritura
        salida(a, {'id': a.id, 'antes': anterior, 'ahora': a.nuevo, 'grupo': g}, '#%d: %s -> %s' % (a.id, anterior, a.nuevo))
        return OK
    if a.accion == 'comentar':
        if (a.texto is None) == (a.desde is None):
            print('FRENA -- comentar pide el texto con --texto "..." o con --desde archivo|- (uno solo). No se escribio nada.')
            return FRENA
        if a.desde is not None:
            try:
                crudo = sys.stdin.buffer.read().decode('utf-8-sig', 'replace') if a.desde == '-' else leer(a.desde)
            except OSError as e:
                print('SIN DATOS -- no pude leer %s (%s). No se escribio nada.' % (a.desde, type(e).__name__))
                return SIN_DATOS
        else:
            crudo = a.texto
        # El comentario conserva sus lineas: la primera va en el item y las siguientes, indentadas debajo (una linea
        # indentada nunca es un "## Comentarios" ni otro item: no rompe la seccion). Una linea en blanco queda en blanco.
        lineas_c = crudo.replace('\r\n', '\n').replace('\r', '\n').strip().split('\n')
        linea = '- %s (%s): %s' % (hoy(), a.autor, lineas_c[0].rstrip())
        linea += ''.join('\n' + (('  ' + l.rstrip()) if l.strip() else '') for l in lineas_c[1:])
        if '## Comentarios' not in cuerpo:
            cuerpo = cuerpo.rstrip('\n') + '\n\n## Comentarios\n'
        cuerpo = cuerpo.rstrip('\n') + '\n' + linea + '\n'
        guardar(p, d, cuerpo)
        salida(a, {'id': a.id, 'comentario': linea}, '#%d comentada: %s' % (a.id, linea))
        return OK
    if a.accion == 'vincular':
        if a.otro not in todos:
            print('SIN DATOS -- no existe el item #%d.' % a.otro)
            return SIN_DATOS
        if a.relacion == 'Parent':
            if desciende_de(todos, a.otro, a.id):
                print('FRENA -- #%d no puede ser padre de #%d: %s. No se escribio nada.' % (
                    a.otro, a.id, 'es la misma tarjeta' if a.otro == a.id else 'desciende de ella (seria un ciclo)'))
                return FRENA
            d['padre'] = a.otro
        elif a.relacion == 'Depends':
            # "a.id depende de a.otro": dirigida, se guarda solo en a.id (como el padre) y sin ciclos
            if a.otro == a.id or depende_de_otra(todos, a.otro, a.id):
                print('FRENA -- #%d no puede depender de #%d: %s. No se escribio nada.' % (
                    a.id, a.otro, 'es la misma tarjeta' if a.otro == a.id else 'ya depende de ella (seria un ciclo)'))
                return FRENA
            dep = [str(x) for x in d.get('depende_de') or []]
            if str(a.otro) not in dep:
                dep.append(str(a.otro))
            d['depende_de'] = dep
        else:
            rel = d.get('relaciones') or []
            if str(a.otro) not in [str(x) for x in rel]:
                rel.append(a.otro)
            d['relaciones'] = rel
            p2, d2, c2 = todos[a.otro]
            rel2 = d2.get('relaciones') or []
            if str(a.id) not in [str(x) for x in rel2]:
                rel2.append(a.id)
                d2['relaciones'] = rel2
                guardar(p2, d2, c2)
        guardar(p, d, cuerpo)
        salida(a, {'id': a.id, 'otro': a.otro, 'relacion': a.relacion}, '#%d %s #%d' % (a.id, a.relacion, a.otro))
        return OK
    if a.accion in ('vincular-externo', 'desvincular-externo'):
        # M-103 B: se escribe SOLO en esta tarjeta (del paraguas); la del otro tablero solo se lee
        ref = a.ref.strip()
        if not REF_EXTERNA.fullmatch(ref):
            print('FRENA -- la referencia "%s" no vale: <tablero>#<numero> (p. ej. tablero-a#9). No se escribio nada.' % ref[:60])
            return FRENA
        actuales = [str(r) for r in d.get('vinculos_externos') or []]
        if a.accion == 'desvincular-externo':
            if ref not in actuales:
                print('SIN DATOS -- #%d no esta vinculada a %s.' % (a.id, ref))
                return SIN_DATOS
            if not a.confirmado:
                print('FRENA -- desvincular #%d de %s saca una relacion: exige --confirmado. No se escribio nada.\n'
                      'ANTES:   %s\nDESPUES: %s' % (a.id, ref, ', '.join(actuales), ', '.join(r for r in actuales if r != ref) or '(ninguna)'))
                return FRENA
            d['vinculos_externos'] = [r for r in actuales if r != ref]
        else:
            if not [x for x in conf.get('tableros_vinculados', []) if x['nombre'] == ref.split('#')[0]]:
                print('FRENA -- el tablero "%s" no esta vinculado (config vinculado-agregar). No se escribio nada.' % ref.split('#')[0])
                return FRENA
            ext = tarjeta_externa(conf, dir_, ref)
            if ext.get('sin_datos'):
                print('SIN DATOS -- %s: %s. No se escribio nada.' % (ref, ext['sin_datos']))
                return SIN_DATOS
            if ref not in actuales:
                actuales.append(ref)
            d['vinculos_externos'] = actuales
        guardar(p, d, cuerpo)
        salida(a, {'id': a.id, 'vinculos_externos': d['vinculos_externos']},
               '#%d vinculos externos: %s' % (a.id, ', '.join(d['vinculos_externos']) or '(ninguno)'))
        return OK
    if a.accion == 'adjuntar':
        if a.desde == '-':
            datos_ = sys.stdin.buffer.read(TOPE_ADJUNTO + 1)
        else:
            with open(a.desde, 'rb') as h:
                datos_ = h.read(TOPE_ADJUNTO + 1)
        if len(datos_) > TOPE_ADJUNTO:
            print('FRENA -- el adjunto pasa de 5 MB. No se escribio nada.')
            return FRENA
        ext = tipo_adjunto(datos_)
        if not ext:
            print('FRENA -- tipo no admitido: solo png, jpg, gif, webp o pdf (se mira el contenido, no la extension). '
                  'No se escribio nada.')
            return FRENA
        carpeta = os.path.join(dir_, 'adjuntos', str(a.id))
        os.makedirs(carpeta, exist_ok=True)
        nombre = nombre_adjunto(a.nombre or (os.path.basename(a.desde) if a.desde != '-' else ''), ext)
        # El nombre se reserva de forma atomica (O_EXCL): dos subidas simultaneas con el mismo nombre nunca se pisan;
        # la que pierde pasa al siguiente -N. Si la escritura falla, se borra lo reservado (nunca queda a medias).
        base, n = nombre[:-len(ext) - 1], 1
        while True:
            destino = os.path.join(carpeta, nombre)
            try:
                fd = os.open(destino, os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, 'O_BINARY', 0), 0o644)
                break
            except FileExistsError:
                n += 1
                nombre = '%s-%d.%s' % (base, n, ext)
                if n > 10000:
                    print('FRENA -- demasiados adjuntos con ese nombre. No se escribio nada.')
                    return FRENA
        try:
            with os.fdopen(fd, 'wb') as h:
                h.write(datos_)
        except BaseException:
            os.remove(destino)
            raise
        ruta = 'adjuntos/%d/%s' % (a.id, nombre)
        md = ('![%s](%s)' if ext != 'pdf' else '[%s](%s)') % (nombre, ruta)
        salida(a, {'id': a.id, 'ruta': ruta, 'markdown': md}, '#%d: adjunto %s' % (a.id, ruta))
        return OK
    if a.accion == 'cuerpo':
        # UTF-8 siempre: con -I en Windows, sys.stdin se lee como cp1252 y rompe los acentos (2da auditoria, H1)
        try:
            if a.desde == '-':
                nuevo = sys.stdin.buffer.read().decode('utf-8-sig')
            else:
                with open(a.desde, 'rb') as h:
                    nuevo = h.read().decode('utf-8-sig')
        except UnicodeDecodeError:
            print('FRENA -- la descripcion nueva no es UTF-8. No se escribio nada.')
            return FRENA
        nuevo = nuevo.replace('\r\n', '\n').replace('\r', '\n')
        if re.search(r'^' + COMENTARIOS, nuevo, re.M):
            print('FRENA -- el cuerpo nuevo trae "%s": los comentarios no se editan por aca. No se escribio nada.' % COMENTARIOS)
            return FRENA
        desc, coms = partir(cuerpo)
        if desc.strip() != nuevo.strip() and not descripcion_vacia(desc, d) and not a.confirmado:
            print('FRENA -- #%d ya tiene descripcion escrita: pisarla es edicion destructiva y exige --confirmado (el "si" '
                  'despues de ver el ANTES y el DESPUES). No se escribio nada. ANTES:\n%s' % (a.id, desc.strip()[:2000]))
            return FRENA
        cuerpo = nuevo.rstrip('\n') + '\n\n' + (coms or COMENTARIOS + '\n')
        guardar(p, d, cuerpo)
        salida(a, {'id': a.id, 'cuerpo': 'actualizado'}, '#%d: descripcion actualizada' % a.id)
        return OK
    if a.accion == 'editar':
        if a.campo == 'asignado' and a.valor.strip() and str(d.get('asignado', '') or '').strip() and \
                d['asignado'] != a.valor and grupo_de(conf, d.get('estado', '')) != 'inicial' and not a.confirmado:
            # ronda 4 MEDIO 1: como tomar, "coordinar, no reasignar": fuera del inicial, sacarsela a otro pide el "si"
            print('FRENA -- #%d ya la tiene %s y esta en %s: reasignarla es edicion destructiva (coordinar, no reasignar); '
                  'exige --confirmado. No se escribio nada.\nANTES:   %s\nDESPUES: %s'
                  % (a.id, d['asignado'], d.get('estado'), d['asignado'], a.valor))
            return FRENA
        if a.campo == 'ejecuta':
            viejo_q = str(d.get('ejecuta', '') or '').strip()
            nuevo_q = (ejecutor(conf, a.valor) or {}).get('id', a.valor) if a.valor.strip() else ''
            cambia = normalizar(nuevo_q) != normalizar(viejo_q)
            # auditoria final M1 + ronda 4 ALTO: cambiar QUIEN lo hace es edicion destructiva si ya tenia valor, o si la
            # tarjeta ya no esta en el inicial o ya tiene asignado (aunque estuviera vacio)
            en_marcha = grupo_de(conf, d.get('estado', '')) != 'inicial' or str(d.get('asignado', '') or '').strip()
            if cambia and nuevo_q and (viejo_q or en_marcha) and not a.confirmado:
                print('FRENA -- cambiar quien hace #%d es edicion destructiva: exige --confirmado. No se escribio nada.\n'
                      'ANTES:   %s\nDESPUES: %s' % (a.id, viejo_q or '(sin decidir)', nuevo_q))
                return FRENA
        if not a.valor.strip() and str(d.get(a.campo, '') or '').strip() and not a.confirmado:
            print('FRENA -- vaciar %s de #%d (hoy "%s") es edicion destructiva: exige --confirmado. No se escribio nada.'
                  % (a.campo, a.id, d.get(a.campo)))
            return FRENA
        if a.campo == 'puntos' and a.valor.strip() and a.valor not in PUNTOS:
            print('FRENA -- puntos fuera de la escala (%s). No se escribio nada.' % ', '.join(PUNTOS))
            return FRENA
        if a.campo == 'proyecto' and a.valor.strip():   # M-103: solo uno de la configuracion, con su nombre canonico
            x = proyecto(conf, a.valor)
            if not x:
                print('FRENA -- no hay un proyecto "%s" en el tablero (%s). No se escribio nada.'
                      % (a.valor, ', '.join(y['nombre'] for y in conf.get('proyectos', [])) or 'ninguno'))
                return FRENA
            a.valor = x['nombre']
        if a.campo == 'ejecuta' and a.valor.strip():   # M-103 A: solo uno de la lista, con su id canonico
            x = ejecutor(conf, a.valor)
            if not x:
                print('FRENA -- no hay un ejecutor "%s" (%s). No se escribio nada.'
                      % (a.valor, ', '.join(y['id'] for y in conf.get('ejecutores', []))))
                return FRENA
            a.valor = x['id']
        anterior = d.get(a.campo, '')
        d[a.campo] = a.valor
        guardar(p, d, cuerpo)
        salida(a, {'id': a.id, 'campo': a.campo, 'antes': anterior, 'ahora': a.valor}, '#%d %s: "%s" -> "%s"' % (a.id, a.campo, anterior, a.valor))
        return OK
    return SIN_DATOS


if __name__ == '__main__':
    try:
        if hasattr(sys.stdout, 'reconfigure'):
            sys.stdout.reconfigure(errors='replace')
        sys.exit(main())
    except Exception as e:
        print('SIN DATOS -- error del script: %s: %s' % (type(e).__name__, e))
        sys.exit(SIN_DATOS)
