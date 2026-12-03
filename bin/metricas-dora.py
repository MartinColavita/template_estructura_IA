#!/usr/bin/env python3
"""Las cuatro metricas DORA de un repositorio, desde archivos locales. Es una MEDICION, no un control. SOLO LECTURA.

    python -I bin/metricas-dora.py --ambiente <nombre-exacto> --despliegues <archivo.csv|.json>
           [--repo back/<repo>] [--incidentes <archivo.csv|.json>]
           [--desde AAAA-MM-DD] [--hasta AAAA-MM-DD] [--zona -03:00]
           [--aproximar-con-tags [--patron-tags 'v*']] [--json]

Tres estados, nunca dos:  0 = OK, pudo medir las cuatro   1 = HALLAZGO, datos incoherentes   2 = SIN DATOS

LAS CUATRO METRICAS, en el ambiente --ambiente (nombre EXACTO, como en la ficha arquitectura/ambientes.md y en la
plataforma: "produccion" no es "Produccion"), dentro de la ventana [--desde 00:00 UTC, --hasta 24:00 UTC]
(por defecto, los 90 dias que terminan hoy):
  Frecuencia de despliegue   despliegues en la ventana (exito o falla; cancelado no cuenta), por semana.
  Tiempo de entrega          por cada commit que llega al ambiente en la ventana: fecha del despliegue menos la
                             fecha de commit (committer date). Cada commit cuenta una vez, en el PRIMER despliegue
                             EXITO que lo trae (git log <sha> --not <los sha desplegados bien antes>): DORA mide
                             hasta que corre bien. Mediana, en dias. Necesita --repo. El primer despliegue exito del
                             archivo es la base: sus commits no se cuentan.
  Tasa de fallas de cambio   despliegues con resultado falla, o nombrados por el sha de un incidente, sobre los
                             despliegues de la ventana.
  Tiempo de recuperacion     con --incidentes: mediana de fin - inicio de los incidentes que empiezan en la ventana
                             (los de otro ambiente no; sin ambiente, cuentan). Sin --incidentes: de cada despliegue
                             falla al siguiente despliegue exito del ambiente. Mediana, en horas. El reporte dice
                             de cual de las dos fuentes sale.

FORMATO MINIMO DE LOS ARCHIVOS (los exporta una persona de la plataforma; este script no la lee).
  Despliegues, CSV (separado por coma o punto y coma, con encabezado) o JSON (una lista de objetos, o
  {"despliegues": [...]}; un objeto anidado se aplana: environment.name). Columnas obligatorias (sin importar
  mayusculas ni acentos; entre parentesis, los alias que tambien se aceptan, en orden: por fila vale el primero
  que trae dato):
    fecha      (date, finished_at, finishTime, created_at)  cuando termino el despliegue:
                              AAAA-MM-DD[THH:MM[:SS]][Z|+HH:MM]. Sin zona: la de --zona, o UTC (se avisa, y contra
                              la fecha del commit se tolera un desfase de hasta 14 horas). Sin hora: se avisa y se
                              tolera el dia entero.
    ambiente   (environment, environment.name)  el nombre exacto del ambiente.
    sha        (commit)       el commit desplegado, de 7 a 40 hexadecimales.
    resultado  (result, status, state)  exito (ok, success, succeeded, succeededWithIssues, inactive: en GitHub un
                              despliegue reemplazado por otro posterior) | falla (fallo, failed, failure, error,
                              rollback, revertido: el despliegue que hubo que remediar) | cancelado (canceled,
                              cancelled, skipped, omitido: no llego, no cuenta). created, running, blocked, queued,
                              pending, in_progress y waiting (sin terminar) se ignoran con aviso.
  Una fila igual a otra (mismo sha, fecha y ambiente) se cuenta una vez, con aviso. Un archivo sin filas es SIN
  DATOS, no "cero despliegues"; si el archivo (todas sus filas, de cualquier ambiente) termina antes de --desde o
  empieza despues de --hasta, tambien: dice que periodo cubre. Si cubre solo una parte de la ventana, se avisa.
  Incidentes, CSV o JSON ({"incidentes": [...]}): inicio (start, created_at) y fin (end, resolved, resolved_at,
  closed_at) obligatorias, mismo formato de fecha; fin vacio es un incidente abierto (no entra en la mediana, se
  avisa); ambiente y sha, opcionales (un sha que no es de 7 a 40 hexadecimales se avisa y no se usa).

COMO SE EXPORTA, POR PLATAFORMA (lo corre una persona con su acceso, en solo lectura; el resultado va a
borrador/despliegue/, que no se versiona):
  GitHub   gh api --paginate "repos/<duenio>/<repo>/deployments?environment=<Ambiente>" da sha, environment y
           created_at; el resultado esta en el ultimo estado de cada uno:
           gh api "repos/<duenio>/<repo>/deployments/<id>/statuses" (state: success, failure, error, inactive).
           Se cruza por el id del despliegue: una fila con created_at del estado final, environment, sha y state.
  GitLab   GET /projects/<id>/deployments?environment=<Ambiente>&order_by=finished_at (o glab api) trae
           sha, environment.name, status, created_at y finished_at en el mismo objeto: el JSON va tal cual.
  Azure    GET _apis/distributedtask/environments/<id>/environmentdeploymentrecords da finishTime, result y
  DevOps   owner.id (la corrida), pero no el sha: se cruza con GET _apis/build/builds/<owner.id>, campo
           sourceVersion, y se arma una fila con finishTime, environment, sha (= sourceVersion) y result.

BANDAS (alto, medio, bajo). Salen del informe DORA "Accelerate State of DevOps 2022", el ultimo con tres grupos
(alto, medio, bajo). El grupo MEDIO del informe se toma tal cual, con sus bordes; mejor que eso es alto y peor es
bajo (el informe deja huecos entre grupos; cerrarlos asi es criterio propio de este script, y el reporte lo dice
cuando una frecuencia cae en el hueco: el informe llama alto a "a demanda", y entre 1 por semana y 1 por dia es
alto por este cierre):
  Frecuencia     alto: mas de 1 por semana      medio: de 1 por mes a 1 por semana   bajo: menos de 1 por mes
  Entrega        alto: menos de 7 dias          medio: de 7 a 30 dias                bajo: mas de 30 dias
  Fallas         alto: hasta 15%                medio: mas de 15% y hasta 30%        bajo: mas de 30%
  Recuperacion   alto: menos de 1 dia           medio: de 1 a 7 dias                 bajo: mas de 7 dias

VEREDICTO. OK si pudo medir las cuatro (cero despliegues en una ventana que el archivo cubre es una medida: la
frecuencia da 0, con aviso, y las otras NO APLICA). SIN DATOS si falta una fuente (sin --despliegues, un archivo
sin filas o que no cubre la ventana, sin --repo, un clon superficial, un ambiente que no figura en el archivo) o
si algo es APROXIMADO. HALLAZGO solo ante datos incoherentes: un sha que no esta en
el historial, un despliegue anterior a la fecha de su commit, un incidente que termina antes de empezar, una fecha
o un resultado que no se entienden. Los numeros se muestran igual.

--aproximar-con-tags: sin archivo de despliegues, toma cada tag (--patron-tags, por defecto v*) como un
despliegue exitoso en la fecha del tag. Es OPCIONAL y el reporte lo dice: un tag no prueba que se desplego, ni
cuando, ni si fallo. Frecuencia y entrega salen APROXIMADA, la tasa de fallas SIN DATOS, y el total nunca es OK.

POR QUE EXISTE. Las metricas DORA se piden seguido ("cuanto tardamos en llegar a produccion", "cuantas veces
fallo") y el modelo las estimaba de memoria o contando merges, distinto cada vez. Este script las cuenta siempre
igual, desde lo que la plataforma registro y el historial de git, y dice que fuente falto.

QUE NO HACE. No llama a ninguna API ni a la red, no lee la plataforma (el archivo lo exporta una persona), no
escribe nada; con --repo solo lee git. No juzga personas ni equipos: DORA advierte que las metricas no son una
meta individual. Solo biblioteca estandar. ASCII puro en este archivo.
"""

