#!/usr/bin/env python3
"""Si la arquitectura de un modulo esta documentada lo suficiente para trabajar: la vista C4 y la cobertura de arc42,
leidas de las fichas del Cerebro. SOLO LECTURA.

    python -I bin/vista-arquitectura.py [--modulo <nombre>] [--raiz <raiz-del-repo>] [--json]
    python -I bin/vista-arquitectura.py --ficha <ruta-de-un-vista-c4.md> [--json]

    --modulo   el modulo de cerebro-digital/ (por defecto, el unico que tiene arquitectura/; con varios, hay que decirlo)
    --raiz     la raiz del repositorio del Cerebro (por defecto, la de este script)
    --ficha    mide solo la parte C4 de un vista-c4.md suelto (el borrador, antes de promoverlo); sin arc42

Tres estados, nunca dos:  0 = OK   1 = HALLAZGO   2 = SIN DATOS
  0 = las dos tablas de la vista C4 tienen filas cargadas y son coherentes entre si y con su diagrama
  1 = una inconsistencia real: un contenedor sin repositorio, una fila sin fuente ni "supuesto", una fuente que quedo
      como la del molde, o un diagrama que nombra algo que no esta en ninguna tabla
  2 = no hay vista C4, alguna de sus dos tablas tiene solo la fila de molde, o algo no se pudo leer (un diagrama de
      un tipo que este script no lee, una tabla sin su columna, una fila con otra cantidad de celdas que su
      encabezado). El template recien clonado da 2, nunca 0.

LA VISTA C4 (cerebro-digital/<modulo>/arquitectura/vista-c4.md):
  Tablas      la de contexto (encabezado que empieza con "Actor") y la de contenedores ("Contenedor"). Una fila
              cuenta si su primera celda no es un molde. Molde es una celda vacia, una raya, o una celda que ENTERA
              (sin acentos graves) es <...> o "<...> o supuesto": un generico en codigo (List<Pedido>) no es molde.
              Las celdas se parten en las barras sin escapar.
  Fuente      cada fila cargada tiene Fuente (una DEC, una ficha, un archivo:linea) o dice "supuesto" en la Fuente o
              en el Estado. Sin ninguna de las dos: HALLAZGO. "X o supuesto" (la eleccion del molde): HALLAZGO.
  Repositorio cada contenedor nombra su repositorio; vacio o molde: HALLAZGO. Marcado pendiente: AVISO (pendiente).
              Fuera de back/, front/ o infra/: AVISO.
  Diagrama    los bloques mermaid de la ficha (flowchart, graph o C4*; las sentencias separadas por ";" cuentan cada
              una). Cada nodo se compara por nombre normalizado (sin acentos, mayusculas, signos ni espacios de mas),
              por su etiqueta (lo de antes del primer <br, sin etiquetas HTML) o por su identificador, con los
              nombres de las dos tablas. Uno que no esta: HALLAZGO. No cuentan las agrupaciones (subgraph, *Boundary)
              ni los nodos de despliegue; un System() que no esta (puede ser el sistema mismo): AVISO. Un elemento
              de una tabla que no esta en el diagrama: AVISO. Sin diagrama: AVISO. Con las dos tablas solo con el
              molde, el diagrama no se compara.

LA COBERTURA DE ARC42 (informativa: no cambia la salida). Las 12 secciones de la plantilla arc42 y la ficha del
modulo donde vive cada una (la constante ARC42): "cargada", "vacia" (la ficha existe y tiene solo el molde, o la
decision esta pendiente) o "sin ficha" (y donde se propone escribirla). Una ficha que nace vacia no es HALLAZGO: es
SIN DATOS de esa seccion. El Estado de una DEC es su parrafo entero: un ALERTA o un molde en cualquiera de sus
lineas la deja pendiente. La seccion 9 cuenta solo DEC de arquitectura del producto: las del ecosistema y del
proceso (DEC_ECOSISTEMA) no cuentan, y si solo quedan las que trae el template (DEC_DEL_TEMPLATE), es "vacia".

POR QUE EXISTE. La skill arquitectura-e-infraestructura (references/disenar-arquitectura.md) pide que cada elemento
de la vista C4 tenga su fuente o su "supuesto", y que el diagrama salga de las tablas. Eso lo miraba el modelo
leyendo, y se le pasaban una fila sin fuente o un nodo que nadie cargo en la tabla. Este script lo cuenta siempre
igual, y dice que secciones de arc42 tienen donde vivir y si estan cargadas.

QUE HACE. Lee las fichas del modulo (vista-c4.md, decisiones.md, esqueleto-proyectos.md, infraestructura.md,
aplicacion/deuda.md y las propuestas, si existen) y cuenta.

QUE NO HACE. No escribe nada, no se conecta a nada y no corre nada. No juzga si la arquitectura es buena ni si una
fuente citada existe y dice eso (eso lo mira el verificador, con disenar-arquitectura.md). Solo biblioteca estandar.
ASCII puro en este archivo.
"""

