#!/usr/bin/env python3
"""GitLab Issues como tablero: traduce un export de issues al modelo del tablero (tipo, estado, padre, sprint), lo
audita y, si se pide, lo baja al tablero local. Nunca lee la API ni escribe en GitLab.

    python -I bin/gitlab-tablero.py --auditar         --issues <export.json> [--json]
    python -I bin/gitlab-tablero.py --a-tablero-local --issues <export.json> [--json]        (vista previa: imprime la huella)
    python -I bin/gitlab-tablero.py --a-tablero-local --issues <export.json> --escribir --plan <huella> [--json]
    opciones: --mapeo <ficha> (por defecto, la unica cerebro-digital/*/arquitectura/gitlab-tablero.md; tiene que estar
              en <raiz>/cerebro-digital/<modulo>/arquitectura/, o FRENA)
              --ficha <gitlab.md> (por defecto, la del mismo modulo; de otro modulo, FRENA)
              --tablero <carpeta> (solo puede ser cerebro-digital/<modulo>/backlog/ del modulo del mapeo)
              --raiz <carpeta> (la raiz del repo del Cerebro)
    <export.json>: la lista de issues como la devuelve la API REST (GET /projects/:id/issues, guardada por una
    persona) o un objeto {"issues": [...]} (lo que arma un MCP). Las etiquetas pueden venir como texto o como objetos
    con name. El padre por campo (parent_iid, o parent.iid) NO viene en REST: sale de GraphQL, de la jerarquia de
    work items (widgets -> hierarchy -> parent), y lo agrega quien arma el export.

Tres estados, nunca dos:  0 = OK   1 = HALLAZGO (o FRENA)   2 = SIN DATOS

POR QUE EXISTE. DEC-006 deja elegir el tablero, y hay proyectos cuyo tablero es GitLab Issues. GitLab no tiene tipo
ni estado como Azure: los pone el equipo con etiquetas, y cada equipo con las suyas. Sin una traduccion escrita, cada
sesion adivinaria que es una Historia y que tarjeta esta congelada. La traduccion vive en la ficha "GitLab como
tablero" del modulo (arquitectura/gitlab-tablero.md), y este script la aplica siempre igual.

QUE HACE. Lee la ficha de mapeo (tipo por etiqueta, estado por etiqueta, de donde sale el padre, que es un sprint)
y el export. --auditar mira lo que necesitan los auditores de tickets, tarjeta por tarjeta: sin tipo o con dos,
estado ambiguo o contradictorio con el abierto/cerrado de GitLab, Historia sin criterios de aceptacion, Feature,
Historia o Tarea sin padre, padre de un tipo que no corresponde, un secreto pegado en la descripcion, issues de
fuera del destino autorizado (la ficha arquitectura/gitlab.md) y las tarjetas congeladas (en un sprint y con estado
distinto de New: solo se comentan). --a-tablero-local, sin --escribir, muestra lo que crearia (con los candidatos a
duplicado que encuentra tablero-local.py buscar) y la huella de esa lista; con --escribir --plan <huella> crea esa
misma lista con bin/tablero-local.py: padres primero, el padre traducido a su #ID local. De cada issue pasan el
tipo, el estado, el titulo, una etiqueta y el sprint, cada uno en una linea, y el enlace al issue en el encabezado
del cuerpo de la tarjeta (solo ahi cuenta para saber que ya estaba: idempotente).

QUE NO HACE. No pide nada a GitLab, no lee el token, no escribe en GitLab. Sin mapeo cargado, o con un tipo o
estado que el tablero no conoce, no adivina: SIN DATOS. No escribe fuera de cerebro-digital/<modulo>/backlog/ del
modulo de la ficha de mapeo (GATE de TABLERO), sin la huella de la vista previa que vio la persona (el "si"), ni con
un candidato a duplicado (ante la duda, es duplicado). Valida todo antes de escribir: si un issue abierto no se
puede traducir, no escribe ninguno; si una escritura falla a mitad, sale HALLAZGO con la lista de lo ya escrito (no
deshace nada: lo mira una persona). No copia la descripcion ni el asignado: pueden traer datos de personas y el
backlog se versiona; quedan en GitLab, por el enlace. No importa los issues cerrados. No decide si una Tarea esta
bien escrita (bin/auditar-tarea.py) ni repite descripciones en la salida. Solo biblioteca estandar. ASCII puro.
"""

import argparse
import glob
import hashlib
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
from auditoria import secretos  # noqa: E402  el mismo criterio de secreto que auditar-diff.py y auditar-gitlab.py
from operacion import inventario  # noqa: E402  el mismo lector de tablas del Cerebro que el GATE de SERVIDOR

OK, HALLAZGO, SIN_DATOS = 0, 1, 2
E_OK, E_HALL, E_SD, E_AVISO = 'OK', 'HALLAZGO', 'SIN DATOS', 'AVISO'
RAIZ = os.path.dirname(AQUI)
TABLERO_LOCAL = os.path.join(AQUI, 'tablero-local.py')
RAYAS = inventario.RAYAS + ' '
plano, celdas, es_separador, limpio = inventario.plano, inventario.celdas, inventario.es_separador, inventario.limpio


def _modulo(nombre, archivo):
    spec = importlib.util.spec_from_file_location(nombre, os.path.join(AQUI, archivo))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# El modelo del tablero es el de bin/tablero-local.py, y el destino autorizado se lee con el mismo lector que
# bin/auditar-gitlab.py: se importan de ahi para no tener dos criterios.
tablero_local = _modulo('tablero_local', 'tablero-local.py')
auditar_gitlab = _modulo('auditar_gitlab', 'auditar-gitlab.py')
TIPOS, ESTADOS = tablero_local.TIPOS, tablero_local.ESTADOS

