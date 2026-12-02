#!/usr/bin/env python3
"""Cobertura de seguridad de un modulo: el modelo de amenazas contra sus respuestas y la matriz de requisitos de
ASVS que llena una persona. SOLO LECTURA.

    python -I bin/cobertura-seguridad.py [--modulo <slug>] [--raiz <repo>]      (nivel y cantidad, de DEC-009)
    python -I bin/cobertura-seguridad.py --nivel 2 --esperados <N> --amenazas <archivo o carpeta> --matriz <archivo>
    opciones: --repo <raiz del codigo> (comprueba cada evidencia archivo:linea)
              --clave-tablero <CLAVE> (la del tablero de DEC-006: CLAVE-123; "#" para el tablero local)  --json

Tres estados, nunca dos:  0 = OK   1 = HALLAZGO   2 = SIN DATOS
Con un HALLAZGO y algo sin datos a la vez sale 1, y la parte sin datos lo dice. OK es siempre "OK de lo
declarado (N filas)": el script no sabe que requisitos trae el estandar.

POR QUE EXISTE. "El modelo de amenazas esta cubierto" y "la matriz de ASVS esta al dia" eran frases que el
modelo de lenguaje armaba leyendo tablas a ojo, y una tabla larga se lee distinto cada vez. Aca se cuentan
siempre igual: que amenaza quedo sin mitigacion, que requisito del nivel elegido sigue pendiente o figura
"verificado" sin evidencia, y cuanto de cada capitulo esta cubierto.

QUE HACE. Lee los modelos de amenazas del modulo (cerebro-digital/<modulo>/seguridad/amenazas/*.md, sin los
que empiezan con "plantilla"; o los de --amenazas): la tabla de amenazas (seccion 2, columnas ID y Categoria) y
la de respuestas (seccion 3, columnas Amenaza y Respuesta; opcional, Ticket). Y la matriz de ASVS
(cerebro-digital/<modulo>/seguridad/matriz-asvs.md, o --matriz): Requisito, Nivel, Estado, Evidencia y Nota.
El id lleva la version, como lo recomienda el propio estandar: v5.0.0-1.2.5 (tambien v5.0.0-V1.2.5); el primer
numero despues del guion es el capitulo. El nivel y la CANTIDAD de requisitos que la matriz tiene que declarar
para ese nivel y esa version salen de la fila "Nivel de ASVS" de DEC-009 (arquitectura/decisiones.md del
modulo; p. ej. "v5.0.0 nivel 2: <N> requisitos") o de --nivel y --esperados. Es un numero, nunca el texto.
- Amenaza: cubierta (OK) si se acepta, decidido por una persona (nunca la IA, un bot o un asistente), o si se
  mitiga con requisitos de ASVS que la matriz da TODOS por verificados con evidencia. "Pendiente de persona", o
  una mitigacion con ticket y sin verificar: SIN DATOS (pendiente declarado); un ticket solo no da OK. Sin
  respuesta, sin requisito ni ticket, con un requisito que la matriz no tiene o sin verificar y sin ticket, un
  id sin version, una respuesta duplicada o huerfana, una fila mal formada (id o un marcador <...>): HALLAZGO.
- Matriz: un requisito del nivel (nivel <= el elegido) pendiente, verificado sin evidencia o con evidencia de
  forma invalida, o "no aplica" sin motivo: HALLAZGO. Una fila mal formada, un requisito dos veces o dos
  versiones en la misma matriz: HALLAZGO, este o no en el nivel. Menos filas del nivel que las esperadas: SIN
  DATOS. Evidencia: archivo:linea relativo al repositorio (nunca absoluto, UNC, //, con letra de unidad o con
  ..; eso se rechaza sin tocar el disco) o un ticket (AB#123, o la clave del tablero).
- SIN DATOS: sin nivel o sin cantidad esperada (no se eligen por defecto), o distintos de DEC-009; sin matriz
  o solo con el molde; ningun modelo de amenazas, o modelos sin ninguna amenaza.

QUE NO HACE. No trae el texto ni la lista de ASVS (licencia CC BY-SA: se lee, no se copia): cuenta filas y
valida la forma de los ids, no que sean los del estandar. Sin --repo no comprueba que la evidencia exista (lo
avisa). No juzga si la evidencia prueba el requisito ni si la amenaza es real: criterio del verificador. No
se conecta a nada, no lee el tablero (un ticket es su forma, no su estado) y no escribe nada.
Solo biblioteca estandar. ASCII puro.
"""

import argparse
import datetime
import glob
import json
import os
import re
import sys
import unicodedata