import argparse
import csv
import datetime as dt
import io
import json
import os
import re
import statistics
import subprocess
import sys
import unicodedata

OK, HALLAZGO, SIN_DATOS = 0, 1, 2
UTC = dt.timezone.utc
HORA = 3600.0
POR_MES = 7.0 / 30   # un despliegue por mes, expresado por semana
FECHA = re.compile(r'^(\d{4})-(\d{2})-(\d{2})(?:[T ](\d{2}):(\d{2})(?::(\d{2})(?:\.\d+)?)?)?\s*(Z|[+-]\d{2}:?\d{2})?$', re.I)
SHA = re.compile(r'^[0-9a-f]{7,40}$')
RESULTADOS = {
    'exito': 'exito', 'ok': 'exito', 'success': 'exito', 'succeeded': 'exito', 'exitoso': 'exito',
    'inactive': 'exito', 'succeededwithissues': 'exito',
    'falla': 'falla', 'fallo': 'falla', 'failed': 'falla', 'failure': 'falla', 'error': 'falla',
    'rollback': 'falla', 'revertido': 'falla',
    'cancelado': 'cancelado', 'canceled': 'cancelado', 'cancelled': 'cancelado', 'skipped': 'cancelado',
    'omitido': 'cancelado',
    # estados de un despliegue que todavia no termino: no es un despliegue, se ignora con aviso
    'created': 'ignorado', 'running': 'ignorado', 'blocked': 'ignorado', 'queued': 'ignorado',
    'pending': 'ignorado', 'in_progress': 'ignorado', 'waiting': 'ignorado'}
COL_DESPLIEGUES = (('fecha', ('fecha', 'date', 'finished_at', 'finishtime', 'created_at'), True),
                   ('ambiente', ('ambiente', 'environment', 'environment.name'), True),
                   ('sha', ('sha', 'commit'), True), ('resultado', ('resultado', 'result', 'status', 'state'), True))