import argparse
import json
import os
import re
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
sys.path.insert(0, AQUI)
from operacion.inventario import BOM, RAYAS, plano, celdas, es_separador  # noqa: E402  el lector de tablas comun

OK, HALLAZGO, SIN_DATOS = 0, 1, 2
NOMBRE = {OK: 'OK', HALLAZGO: 'HALLAZGO', SIN_DATOS: 'SIN DATOS'}
ALERTA = chr(0x26A0)
# Un molde: <algo> (no una etiqueta HTML comun) o lo mismo con comillas angulares simples. Puede ocupar mas de una
# linea (<completar: ...> partido en dos), hasta 600 caracteres.
MOLDE = re.compile(r'<(?!/?(?:br|b|i|em|strong|code|sub|sup|p)\s*/?>)[^<>]{1,600}>|' + chr(0x2039) + '[^' + chr(0x203A)
                   + r']{0,600}' + chr(0x203A))
# Una CELDA es molde solo si entera (sin acentos graves ni negrita) es <...> o "<...> o supuesto": un generico en
# codigo (List<Pedido>, Cola<Evento>) no es molde.
MOLDE_CELDA = re.compile(r'^(?:<[^<>]+>|' + chr(0x2039) + '[^' + chr(0x203A) + ']*' + chr(0x203A) + r')'
                         r'(?:\s+o\s+\W*\s*supuesto)?$', re.I)
# Las etiquetas HTML que Mermaid acepta en una etiqueta de nodo: se sacan antes de comparar.
RX_HTML = re.compile(r'</?(?:br|b|i|em|strong|code|sub|sup|p|span|small|u)\b[^<>]*>', re.I)
# Seccion 9 de arc42: DEC que no son de arquitectura del producto (el ecosistema y el proceso: donde vive el codigo,
# el modo desatendido, el modo de trabajo y el tablero), y las de arquitectura que ya vienen confirmadas con el
# template (los modulos de dominio con capas): con solo esas, el proyecto todavia no decidio nada propio.
DEC_ECOSISTEMA = ('DEC-001', 'DEC-005', 'DEC-006')
DEC_DEL_TEMPLATE = ('DEC-002',)
PREFIJOS_REPO = ('back/', 'front/', 'infra/')
FICHA_C4 = 'arquitectura/vista-c4.md'
# arc42 (12 secciones) -> donde vive en el modulo. Tipos:
#   seccion    la seccion de una ficha cuyo titulo empieza asi (sin acentos): cargada si no tiene marcas de molde
#   dec        esas DEC de decisiones.md: cargada si todas tienen el Estado sin la marca de pendiente
#   decs       decisiones.md: cargada si al menos una DEC propia (ni DEC_ECOSISTEMA ni DEC_DEL_TEMPLATE) esta decidida
#   tabla      la tabla de una ficha cuyo encabezado empieza asi; cargada si la columna clave tiene una fila sin molde
#   propuesta  no hay ficha en el template: se propone esta; si alguien la escribio, se mira como cualquier tabla
ARC42 = (
    (1, 'Introduccion y objetivos', 'seccion', 'arquitectura/esqueleto-proyectos.md', '1. contexto y objetivos tecnicos'),
    (2, 'Restricciones', 'dec', 'arquitectura/decisiones.md', ('DEC-001', 'DEC-007')),
    (3, 'Contexto y alcance', 'tabla', FICHA_C4, ('actor', 0)),
    (4, 'Estrategia de solucion', 'dec', 'arquitectura/decisiones.md', ('DEC-002', 'DEC-003')),
    (5, 'Bloques de construccion', 'tabla', FICHA_C4, ('contenedor', 0)),
    (6, 'Ejecucion', 'propuesta', 'arquitectura/ejecucion.md',
     'los escenarios de ejecucion: una fila por flujo importante, que contenedores toca y en que orden'),
    (7, 'Despliegue', 'tabla', 'arquitectura/infraestructura.md', ('elemento', 0)),
    (8, 'Conceptos transversales', 'seccion', 'arquitectura/esqueleto-proyectos.md', 'convenciones de codigo'),
    (9, 'Decisiones de arquitectura', 'decs', 'arquitectura/decisiones.md', None),
    (10, 'Requisitos de calidad', 'propuesta', 'arquitectura/calidad.md',
     'los atributos de calidad como escenarios medibles (disenar-arquitectura.md)'),
    (11, 'Riesgos y deuda tecnica', 'tabla', 'aplicacion/deuda.md', ('#', 1)),
    (12, 'Glosario', 'propuesta', 'funcional/glosario.md', 'el glosario de dominio que anuncia el pilar funcional'),
)
ELEMENTO_C4 = re.compile(r'^(Person|System|SystemDb|SystemQueue|Container|ContainerDb|ContainerQueue|Component|'
                         r'ComponentDb|ComponentQueue)(_Ext)?$')