OK, HALLAZGO, SIN_DATOS = 0, 1, 2
NOMBRE = {OK: 'OK', HALLAZGO: 'HALLAZGO', SIN_DATOS: 'SIN DATOS'}
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ORIGEN = 'cobertura-seguridad'
BOM = chr(0xFEFF)
SEPARADOR = re.compile(r'^:?-{2,}:?$')
CONTROL = re.compile(r'[\x00-\x1f\x7f-\x9f]')
ID_ASVS = re.compile(r'^v(\d+\.\d+(?:\.\d+)?)-[Vv]?(\d{1,2})\.(\d{1,2})\.(\d{1,2})$')
CITA_ASVS = re.compile(r'(?<![\w.-])v(\d+\.\d+(?:\.\d+)?)-[Vv]?(\d{1,2})\.(\d{1,2})\.(\d{1,2})(?![\w.])')
SIN_VERSION = re.compile(r'(?<![\w.-])[Vv]\d{1,2}\.\d{1,2}\.\d{1,2}(?![\w.-])')     # V1.2.5; no la version de un id (v5.0.0-)
ARCHIVO_LINEA = re.compile(r'((?:[A-Za-z]:)?[A-Za-z0-9_./\\-]+\.[A-Za-z0-9]+):(\d+)\b')
URL = re.compile(r'[A-Za-z][A-Za-z0-9+.-]*://\S*')          # archivo:linea nunca sale de una direccion (host:puerto)
UNIDAD = re.compile(r'^[A-Za-z]:')
AB = re.compile(r'(?<![\w#])AB#\d+(?![\w])')
CLAVES_PROHIBIDAS = ('CWE', 'CVE', 'UTF', 'SHA', 'ISO', 'RFC', 'AB')
ID_AMENAZA = re.compile(r'^[A-Za-z]{1,6}-\d{1,4}$')
ESTADOS = ('verificado', 'no aplica', 'pendiente')
LA_IA = re.compile(r'(?<![a-z0-9])(ia|i\.a\.?|ai|a\.i\.?|inteligencia artificial|agente|claude|gpt[\w.-]*|chatgpt|copilot|'
                   r'gemini|modelo|asistente|llm|bot|chatbot|robot)(?![a-z0-9])')
NO_MIRA = ('que las filas de la matriz sean los requisitos del estandar para ese nivel: cuenta cuantas hay contra lo que fija DEC-009',
           'si la evidencia citada prueba el requisito, y si cada amenaza es real en este sistema: es criterio del verificador',
           'el estado de un ticket en el tablero: solo su forma',
           'el anclaje, las fronteras y los supuestos del modelo de amenazas (los cuenta el verificador con la plantilla a la vista)',
           'el codigo: para eso escanear-seguridad.py')


def limpio(texto, largo=140):
    """Lo que viene de un archivo es dato: sin caracteres de control y acotado."""
    t = CONTROL.sub('', str(texto if texto is not None else ''))
    return t if len(t) <= largo else t[:largo - 3] + '...'


def plano(texto):
    """Minusculas, sin acentos, sin marcas de markdown y sin espacios de mas."""
    t = unicodedata.normalize('NFD', texto)
    t = ''.join(c for c in t if unicodedata.category(c) != 'Mn')
    return re.sub(r'\s+', ' ', re.sub(r'[`*_]', '', t)).strip().lower()


def sin_marcas(valor):
    return re.sub(r'[`*]', '', valor).strip()


def es_marcador(valor):
    """Una celda de molde: vacia, una raya o un <...>."""
    v = sin_marcas(valor)
    return not v.strip('-' + chr(0x2013) + chr(0x2014) + ' ') or ('<' in v and '>' in v)


def con_marcador(valor):
    v = sin_marcas(valor)
    return '<' in v and '>' in v


def celdas(linea):
    l = linea.strip()
    if not l.startswith('|'):
        return None
    l = l[1:-1] if l.endswith('|') else l[1:]
    return [c.strip() for c in l.split('|')]


def es_separador(fila):
    return bool(fila) and all(SEPARADOR.match(c) for c in fila)


def leer_texto(ruta):
    """(texto, motivo). texto None si no se pudo leer."""
    if not ruta or not os.path.isfile(ruta):
        return None, 'no existe %s' % (os.path.basename(ruta) if ruta else 'el archivo')
    try:
        with open(ruta, 'rb') as h:
            crudo = h.read()
    except OSError as e:
        return None, 'no se pudo leer %s: %s' % (os.path.basename(ruta), type(e).__name__)
    texto = crudo.decode('utf-8', 'replace').replace('\r\n', '\n')
    return (texto[1:] if texto.startswith(BOM) else texto), ''