# El padre que corresponde a cada tipo (Epica > Feature > Historia > Tarea). Los que no estan no exigen padre.
PADRE_EXIGIDO = {'Feature': ('Epica',), 'Historia': ('Feature',), 'Tarea': ('Historia', 'Bug', 'Habilitador')}
PADRE_PERMITIDO = dict(PADRE_EXIGIDO, Bug=('Epica', 'Feature', 'Historia'), Habilitador=('Epica', 'Feature'))
NATIVOS = {'task': 'Tarea', 'incident': 'Bug'}
PAGINAS = (20, 100)      # per_page por defecto y maximo de la API: un export de ese tamanio justo puede estar cortado
MARCA_ORIGEN = '**Origen (GitLab):** '
CRITERIOS = re.compile(r'criterios de aceptacion|^\W*(escenario|esquema del escenario|scenario|scenario outline)\s*:', re.M)
PADRE_DESC = re.compile(r'^\W*padre\W*:\s*#(\d+)\b', re.M | re.I)

NO_MIRA = {
    'auditar': ('si cada Tarea o Historia esta bien escrita (bin/auditar-tarea.py y bin/auditar-historia.py, sobre su '
                'descripcion)', 'duplicados por objetivo (el GATE de deduplicacion lo decide la skill)',
                'si el modo es solo (DEC-006) y la tarjeta congelada no aplica: la lista igual, para que lo decida la skill',
                'datos personales en titulos y descripciones (los lee el auditor)', 'issues que no esten en el export'),
    'a-tablero-local': ('los issues cerrados: no se importan', 'si cada tarjeta esta bien escrita (--auditar y los auditores)',
                        'cambios posteriores en GitLab: es una foto del export, no una sincronizacion',
                        'duplicados por objetivo con otro titulo: buscar solo encuentra el mismo titulo; el resto lo '
                        'decide la skill antes del "si" (GATE de deduplicacion)',
                        'datos personales en los titulos (los lee la persona en la vista previa); la descripcion y el '
                        'asignado no se copian'),
}


# ---------------------------------------------------------------- tablas markdown

def es_molde(*cs):
    crudo = ''.join(cs)
    return '<' in crudo or '>' in crudo or not crudo.strip(RAYAS)


def tablas(texto):
    """[(seccion plana, encabezado plano, [filas limpias])], una por tabla con encabezado y separador."""
    res, seccion = [], ''
    lineas = texto.replace('\r\n', '\n').split('\n')
    i = 0
    while i < len(lineas):
        l = lineas[i]
        if l.startswith('#'):
            seccion = plano(l.lstrip('#'))
        f = celdas(l)
        if f is not None and i + 1 < len(lineas) and es_separador(celdas(lineas[i + 1]) or []):
            filas, j = [], i + 2
            while j < len(lineas) and celdas(lineas[j]) is not None:
                filas.append([limpio(c) for c in celdas(lineas[j])])
                j += 1
            res.append((seccion, [plano(c) for c in f], filas))
            i = j
            continue
        i += 1
    return res


def leer_texto(ruta):
    with open(ruta, 'rb') as h:
        return h.read().decode('utf-8', errors='replace').lstrip(inventario.BOM)


# ---------------------------------------------------------------- la ficha de mapeo

def ubicar_mapeo(raiz, mapeo):
    if mapeo:
        return (mapeo, '') if os.path.isfile(mapeo) else (None, 'no existe la ficha de mapeo %s' % mapeo)
    rutas = sorted(r for r in glob.glob(os.path.join(raiz, 'cerebro-digital', '*', 'arquitectura', 'gitlab-tablero.md'))
                   if os.path.basename(os.path.dirname(os.path.dirname(r))) != 'configuracion-ia')
    if not rutas:
        return None, ('ningun modulo de cerebro-digital/ tiene arquitectura/gitlab-tablero.md (la ficha de mapeo "GitLab '
                      'como tablero"): sin mapeo no se sabe que etiqueta es que tipo ni que estado')
    if len(rutas) > 1:
        return None, 'hay %d fichas de mapeo: hay que decir cual (--mapeo)' % len(rutas)
    return rutas[0], ''


def leer_mapeo(ruta):
    """(mapeo, motivo). Lo que falta o no se entiende es SIN DATOS: no se adivina."""
    tipos, estados, ajustes, problemas = {}, {}, {}, []
    for seccion, enc, filas in tablas(leer_texto(ruta)):
        if seccion.startswith('tipo por etiqueta') or seccion.startswith('estado por etiqueta'):
            destino, validos = (tipos, TIPOS) if seccion.startswith('tipo') else (estados, ESTADOS)
            for f in filas:
                if len(f) < 2 or es_molde(f[0], f[1]):
                    continue
                valor = [v for v in validos if plano(v) == plano(f[1])]
                if not valor:
                    problemas.append('"%s" no es un %s del tablero (%s)' % (f[1], 'tipo' if destino is tipos else 'estado',
                                                                          ', '.join(validos)))
                elif f[0] in destino or f[0] in (tipos if destino is estados else estados):
                    problemas.append('la etiqueta %s figura dos veces en el mapeo' % f[0])
                else:
                    destino[f[0]] = valor[0]
        elif seccion.startswith('ajustes') and len(enc) >= 2 and enc[0].startswith('ajuste') and enc[1].startswith('valor'):
            for f in filas:     # solo la tabla Ajuste | Valor: la de explicaciones, debajo, no pisa los valores
                if len(f) >= 2 and not es_molde(f[0], f[1]):
                    ajustes[plano(f[0])] = plano(f[1])
    if problemas:
        return None, 'el mapeo no se entiende: ' + '; '.join(problemas)
    if not tipos or not estados:
        return None, ('la ficha de mapeo %s no tiene filas cargadas en "Tipo por etiqueta" y "Estado por etiqueta" (solo '
                      'el molde): no se sabe que es cada issue' % ruta)
    padre = ajustes.get('fuente del padre')
    sprint = ajustes.get('sprint')
    nativos = ajustes.get('tipos nativos', '')
    return {'tipos': tipos, 'estados': estados,
            'padre': padre if padre in ('descripcion', 'campo', 'ninguna') else None,
            'padre_crudo': padre,
            'sprint': sprint if sprint in ('milestone', 'iteration', 'ninguno') else None,
            'sprint_crudo': sprint,
            'nativos': nativos in ('si', 'yes', 'true')}, ''