COL_INCIDENTES = (('inicio', ('inicio', 'start', 'created_at'), True), ('fin', ('fin', 'end', 'resolved', 'resolved_at',
                                                                                 'closed_at'), True),
                  ('ambiente', ('ambiente', 'environment', 'environment.name'), False), ('sha', ('sha', 'commit'), False))
TOLERANCIA_SIN_ZONA = 14   # horas: el mayor desfase horario posible, para una hora local sin zona y sin --zona
# metrica -> (unidad, clasificador): el grupo medio del informe 2022, con sus bordes; mejor, alto; peor, bajo.
BANDAS = {
    'frecuencia': ('por semana', lambda v: 'alto' if v > 1.0 else 'medio' if v >= POR_MES else 'bajo'),
    'entrega': ('horas', lambda v: 'alto' if v < 7 * 24 else 'medio' if v <= 30 * 24 else 'bajo'),
    'fallas': ('fraccion', lambda v: 'alto' if v <= 0.15 else 'medio' if v <= 0.30 else 'bajo'),
    'recuperacion': ('horas', lambda v: 'alto' if v < 24 else 'medio' if v <= 7 * 24 else 'bajo'),
}
TEXTO_BANDAS = ('Bandas: cotas del informe DORA "Accelerate State of DevOps 2022" (grupo medio tal cual; mejor, alto; '
                'peor, bajo; los huecos del informe los cierra este script, criterio propio): frecuencia alto '
                '>1/semana (el informe dice "a demanda"), medio 1/mes a 1/semana, bajo <1/mes; entrega alto <7 dias, '
                'medio 7 a 30, bajo >30; fallas alto <=15%, medio <=30%, bajo >30%; recuperacion alto <1 dia, medio 1 '
                'a 7 dias, bajo >7 dias.')
NOMBRES = (('frecuencia', 'Frecuencia de despliegue'), ('entrega', 'Tiempo de entrega'),
           ('fallas', 'Tasa de fallas de cambio'), ('recuperacion', 'Tiempo de recuperacion'))
NO_MIRA = ('si el archivo trae todos los despliegues: lo exporta una persona y se toma como viene',
           'un despliegue "exito" que rompio algo y nadie registro como falla ni como incidente',
           'si el sha esta en la rama principal: solo que existe en el historial del repositorio',
           'otros ambientes que el nombrado, ni si el nombre figura en la ficha arquitectura/ambientes.md',
           'el tiempo antes del commit (desde que se pidio, o desde el primer commit de la rama)',
           'la causa de las fallas ni la confiabilidad (la quinta metrica de DORA)',
           'si las metricas se usan bien: no son una meta por persona ni por equipo')


def banda(metrica, valor):
    """'alto', 'medio' o 'bajo' para un valor en la unidad de BANDAS (por semana, horas o fraccion)."""
    return BANDAS[metrica][1](valor)


# ---------------------------------------------------------------------------------------------------------
# Fechas y archivos
# ---------------------------------------------------------------------------------------------------------

def leer_zona(texto):
    """'+HH:MM', '-HHMM' o 'Z' a un timezone, o None si no se entiende."""
    t = (texto or '').strip()
    if t.upper() == 'Z':
        return UTC
    m = re.match(r'^([+-])(\d{2}):?(\d{2})$', t)
    if not m or int(m.group(2)) > 14 or int(m.group(3)) > 59:
        return None
    minutos = int(m.group(2)) * 60 + int(m.group(3))
    return dt.timezone(dt.timedelta(minutes=minutos if m.group(1) == '+' else -minutos))


def leer_fecha(texto, zona=None):
    """(datetime en UTC, sin_zona, solo_dia), o (None, False, False) si no se entiende. Sin zona en el texto, se usa
    `zona` (la de --zona) o UTC; sin_zona es True solo cuando no hubo ninguna de las dos."""
    m = FECHA.match((texto or '').strip())
    if not m:
        return None, False, False
    an, me, di, ho, mi, se, z = m.groups()
    try:
        tz = leer_zona(z) if z else (zona or UTC)
        if tz is None:
            return None, False, False
        f = dt.datetime(int(an), int(me), int(di), int(ho or 0), int(mi or 0), int(se or 0), tzinfo=tz)
    except ValueError:
        return None, False, False
    return f.astimezone(UTC), z is None and zona is None, ho is None


def aplanar(objeto, prefijo=''):
    """{'environment': {'name': 'X'}} -> {'environment.name': 'X'}: GitLab anida el ambiente."""
    plano = {}
    for k, v in objeto.items():
        nombre = prefijo + clave(k)
        if isinstance(v, dict):
            plano.update(aplanar(v, nombre + '.'))
        else:
            plano[nombre] = '' if v is None else str(v)
    return plano


def clave(texto):
    """Un nombre de columna sin mayusculas, acentos ni espacios de mas."""
    t = unicodedata.normalize('NFKD', str(texto)).encode('ascii', 'ignore').decode('ascii')
    return t.strip().lower()