def tablas(texto, requeridas, columnas):
    """Las filas (dict columna -> valor, mas 'linea' y 'celdas') de cada tabla cuyo ENCABEZADO tiene todas las
    palabras de <requeridas>. <columnas>: [(palabra del encabezado, clave)], la primera que calza gana."""
    filas = [celdas(l) for l in texto.split('\n')]
    salida, orden, en_tabla = [], None, False
    for i, fila in enumerate(filas):
        if fila is None:
            orden, en_tabla = None, False
            continue
        if not en_tabla:
            en_tabla, orden = True, None
            siguiente = filas[i + 1] if i + 1 < len(filas) else None
            enc = [plano(c) for c in fila]
            if siguiente is not None and es_separador(siguiente) and all(any(r in e for e in enc) for r in requeridas):
                orden = {}
                for j, e in enumerate(enc):
                    for palabra, clave in columnas:
                        if palabra in e and clave not in orden.values():
                            orden[j] = clave
                            break
            continue
        if orden is None or es_separador(fila):
            continue
        dato = dict((clave, '') for _, clave in columnas)
        for j, c in enumerate(fila):
            if j in orden:
                dato[orden[j]] = c.strip()
        dato['linea'] = i + 1
        dato['celdas'] = fila
        salida.append(dato)
    return salida


# ------------------------------------------------------------------------------------------- tickets y evidencia

def lector_de_tickets(clave):
    """Una funcion texto -> tickets: AB#n siempre; la clave del tablero (DEC-006) si se pasa ('#' = tablero local)."""
    extra = None
    if clave == '#':
        extra = re.compile(r'(?<![\w#])#\d+(?![\w])')
    elif clave:
        extra = re.compile(r'(?<![\w-])%s-\d+(?![\w])' % re.escape(clave))

    def tickets(texto):
        t = URL.sub(' ', sin_marcas(texto))
        return AB.findall(t) + (extra.findall(t) if extra else [])
    return tickets


def evidencias(texto, tickets):
    """(archivos [(ruta, linea)], tickets). Las direcciones (://) se sacan antes: host:puerto no es archivo:linea."""
    t = URL.sub(' ', sin_marcas(texto))
    return [(m.group(1), int(m.group(2))) for m in ARCHIVO_LINEA.finditer(t)], tickets(texto)


def forma_evidencia(ruta):
    """'' si la ruta es relativa y no sale del repositorio; si no, el problema. No toca el disco."""
    if ruta.startswith(('//', '\\\\')):
        return 'es una ruta de red (%s): no se abre' % limpio(ruta, 60)
    if UNIDAD.match(ruta) or ruta.startswith(('/', '\\')) or os.path.isabs(ruta):
        return 'es una ruta absoluta (%s): va relativa al repositorio' % limpio(ruta, 60)
    partes = os.path.normpath(ruta.replace('\\', '/')).replace('\\', '/').split('/')
    if '..' in partes:
        return '%s sale del repositorio (..)' % limpio(ruta, 60)
    return ''


def revisar_evidencia(repo, ruta, linea):
    """'' si archivo:linea existe adentro de <repo>; si no, el problema. La forma se mira ANTES de realpath."""
    problema = forma_evidencia(ruta)
    if problema:
        return 'linea %d: %s' % (linea, problema)
    base = os.path.realpath(repo)
    destino = os.path.realpath(os.path.join(base, ruta))
    try:
        adentro = os.path.commonpath([base, destino]) == base
    except ValueError:
        adentro = False
    if not adentro:
        return '%s:%d sale del repositorio' % (ruta, linea)
    if not os.path.isfile(destino):
        return '%s:%d no existe en el repositorio' % (ruta, linea)
    try:
        with open(destino, 'rb') as h:
            total = sum(1 for _ in h)
    except OSError:
        return '%s:%d no se pudo leer' % (ruta, linea)
    if linea < 1 or linea > total:
        return '%s:%d: el archivo tiene %d lineas' % (ruta, linea, total)
    return ''


# ------------------------------------------------------------------------------------------- la matriz de ASVS

def id_asvs(valor):
    """(id normalizado, version, capitulo) o None."""
    m = ID_ASVS.match(sin_marcas(valor))
    if not m:
        return None
    return 'v%s-%d.%d.%d' % (m.group(1), int(m.group(2)), int(m.group(3)), int(m.group(4))), m.group(1), str(int(m.group(2)))


def nivel_de(valor):
    v = plano(valor).lstrip('l').strip()
    return int(v) if v in ('1', '2', '3') else None