# ---------------------------------------------------------------- el destino autorizado (ficha gitlab.md)

def leer_destinos(ruta, raiz):
    """(destinos [(instancia, ruta)], motivo)."""
    if not ruta or not os.path.isfile(ruta):
        return None, 'no existe la ficha de GitLab %s: sin ficha, ningun GitLab esta autorizado' % (ruta or '(ninguna)')
    if not inventario.en_el_cerebro(ruta, raiz):
        return None, 'la ficha %s no esta adentro de %s: no autoriza nada' % (ruta, os.path.join(raiz, 'cerebro-digital'))
    try:
        filas, _ = auditar_gitlab.leer_ficha(ruta)      # el mismo lector y las mismas reglas (https, molde) del GATE
    except OSError as e:
        return None, 'no se pudo leer la ficha de GitLab: %s' % type(e).__name__
    res = [(f['instancia'], f['ruta']) for f in filas]
    if not res:
        return None, 'la tabla "Destino autorizado" de %s no tiene filas cargadas (solo el molde): nada esta autorizado' % ruta
    return res, ''


def en_destino(url, destinos):
    return any(url.startswith(inst + '/' + ruta + '/') for inst, ruta in destinos)


# ---------------------------------------------------------------- el export

def leer_export(ruta):
    """(issues normalizados, motivo). Lista blanca: de cada issue entra solo lo que se usa."""
    if not ruta:
        return None, 'falta --issues <export.json>'
    if not os.path.isfile(ruta):
        return None, 'no existe el export %s' % ruta
    try:
        datos = json.loads(leer_texto(ruta))
    except ValueError:
        return None, 'el export %s no es un JSON valido' % ruta
    if isinstance(datos, dict) and isinstance(datos.get('issues'), list):
        datos = datos['issues']
    if not isinstance(datos, list):
        return None, 'el export no es una lista de issues (ni un objeto con "issues")'
    if not datos:
        return None, 'el export esta vacio: no hay nada que mirar (un tablero vacio no es un tablero sano)'
    res = []
    for n, d in enumerate(datos, 1):
        if not isinstance(d, dict) or not isinstance(d.get('iid'), int):
            return None, 'el elemento %d del export no es un issue con iid' % n
        if d.get('state') not in ('opened', 'closed'):
            return None, 'el issue #%d tiene state %r: se espera opened o closed' % (d['iid'], d.get('state'))
        etiquetas = []
        for e in d.get('labels') or []:
            nombre = e.get('name') if isinstance(e, dict) else e
            if isinstance(nombre, str) and nombre.strip():
                etiquetas.append(nombre.strip())
        padre = d.get('parent_iid')
        if not isinstance(padre, int) and isinstance(d.get('parent'), dict):
            padre = d['parent'].get('iid')
        url = d.get('web_url') if isinstance(d.get('web_url'), str) else ''
        m = re.match(r'^https://[^/]+/(.+?)/-/', url)
        ms = d.get('milestone') if isinstance(d.get('milestone'), dict) else None
        it = d.get('iteration') if isinstance(d.get('iteration'), dict) else None
        asig = [a.get('username') for a in d.get('assignees') or [] if isinstance(a, dict) and isinstance(a.get('username'), str)]
        res.append({'iid': d['iid'], 'titulo': str(d.get('title') or '').strip(), 'abierto': d['state'] == 'opened',
                    'etiquetas': etiquetas, 'descripcion': str(d.get('description') or ''),
                    'milestone': str(ms.get('title') or '') if ms else '',
                    'iteration': str(it.get('title') or it.get('id') or '') if it else '',
                    'asignado': asig[0] if asig else '', 'url': url, 'proyecto': m.group(1) if m else '',
                    'nativo': plano(d.get('issue_type') or d.get('type') or ''),
                    'padre_campo': padre if isinstance(padre, int) else None})
    vistos = set()
    for i in res:
        if (i['proyecto'], i['iid']) in vistos:
            return None, 'el issue #%d figura dos veces en el export' % i['iid']
        vistos.add((i['proyecto'], i['iid']))
    return res, ''


# ---------------------------------------------------------------- la traduccion

def una_linea(texto):
    """Un campo de la tarjeta en una sola linea: un salto de linea en un titulo, una etiqueta o un milestone meteria
    otra clave en el encabezado de la tarjeta (estado, asignado, padre)."""
    return re.sub(r'\s+', ' ', str(texto or '')).strip()