def leer_tabla(ruta, columnas, raiz_json):
    """(filas, motivo). Cada fila es un dict con las claves canonicas y 'fila' (la linea del CSV o el elemento del
    JSON). filas es None si el archivo no se puede usar (SIN DATOS)."""
    if not os.path.isfile(ruta):
        return None, 'no existe %s' % ruta
    try:
        with open(ruta, 'rb') as h:
            texto = h.read().decode('utf-8-sig')
    except (OSError, UnicodeDecodeError) as e:
        return None, 'no se pudo leer %s: %s' % (ruta, e)
    crudas = []
    if ruta.lower().endswith('.json'):
        try:
            datos = json.loads(texto)
        except ValueError as e:
            return None, '%s no es JSON valido: %s' % (ruta, e)
        if isinstance(datos, dict):
            datos = datos.get(raiz_json)
        if not isinstance(datos, list) or not all(isinstance(x, dict) for x in datos):
            return None, '%s: se espera una lista de objetos (o {"%s": [...]})' % (ruta, raiz_json)
        crudas = [(i + 1, aplanar(x)) for i, x in enumerate(datos)]
        encabezado = set(k for _, x in crudas for k in x)
    else:
        primera = texto.split('\n', 1)[0]
        sep = ';' if primera.count(';') > primera.count(',') else ','
        lector = csv.reader(io.StringIO(texto), delimiter=sep)
        filas = list(lector)
        if not filas:
            return None, '%s esta vacio' % ruta
        cab = [clave(c) for c in filas[0]]
        encabezado = set(cab)
        for n, f in enumerate(filas[1:], start=2):
            if not any(c.strip() for c in f):
                continue
            crudas.append((n, dict((cab[j], f[j]) for j in range(min(len(cab), len(f))))))
    mapa, faltan = {}, []
    for canon, alias, obligatoria in columnas:
        halladas = [a for a in alias if a in encabezado]
        if halladas:
            mapa[canon] = halladas
        elif obligatoria:
            faltan.append(canon)
    if faltan and (crudas or not ruta.lower().endswith('.json')):
        return None, '%s no tiene la columna %s (formato minimo en el encabezado del script)' % (ruta, ', '.join(faltan))
    salida = []
    for n, x in crudas:
        # por fila, el primer alias con dato (GitLab trae finished_at vacio mientras corre: vale created_at)
        d = dict((canon, next((x.get(a, '').strip() for a in mapa.get(canon, []) if x.get(a, '').strip()), ''))
                 for canon, _, _ in columnas)
        d['fila'] = n
        salida.append(d)
    return salida, ''


# ---------------------------------------------------------------------------------------------------------
# git (solo lectura)
# ---------------------------------------------------------------------------------------------------------

def git(repo, *args, entrada=None):
    r = subprocess.run(['git', '-C', repo] + list(args), input=entrada, capture_output=True, text=True,
                       encoding='utf-8', errors='replace')
    return r.returncode, r.stdout


def resolver(repo, sha):
    """(sha completo, fecha de commit) en una sola llamada, o (None, None) si no esta en el repositorio."""
    rc, out = git(repo, 'log', '-1', '--format=%H %cI', sha + '^{commit}', '--')
    partes = out.strip().split(' ', 1)
    if rc != 0 or len(partes) != 2:
        return None, None
    return partes[0], leer_fecha(partes[1])[0]


def commits_nuevos(repo, sha, previos):
    """[(sha, fecha de commit)] alcanzables desde sha y no desde ningun despliegue previo."""
    entrada = '\n'.join([sha] + ['^' + p for p in sorted(set(previos))]) + '\n'
    rc, out = git(repo, 'log', '--format=%H %cI', '--stdin', entrada=entrada)
    if rc != 0:
        return None
    res = []
    for l in out.splitlines():
        partes = l.split(' ', 1)
        if len(partes) == 2:
            res.append((partes[0], leer_fecha(partes[1])[0]))
    return res


def tags_como_despliegues(repo, patron, ambiente):
    """Filas de despliegue armadas con los tags (aproximacion)."""
    rc, out = git(repo, 'for-each-ref', 'refs/tags/' + patron,
                  '--format=%(refname:short)%09%(objectname)%09%(*objectname)%09%(creatordate:iso-strict)')
    if rc != 0:
        return None
    filas = []
    for n, l in enumerate(out.splitlines(), start=1):
        p = l.split('\t')
        if len(p) == 4:
            filas.append({'fecha': p[3], 'ambiente': ambiente, 'sha': p[2] or p[1], 'resultado': 'exito',
                          'fila': 'tag %s' % p[0]})
    return filas


# ---------------------------------------------------------------------------------------------------------
# La medicion
# ---------------------------------------------------------------------------------------------------------

def mediana(valores):
    return statistics.median(valores) if valores else None