def leer_matriz(ruta, nivel, repo, tickets):
    """(requisitos, hallazgos, motivo_sin_datos, sin_comprobar). requisitos None si no hay matriz usable."""
    texto, motivo = leer_texto(ruta)
    if texto is None:
        return None, [], 'sin matriz de ASVS: %s' % motivo, 0
    cols = [('requisito', 'id'), ('nivel', 'nivel'), ('estado', 'estado'), ('evidencia', 'evidencia'), ('nota', 'nota'),
            ('motivo', 'nota')]
    filas = [f for f in tablas(texto, ('requisito', 'estado'), cols) if not all(es_marcador(c) for c in f['celdas'])]
    if not filas:
        return None, [], 'la matriz de ASVS no tiene ningun requisito cargado (solo el molde)', 0
    reqs, hall, vistos, versiones, sin_comprobar = [], [], {}, {}, 0
    for f in filas:
        donde = 'matriz-asvs linea %d' % f['linea']
        ident = id_asvs(f['id'])
        niv = nivel_de(f['nivel'])
        estado = plano(f['estado'])
        problemas = []
        if not ident:
            problemas.append('el id "%s" no tiene la forma v<version>-<capitulo>.<seccion>.<requisito>' % limpio(sin_marcas(f['id']), 40))
        if niv is None:
            problemas.append('el nivel "%s" no es 1, 2 ni 3' % limpio(sin_marcas(f['nivel']), 20))
        if estado not in ESTADOS:
            problemas.append('el estado "%s" no es verificado, no aplica ni pendiente' % limpio(sin_marcas(f['estado']), 30))
        rid = ident[0] if ident else limpio(sin_marcas(f['id']), 40)
        if problemas:
            hall.append({'parte': 'asvs', 'id': rid, 'donde': donde, 'motivo': 'fila mal formada: ' + '; '.join(problemas)})
            continue
        rid, version, capitulo = ident
        vistos.setdefault(rid, []).append(f['linea'])
        versiones.setdefault(version, []).append(rid)
        archivos, tks = evidencias(f['evidencia'], tickets)
        r = {'id': rid, 'version': version, 'capitulo': capitulo, 'nivel': niv, 'estado': estado,
             'evidencia': [('%s:%d' % a) for a in archivos] + tks, 'en_nivel': nivel is not None and niv <= nivel,
             'linea': f['linea'], 'cubierto': False, 'motivo': ''}
        if estado == 'verificado':
            if repo:
                rotas = [p for p in (revisar_evidencia(repo, a, l) for a, l in archivos) if p]
            else:
                rotas = ['%s:%d %s' % (limpio(a, 60), l, p) for a, l in archivos for p in [forma_evidencia(a)] if p]
                sin_comprobar += len(archivos) - len(rotas)
            if not archivos and not tks:
                r['motivo'] = 'verificado sin evidencia (archivo:linea o ticket)'
            elif rotas:
                r['motivo'] = 'verificado con evidencia invalida: ' + '; '.join(limpio(x, 90) for x in rotas)
            else:
                r['cubierto'] = True
        elif estado == 'no aplica':
            if plano(f['nota']) or plano(f['evidencia']):
                r['cubierto'] = True
            else:
                r['motivo'] = 'no aplica sin motivo escrito'
        else:
            r['motivo'] = 'pendiente' + (' (ticket %s)' % ', '.join(tks) if tks else ' sin ticket')
        reqs.append(r)
        if r['en_nivel'] and not r['cubierto']:
            hall.append({'parte': 'asvs', 'id': rid, 'donde': donde, 'motivo': r['motivo']})
    for rid, lineas in sorted(vistos.items()):
        if len(lineas) > 1:
            hall.append({'parte': 'asvs', 'id': rid, 'donde': 'matriz-asvs lineas %s' % ', '.join(str(x) for x in lineas),
                         'motivo': 'figura %d veces: no se puede saber cual vale' % len(lineas)})
    if len(versiones) > 1:
        hall.append({'parte': 'asvs', 'id': '-', 'donde': 'matriz-asvs',
                     'motivo': 'mezcla versiones de ASVS (%s): una matriz es de una sola version' % ', '.join('v' + v for v in sorted(versiones))})
    return reqs, hall, '', sin_comprobar


def por_capitulo(reqs):
    caps = {}
    for r in reqs:
        if not r['en_nivel']:
            continue
        c = caps.setdefault(r['capitulo'], {'total': 0, 'verificado': 0, 'no_aplica': 0, 'pendiente': 0, 'sin_evidencia': 0})
        c['total'] += 1
        if r['cubierto']:
            c['verificado' if r['estado'] == 'verificado' else 'no_aplica'] += 1
        elif r['estado'] == 'pendiente':
            c['pendiente'] += 1
        else:
            c['sin_evidencia'] += 1
    return caps