def traducir(issues, mapeo, destinos):
    """Agrega a cada issue: tipo, tipos, estado, estados, problema de estado, padre, fuera, secreto."""
    for i in issues:
        i['fuera'] = (destinos is not None and bool(i['url']) and not en_destino(i['url'], destinos))
    # la referencia es el iid; con issues de mas de un proyecto (o de fuera del destino), ruta#iid
    varios = len(set(i['proyecto'] for i in issues if not i['fuera'])) > 1
    for i in issues:
        i['ref'] = ('%s#%d' % (i['proyecto'], i['iid'])) if (varios or i['fuera']) else i['iid']
        tipos = sorted(set(mapeo['tipos'][e] for e in i['etiquetas'] if e in mapeo['tipos']))
        if not tipos and mapeo['nativos'] and i['nativo'] in NATIVOS:
            tipos = [NATIVOS[i['nativo']]]
        i['tipos'] = tipos
        i['tipo'] = tipos[0] if len(tipos) == 1 else None
        est = sorted(set(mapeo['estados'][e] for e in i['etiquetas'] if e in mapeo['estados']))
        i['estados'] = est
        i['contradiccion'] = ''
        if len(est) > 1:
            i['estado'] = None
        elif not est:
            i['estado'] = 'New' if i['abierto'] else 'Closed'
        else:
            i['estado'] = est[0]
            if i['abierto'] and est[0] in ('Closed', 'Removed'):
                i['contradiccion'] = 'abierto en GitLab y %s por etiqueta' % est[0]
            elif not i['abierto'] and est[0] in ('New', 'Active'):
                i['contradiccion'] = 'cerrado en GitLab y %s por etiqueta' % est[0]
        if mapeo['padre'] == 'descripcion':
            m = PADRE_DESC.search(i['descripcion'])
            i['padre'] = int(m.group(1)) if m else None
        elif mapeo['padre'] == 'campo':
            i['padre'] = i['padre_campo']
        else:
            i['padre'] = None
        i['secreto'] = bool(secretos.formatos(i['titulo'] + '\n' + i['descripcion']))
        i['secreto_titulo'] = bool(secretos.formatos(i['titulo']))
        etiqueta = [e for e in i['etiquetas'] if e not in mapeo['tipos'] and e not in mapeo['estados']]
        i['etiqueta'] = una_linea(etiqueta[0]) if etiqueta else ''
        i['sprint'] = una_linea(i['milestone'] if mapeo['sprint'] == 'milestone' else
                                i['iteration'] if mapeo['sprint'] == 'iteration' else '')
        i['titulo_linea'] = una_linea(i['titulo'])
    indice = dict(((i['proyecto'], i['iid']), i) for i in issues)
    for i in issues:
        i['padre_issue'] = indice.get((i['proyecto'], i['padre'])) if i['padre'] is not None else None
    return issues


def refs(lista):
    return ', '.join('#%s' % x['ref'] for x in lista[:30]) + (' (y %d mas)' % (len(lista) - 30) if len(lista) > 30 else '')


class Informe(object):
    def __init__(self):
        self.chequeos, self.tarjetas = [], {}

    def anotar(self, cid, estado, detalle, lista=None):
        self.chequeos.append({'id': cid, 'estado': estado, 'detalle': detalle})
        if lista:
            self.tarjetas[cid] = [x['ref'] for x in lista]

    def lista(self, cid, lista, si_mal, si_bien, estado_mal=E_HALL):
        if lista:
            self.anotar(cid, estado_mal, '%s: %s' % (si_mal, refs(lista)), lista)
        else:
            self.anotar(cid, E_OK, si_bien)


def auditar(issues, mapeo, destinos, motivo_destino, inf):
    if destinos is None:
        inf.anotar('destino', E_SD, motivo_destino)
    else:
        sin_url = [i for i in issues if not i['url']]
        fuera = [i for i in issues if i['fuera']]
        if fuera:
            inf.anotar('destino', E_HALL, 'issues de fuera del destino autorizado (no existen para la IA y no se traducen): '
                       + refs(fuera), fuera)
        elif sin_url:
            inf.anotar('destino', E_SD, 'issues sin web_url: no se puede saber de que proyecto son: ' + refs(sin_url))
        else:
            inf.anotar('destino', E_OK, 'todos los issues son del destino autorizado')
    n = len(issues)
    if n in PAGINAS:
        inf.anotar('export-completo', E_AVISO, 'el export tiene %d issues justos, el tamanio de una pagina de la API: puede '
                   'faltar el resto (mirar el encabezado X-Next-Page al exportar)' % n)
    else:
        inf.anotar('export-completo', E_OK, '%d issues en el export' % n)
    dentro = [i for i in issues if not i['fuera']]
    abiertos = [i for i in dentro if i['abierto']]
    inf.lista('sin-tipo', [i for i in abiertos if not i['tipos']], 'issues abiertos sin etiqueta de tipo',
              'todos los issues abiertos tienen tipo')
    inf.lista('tipo-ambiguo', [i for i in abiertos if len(i['tipos']) > 1], 'issues con mas de un tipo',
              'ningun issue tiene dos tipos')
    inf.lista('estado-ambiguo', [i for i in dentro if len(i['estados']) > 1], 'issues con mas de una etiqueta de estado',
              'ningun issue tiene dos estados')
    inf.lista('estado-contradictorio', [i for i in dentro if i['contradiccion']],
              'el estado por etiqueta contradice el abierto/cerrado de GitLab', 'ningun estado contradice a GitLab')
    inf.lista('historia-sin-criterios', [i for i in abiertos if i['tipo'] == 'Historia' and
                                         not CRITERIOS.search(plano(i['descripcion']))],
              'Historias abiertas sin criterios de aceptacion (ni la seccion ni un Escenario)',
              'toda Historia abierta trae criterios de aceptacion')
    inf.lista('secreto-en-descripcion', [i for i in dentro if i['secreto']],
              'un token o clave con formato conocido en el titulo o la descripcion (el valor no se muestra; si es real, se '
              'revoca: borrarlo no alcanza)', 'sin tokens ni claves con formato conocido')
    exigen = [i for i in abiertos if i['tipo'] in PADRE_EXIGIDO]
    if mapeo['padre'] in (None, 'ninguna'):
        motivo = ('la ficha de mapeo no dice de donde sale el padre (Fuente del padre: %s)' % (mapeo['padre_crudo'] or 'sin declarar'))
        for cid in ('sin-padre', 'padre-invalido', 'padre-fuera-del-export'):
            inf.anotar(cid, E_SD, motivo)
    else:
        inf.lista('sin-padre', [i for i in exigen if i['padre'] is None], 'Features, Historias o Tareas abiertas sin padre',
                  'toda Feature, Historia y Tarea abierta tiene padre')
        inf.lista('padre-invalido', [i for i in abiertos if i['tipo'] in PADRE_PERMITIDO and i['padre_issue'] is not None
                                     and i['padre_issue']['tipo'] and i['padre_issue']['tipo'] not in PADRE_PERMITIDO[i['tipo']]],
                  'el padre no es del tipo que corresponde (Epica > Feature > Historia > Tarea)', 'cada padre es del tipo que corresponde')
        inf.lista('padre-fuera-del-export', [i for i in abiertos if i['padre'] is not None and i['padre_issue'] is None],
                  'el padre no esta en el export (puede estar en otra pagina o en otro proyecto): mirarlo a mano',
                  'todos los padres estan en el export', estado_mal=E_AVISO)
    if mapeo['sprint'] in (None, 'ninguno'):
        inf.anotar('congeladas', E_SD, 'la ficha de mapeo no dice que es un sprint (Sprint: %s): no se puede saber que '
                   'tarjeta esta congelada, y ante la duda esta congelada' % (mapeo['sprint_crudo'] or 'sin declarar'))
        return None
    cong = [i for i in abiertos if i['sprint'] and i['estado'] not in (None, 'New')]
    inf.lista('congeladas', cong, 'tarjetas congeladas (en un sprint y con estado distinto de New): solo se comentan, '
              'en modo equipo', 'ninguna tarjeta abierta esta congelada', estado_mal=E_AVISO)
    return [i['ref'] for i in cong]