RX_C4 = re.compile(r'^\s*([A-Za-z_]+)\s*\(\s*([A-Za-z_][\w-]*)\s*(?:,\s*"([^"]*)")?')
# Un nodo de flowchart: id pegado a la forma ([..], (..), ((..)), [(..)], {..}, ...), con la etiqueta entre comillas o no.
RX_NODO = re.compile(r'(?<![\w"])([A-Za-z_]\w*)(\(\(\(|\(\(|\(\[|\[\[|\[\(|\[/|\[\\|\{\{|\[|\(|\{)\s*'
                     r'(?:"([^"]*)"|([^\]\)\}"\n]*))[^\n]*?(?:\)\)\)|\)\)|\]\)|\]\]|\)\]|/\]|\\\]|\}\}|\]|\)|\})')
RX_ID = re.compile(r'(?<![\w"])([A-Za-z_]\w*)(?![\w"])')
NO_NODO = ('flowchart', 'graph', 'subgraph', 'end', 'direction', 'classdef', 'class', 'style', 'linkstyle', 'click')
NO_MIRA = ('si la arquitectura es buena, y si cada fuente citada existe y dice eso (lo mira el verificador, con '
           'disenar-arquitectura.md)',
           'las relaciones del diagrama (etiquetas, protocolos) y la columna "Habla con"',
           'diagramas que no sean flowchart, graph o C4 de Mermaid; identificadores con guion y formas raras de nodos '
           '(son expresiones acotadas, no un lector de Mermaid)',
           'la vista de despliegue contra los contenedores (infraestructura.md)',
           'el contenido de cada seccion de arc42 mas alla de si tiene algo cargado')


class Informe(object):
    def __init__(self):
        self.hallazgos, self.avisos, self.sin_datos = [], [], []

    def h(self, archivo, linea, detalle):
        self.hallazgos.append({'archivo': archivo, 'linea': linea, 'detalle': detalle})

    def aviso(self, texto):
        if texto not in self.avisos:
            self.avisos.append(texto)

    def no_mirado(self, texto):
        """Algo que no se pudo saber: sin hallazgos, el total no es OK."""
        if texto not in self.sin_datos:
            self.sin_datos.append(texto)


# ---------------------------------------------------------------- lectura de markdown

def leer(ruta):
    with open(ruta, 'rb') as h:
        texto = h.read().decode('utf-8', errors='replace').replace('\r\n', '\n').replace('\r', '\n')
    return texto[1:] if texto.startswith(BOM) else texto


def marcar_codigo(lineas):
    """Por linea, True si esta adentro de un bloque de codigo (o es su cerco)."""
    res, cerco = [], None
    for l in lineas:
        s = l.strip()
        if cerco is None and (s.startswith('```') or s.startswith('~~~')):
            cerco = s[:3]
            res.append(True)
        elif cerco is not None:
            res.append(True)
            if s.startswith(cerco) and not s[3:].strip():
                cerco = None
        else:
            res.append(False)
    return res


def sin_frontmatter(lineas):
    """El indice de la primera linea despues del frontmatter (--- ... ---), o 0."""
    if lineas and lineas[0].strip() == '---':
        for i in range(1, len(lineas)):
            if lineas[i].strip() == '---':
                return i + 1
    return 0


def tablas(lineas):
    """Las tablas fuera de los bloques de codigo: {'encabezado': [plano], 'linea': n, 'filas': [(n, celdas)]}."""
    codigo = marcar_codigo(lineas)
    res, i = [], 0
    while i < len(lineas):
        fila = None if codigo[i] else celdas(lineas[i])
        sig = celdas(lineas[i + 1]) if i + 1 < len(lineas) and not codigo[i + 1] else None
        if fila is not None and sig is not None and es_separador(sig):
            t = {'encabezado': [plano(c) for c in fila], 'linea': i + 1, 'filas': []}
            j = i + 2
            while j < len(lineas) and not codigo[j] and celdas(lineas[j]) is not None:
                t['filas'].append((j + 1, celdas(lineas[j])))
                j += 1
            res.append(t)
            i = j
            continue
        i += 1
    return res