def leer_dec009(ruta):
    """(version, nivel, esperados, motivo) de la fila "Nivel de ASVS" de DEC-009; None donde no lo fija."""
    texto, motivo = leer_texto(ruta)
    if texto is None:
        return None, None, None, 'sin decisiones del modulo (%s)' % motivo
    m = re.search(r'(?m)^##\s+DEC-009\b.*$', texto)
    if not m:
        return None, None, None, 'las decisiones del modulo no tienen DEC-009'
    seccion = texto[m.end():]
    fin = re.search(r'(?m)^##\s', seccion)
    seccion = seccion[:fin.start()] if fin else seccion
    filas = [f for f in tablas(seccion, ('tema',), [('tema', 'tema'), ('decisi', 'decision')]) if 'asvs' in plano(f['tema'])]
    if not filas:
        return None, None, None, 'DEC-009 no tiene la fila "Nivel de ASVS"'
    d = plano(filas[0]['decision'])
    v, n, e = re.search(r'v(\d+\.\d+\.\d+)', d), re.search(r'nivel\s*(\d)', d), re.search(r'(\d+)\s*requisitos', d)
    if not (v and n and e) or chr(0x26A0) in filas[0]['decision']:
        return None, None, None, 'DEC-009 no fija la version, el nivel y la cantidad esperada de requisitos ("v5.0.0 nivel 2: <N> requisitos")'
    return v.group(1), int(n.group(1)), int(e.group(1)), ''


# ------------------------------------------------------------------------------------------- el modelo de amenazas

def archivos_de_amenazas(rutas):
    salida = []
    for r in rutas:
        if os.path.isdir(r):
            salida += sorted(x for x in glob.glob(os.path.join(r, '*.md')) if not os.path.basename(x).lower().startswith('plantilla'))
        else:
            salida.append(r)
    return salida


def separar(filas, nombre, hall, que):
    """Las filas utiles; las de molde (todas las celdas marcadores) se saltean y las mal formadas son HALLAZGO."""
    buenas = []
    for f in filas:
        if all(es_marcador(c) for c in f['celdas']):
            continue
        ident = sin_marcas(f['id'])
        malas = [c for c in f['celdas'] if con_marcador(c)]
        if not ID_AMENAZA.match(ident) or malas:
            hall.append({'parte': 'amenazas', 'id': limpio(ident, 20) or '-', 'donde': '%s linea %d' % (nombre, f['linea']),
                         'motivo': 'fila de %s mal formada: %s' % (que, 'el ID no tiene la forma A-01' if not ID_AMENAZA.match(ident)
                                                                  else 'quedo un marcador <...> sin llenar')})
            continue
        buenas.append(f)
    return buenas


def leer_modelo(ruta, hall):
    """(amenazas, respuestas, motivo). amenazas None si no se pudo leer."""
    texto, motivo = leer_texto(ruta)
    if texto is None:
        return None, None, motivo
    nombre = os.path.basename(ruta)
    amen = tablas(texto, ('id', 'categor'), [('id', 'id'), ('elemento', 'elemento'), ('categor', 'categoria')])
    resp = tablas(texto, ('amenaza', 'respuesta'), [('amenaza', 'id'), ('respuesta', 'respuesta'), ('decide', 'decide'),
                                                    ('requisito', 'requisito'), ('test', 'test'), ('escenario', 'test'),
                                                    ('ticket', 'ticket'), ('tarjeta', 'ticket')])
    return separar(amen, nombre, hall, 'amenaza'), separar(resp, nombre, hall, 'respuesta'), ''