def estado_final(chequeos):
    est = [c['estado'] for c in chequeos]
    if E_HALL in est:
        return HALLAZGO
    if E_SD in est or E_OK not in est:
        return SIN_DATOS
    return OK


# ---------------------------------------------------------------- al tablero local

def bloqueos(issues):
    """Lo que impide traducir un issue abierto: [(issue, motivo)]."""
    res = []
    for i in issues:
        if not i['abierto']:
            continue
        if i['fuera']:
            res.append((i, 'de fuera del destino autorizado'))
        elif not i['tipos']:
            res.append((i, 'sin tipo'))
        elif len(i['tipos']) > 1:
            res.append((i, 'con mas de un tipo'))
        elif i['estado'] is None:
            res.append((i, 'con mas de un estado'))
        elif i['contradiccion']:
            res.append((i, i['contradiccion']))
        elif i['secreto_titulo']:
            res.append((i, 'con un secreto en el titulo (no se copia al Cerebro)'))
        elif not i['titulo_linea']:
            res.append((i, 'sin titulo'))
    return res


def orden_padres_primero(lista):
    por_clave = dict(((i['proyecto'], i['iid']), i) for i in lista)
    vistos, res = set(), []

    def visitar(i, camino):
        k = (i['proyecto'], i['iid'])
        if k in vistos or k in camino:
            return
        p = i['padre_issue']
        if p is not None and (p['proyecto'], p['iid']) in por_clave:
            visitar(p, camino | {k})
        vistos.add(k)
        res.append(i)

    for i in sorted(lista, key=lambda x: (x['proyecto'], x['iid'])):
        visitar(i, frozenset())
    return res


def correr_tablero(dir_, *args):
    r = subprocess.run([sys.executable, '-I', TABLERO_LOCAL, '--tablero', dir_] + list(args), capture_output=True,
                       text=True, encoding='utf-8', errors='replace', timeout=120)
    return r.returncode, (r.stdout or '') + (r.stderr or '')


def origen_de(cuerpo):
    """La URL del issue, SOLO si esta donde la escribe este script: la linea que sigue al titulo de la tarjeta. Una
    linea "Origen" en otro lado (escrita a mano, o copiada) no cuenta."""
    lineas = cuerpo.lstrip('\n').split('\n')
    if len(lineas) >= 3 and lineas[0].startswith('# ') and not lineas[1].strip() and lineas[2].startswith(MARCA_ORIGEN):
        return lineas[2][len(MARCA_ORIGEN):].strip()
    return None


def planificar(issues, dir_):
    """La vista previa: (crear, ya_estaban). Cada fila de crear trae sus candidatos a duplicado."""
    existentes = {}
    if os.path.isdir(dir_):
        for nid, (_, _, cuerpo) in tablero_local.items(dir_).items():
            url = origen_de(cuerpo)
            if url:
                existentes[url] = nid
    local, crear, ya = {}, [], []
    for i in orden_padres_primero([x for x in issues if x['abierto']]):
        k = (i['proyecto'], i['iid'])
        p = i['padre_issue']
        padre = local.get((p['proyecto'], p['iid'])) if p is not None else None
        fila = {'ref': i['ref'], 'tipo': i['tipo'], 'estado': i['estado'], 'titulo': i['titulo_linea'],
                'etiqueta': i['etiqueta'], 'iteracion': i['sprint'], 'url': i['url'], 'padre_local': padre,
                'padre_gitlab': i['padre'], 'clave': k}
        if i['url'] in existentes:
            local[k] = existentes[i['url']]
            ya.append(dict(fila, id=existentes[i['url']]))
            continue
        local[k] = '(nuevo #%s)' % i['ref']
        candidatos = []
        if os.path.isdir(dir_):
            rc, out = correr_tablero(dir_, 'buscar', i['titulo_linea'], '--abiertos', '--json')
            try:
                candidatos = [c['id'] for c in json.loads(out)] if rc == 0 else None
            except (ValueError, KeyError, TypeError):
                candidatos = None
        fila['candidatos'] = candidatos
        crear.append(fila)
    return crear, ya