def limpio(valor):
    return re.sub(r'\*\*(.*?)\*\*', r'\1', valor.replace('`', '')).strip()


def vacio(valor):
    """Una celda sin dato: vacia, una raya o un molde (la celda entera es <...>)."""
    v = limpio(valor)
    return not v.strip(RAYAS + ' ') or es_molde(v)


def es_molde(valor):
    return bool(MOLDE_CELDA.match(limpio(valor)))


def etiqueta_limpia(texto):
    """La etiqueta de un nodo sin lo de despues del primer <br ni otras etiquetas HTML."""
    m = re.search(r'<br\b', texto, re.I)
    return RX_HTML.sub(' ', texto[:m.start()] if m else texto).strip()


def sentencias(linea):
    """Las sentencias de una linea de Mermaid, separadas por ';' fuera de las comillas."""
    res, actual, comillas = [], [], False
    for ch in linea:
        if ch == '"':
            comillas = not comillas
        if ch == ';' and not comillas:
            res.append(''.join(actual))
            actual = []
        else:
            actual.append(ch)
    res.append(''.join(actual))
    return res


def norm(texto):
    """El nombre para comparar: sin acentos, minusculas, sin signos ni espacios de mas."""
    return re.sub(r'[^a-z0-9]+', ' ', plano(texto)).strip()


def celda(fila, j):
    return fila[j] if j is not None and j < len(fila) else ''


def columna(encabezado, palabra):
    return next((j for j, e in enumerate(encabezado) if palabra in e), None)


def tabla_que_empieza(tbls, prefijo):
    for t in tbls:
        if t['encabezado'] and (t['encabezado'][0] == prefijo if prefijo == '#' else t['encabezado'][0].startswith(prefijo)):
            return t
    return None


def ascii(texto):
    return str(texto).encode('ascii', 'backslashreplace').decode('ascii')


# ---------------------------------------------------------------- la vista C4

def analizar_tablas(lineas, rel, inf):
    """(resumen, elementos): por tabla, las filas cargadas; los elementos (nombre, clave, linea)."""
    tbls = tablas(lineas)
    resumen, elementos = {}, []
    for clave, prefijo, que in (('contexto', 'actor', 'Actor o sistema externo'), ('contenedores', 'contenedor', 'Contenedor')):
        t = tabla_que_empieza(tbls, prefijo)
        if t is None:
            inf.no_mirado('%s: no hay tabla de %s (un encabezado que empiece con "%s")' % (rel, clave, que))
            resumen[clave] = None
            continue
        enc = t['encabezado']
        c_fuente, c_estado, c_repo = columna(enc, 'fuente'), columna(enc, 'estado'), columna(enc, 'repositorio')
        if c_fuente is None:
            inf.no_mirado('%s:%d: la tabla de %s no tiene columna Fuente: no se sabe de donde sale cada fila' % (rel, t['linea'], clave))
        if clave == 'contenedores' and c_repo is None:
            inf.no_mirado('%s:%d: la tabla de contenedores no tiene columna Repositorio' % (rel, t['linea']))
        cargadas = 0
        for n, fila in t['filas']:
            if len(fila) != len(enc):
                inf.no_mirado('%s:%d: la fila tiene %d celdas y el encabezado %d: las columnas se corren y no se sabe '
                              'que dice cada una (una barra adentro de una celda se escapa)' % (rel, n, len(fila), len(enc)))
            nombre = celda(fila, 0)
            if vacio(nombre):
                continue
            cargadas += 1
            nombre = limpio(nombre)
            elementos.append((nombre, norm(nombre), n))
            if c_fuente is not None:
                fuente, estado = celda(fila, c_fuente), celda(fila, c_estado)
                fp, ep = plano(fuente), plano(estado)
                if es_molde(fuente) or re.search(r'(^|\s)o\s+\W*\s*supuesto', fp):
                    inf.h(rel, n, '%s: la fuente sigue siendo la del molde ("%s"): va una fuente o "supuesto", no las dos' % (
                        nombre, limpio(fuente)))
                elif vacio(fuente) and 'supuesto' not in ep:
                    inf.h(rel, n, '%s: no tiene fuente (una DEC, una ficha o un archivo:linea) ni "%s supuesto"' % (nombre, ALERTA))
            if clave == 'contenedores' and c_repo is not None:
                repo = limpio(celda(fila, c_repo))
                if ALERTA in repo:
                    inf.aviso('%s:%d: el repositorio de %s esta pendiente ("%s")' % (rel, n, nombre, repo))
                elif vacio(repo):
                    inf.h(rel, n, '%s: el contenedor no nombra su repositorio (en back/, front/ o infra/; una base '
                                  'administrada nombra el de infraestructura que la declara)' % nombre)
                elif not repo.startswith(PREFIJOS_REPO):
                    inf.aviso('%s:%d: el repositorio de %s ("%s") no esta en back/, front/ ni infra/' % (rel, n, nombre, repo))
        resumen[clave] = {'filas_cargadas': cargadas, 'linea': t['linea']}
    vistos = {}
    for nombre, k, n in elementos:
        vistos.setdefault(k, []).append(n)
    for k, ns in sorted(vistos.items()):
        if len(ns) > 1:
            inf.aviso('%s: el mismo nombre figura %d veces (lineas %s)' % (rel, len(ns), ', '.join(str(x) for x in ns)))
    return resumen, elementos