def clasificar(resp, matriz, tickets):
    """(estado, motivo, citas) de una amenaza. estado: OK, HALLAZGO o SIN_DATOS (pendiente declarado)."""
    if resp is None:
        return HALLAZGO, 'sin fila en la seccion 3 (sin respuesta)', []
    texto_req = sin_marcas(resp['requisito'])
    citas = ['v%s-%d.%d.%d' % (m.group(1), int(m.group(2)), int(m.group(3)), int(m.group(4))) for m in CITA_ASVS.finditer(texto_req)]
    sueltos = SIN_VERSION.findall(texto_req)
    tks = tickets(resp['ticket'])
    con_ticket = ' (ticket %s)' % ', '.join(tks) if tks else ''
    if sueltos:
        return HALLAZGO, 'cita %s sin la version de ASVS (el id lleva la version: v5.0.0-1.2.5)' % ', '.join(sueltos[:3]), citas
    m = re.match(r'[a-z]+', plano(resp['respuesta']))
    respuesta = m.group(0) if m else ''
    if respuesta == 'aceptar':
        quien = limpio(sin_marcas(resp['decide']), 60)
        if not plano(quien):
            return HALLAZGO, 'aceptar sin quien lo decide (lo decide una persona, por rol)', citas
        if LA_IA.search(plano(quien)):
            return HALLAZGO, 'aceptar decidido por "%s": aceptar un riesgo lo decide una persona, nunca la IA' % quien, citas
        return OK, 'aceptada, decidio %s' % quien, citas
    if respuesta == 'pendiente':
        return SIN_DATOS, 'pendiente declarado (pendiente de persona)%s' % con_ticket, citas
    if respuesta in ('mitigar', 'eliminar', 'transferir'):
        if citas and matriz is None:
            return SIN_DATOS, '%s con %s, y sin matriz de ASVS no se sabe si esta verificado' % (respuesta, ', '.join(citas)), citas
        if citas:
            por_id = dict((r['id'], r) for r in matriz)
            faltan = [c for c in citas if c not in por_id]
            if faltan:
                return HALLAZGO, '%s con %s, que la matriz de ASVS no tiene' % (respuesta, ', '.join(faltan)), citas
            sin_verificar = [c for c in citas if not (por_id[c]['cubierto'] and por_id[c]['estado'] == 'verificado')]
            if not sin_verificar:
                return OK, '%s, verificado %s' % (respuesta, ', '.join(citas)), citas
            detalle = '%s sin verificar: %s' % (respuesta, '; '.join('%s %s' % (c, por_id[c]['motivo'] or por_id[c]['estado']) for c in sin_verificar))
            if tks:
                return SIN_DATOS, 'pendiente declarado: %s%s' % (detalle, con_ticket), citas
            return HALLAZGO, detalle + ', y sin ticket', citas
        if tks:
            return SIN_DATOS, 'pendiente declarado: %s sin requisito de ASVS verificado%s' % (respuesta, con_ticket), citas
        return HALLAZGO, '%s sin requisito de ASVS ni ticket' % respuesta, citas
    if tks:
        return SIN_DATOS, 'pendiente declarado: sin mitigacion%s' % con_ticket, citas
    return HALLAZGO, 'sin mitigacion ni ticket (respuesta: %s)' % (limpio(sin_marcas(resp['respuesta']), 40) or 'vacia'), citas


def revisar_amenazas(rutas, matriz, tickets):
    """(amenazas, hallazgos, sin_datos, motivo_parte). amenazas None si no hay ningun modelo usable."""
    archivos = archivos_de_amenazas(rutas)
    if not archivos:
        return None, [], [], 'no hay ningun modelo de amenazas (solo la plantilla, o la carpeta no existe)'
    salida, hall, sin, leidos = [], [], [], 0
    for ruta in archivos:
        nombre = os.path.basename(ruta)
        amen, resp, motivo = leer_modelo(ruta, hall)
        if amen is None:
            sin.append('%s: %s' % (nombre, motivo))
            continue
        leidos += 1
        ids = {}
        for a in amen:
            ids.setdefault(sin_marcas(a['id']), []).append(a['linea'])
        for i, lineas in sorted(ids.items()):
            if len(lineas) > 1:
                hall.append({'parte': 'amenazas', 'id': i, 'donde': nombre, 'motivo': 'el ID figura dos veces (lineas %s)' % ', '.join(str(x) for x in lineas)})
        respuestas = {}
        for r in resp:
            respuestas.setdefault(sin_marcas(r['id']), []).append(r)
        for i, rs in sorted(respuestas.items()):
            if i not in ids:
                hall.append({'parte': 'amenazas', 'id': i, 'donde': nombre, 'motivo': 'respuesta huerfana: la amenaza no esta en la seccion 2'})
            elif len(rs) > 1:
                hall.append({'parte': 'amenazas', 'id': i, 'donde': nombre,
                             'motivo': 'la amenaza tiene %d respuestas (lineas %s): no se sabe cual vale' % (len(rs), ', '.join(str(r['linea']) for r in rs))})
        for i in sorted(ids, key=lambda x: (len(x), x)):
            rs = respuestas.get(i) or [None]
            estado, motivo, citas = clasificar(rs[0], matriz, tickets)
            salida.append({'modelo': nombre, 'id': i, 'estado': NOMBRE[estado], 'motivo': limpio(motivo, 200), 'asvs': citas})
            if estado == HALLAZGO:
                hall.append({'parte': 'amenazas', 'id': i, 'donde': nombre, 'motivo': limpio(motivo, 200), 'por_amenaza': True})
            elif estado == SIN_DATOS:
                sin.append('amenazas: %s %s: %s' % (nombre, i, limpio(motivo, 160)))
    if not salida:
        return None, hall, sin, 'los modelos de amenazas no tienen ninguna amenaza cargada' if leidos else 'no se pudo leer ningun modelo'
    return salida, hall, sin, ''


# ------------------------------------------------------------------------------------------- ubicacion y veredicto