def huella(crear, dir_):
    """Doce hex que resumen la lista mostrada (y el tablero): el "si" de la persona es sobre esta lista exacta."""
    canon = [[str(c['ref']), c['tipo'], c['estado'], c['titulo'], c['etiqueta'], c['iteracion'], str(c['padre_local']),
              c['url']] for c in crear]
    texto = json.dumps([os.path.normcase(os.path.realpath(dir_)), canon], ensure_ascii=True, sort_keys=True)
    return hashlib.sha256(texto.encode('ascii')).hexdigest()[:12]


def escribir_plan(crear, ya, dir_):
    """(creados, motivo). Si falla a mitad, devuelve lo creado hasta ahi y el motivo."""
    local = dict((c['clave'], c['id']) for c in ya)
    creados = []
    for c in crear:
        padre = c['padre_local']
        if isinstance(padre, str):
            padre = local.get(next((x['clave'] for x in crear if '(nuevo #%s)' % x['ref'] == padre), None))
        os.makedirs(dir_, exist_ok=True)
        fd, cuerpo = tempfile.mkstemp(suffix='.md', prefix='gitlab-tablero-')
        with os.fdopen(fd, 'w', encoding='utf-8', newline='\n') as h:
            h.write('# %s %s\n\n%s%s\n\nLa descripcion vive en GitLab, en el enlace de arriba: no se copia (puede traer '
                    'datos de personas, y el backlog se versiona).\n' % (c['tipo'], c['titulo'], MARCA_ORIGEN, c['url']))
        args = ['crear', '--tipo', c['tipo'], '--titulo', c['titulo'], '--etiqueta', c['etiqueta'], '--iteracion',
                c['iteracion'], '--cuerpo', cuerpo, '--json']
        if isinstance(padre, int) and padre:
            args += ['--padre', str(padre)]
        rc, out = correr_tablero(dir_, *args)
        try:
            os.remove(cuerpo)
        except OSError:
            pass
        try:
            nid = json.loads(out)['id'] if rc == 0 else None
        except (ValueError, KeyError, TypeError):
            nid = None
        if not isinstance(nid, int):
            return creados, 'tablero-local.py no pudo crear #%s (codigo %d)' % (c['ref'], rc)
        local[c['clave']] = nid
        creados.append(dict(c, id=nid, padre_local=padre))
        if c['estado'] != 'New':
            # M-100: el estado del mapeo es canonico (el de Azure); en el tablero va la columna de su mismo GRUPO
            conf = tablero_local.cargar_config(dir_)[0]
            destino = tablero_local.nombre_para(conf, c['estado'])
            if not destino:
                return creados, 'el tablero no tiene una columna del grupo de %s: #%d queda en el inicial' % (c['estado'], nid)
            grupo = tablero_local.grupo_de(conf, destino)
            extra = ['--confirmado'] if c['estado'] == 'Resolved' else []   # como antes: solo lo que la vista previa marco REVISAR
            if grupo == 'inicial':
                continue
            rc, out = correr_tablero(dir_, 'estado', str(nid), destino, *extra)
            if rc != 0:
                return creados, 'tablero-local.py no pudo pasar #%d a %s (codigo %d)' % (nid, destino, rc)
    return creados, ''


# ---------------------------------------------------------------- salida

def imprimir(a, d, lineas, codigo):
    if a.json:
        print(json.dumps(d, ensure_ascii=True, indent=1))
    else:
        print('\n'.join(lineas))
    return codigo


def cortar(a, modo, motivo, frena=False):
    nombre = 'FRENA' if frena else 'SIN DATOS'
    return imprimir(a, {'modo': modo, 'estado': nombre, 'motivo': motivo, 'chequeos': [], 'no_mira': list(NO_MIRA[modo])},
                    ['GITLAB COMO TABLERO (%s) -- %s' % (modo, nombre), '  %s: %s' % (nombre, motivo),
                     '  Lo que este script NO mira: ' + '; '.join(NO_MIRA[modo]) + '.'], HALLAZGO if frena else SIN_DATOS)


def modulo_del_mapeo(ruta, raiz):
    """La carpeta del modulo si el mapeo esta en <raiz>/cerebro-digital/<modulo>/arquitectura/; si no, None."""
    arq = os.path.dirname(os.path.realpath(ruta))
    modulo = os.path.dirname(arq)
    base = os.path.realpath(os.path.join(raiz, 'cerebro-digital'))
    if (os.path.basename(arq) != 'arquitectura' or os.path.normcase(os.path.dirname(modulo)) != os.path.normcase(base)
            or os.path.basename(modulo) == 'configuracion-ia'):
        return None
    return modulo