def medir(a):
    hallazgos, avisos, fuentes = [], [], {}
    metricas = {}

    def poner(m, estado, detalle, valor=None, unidad='', fuente=''):
        metricas[m] = {'metrica': m, 'estado': estado, 'detalle': detalle, 'valor': valor, 'unidad': unidad,
                       'banda': banda(m, valor if m != 'entrega' else valor * 24) if (valor is not None and estado in (
                           'MEDIDA', 'APROXIMADA')) else None, 'fuente': fuente}

    desde, hasta = a._desde, a._hasta
    dias = (hasta - desde).days
    en_ventana = lambda f: desde <= f < hasta  # noqa: E731

    # ---- el repositorio
    repo, motivo_repo, superficial = None, 'falta --repo (el repositorio de la aplicacion, p. ej. back/<repo>)', False
    if a.repo:
        r = os.path.abspath(a.repo)
        rc, _ = git(r, 'rev-parse', '--git-dir') if os.path.isdir(r) else (1, '')
        if rc != 0:
            motivo_repo = '%s no es un repositorio git' % a.repo
        else:
            repo, motivo_repo = r, ''
            superficial = git(r, 'rev-parse', '--is-shallow-repository')[1].strip() == 'true'
            if superficial:
                motivo_repo = ('%s es un clon superficial: el historial esta cortado (git fetch --unshallow)' % a.repo)
    fuentes['repo'] = repo

    # ---- los despliegues
    aproximado = False
    filas, motivo_desp = None, ('falta --despliegues (el archivo exportado de la plataforma): no se infiere de tags ni '
                                'de merges; --aproximar-con-tags lo aproxima y lo dice')
    if a.despliegues:
        if a.aproximar_con_tags:
            avisos.append('hay --despliegues: se ignora --aproximar-con-tags')
        filas, motivo = leer_tabla(a.despliegues, COL_DESPLIEGUES, 'despliegues')
        if filas is None:
            motivo_desp = motivo
        fuentes['despliegues'] = a.despliegues
    elif a.aproximar_con_tags:
        if not repo:
            motivo_desp = '--aproximar-con-tags necesita --repo: %s' % motivo_repo
        else:
            filas = tags_como_despliegues(repo, a.patron_tags, a.ambiente)
            aproximado = filas is not None
            if filas is None:
                motivo_desp = 'git no pudo listar los tags'
            elif not filas:
                motivo_desp = 'ningun tag coincide con %s en %s: no hay nada que aproximar' % (a.patron_tags, a.repo)
                filas, aproximado = None, False
            fuentes['despliegues'] = 'tags %s de %s (APROXIMADO)' % (a.patron_tags, a.repo)

    despl, sin_zona, solo_dia, ignorados, vistos = [], False, False, {}, set()
    if filas is not None:
        for d in filas:
            f, sz, sd = leer_fecha(d['fecha'], a._zona)
            res = RESULTADOS.get(clave(d['resultado']))
            sha = d['sha'].lower()
            donde = 'despliegues, fila %s' % d['fila']
            if res == 'ignorado':
                ignorados[clave(d['resultado'])] = ignorados.get(clave(d['resultado']), 0) + 1
                if f is not None:
                    despl.append({'fecha': f, 'ambiente': '', 'sha': sha, 'resultado': res, 'donde': donde})
                continue
            if f is None:
                hallazgos.append('%s: la fecha "%s" no se entiende' % (donde, d['fecha']))
                continue
            if res is None:
                hallazgos.append('%s: el resultado "%s" no se entiende (exito, falla o cancelado)' % (donde, d['resultado']))
                continue
            if not SHA.match(sha):
                hallazgos.append('%s: el sha "%s" no es un commit (7 a 40 hexadecimales)' % (donde, d['sha']))
                continue
            amb = d['ambiente'].replace('`', '').strip()
            if (sha, f, amb) in vistos:
                avisos.append('%s: duplicada (mismo sha, fecha y ambiente que otra): se cuenta una vez' % donde)
                continue
            vistos.add((sha, f, amb))
            sin_zona, solo_dia = sin_zona or sz, solo_dia or sd
            # cuanto puede correrse la fecha real: una fecha sin hora es el dia entero; una hora local sin zona,
            # hasta el mayor desfase horario
            tolerancia = (24 if sd else 0) + (TOLERANCIA_SIN_ZONA if sz else 0)
            despl.append({'fecha': f, 'ambiente': amb, 'sha': sha, 'resultado': res, 'donde': donde,
                          'tolerancia': tolerancia})
        for estado_ign, n in sorted(ignorados.items()):
            avisos.append('%d fila(s) con estado "%s": un despliegue que no termino, se ignora' % (n, estado_ign))
        fechas = [d['fecha'] for d in despl]
        nombres = sorted(set(d['ambiente'] for d in despl if d['ambiente']))
        if not filas or not fechas:
            motivo_desp = ('el archivo no trae despliegues (%s): sin filas no se mide, ni siquiera "cero"' % (
                fuentes.get('despliegues')))
            filas = None
        elif max(fechas) < desde or min(fechas) >= hasta:
            motivo_desp = ('el archivo cubre del %s al %s y la ventana va del %s al %s: no hay datos de la ventana' % (
                min(fechas).date().isoformat(), max(fechas).date().isoformat(), desde.date().isoformat(),
                (hasta - dt.timedelta(days=1)).date().isoformat()))
            filas = None
        elif a.ambiente not in nombres:
            parecido = [n for n in nombres if n.lower() == a.ambiente.lower()]
            motivo_desp = ('ninguna fila del ambiente %s en los despliegues%s (figuran: %s)' % (
                a.ambiente, ' (figura como "%s": el nombre se compara exacto)' % parecido[0] if parecido else '',
                ', '.join(nombres) or 'ninguno'))
            filas = None
        elif min(fechas) > desde or max(fechas) < hasta - dt.timedelta(days=1):
            avisos.append('el archivo cubre del %s al %s: una parte de la ventana no tiene datos y la frecuencia puede '
                          'quedar corta' % (min(fechas).date().isoformat(), max(fechas).date().isoformat()))
        if filas is not None:
            a._cubre = (min(fechas).date().isoformat(), max(fechas).date().isoformat())
    if sin_zona and filas is not None:
        avisos.append('hay fechas de despliegue sin zona horaria: se tomaron como UTC y, contra la fecha del commit, '
                      'se tolera un desfase de hasta %d horas; con --zona (p. ej. --zona -03:00) se toman en esa zona'
                      % TOLERANCIA_SIN_ZONA)
    if solo_dia and filas is not None:
        avisos.append('hay fechas de despliegue sin hora: se toman a las 00:00 y, contra la fecha del commit, se '
                      'tolera el dia entero')
    prod = sorted([d for d in despl if d['ambiente'] == a.ambiente and d['resultado'] in ('exito', 'falla')],
                  key=lambda d: d['fecha']) if filas is not None else []
    ventana = [d for d in prod if en_ventana(d['fecha'])]

    # ---- los sha contra el historial
    if repo and prod:
        for d in prod:
            completo, fc = resolver(repo, d['sha'])
            d['completo'], d['fecha_commit'] = completo, fc
            if completo is None:
                if not superficial:
                    hallazgos.append('%s: el sha %s no esta en el historial de %s' % (d['donde'], d['sha'], a.repo))
                continue
            if fc and d['fecha'] + dt.timedelta(hours=d['tolerancia']) < fc:
                hallazgos.append('%s: el despliegue (%s) es anterior a su commit %s (%s)' % (
                    d['donde'], d['fecha'].isoformat(), d['sha'][:12], fc.isoformat()))

    # ---- los incidentes
    incidentes, motivo_inc = None, ''
    if a.incidentes:
        filas_inc, motivo_inc = leer_tabla(a.incidentes, COL_INCIDENTES, 'incidentes')
        fuentes['incidentes'] = a.incidentes
        if filas_inc is not None:
            incidentes = []
            for x in filas_inc:
                donde = 'incidentes, fila %s' % x['fila']
                ini = leer_fecha(x['inicio'], a._zona)[0]
                fin = leer_fecha(x['fin'], a._zona)[0] if x['fin'] else None
                if ini is None or (x['fin'] and fin is None):
                    hallazgos.append('%s: una fecha no se entiende ("%s", "%s")' % (donde, x['inicio'], x['fin']))
                    continue
                if fin is not None and fin < ini:
                    hallazgos.append('%s: termina (%s) antes de empezar (%s)' % (donde, x['fin'], x['inicio']))
                    continue
                amb = x['ambiente'].replace('`', '').strip()
                if amb and amb != a.ambiente:
                    continue
                sha = x['sha'].lower()
                if sha and not SHA.match(sha):
                    avisos.append('%s: el sha "%s" no es un commit (7 a 40 hexadecimales): no se usa' % (donde, x['sha']))
                    sha = ''
                incidentes.append({'inicio': ini, 'fin': fin, 'sha': sha, 'donde': donde})

    # ---- frecuencia
    etiqueta = 'APROXIMADA' if aproximado else 'MEDIDA'
    if filas is None:
        poner('frecuencia', 'SIN DATOS', motivo_desp)
    else:
        por_semana = len(ventana) * 7.0 / dias
        notas = []
        if aproximado:
            notas.append('con tags: un tag no prueba que se desplego')
        if 1.0 < por_semana < 7.0:
            notas.append('alto por criterio propio: el informe llama alto a "a demanda" y este script cierra el hueco '
                         'hasta 1 por semana')
        if not ventana:
            avisos.append('0 despliegues de %s en la ventana; el archivo cubre del %s al %s' % (
                a.ambiente, a._cubre[0], a._cubre[1]))
        poner('frecuencia', etiqueta, '%d despliegues, %.1f por semana%s' % (
            len(ventana), por_semana, ''.join(' (%s)' % n for n in notas)),
            por_semana, 'por semana', fuentes.get('despliegues', ''))

    # ---- entrega
    if filas is None:
        poner('entrega', 'SIN DATOS', motivo_desp)
    elif not repo or superficial:
        poner('entrega', 'SIN DATOS', motivo_repo)
    else:
        previos, horas, base = [], [], None
        for d in prod:
            if d['fecha'] >= hasta:
                break
            # DORA mide hasta que el cambio corre bien: un despliegue falla no entrega sus commits; los entrega el
            # primer despliegue exito que los trae
            if not d.get('completo') or d['resultado'] != 'exito':
                continue
            if en_ventana(d['fecha']):
                if not previos:
                    base = d
                else:
                    nuevos = commits_nuevos(repo, d['completo'], previos)
                    for sha, fc in nuevos or []:
                        if fc is None:
                            continue
                        h = (d['fecha'] - fc).total_seconds() / HORA
                        if h < 0 and -h <= d['tolerancia']:
                            h = 0.0   # dentro de la imprecision de la fecha (sin hora o sin zona): cuenta como cero
                        if h < 0:
                            avisos.append('el commit %s es posterior a su despliegue (%s): no entra en la mediana' % (
                                sha[:12], d['donde']))
                            continue
                        horas.append(h)
            previos.append(d['completo'])
        if base is not None:
            avisos.append('ningun despliegue anterior a la ventana: el primero (%s) es la base y sus commits no se '
                          'cuentan' % base['donde'])
        if not horas:
            poner('entrega', 'NO APLICA', 'ningun commit nuevo llego a %s en la ventana' % a.ambiente)
        else:
            m = mediana(horas) / 24
            poner('entrega', etiqueta, 'mediana %.1f dias (%d commits%s)' % (
                m, len(horas), '; con tags: la fecha del tag no es la del despliegue' if aproximado else ''),
                m, 'dias', fuentes.get('despliegues', ''))

    # ---- tasa de fallas
    if filas is None:
        poner('fallas', 'SIN DATOS', motivo_desp)
    elif aproximado:
        poner('fallas', 'SIN DATOS', 'con tags no se sabe que despliegue fallo: hace falta --despliegues')
    elif not ventana:
        poner('fallas', 'NO APLICA', 'ningun despliegue en la ventana')
    else:
        shas_inc = [i['sha'] for i in (incidentes or []) if i['sha']]

        def nombrado(d):
            propios = [d['sha']] + ([d['completo']] if d.get('completo') else [])
            return any(p.startswith(s) or s.startswith(p) for s in shas_inc for p in propios)
        fallidos = [d for d in ventana if d['resultado'] == 'falla' or nombrado(d)]
        frac = len(fallidos) * 1.0 / len(ventana)
        poner('fallas', 'MEDIDA', '%d%% (%d de %d despliegues%s)' % (
            round(frac * 100), len(fallidos), len(ventana), '; cuenta tambien los nombrados por un incidente'
            if shas_inc else ''), frac, 'fraccion', fuentes.get('despliegues', ''))

    # ---- recuperacion
    if a.incidentes:
        if incidentes is None:
            poner('recuperacion', 'SIN DATOS', motivo_inc)
        else:
            del_periodo = [i for i in incidentes if en_ventana(i['inicio'])]
            abiertos = [i for i in del_periodo if i['fin'] is None]
            for i in abiertos:
                avisos.append('%s: sigue abierto (sin fin): no entra en la mediana' % i['donde'])
            horas = [(i['fin'] - i['inicio']).total_seconds() / HORA for i in del_periodo if i['fin'] is not None]
            if not del_periodo:
                poner('recuperacion', 'NO APLICA', 'ningun incidente de %s en la ventana' % a.ambiente)
            elif not horas:
                poner('recuperacion', 'SIN DATOS', 'todos los incidentes de la ventana siguen abiertos')
            else:
                m = mediana(horas)
                poner('recuperacion', 'MEDIDA', 'mediana %.1f horas (%d incidentes; fuente: incidentes)' % (m, len(horas)),
                      m, 'horas', a.incidentes)
    elif filas is None:
        poner('recuperacion', 'SIN DATOS', motivo_desp)
    elif aproximado:
        poner('recuperacion', 'SIN DATOS', 'con tags no se sabe que fallo: hace falta --despliegues o --incidentes')
    else:
        fallas = [d for d in ventana if d['resultado'] == 'falla']
        horas = []
        for d in fallas:
            sig = next((x for x in prod if x['fecha'] > d['fecha'] and x['resultado'] == 'exito'), None)
            if sig is None:
                avisos.append('%s: la falla no tiene un despliegue exito despues: sin recuperar' % d['donde'])
                continue
            horas.append((sig['fecha'] - d['fecha']).total_seconds() / HORA)
        if not fallas:
            poner('recuperacion', 'NO APLICA', 'ningun despliegue falla en la ventana')
        elif not horas:
            poner('recuperacion', 'SIN DATOS', 'ninguna falla de la ventana tiene un despliegue exito despues')
        else:
            m = mediana(horas)
            poner('recuperacion', 'MEDIDA', 'mediana %.1f horas (%d fallas; fuente: despliegues, de la falla al '
                                            'siguiente exito)' % (m, len(horas)), m, 'horas', fuentes.get('despliegues', ''))

    estados = [m['estado'] for m in metricas.values()]
    if hallazgos:
        estado = 'HALLAZGO'
    elif any(e in ('SIN DATOS', 'APROXIMADA') for e in estados):
        estado = 'SIN DATOS'
    else:
        estado = 'OK'
    return estado, [metricas[m] for m, _ in NOMBRES], hallazgos, avisos, fuentes, dias