def bloques_mermaid(lineas):
    """[(numero de la primera linea de adentro, [lineas])] de los bloques ```mermaid."""
    res, i = [], 0
    while i < len(lineas):
        s = lineas[i].strip()
        if (s.startswith('```') or s.startswith('~~~')) and s[3:].strip().lower().startswith('mermaid'):
            cerco, j, cuerpo = s[:3], i + 1, []
            while j < len(lineas) and not (lineas[j].strip().startswith(cerco) and not lineas[j].strip()[3:].strip()):
                cuerpo.append(lineas[j])
                j += 1
            res.append((i + 2, cuerpo))
            i = j + 1
            continue
        i += 1
    return res


def nodos_flowchart(cuerpo, base):
    """[{'nombre', 'claves', 'linea', 'sistema'}] de un flowchart o graph. Las agrupaciones no cuentan."""
    definidos, orden, primera = {}, [], True
    partes = [(k, x) for k, l in enumerate(cuerpo) for x in sentencias(l)]
    for k, l in partes:
        s = l.strip()
        if not s or s.startswith('%%'):
            continue
        if primera:
            primera = False
            continue
        if s.split()[0].lower() in NO_NODO:
            continue
        s = re.sub(r':::[\w-]+', ' ', s)
        quedan = []

        def poner(m):
            ident = m.group(1)
            etiqueta = etiqueta_limpia(m.group(3) if m.group(3) is not None else m.group(4) or '')
            if ident not in definidos:
                definidos[ident] = (etiqueta, base + k)
                orden.append(ident)
            return ' %s ' % ident
        s = RX_NODO.sub(poner, s)
        s = re.sub(r'\|[^|\n]*\|', ' ', s)                                       # -->|texto|
        s = re.sub(r'(--|==|-\.)\s+[^\n]*?\s*(-->|==>|\.->|---|===)', ' --> ', s)  # -- texto -->
        s = re.sub(r'--[ox](?=\s|$)', '-->', s)
        for m in RX_ID.finditer(s):
            quedan.append(m.group(1))
        for ident in quedan:
            if ident not in definidos and ident.lower() not in NO_NODO:
                definidos[ident] = ('', base + k)
                orden.append(ident)
    res = []
    for ident in orden:
        etiqueta, linea = definidos[ident]
        claves = set(x for x in (norm(etiqueta), norm(ident)) if x)
        res.append({'nombre': etiqueta or ident, 'claves': claves, 'linea': linea, 'sistema': False})
    return res


def nodos_c4(cuerpo, base):
    res = []
    for k, l in enumerate(cuerpo):
        m = RX_C4.match(l)
        if not m:
            continue
        macro, ident, etiqueta = m.group(1), m.group(2), etiqueta_limpia(m.group(3) or '')
        e = ELEMENTO_C4.match(macro)
        if not e:
            continue                    # Rel*, *Boundary, Deployment_Node, Update*: no son elementos de las tablas
        claves = set(x for x in (norm(etiqueta), norm(ident)) if x)
        res.append({'nombre': etiqueta or ident, 'claves': claves, 'linea': base + k,
                    'sistema': e.group(1).startswith('System') and not e.group(2)})
    return res