def ubicar(raiz, modulo):
    """(carpeta de seguridad del modulo, motivo)."""
    base = os.path.join(raiz, 'cerebro-digital')
    if modulo:
        ruta = os.path.join(base, modulo, 'seguridad')
        return (ruta, '') if os.path.isdir(ruta) else (None, 'no existe cerebro-digital/%s/seguridad' % modulo)
    rutas = sorted(r for r in glob.glob(os.path.join(base, '*', 'seguridad'))
                   if os.path.basename(os.path.dirname(r)) != 'configuracion-ia'
                   and (os.path.isfile(os.path.join(r, 'matriz-asvs.md')) or os.path.isdir(os.path.join(r, 'amenazas'))))
    if not rutas:
        return None, 'ningun modulo de cerebro-digital/ tiene seguridad/ con matriz o amenazas'
    if len(rutas) > 1:
        return None, 'hay %d modulos con seguridad (%s): hay que decir de cual con --modulo' % (
            len(rutas), ', '.join(os.path.basename(os.path.dirname(r)) for r in rutas))
    return rutas[0], ''


def estado_parte(hall, sin, motivo):
    if hall:
        return HALLAZGO
    if motivo or sin:
        return SIN_DATOS
    return OK


def main(argv=None):
    ap = argparse.ArgumentParser(description='Cobertura del modelo de amenazas y de ASVS (solo lectura).', allow_abbrev=False)
    ap.add_argument('--nivel', type=int, choices=(1, 2, 3), default=None, help='nivel de ASVS (si no, el de DEC-009)')
    ap.add_argument('--esperados', type=int, default=None, help='cuantos requisitos del nivel tiene que declarar la matriz (si no, DEC-009)')
    ap.add_argument('--modulo', default='')
    ap.add_argument('--raiz', default=RAIZ)
    ap.add_argument('--amenazas', action='append', default=[], help='un modelo de amenazas o una carpeta (se repite)')
    ap.add_argument('--matriz', default='', help='la matriz de requisitos de ASVS')
    ap.add_argument('--repo', default='', help='la raiz del codigo, para comprobar cada evidencia archivo:linea')
    ap.add_argument('--clave-tablero', default='', help='la clave de los tickets del tablero de DEC-006 (PROY), o "#" para el local')
    ap.add_argument('--json', action='store_true')
    a = ap.parse_args(argv)

    def corta(motivo):
        print('COBERTURA DE SEGURIDAD -- SIN DATOS: %s' % motivo)
        return SIN_DATOS

    clave = a.clave_tablero.strip()
    if clave and clave != '#' and (not re.match(r'^[A-Z][A-Z0-9]{1,9}$', clave) or clave in CLAVES_PROHIBIDAS):
        return corta('--clave-tablero "%s" no vale: va la clave del tablero de DEC-006 (mayusculas y numeros, no %s) o "#"'
                     % (limpio(clave, 20), ', '.join(CLAVES_PROHIBIDAS)))
    if a.esperados is not None and a.esperados < 1:
        return corta('--esperados va de 1 en adelante')
    tickets = lector_de_tickets(clave)

    raiz = os.path.abspath(a.raiz)
    carpeta, motivo_ubicar = ('', '') if (a.amenazas and a.matriz) else ubicar(raiz, a.modulo)
    rutas_amen = a.amenazas or ([os.path.join(carpeta, 'amenazas')] if carpeta else [])
    ruta_matriz = a.matriz or (os.path.join(carpeta, 'matriz-asvs.md') if carpeta else '')

    # nivel y cantidad esperada: los flags, o DEC-009 del modulo
    nivel, esperados, version_dec, motivo_dec = a.nivel, a.esperados, None, ''
    if carpeta:
        version_dec, nivel_dec, esperados_dec, motivo_dec = leer_dec009(os.path.join(os.path.dirname(carpeta), 'arquitectura', 'decisiones.md'))
        if nivel_dec is not None:
            if nivel is not None and nivel != nivel_dec:
                motivo_dec = '--nivel %d no es el nivel %d que fija DEC-009' % (nivel, nivel_dec)
                nivel = None
            else:
                nivel = nivel_dec
            esperados = esperados if esperados is not None else esperados_dec
    # ASVS
    sin_comprobar = 0
    if not ruta_matriz:
        reqs, hall_asvs, motivo_asvs = None, [], motivo_ubicar
    else:
        reqs, hall_asvs, motivo_asvs, sin_comprobar = leer_matriz(ruta_matriz, nivel, os.path.abspath(a.repo) if a.repo else '', tickets)
    en = [r for r in reqs or [] if r['en_nivel']]
    declarados = len(set(r['id'] for r in en))
    if not motivo_asvs:
        if nivel is None:
            motivo_asvs = motivo_dec if motivo_dec.startswith('--nivel') else 'falta el nivel: --nivel 1|2|3 o la fila "Nivel de ASVS" de DEC-009'
        elif not en:
            motivo_asvs = 'ningun requisito de la matriz es del nivel %d o menor' % nivel
        elif esperados is None:
            motivo_asvs = 'falta la cantidad esperada de requisitos del nivel (DEC-009 o --esperados): %s' % (
                motivo_dec or 'sin ella, una matriz de una fila pareceria completa')
        elif version_dec and a.esperados is None and any(r['version'] != version_dec for r in en):
            motivo_asvs = 'DEC-009 fija v%s y la matriz es de otra version (%s)' % (version_dec, ', '.join(sorted(set('v' + r['version'] for r in en))))
        elif declarados < esperados:
            motivo_asvs = 'la matriz declara %d requisito(s) del nivel %d y se esperan %d: la cantidad esperada no llega' % (declarados, nivel, esperados)
    if version_dec and not motivo_asvs and a.esperados is None and any(r['version'] != version_dec for r in reqs or []):
        motivo_asvs = 'DEC-009 fija v%s y la matriz trae otra version' % version_dec
    # amenazas
    if rutas_amen:
        amen, hall_amen, sin_amen, motivo_amen = revisar_amenazas(rutas_amen, reqs, tickets)
    else:
        amen, hall_amen, sin_amen, motivo_amen = None, [], [], motivo_ubicar

    sin_datos = (['amenazas: ' + motivo_amen] if motivo_amen else []) + sin_amen + (['asvs: ' + motivo_asvs] if motivo_asvs else [])
    e_amen = estado_parte(hall_amen, sin_amen, motivo_amen)
    e_asvs = estado_parte(hall_asvs, [], motivo_asvs)
    codigo = HALLAZGO if HALLAZGO in (e_amen, e_asvs) else SIN_DATOS if SIN_DATOS in (e_amen, e_asvs) else OK
    caps = por_capitulo(reqs or []) if nivel is not None else {}
    hall = [dict((k, v) for k, v in h.items() if k != 'por_amenaza') for h in hall_amen + hall_asvs]
    avisos = ['evidencia sin comprobar: %d archivo:linea no se comprobaron contra el codigo (falta --repo)' % sin_comprobar] if sin_comprobar else []
    veredicto = 'OK de lo declarado (%d filas)' % declarados if codigo == OK else NOMBRE[codigo]

    if a.json:
        inf = {'veredicto': NOMBRE[codigo], 'origen': ORIGEN, 'generado': datetime.datetime.now().strftime('%Y-%m-%dT%H:%M:%S'),
               'nivel': nivel, 'esperados': esperados, 'declarados': declarados,
               'partes': {'amenazas': {'estado': NOMBRE[e_amen], 'motivo': motivo_amen},
                          'asvs': {'estado': NOMBRE[e_asvs], 'motivo': motivo_asvs}},
               'capitulos': caps, 'amenazas': amen or [],
               'requisitos': [dict((k, v) for k, v in r.items() if k != 'linea') for r in (reqs or [])],
               'hallazgos': hall, 'sin_datos': sin_datos, 'avisos': avisos, 'no_mira': list(NO_MIRA)}
        print(json.dumps(inf, ensure_ascii=True, indent=1))
        return codigo

    print('COBERTURA DE SEGURIDAD%s -- %s' % (' (ASVS nivel %d)' % nivel if nivel else '', veredicto))
    print('  amenazas  %-9s %s' % (NOMBRE[e_amen], motivo_amen or ('%d amenaza(s), %d con hallazgo' % (
        len(amen or []), sum(1 for x in amen or [] if x['estado'] == 'HALLAZGO')))))
    for x in amen or []:
        print('    %-9s %s %s -- %s' % (x['estado'], limpio(x['modelo'], 40), limpio(x['id'], 12), x['motivo']))
    for h in hall_amen:
        if not h.get('por_amenaza'):
            print('    HALLAZGO  %s %s -- %s' % (limpio(h['donde'], 50), limpio(h['id'], 20), h['motivo']))
    print('  asvs      %-9s %s' % (NOMBRE[e_asvs], motivo_asvs or '%d requisito(s) en el nivel (se esperan %s), %d sin cubrir; %d fuera del nivel' % (
        declarados, esperados, sum(1 for r in en if not r['cubierto']), len(reqs or []) - len(en))))
    for c in sorted(caps, key=int):
        x = caps[c]
        print('    capitulo %-3s %d/%d cubiertos (verificado %d, no aplica %d, pendiente %d, sin evidencia o sin motivo %d)' % (
            c, x['verificado'] + x['no_aplica'], x['total'], x['verificado'], x['no_aplica'], x['pendiente'], x['sin_evidencia']))
    for h in hall_asvs:
        print('    HALLAZGO  %s (%s) -- %s' % (limpio(h['id'], 40), h['donde'], limpio(h['motivo'], 200)))
    for s in sin_datos:
        print('  SIN DATOS %s' % limpio(s, 200))
    for s in avisos:
        print('  Aviso: %s' % s)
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