def fila_de(c, escritura):
    padre = c['padre_local']
    if isinstance(padre, int):
        txt = '  (padre #%d local)' % padre
    elif isinstance(padre, str):
        txt = '  (padre: %s)' % padre
    elif c['padre_gitlab'] is not None:
        txt = '  (padre #%s de GitLab: no se importa, queda sin padre)' % c['padre_gitlab']
    else:
        txt = ''
    l = '  %s %-11s %-9s %s <- #%s%s' % ('creado ' if escritura else 'crearia', c['tipo'], c['estado'], c['titulo'][:60],
                                         c['ref'], txt)
    if escritura:
        l += ' -> #%d' % c['id']
    if c['estado'] == 'Resolved':
        l += '  << REVISAR: abierto en GitLab y Resolved por etiqueta'
    if c.get('candidatos'):
        l += '  << POSIBLE DUPLICADO de #%s' % ', #'.join(str(x) for x in c['candidatos'])
    elif c.get('candidatos') is None and not escritura:
        l += '  << no se pudo buscar duplicados: SIN DATOS'
    return l


def publico(c):
    return dict((k, v) for k, v in c.items() if k != 'clave')


def main():
    ap = argparse.ArgumentParser(description='GitLab Issues como tablero: auditar el export o bajarlo al tablero local.')
    modo = ap.add_mutually_exclusive_group()
    modo.add_argument('--auditar', action='store_true')
    modo.add_argument('--a-tablero-local', action='store_true')
    ap.add_argument('--issues', default='')
    ap.add_argument('--mapeo', default='')
    ap.add_argument('--ficha', default='')
    ap.add_argument('--raiz', default=RAIZ)
    ap.add_argument('--tablero', default='')
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--escribir', action='store_true')
    ap.add_argument('--plan', default=None, help='la huella que imprimio la vista previa')
    ap.add_argument('--json', action='store_true')
    a = ap.parse_args()
    if not a.auditar and not a.a_tablero_local:
        print('SIN DATOS -- falta el modo: --auditar o --a-tablero-local.')
        return SIN_DATOS
    m = 'auditar' if a.auditar else 'a-tablero-local'
    if a.dry_run and a.escribir:
        return cortar(a, m, '--dry-run y --escribir juntos: no se sabe que se pidio, y no se escribe')
    raiz = os.path.abspath(a.raiz)
    ruta_mapeo, motivo = ubicar_mapeo(raiz, a.mapeo)
    if not ruta_mapeo:
        return cortar(a, m, motivo)
    modulo = modulo_del_mapeo(ruta_mapeo, raiz)
    if modulo is None:
        return cortar(a, m, 'la ficha de mapeo %s no esta en %s: un mapeo armado en otro lado no autoriza ningun '
                      'tablero (GATE de TABLERO). No se escribio nada.' % (
                          ruta_mapeo, os.path.join(raiz, 'cerebro-digital', '<modulo>', 'arquitectura')), frena=True)
    ficha = a.ficha or os.path.join(modulo, 'arquitectura', 'gitlab.md')
    if os.path.normcase(os.path.dirname(os.path.realpath(ficha))) != os.path.normcase(os.path.join(modulo, 'arquitectura')):
        return cortar(a, m, 'la ficha de GitLab %s no es del modulo de la ficha de mapeo (%s): no se mezclan destinos '
                      'de dos modulos. No se escribio nada.' % (ficha, os.path.basename(modulo)), frena=True)
    mapeo, motivo = leer_mapeo(ruta_mapeo)
    if mapeo is None:
        return cortar(a, m, motivo)
    issues, motivo = leer_export(a.issues)
    if issues is None:
        return cortar(a, m, motivo)
    destinos, motivo_destino = leer_destinos(ficha, raiz)
    traducir(issues, mapeo, destinos)
    abiertos = sum(1 for i in issues if i['abierto'])
    if not abiertos:
        return cortar(a, m, 'el export no tiene ningun issue abierto: no hay tablero que mirar (puede ser un filtro '
                      'state=closed al exportar)')
    cabeza = '  Export: %s (%d issues: %d abiertos, %d cerrados)  Mapeo: %s' % (a.issues, len(issues), abiertos,
                                                                           len(issues) - abiertos, ruta_mapeo)

    if m == 'auditar':
        inf = Informe()
        cong = auditar(issues, mapeo, destinos, motivo_destino, inf)
        codigo = estado_final(inf.chequeos)
        nombre = {OK: 'OK', HALLAZGO: 'HALLAZGO', SIN_DATOS: 'SIN DATOS'}[codigo]
        cuenta = dict((e, sum(1 for c in inf.chequeos if c['estado'] == e)) for e in (E_OK, E_HALL, E_SD, E_AVISO))
        lineas = ['GITLAB COMO TABLERO (auditar) -- %s' % nombre, cabeza]
        lineas += ['  %-10s %-24s %s' % (c['estado'], c['id'], c['detalle']) for c in inf.chequeos]
        lineas.append('  Resumen: %d OK, %d HALLAZGO, %d SIN DATOS, %d AVISO' % (cuenta[E_OK], cuenta[E_HALL], cuenta[E_SD], cuenta[E_AVISO]))
        lineas.append('  Lo que este script NO mira: ' + '; '.join(NO_MIRA[m]) + '.')
        return imprimir(a, {'modo': m, 'estado': nombre, 'export': a.issues, 'mapeo': ruta_mapeo, 'chequeos': inf.chequeos,
                            'tarjetas': inf.tarjetas, 'congeladas': cong, 'cuenta': cuenta, 'no_mira': list(NO_MIRA[m])},
                        lineas, codigo)

    # --a-tablero-local
    if destinos is None:
        return cortar(a, m, motivo_destino)
    sin_url = [i for i in issues if i['abierto'] and not i['url']]
    if sin_url:
        return cortar(a, m, 'issues abiertos sin web_url: no se puede saber de que proyecto son ni hacerlo idempotente: '
                      + refs(sin_url))
    propio = os.path.join(modulo, 'backlog')
    dir_ = os.path.abspath(a.tablero) if a.tablero else propio
    if os.path.normcase(os.path.realpath(dir_)) != os.path.normcase(os.path.realpath(propio)):
        return cortar(a, m, '%s no es el tablero autorizado: con tablero local es solo %s, la carpeta backlog/ del modulo '
                      'de la ficha de mapeo (GATE de TABLERO). No se escribio nada.' % (dir_, propio), frena=True)
    no_mira = list(NO_MIRA[m])
    bl = bloqueos(issues)
    if bl:
        detalle = '; '.join('#%s %s' % (i['ref'], porque) for i, porque in bl[:30])
        lineas = ['GITLAB COMO TABLERO (a-tablero-local) -- HALLAZGO', cabeza,
                  '  HALLAZGO: %d issue(s) abierto(s) no se pueden traducir, y la validacion es antes de escribir: no se '
                  'escribe ninguno: %s' % (len(bl), detalle),
                  '  Se arregla en GitLab (o en la ficha de mapeo) y se vuelve a exportar. No se escribio nada.',
                  '  Lo que este script NO mira: ' + '; '.join(no_mira) + '.']
        return imprimir(a, {'modo': m, 'estado': 'HALLAZGO', 'bloqueos': [{'ref': i['ref'], 'motivo': p} for i, p in bl],
                            'creados': [], 'ya_estaban': [], 'no_mira': no_mira}, lineas, HALLAZGO)
    crear, ya = planificar(issues, dir_)
    h = huella(crear, dir_)
    cerrados = [i['ref'] for i in issues if not i['abierto']]
    aviso = ('La descripcion y el asignado de cada issue NO se copian (pueden traer datos de personas, y el backlog se '
             'versiona): la tarjeta lleva el titulo y el enlace al issue.')
    base = {'modo': m, 'tablero': dir_, 'huella': h, 'ya_estaban': [publico(c) for c in ya],
            'cerrados_no_se_importan': cerrados, 'aviso': aviso, 'no_mira': no_mira}

    if not a.escribir:
        sin_busqueda = [c for c in crear if c['candidatos'] is None and os.path.isdir(dir_)]
        estado = 'SIN DATOS' if sin_busqueda else 'OK'
        lineas = ['GITLAB COMO TABLERO (a-tablero-local) -- %s  (vista previa: no se escribio nada) -> %s' % (estado, dir_), cabeza]
        lineas += [fila_de(c, False) for c in crear]
        lineas += ['  ya estaba  #%s -> #%d local (no se duplica)' % (c['ref'], c['id']) for c in ya]
        if cerrados:
            lineas.append('  No se importan (cerrados): %d' % len(cerrados))
        lineas.append('  ' + aviso)
        if crear:
            lineas.append('  Huella: %s  -- con el "si" de la persona sobre ESTA lista: el mismo comando con --escribir '
                          '--plan %s' % (h, h))
        lineas.append('  Lo que este script NO mira: ' + '; '.join(no_mira) + '.')
        return imprimir(a, dict(base, estado=estado, escritura=False, crearia=[publico(c) for c in crear]), lineas,
                        SIN_DATOS if sin_busqueda else OK)

    if not a.plan:
        return cortar(a, m, '--escribir exige --plan <huella>: la huella de la vista previa que vio la persona (su "si" '
                      'es sobre esa lista). No se escribio nada.', frena=True)
    if a.plan != h:
        return cortar(a, m, 'la huella %s no es la de esta lista (%s): el export, el tablero o el mapeo cambiaron desde la '
                      'vista previa. Se vuelve a mostrar y a preguntar. No se escribio nada.' % (a.plan, h), frena=True)
    dudosos = [c for c in crear if c['candidatos'] or (c['candidatos'] is None and os.path.isdir(dir_))]
    if dudosos:
        return cortar(a, m, 'posibles duplicados (ante la duda, es duplicado): %s. Se resuelve antes con la persona; no '
                      'se escribio nada.' % '; '.join('#%s con #%s' % (c['ref'], ', #'.join(str(x) for x in c['candidatos'] or ['?']))
                                                    for c in dudosos), frena=True)
    creados, motivo = escribir_plan(crear, ya, dir_)
    estado = 'HALLAZGO' if motivo else 'OK'
    lineas = ['GITLAB COMO TABLERO (a-tablero-local) -- %s  (escritura) -> %s' % (estado, dir_), cabeza]
    lineas += [fila_de(c, True) for c in creados]
    lineas += ['  ya estaba  #%s -> #%d local (no se duplica)' % (c['ref'], c['id']) for c in ya]
    if motivo:
        lineas.append('  HALLAZGO: la escritura se corto a mitad: %s. Quedaron escritas %d de %d tarjetas (las de arriba); '
                      'no se deshace nada: lo mira una persona.' % (motivo, len(creados), len(crear)))
    if cerrados:
        lineas.append('  No se importan (cerrados): %d' % len(cerrados))
    lineas.append('  ' + aviso)
    lineas.append('  Lo que este script NO mira: ' + '; '.join(no_mira) + '.')
    return imprimir(a, dict(base, estado=estado, escritura=True, creados=[publico(c) for c in creados], motivo=motivo,
                            pendientes=[publico(c) for c in crear[len(creados):]]), lineas, HALLAZGO if motivo else OK)


if __name__ == '__main__':
    try:
        if hasattr(sys.stdout, 'reconfigure'):
            sys.stdout.reconfigure(errors='replace')
        sys.exit(main())
    except Exception as e:
        print('SIN DATOS -- error del script: %s: %s' % (type(e).__name__, e))
        sys.exit(SIN_DATOS)