def analizar_diagrama(lineas, rel, elementos, comparar, inf):
    bloques = bloques_mermaid(lineas)
    info = {'bloques': len(bloques), 'elementos': []}
    if not bloques:
        inf.aviso('%s: no tiene diagrama Mermaid (las tablas mandan; el diagrama sale de ellas)' % rel)
        return info
    conocidos = set(k for _, k, _ in elementos)
    en_diagrama, leidos = set(), 0
    for base, cuerpo in bloques:
        tipo = next((l.strip() for l in cuerpo if l.strip() and not l.strip().startswith('%%')), '')
        primera = tipo.split()[0].lower() if tipo else ''
        if primera.startswith('c4'):
            nodos = nodos_c4(cuerpo, base)
        elif primera in ('flowchart', 'graph'):
            nodos = nodos_flowchart(cuerpo, base)
        else:
            inf.no_mirado('%s:%d: un diagrama "%s" no se lee (solo flowchart, graph y C4*): no se sabe si nombra algo '
                          'que no esta en las tablas' % (rel, base, tipo[:40] or 'vacio'))
            continue
        leidos += 1
        for nd in nodos:
            info['elementos'].append(nd['nombre'])
            en_diagrama |= nd['claves']
            if not comparar or nd['claves'] & conocidos:
                continue
            if nd['sistema']:
                inf.aviso('%s:%d: el diagrama nombra el sistema "%s", que no esta en las tablas (si es el sistema mismo, '
                          'esta bien)' % (rel, nd['linea'], nd['nombre']))
            else:
                inf.h(rel, nd['linea'], 'el diagrama nombra "%s", que no esta en ninguna tabla: lo que no esta en una '
                                        'tabla no va al diagrama' % nd['nombre'])
    if comparar and leidos:
        for nombre, k, n in elementos:
            if k not in en_diagrama:
                inf.aviso('%s:%d: %s esta en la tabla y no en el diagrama' % (rel, n, nombre))
    return info


def analizar_c4(ruta, rel, inf):
    if not os.path.isfile(ruta):
        inf.no_mirado('no existe %s: sin vista C4 no hay arquitectura documentada' % rel)
        return None
    lineas = leer(ruta).split('\n')
    resumen, elementos = analizar_tablas(lineas, rel, inf)
    vacias = [c for c in ('contexto', 'contenedores') if resumen.get(c) is not None and not resumen[c]['filas_cargadas']]
    for c in vacias:
        inf.no_mirado('%s: la tabla de %s tiene solo la fila de molde' % (rel, c))
    comparar = bool(elementos)
    resumen['diagrama'] = analizar_diagrama(lineas, rel, elementos, comparar, inf)
    if not comparar and resumen['diagrama']['bloques']:
        inf.aviso('%s: el diagrama no se compara: las tablas no tienen filas cargadas' % rel)
    return resumen


# ---------------------------------------------------------------- arc42

def estados_dec(texto):
    """{DEC-nnn: True si esta decidida}. El Estado es su parrafo entero (hasta la linea en blanco o el titulo
    siguiente): un ALERTA o un molde en cualquiera de sus lineas la deja pendiente."""
    lineas, res, actual = texto.split('\n'), {}, None
    for i, l in enumerate(lineas):
        m = re.match(r'^#+\s*(DEC-\d+)', l.strip())
        if m:
            actual = m.group(1)
            continue
        if actual and actual not in res and re.match(r'^\**\s*Estado\s*:', l.strip()):
            parrafo = [l]
            for sig in lineas[i + 1:]:
                if not sig.strip() or re.match(r'^#{1,6}\s', sig):
                    break
                parrafo.append(sig)
            p = '\n'.join(parrafo)
            res[actual] = ALERTA not in p and not MOLDE.search(p)
    return res


def seccion(lineas, titulo):
    """Las lineas del cuerpo de la seccion cuyo titulo (sin #) empieza con titulo, hasta el titulo siguiente."""
    codigo = marcar_codigo(lineas)
    for i, l in enumerate(lineas):
        if not codigo[i] and re.match(r'^#{1,6}\s', l) and plano(l.lstrip('#')).startswith(titulo):
            cuerpo = []
            for j in range(i + 1, len(lineas)):
                if not codigo[j] and re.match(r'^#{1,6}\s', lineas[j]):
                    break
                cuerpo.append((lineas[j], codigo[j]))
            return cuerpo
    return None


def tiene_texto_cargado(cuerpo):
    """(cargado, detalle) de un pedazo de prosa: algo escrito, sin marcas de molde."""
    utiles = [l for l, cod in cuerpo if not cod and l.strip() and not l.strip().startswith('>')]
    if not utiles:
        return False, 'sin texto'
    moldes = len(MOLDE.findall('\n'.join(utiles)))
    if moldes:
        return False, 'todavia tiene %d marca%s de molde (<...>)' % (moldes, '' if moldes == 1 else 's')
    return True, '%d linea%s escrita%s' % (len(utiles), '' if len(utiles) == 1 else 's', '' if len(utiles) == 1 else 's')


def filas_cargadas(t, j):
    return sum(1 for _, fila in t['filas'] if not vacio(celda(fila, j)))