def main():
    ap = argparse.ArgumentParser(description='Las cuatro metricas DORA, desde archivos locales (solo lectura).')
    ap.add_argument('--ambiente', default='', help='nombre exacto del ambiente (el de produccion)')
    ap.add_argument('--despliegues', default='', help='CSV o JSON exportado de la plataforma')
    ap.add_argument('--incidentes', default='', help='CSV o JSON de incidentes (opcional)')
    ap.add_argument('--repo', default='', help='repositorio de la aplicacion (p. ej. back/<repo>)')
    ap.add_argument('--desde', default='', help='AAAA-MM-DD (por defecto, 89 dias antes de --hasta)')
    ap.add_argument('--hasta', default='', help='AAAA-MM-DD, incluido (por defecto, hoy en UTC)')
    ap.add_argument('--aproximar-con-tags', action='store_true')
    ap.add_argument('--patron-tags', default='v*')
    ap.add_argument('--zona', default='', help='zona de las fechas que no la traen, p. ej. -03:00 (por defecto, UTC '
                                               'con tolerancia contra el commit)')
    ap.add_argument('--json', action='store_true')
    argv = list(sys.argv[1:])
    for i in range(len(argv) - 1):   # "--zona -03:00": argparse tomaria -03:00 por una opcion
        if argv[i] == '--zona' and argv[i + 1].startswith('-'):
            argv[i:i + 2] = ['--zona=' + argv[i + 1]]
            break
    a = ap.parse_args(argv)
    if not a.ambiente:
        print('SIN DATOS -- falta --ambiente <nombre exacto en la plataforma> (el de produccion).')
        return SIN_DATOS
    a._zona, a._cubre = None, ('?', '?')
    if a.zona:
        a._zona = leer_zona(a.zona)
        if a._zona is None:
            print('SIN DATOS -- --zona va como +HH:MM o -HH:MM (p. ej. -03:00), no "%s".' % a.zona)
            return SIN_DATOS
    try:
        hasta = (dt.datetime.strptime(a.hasta, '%Y-%m-%d').replace(tzinfo=UTC) if a.hasta
                 else dt.datetime.now(UTC).replace(hour=0, minute=0, second=0, microsecond=0)) + dt.timedelta(days=1)
        desde = (dt.datetime.strptime(a.desde, '%Y-%m-%d').replace(tzinfo=UTC) if a.desde
                 else hasta - dt.timedelta(days=90))
    except ValueError:
        print('SIN DATOS -- --desde y --hasta van como AAAA-MM-DD.')
        return SIN_DATOS
    if desde >= hasta:
        print('SIN DATOS -- la ventana esta al reves: --desde %s es posterior a --hasta %s.' % (a.desde, a.hasta))
        return SIN_DATOS
    a._desde, a._hasta = desde, hasta
    estado, metricas, hallazgos, avisos, fuentes, dias = medir(a)
    codigo = {'OK': OK, 'HALLAZGO': HALLAZGO}.get(estado, SIN_DATOS)
    ultimo = (hasta - dt.timedelta(days=1)).date().isoformat()
    if a.json:
        print(json.dumps({'estado': estado, 'ambiente': a.ambiente,
                          'ventana': {'desde': desde.date().isoformat(), 'hasta': ultimo, 'dias': dias},
                          'fuentes': fuentes, 'metricas': metricas, 'hallazgos': hallazgos, 'avisos': avisos,
                          'bandas': TEXTO_BANDAS, 'no_mira': list(NO_MIRA)}, ensure_ascii=True, indent=1))
        return codigo
    print('METRICAS DORA -- %s: ambiente %s, %s a %s (%d dias)' % (estado, a.ambiente, desde.date().isoformat(), ultimo, dias))
    print('  Fuentes: despliegues %s; repositorio %s; incidentes %s' % (
        fuentes.get('despliegues') or 'no', fuentes.get('repo') or 'no', fuentes.get('incidentes') or 'no'))
    nombres = dict(NOMBRES)
    for m in metricas:
        print('  %-25s: %-10s %-6s %s' % (nombres[m['metrica']], m['estado'], m['banda'] or '-', m['detalle']))
    for h in hallazgos:
        print('  hallazgo: ' + h)
    for v in avisos[:30]:
        print('  aviso: ' + v)
    print('  ' + TEXTO_BANDAS)
    print('  Es una medicion, no un control: OK quiere decir que se pudieron medir las cuatro, no que esten bien.')
    print('  Lo que este script NO mira: ' + '; '.join(NO_MIRA) + '.')
    return codigo


if __name__ == '__main__':
    try:
        if hasattr(sys.stdout, 'reconfigure'):
            sys.stdout.reconfigure(errors='replace')
        sys.exit(main())
    except Exception as e:
        print('SIN DATOS -- error del script: %s: %s' % (type(e).__name__, e))
        sys.exit(SIN_DATOS)