def chequear_seccion(tipo, texto, arg):
    lineas = texto.split('\n')
    if tipo == 'seccion':
        cuerpo = seccion(lineas, arg)
        if cuerpo is None:
            return 'vacia', 'la ficha no tiene la seccion "%s"' % arg
        cargado, detalle = tiene_texto_cargado(cuerpo)
        return ('cargada' if cargado else 'vacia'), 'seccion "%s": %s' % (arg, detalle)
    if tipo == 'tabla':
        prefijo, j = arg
        t = tabla_que_empieza(tablas(lineas), prefijo)
        if t is None:
            return 'vacia', 'la ficha no tiene la tabla (encabezado "%s...")' % prefijo
        n = filas_cargadas(t, j)
        return ('cargada', '%d fila%s cargada%s' % (n, '' if n == 1 else 's', '' if n == 1 else 's')) if n else (
            'vacia', 'solo la fila de molde')
    if tipo in ('dec', 'decs'):
        estados = estados_dec(texto)
        if tipo == 'decs':
            producto = dict((d, v) for d, v in estados.items() if d not in DEC_ECOSISTEMA)
            si = sorted(d for d, v in producto.items() if v)
            propias = [d for d in si if d not in DEC_DEL_TEMPLATE]
            no = len(producto) - len(si)
            pend = '%d pendiente%s; no cuentan las del ecosistema y del proceso (%s)' % (
                no, '' if no == 1 else 's', ', '.join(DEC_ECOSISTEMA))
            if propias:
                return 'cargada', '%d DEC de arquitectura decidida%s (%s), %s' % (
                    len(si), '' if len(si) == 1 else 's', ', '.join(si), pend)
            if si:
                return 'vacia', 'solo las que trae el template (%s), %s' % (', '.join(si), pend)
            return 'vacia', 'ninguna DEC de arquitectura decidida (%s)' % pend
        partes, todas = [], True
        for d in arg:
            if d not in estados:
                partes.append('%s no existe' % d)
                todas = False
            elif estados[d]:
                partes.append('%s decidida' % d)
            else:
                partes.append('%s pendiente' % d)
                todas = False
        return ('cargada' if todas else 'vacia'), '; '.join(partes)
    # propuesta que alguien ya escribio: una tabla con una fila sin molde, o prosa sin molde
    tbls = tablas(lineas)
    if tbls:
        n = sum(filas_cargadas(t, 0) for t in tbls)
        return ('cargada', '%d fila%s cargada%s' % (n, '' if n == 1 else 's', '' if n == 1 else 's')) if n else (
            'vacia', 'solo filas de molde')
    desde = sin_frontmatter(lineas)
    codigo = marcar_codigo(lineas)
    cuerpo = [(l, codigo[i]) for i, l in enumerate(lineas) if i >= desde and not re.match(r'^#{1,6}\s', l)]
    cargado, detalle = tiene_texto_cargado(cuerpo)
    return ('cargada' if cargado else 'vacia'), detalle


def cobertura_arc42(dir_modulo, rel_modulo):
    res = []
    for numero, nombre, tipo, rel, arg in ARC42:
        ruta = os.path.join(dir_modulo, *rel.split('/'))
        donde = '%s/%s' % (rel_modulo, rel)
        if not os.path.isfile(ruta):
            detalle = ('se propone escribirla en %s: %s' % (donde, arg) if tipo == 'propuesta'
                       else 'no existe %s' % donde)
            res.append({'numero': numero, 'seccion': nombre, 'estado': 'sin ficha', 'donde': donde, 'detalle': detalle})
            continue
        try:
            estado, detalle = chequear_seccion(tipo, leer(ruta), arg)
        except OSError as e:
            estado, detalle = 'vacia', 'no se pudo leer: %s' % e
        res.append({'numero': numero, 'seccion': nombre, 'estado': estado, 'donde': donde, 'detalle': detalle})
    return res


# ---------------------------------------------------------------- el modulo y el reporte

def ubicar_modulo(raiz, modulo):
    """(nombre, carpeta, motivo). carpeta None si no se puede decidir."""
    base = os.path.join(raiz, 'cerebro-digital')
    if not os.path.isdir(base):
        return modulo or None, None, 'no hay cerebro-digital/ en %s' % raiz
    if modulo:
        carpeta = os.path.join(base, modulo)
        return (modulo, carpeta, '') if os.path.isdir(carpeta) else (modulo, None, 'no existe cerebro-digital/%s' % modulo)
    candidatos = sorted(d for d in os.listdir(base)
                        if d != 'configuracion-ia' and os.path.isdir(os.path.join(base, d, 'arquitectura'))
                        and os.path.isdir(os.path.join(base, d)))
    if len(candidatos) > 1:
        return None, None, 'hay %d modulos con arquitectura/ (%s): hay que decir cual (--modulo)' % (
            len(candidatos), ', '.join(candidatos))
    nombre = candidatos[0] if candidatos else 'modulo-ejemplo'
    carpeta = os.path.join(base, nombre)
    return (nombre, carpeta, '') if os.path.isdir(carpeta) else (nombre, None, 'ningun modulo de cerebro-digital/ tiene arquitectura/')


def main():
    ap = argparse.ArgumentParser(description='La vista C4 y la cobertura de arc42 de un modulo (solo lectura).')
    ap.add_argument('--modulo', default='')
    ap.add_argument('--raiz', default=RAIZ)
    ap.add_argument('--ficha', default='', help='un vista-c4.md suelto (el borrador): solo la parte C4, sin arc42')
    ap.add_argument('--json', action='store_true')
    a = ap.parse_args()
    inf, c4, arc = Informe(), None, []
    if a.ficha:
        nombre, rel_c4, hay = None, a.ficha, True
        c4 = analizar_c4(os.path.abspath(a.ficha), rel_c4, inf)
        titulo = 'ficha %s' % a.ficha
    else:
        nombre, carpeta, motivo = ubicar_modulo(os.path.abspath(a.raiz), a.modulo)
        rel_modulo = 'cerebro-digital/%s' % (nombre or '<modulo>')
        rel_c4, hay = '%s/%s' % (rel_modulo, FICHA_C4), carpeta is not None
        if carpeta is None:
            inf.no_mirado(motivo)
        else:
            c4 = analizar_c4(os.path.join(carpeta, *FICHA_C4.split('/')), rel_c4, inf)
            arc = cobertura_arc42(carpeta, rel_modulo)
        titulo = 'modulo %s%s' % (nombre or '?', ' (%s)' % rel_c4 if hay else '')
    codigo = HALLAZGO if inf.hallazgos else SIN_DATOS if inf.sin_datos or c4 is None else OK
    if a.json:
        print(json.dumps({'estado': NOMBRE[codigo], 'modulo': nombre, 'ficha': rel_c4 if hay else None, 'c4': c4,
                          'hallazgos': inf.hallazgos, 'sin_datos': inf.sin_datos, 'avisos': inf.avisos, 'arc42': arc,
                          'no_mira': list(NO_MIRA)}, ensure_ascii=True, indent=1))
        return codigo
    print(ascii('VISTA DE ARQUITECTURA -- %s: %s' % (NOMBRE[codigo], titulo)))
    if c4 is not None:
        print('  Vista C4')
        for clave, titulo in (('contexto', 'Contexto'), ('contenedores', 'Contenedores')):
            r = c4.get(clave)
            if r is None:
                print('    %-13s: SIN DATOS (no hay tabla)' % titulo)
            elif r['filas_cargadas']:
                print('    %-13s: %d filas cargadas (tabla en la linea %d)' % (titulo, r['filas_cargadas'], r['linea']))
            else:
                print('    %-13s: SIN DATOS (solo la fila de molde)' % titulo)
        d = c4['diagrama']
        print(ascii('    %-13s: %d bloque%s mermaid, %d elemento%s%s' % (
            'Diagrama', d['bloques'], '' if d['bloques'] == 1 else 's', len(d['elementos']),
            '' if len(d['elementos']) == 1 else 's', (': ' + ', '.join(d['elementos'][:12])) if d['elementos'] else '')))
    for x in inf.hallazgos:
        print(ascii('  HALLAZGO  %s:%d: %s' % (x['archivo'], x['linea'], x['detalle'])))
    for x in inf.sin_datos:
        print(ascii('  SIN DATOS %s' % x))
    for x in inf.avisos:
        print(ascii('  aviso: %s' % x))
    if arc:
        print('  Cobertura de arc42 (informativa: no cambia la salida)')
        for s in arc:
            print(ascii('    %2d %-27s: %-9s %s -- %s' % (s['numero'], s['seccion'], s['estado'], s['donde'], s['detalle'])))
    print('  Lo que este script NO mira: ' + '; '.join(NO_MIRA) + '.')
    return codigo


if __name__ == '__main__':
    try:
        if hasattr(sys.stdout, 'reconfigure'):
            sys.stdout.reconfigure(errors='replace')
        sys.exit(main())
    except Exception as e:  # noqa: BLE001
        print('SIN DATOS -- error del script: %s: %s' % (type(e).__name__, e))
        sys.exit(SIN_DATOS)
