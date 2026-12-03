#!/usr/bin/env python3
"""Reglas de alerta exportadas: si cubren lo minimo, con severidad, runbook y un for. SOLO LECTURA.

    python -I bin/reglas-alerta.py --archivo <rules.yml> [--archivo <otro>]
    python -I bin/reglas-alerta.py --carpeta <carpeta>      (sus *.yml, *.yaml y *.json)
    opciones: --json

Salidas:  0 = OK (tambien con AVISOS, que se listan)   1 = HALLAZGO   2 = SIN DATOS
Con un HALLAZGO y un archivo ilegible a la vez sale 1, y la linea de ese archivo dice SIN DATOS.

POR QUE EXISTE. "Las alertas estan configuradas" no dice si alguien se entera cuando se cae un servidor, se
llena un disco o vence un certificado, ni si quien recibe la alerta sabe que hacer. El modelo lo leia a ojo
entre cientos de reglas. Este script lee siempre igual las reglas exportadas y mide lo minimo (DEC-008,
observabilidad): que esten las cinco alertas que no pueden faltar, que cada una tenga severidad y runbook, y
que ninguna dispare con la primera muestra.

QUE HACE. Lee:
  - rules.yml de Prometheus (groups -> rules -> alert, expr, for, labels.severity, annotations), tambien dentro
    de un PrometheusRule de Kubernetes (spec.groups) y con varios documentos separados por ---. Lo lee un lector
    minimo de YAML, sin PyYAML: mapas, listas, textos simples o entre comillas, bloques | y >, y {..} o [..] de
    una linea. Anclas, alias o etiquetas (&, *, !) no los sigue: ese archivo es SIN DATOS, nunca un OK adivinado.
  - JSON simple: las mismas claves que rules.yml ({"groups": [{"name": .., "rules": [{"alert": .., "expr": ..,
    "for": "5m", "labels": {"severity": ..}, "annotations": {"runbook_url": ..}}]}]}).
  - la respuesta de la API de Prometheus /api/v1/rules guardada en un archivo (data.groups, type alerting,
    name, query, duration en segundos).
  - la salida de "kubectl get prometheusrules -A -o yaml" (o -o json): una List con items[].spec.groups.
Las reglas de registro (record) no cuentan. Cobertura minima (constante COBERTURA): servidor caido, disco,
memoria, certificado por vencer y respaldo fallido. Una alerta cubre una clave SOLO si su expr usa una metrica
de la clave en posicion de metrica: no dentro de {..} (up{job="x"} es la metrica up; node_load1{job="up"} no lo
es), ni de un [..], ni de un by(..), ni de un texto entre comillas, ni como nombre de funcion. Si solo el
nombre de la alerta la nombra (DiskIOSaturation, BackupServerDown), la clave queda "cubierta solo por nombre:
verificar", que es SIN DATOS: no cuenta como OK.
HALLAZGO: falta una clave de la cobertura; una alerta sin labels.severity o con la severidad vacia; una alerta
sin runbook en annotations (una clave que contenga "runbook", con valor). AVISO (no cambia la salida): una
alerta sin for (o con for 0), que dispara con la primera muestra y despierta de mas; vector(1), el Watchdog que
dispara siempre a proposito, no lo necesita. SIN DATOS: ninguna alerta, un archivo que no se puede leer o no
trae groups; una clave cubierta solo por nombre; y una clave sin cubrir cuando hay un archivo ilegible
(quizas estaba ahi).

QUE NO HACE. No se conecta a Prometheus ni a Alertmanager: lee archivos que exporta una persona. No crea,
cambia, silencia ni apaga una alerta (apagar una alerta es N3: lo hace una persona). No evalua si la expr es
correcta, si la metrica existe ni si el umbral es bueno.
Solo biblioteca estandar. ASCII puro.
"""

import argparse
import glob
import json
import os
import re
import sys

OK, HALLAZGO, SIN_DATOS = 0, 1, 2
CODIGO = {'OK': OK, 'AVISO': OK, 'HALLAZGO': HALLAZGO, 'SIN DATOS': SIN_DATOS}
# clave, como se dice, nombre de metrica (entero, en posicion de metrica), palabras en el nombre de la alerta
# (estas solo dan "cubierta solo por nombre: verificar"). Sin distinguir mayusculas.
COBERTURA = (
    ('servidor_caido', 'servidor caido', r'up|probe_success',
     r'(host|node|instance|instancia|server|servidor|target).*(down|caid|unreachable|nocontesta)'),
    ('disco', 'disco', r'node_filesystem_(avail|free|size)_bytes',
     r'disk|disco|filesystem|volume|volumen'),
    ('memoria', 'memoria', r'node_memory_(MemAvailable|MemFree|MemTotal)_bytes|windows_os_physical_memory_free_bytes',
     r'memory|memoria|oom'),
    ('certificado', 'certificado por vencer',
     r'probe_ssl_earliest_cert_expiry|ssl_cert_not_after|x509_cert_not_after|certmanager_certificate_expiration_timestamp_seconds',
     r'cert|ssl|tls'),
    ('respaldo', 'respaldo fallido', r'[a-z0-9_:]*(backup|respaldo|restic|borg|velero|pgbackrest|barman)[a-z0-9_:]*',
     r'backup|respaldo|restic|borg|velero'),
)
EXTENSIONES = ('*.yml', '*.yaml', '*.json')
SIN_FOR = ('', '0', '0s', '0m', '0h', '0ms')
RE_CLAVE = re.compile(r'''^("(?:[^"\\]|\\.)*"|'(?:[^']|'')*'|[^\s#'"{\[\-][^:#]*?|-[^\s:#][^:#]*?)\s*:(?=\s|$)''')
RE_BLOQUE = re.compile(r'^[|>]([+-]?([1-9])?|([1-9])[+-])\s*(#.*)?$')
RE_TEXTO_PROMQL = re.compile(r'"(?:[^"\\]|\\.)*"|\'(?:[^\'\\]|\\.)*\'|`[^`]*`')
RE_AGRUPA = re.compile(r'\b(by|without|on|ignoring|group_left|group_right)\s*\([^)]*\)')
RE_METRICA = re.compile(r'(?<![A-Za-z0-9_:])([A-Za-z_:][A-Za-z0-9_:]*)(?![A-Za-z0-9_:]|\s*\()')
NO_MIRA = ('si Alertmanager manda cada alerta a alguien (receptores, rutas, inhibiciones y silencios)',
           'si la expr es correcta, si la metrica existe y si el umbral sirve',
           'si el runbook al que apunta existe y esta al dia',
           'las alertas que viven fuera de los archivos que se le pasan (Grafana, la nube, otro Prometheus)')


class NoEntiende(Exception):
    """El archivo no se puede leer con certeza."""


def limpio(texto, largo=80):
    """Lo que viene de afuera es dato: a la pantalla va sin caracteres de control y acotado."""
    return ''.join(c if 32 <= ord(c) < 127 else '?' for c in str(texto))[:largo]


# ---------------------------------------------------------------- un lector minimo de YAML

def sin_comentario(texto):
    """Saca un comentario ' #...' que no este entre comillas."""
    comilla = None
    for i, c in enumerate(texto):
        if comilla:
            if c == comilla:
                comilla = None
        elif c in ('"', "'") and (i == 0 or texto[i - 1] in ' \t:,[{'):
            comilla = c
        elif c == '#' and (i == 0 or texto[i - 1] in ' \t'):
            return texto[:i].rstrip()
    return texto.rstrip()


def entre_comillas(texto, n):
    t = texto.strip()
    if t.startswith('"'):
        m = re.match(r'^"((?:[^"\\]|\\.)*)"\s*(#.*)?$', t)
        if not m:
            raise NoEntiende('linea %d: un texto entre comillas que no cierra en la misma linea' % n)
        return re.sub(r'\\(.)', lambda x: {'n': '\n', 't': '\t'}.get(x.group(1), x.group(1)), m.group(1))
    if t.startswith("'"):
        m = re.match(r"^'((?:[^']|'')*)'\s*(#.*)?$", t)
        if not m:
            raise NoEntiende('linea %d: un texto entre comillas que no cierra en la misma linea' % n)
        return m.group(1).replace("''", "'")
    return t


def partir_flujo(texto, n):
    """Las partes de un {..} o [..] de una linea, sin anidar."""
    if any(c in texto for c in '{}[]'):
        raise NoEntiende('linea %d: un {..} o [..] anidado: este lector no lo sigue' % n)
    partes, actual, comilla = [], '', None
    for c in texto:
        if comilla:
            actual += c
            if c == comilla:
                comilla = None
        elif c in ('"', "'"):
            comilla, actual = c, actual + c
        elif c == ',':
            partes.append(actual.strip())
            actual = ''
        else:
            actual += c
    if actual.strip():
        partes.append(actual.strip())
    return partes


class Lector(object):
    def __init__(self, lineas, base):
        self.l, self.base, self.i = lineas, base, 0

    def n(self):
        return self.base + self.i + 1

    def mirar(self):
        """(indentacion, texto) del proximo renglon con contenido, o None."""
        while self.i < len(self.l):
            cruda = self.l[self.i]
            t = cruda.strip()
            if not t or t.startswith('#'):
                self.i += 1
                continue
            sangria = len(cruda) - len(cruda.lstrip(' '))
            if cruda[sangria:sangria + 1] == '\t':
                raise NoEntiende('linea %d: indentacion con tabulador' % self.n())
            return sangria, t
        return None

    def bloque(self, sangria):
        t = self.mirar()[1]
        return self.lista(sangria) if (t == '-' or t.startswith('- ')) else self.mapa(sangria)

    def lista(self, sangria):
        res = []
        while True:
            pos = self.mirar()
            if pos is None or pos[0] < sangria:
                return res
            if pos[0] > sangria:
                raise NoEntiende('linea %d: indentacion inesperada' % self.n())
            t = pos[1]
            if not (t == '-' or t.startswith('- ')):
                return res
            resto = t[1:].lstrip(' ')
            if not resto or resto.startswith('#'):
                self.i += 1
                sig = self.mirar()
                res.append(self.bloque(sig[0]) if sig is not None and sig[0] > sangria else None)
                continue
            sub = sangria + len(t) - len(resto)
            if RE_CLAVE.match(resto) or resto == '-' or resto.startswith('- '):
                self.l[self.i] = ' ' * sub + resto          # el elemento sigue como un bloque en su columna
                res.append(self.bloque(sub))
            else:
                self.i += 1
                res.append(self.valor(resto, sangria))
        return res

    def mapa(self, sangria):
        res = {}
        while True:
            pos = self.mirar()
            if pos is None or pos[0] < sangria:
                return res
            if pos[0] > sangria:
                raise NoEntiende('linea %d: indentacion inesperada' % self.n())
            t = pos[1]
            if t == '-' or t.startswith('- '):
                raise NoEntiende('linea %d: un elemento de lista donde se esperaba "clave: valor"' % self.n())
            m = RE_CLAVE.match(t)
            if not m:
                raise NoEntiende('linea %d: no es "clave: valor"' % self.n())
            clave = entre_comillas(m.group(1), self.n())
            if clave in res:
                raise NoEntiende('linea %d: la clave %s figura dos veces' % (self.n(), limpio(clave, 40)))
            self.i += 1
            res[clave] = self.valor(t[m.end():].strip(), sangria)

    def valor(self, resto, sangria):
        """El valor de una clave (o de un elemento de lista) que empieza con <resto>; el renglon ya se consumio."""
        n = self.n() - 1
        if resto[:1] in ('&', '*', '!'):
            raise NoEntiende('linea %d: anclas, alias o etiquetas de YAML (&, *, !): este lector no los sigue' % n)
        if not resto or resto.startswith('#'):
            sig = self.mirar()
            if sig is None:
                return None
            if sig[0] > sangria or (sig[0] == sangria and (sig[1] == '-' or sig[1].startswith('- '))):
                return self.bloque(sig[0])
            return None
        if resto[0] in '|>':
            mb = RE_BLOQUE.match(resto)
            if not mb:
                raise NoEntiende('linea %d: un bloque %s que no se entiende' % (n, resto[0]))
            indicador = mb.group(2) or mb.group(3)           # |2- o |-2: la sangria del bloque, relativa a la clave
            partes, propia = [], (sangria + int(indicador)) if indicador else None
            while self.i < len(self.l):
                cruda = self.l[self.i]
                if cruda.strip():
                    s = len(cruda) - len(cruda.lstrip(' '))
                    if s <= sangria:
                        break
                    if propia is None:
                        propia = s
                    elif s < propia:
                        break
                    partes.append(cruda[propia:])
                else:
                    partes.append('')
                self.i += 1
            while partes and not partes[-1]:
                partes.pop()
            return '\n'.join(partes) if resto[0] == '|' else ' '.join(p.strip() for p in partes if p.strip())
        texto = sin_comentario(resto)
        if texto[:1] == '{':
            if not texto.endswith('}'):
                raise NoEntiende('linea %d: un {..} que no cierra en la misma linea' % n)
            res = {}
            for p in partir_flujo(texto[1:-1], n):
                m = RE_CLAVE.match(p)
                if not m:
                    raise NoEntiende('linea %d: un {..} que no se entiende' % n)
                res[entre_comillas(m.group(1), n)] = entre_comillas(p[m.end():], n)
            return res
        if texto[:1] == '[':
            if not texto.endswith(']'):
                raise NoEntiende('linea %d: un [..] que no cierra en la misma linea' % n)
            return [entre_comillas(p, n) for p in partir_flujo(texto[1:-1], n)]
        if texto[:1] in ('"', "'"):
            for _ in range(50):                           # un texto entre comillas que sigue en los renglones de abajo
                try:
                    return entre_comillas(texto, n)
                except NoEntiende:
                    if self.i >= len(self.l):
                        raise
                    texto = sin_comentario(texto + ' ' + self.l[self.i].strip())
                    self.i += 1
            raise NoEntiende('linea %d: un texto entre comillas que no cierra en 50 lineas' % n)
        partes = [texto]
        while True:                                       # un texto simple que sigue en los renglones de abajo
            sig = self.mirar()
            if sig is None or sig[0] <= sangria:
                break
            if RE_CLAVE.match(sig[1]) or sig[1].startswith('- '):
                raise NoEntiende('linea %d: indentacion inesperada' % self.n())
            partes.append(sin_comentario(sig[1]))
            self.i += 1
        return ' '.join(partes)


def leer_yaml(texto):
    """Lista de documentos."""
    lineas = texto.split('\n')
    docs, actual, base = [], [], 0
    for i, l in enumerate(lineas + ['---']):
        if l.rstrip() in ('---', '...') or l.startswith('--- '):
            docs.append((base, actual))
            actual, base = [], i + 1
        else:
            actual.append(l)
    res = []
    for base, ls in docs:
        lector = Lector(ls, base)
        pos = lector.mirar()
        if pos is None:
            continue
        res.append(lector.bloque(pos[0]))
        if lector.mirar() is not None:
            raise NoEntiende('linea %d: indentacion inesperada' % lector.n())
    return res


# ---------------------------------------------------------------- las reglas

def grupos_de(doc):
    if isinstance(doc, dict) and isinstance(doc.get('items'), list) and 'groups' not in doc:
        grupos = []                                         # kubectl get prometheusrules -o yaml|json: una List
        for item in doc['items']:
            grupos += grupos_de(item)
        return grupos
    if isinstance(doc, dict):
        if isinstance(doc.get('groups'), list):
            return doc['groups']
        for envoltorio in ('spec', 'data'):                 # PrometheusRule de Kubernetes; la API de Prometheus
            if isinstance(doc.get(envoltorio), dict) and isinstance(doc[envoltorio].get('groups'), list):
                return doc[envoltorio]['groups']
    raise NoEntiende('no trae "groups" (ni spec.groups ni data.groups): no es un archivo de reglas')


def metricas_de(expr):
    """Los nombres en posicion de metrica de una expr de PromQL: sin textos, {..}, [..], by(..) ni funciones."""
    t = RE_TEXTO_PROMQL.sub(' ', expr or '')
    t = re.sub(r'\{[^}]*\}', ' ', t)
    t = re.sub(r'\[[^\]]*\]', ' ', t)
    t = RE_AGRUPA.sub(' ', t)
    return set(RE_METRICA.findall(t))


def texto_de(valor):
    return '' if valor is None else str(valor).strip()


def alertas_de(docs, archivo):
    """(alertas, de_registro)."""
    alertas, registro = [], 0
    for doc in docs:
        for g in grupos_de(doc):
            if not isinstance(g, dict):
                raise NoEntiende('un grupo no es un mapa')
            reglas = g.get('rules') or []
            if not isinstance(reglas, list):
                raise NoEntiende('las rules del grupo %s no son una lista' % limpio(g.get('name', '?'), 40))
            for r in reglas:
                if not isinstance(r, dict):
                    raise NoEntiende('una regla del grupo %s no es un mapa' % limpio(g.get('name', '?'), 40))
                if 'type' in r and 'query' in r:          # la API de Prometheus
                    if r.get('type') != 'alerting':
                        registro += 1
                        continue
                    nombre, expr, dur = r.get('name'), r.get('query'), r.get('duration')
                    para = '' if dur in (None, 0, 0.0, '0') else '%ss' % dur
                elif 'alert' in r:
                    nombre, expr, para = r.get('alert'), r.get('expr'), texto_de(r.get('for'))
                elif 'record' in r:
                    registro += 1
                    continue
                else:
                    raise NoEntiende('una regla del grupo %s no tiene alert ni record' % limpio(g.get('name', '?'), 40))
                etiquetas = r.get('labels') if isinstance(r.get('labels'), dict) else {}
                notas = r.get('annotations') if isinstance(r.get('annotations'), dict) else {}
                alertas.append({'alerta': texto_de(nombre), 'expr': texto_de(expr), 'for': texto_de(para),
                                'severidad': texto_de(etiquetas.get('severity')),
                                'runbook': any('runbook' in str(k).lower() and texto_de(v) for k, v in notas.items()),
                                'archivo': archivo})
    return alertas, registro


def leer_archivo(ruta):
    try:
        with open(ruta, 'rb') as h:
            texto = h.read().decode('utf-8', errors='replace').lstrip(chr(0xFEFF))
    except OSError as e:
        raise NoEntiende('no se pudo leer: %s' % (e.strerror or type(e).__name__))
    texto = texto.replace('\r\n', '\n').replace('\r', '\n')
    if not texto.strip():
        raise NoEntiende('el archivo esta vacio')
    if any(ord(c) < 32 and c not in '\n\t' for c in texto) and not ruta.lower().endswith(('.yml', '.yaml', '.json')):
        raise NoEntiende('no es texto')
    if ruta.lower().endswith('.json') or texto.lstrip()[:1] in ('{', '['):
        try:
            return [json.loads(texto)]
        except ValueError:
            raise NoEntiende('el JSON no se puede leer')
    return leer_yaml(texto)


def main(argv=None):
    ap = argparse.ArgumentParser(description='Reglas de alerta exportadas: cobertura minima, severidad, runbook y for (solo lectura).')
    ap.add_argument('--archivo', action='append', default=[], help='un archivo de reglas (se puede repetir)')
    ap.add_argument('--carpeta', default='', help='una carpeta: sus *.yml, *.yaml y *.json')
    ap.add_argument('--json', action='store_true')
    a = ap.parse_args(argv)

    archivos = list(a.archivo)
    if a.carpeta:
        archivos += sorted(set(r for e in EXTENSIONES for r in glob.glob(os.path.join(a.carpeta, e))))
    if not archivos:
        motivo = 'va --archivo <reglas> o --carpeta <carpeta con *.yml, *.yaml o *.json>: cero reglas no es OK'
        if a.json:
            print(json.dumps({'estado': 'SIN DATOS', 'motivo': motivo, 'no_mira': list(NO_MIRA)}, ensure_ascii=True, indent=1))
        else:
            print('SIN DATOS -- %s' % motivo)
        return SIN_DATOS

    alertas, registro, ilegibles = [], 0, []
    for ruta in archivos:
        nombre = limpio(os.path.basename(ruta), 60)
        try:
            al, reg = alertas_de(leer_archivo(ruta), nombre)
        except NoEntiende as e:
            ilegibles.append({'archivo': nombre, 'estado': 'SIN DATOS', 'detalle': str(e)})
            continue
        alertas += al
        registro += reg

    cobertura = {}
    for clave, dicho, metrica, en_nombre in COBERTURA:
        quienes = [x['alerta'] for x in alertas if any(re.fullmatch(metrica, m, re.I) for m in metricas_de(x['expr']))]
        por_nombre = [x['alerta'] for x in alertas if x['alerta'] not in quienes and re.search(en_nombre, x['alerta'], re.I)]
        if quienes:
            estado, detalle = 'OK', ', '.join(limpio(q, 60) for q in quienes[:5])
        elif por_nombre:
            estado, detalle = 'SIN DATOS', 'cubierta solo por nombre (%s): verificar, su expr no usa %s' % (
                ', '.join(limpio(q, 60) for q in por_nombre[:5]), metrica.replace('|', ' o '))
        elif ilegibles or not alertas:
            estado, detalle = 'SIN DATOS', 'ninguna alerta legible lo cubre (hay archivos sin leer)'
        else:
            estado, detalle = 'HALLAZGO', 'ninguna alerta lo cubre: falta una que use %s' % metrica.replace('|', ' o ')
        cobertura[clave] = {'como': dicho, 'estado': estado, 'detalle': detalle, 'alertas': [limpio(q, 60) for q in quienes]}
    problemas = []
    for x in alertas:
        malos, avisos = [], []
        if not x['severidad']:
            malos.append('sin severidad (labels.severity)')
        if not x['runbook']:
            malos.append('sin runbook en annotations (runbook_url)')
        if x['for'].lower() in SIN_FOR and re.sub(r'\s', '', x['expr']) != 'vector(1)':
            avisos.append('sin for: dispara con la primera muestra y despierta de mas')
        if malos or avisos:
            problemas.append({'alerta': limpio(x['alerta'], 60) or '(sin nombre)', 'archivo': x['archivo'],
                              'estado': 'HALLAZGO' if malos else 'AVISO', 'detalle': '; '.join(malos + avisos)})

    estados = [c['estado'] for c in cobertura.values()] + [p['estado'] for p in problemas] + [i['estado'] for i in ilegibles]
    if not alertas:
        estados.append('SIN DATOS')
    total = ('HALLAZGO' if 'HALLAZGO' in estados else 'SIN DATOS' if 'SIN DATOS' in estados
             else 'AVISO' if 'AVISO' in estados else 'OK')
    if a.json:
        print(json.dumps({'estado': total, 'alertas': len(alertas), 'de_registro': registro, 'archivos': len(archivos),
                          'cobertura': cobertura, 'problemas': problemas, 'ilegibles': ilegibles, 'no_mira': list(NO_MIRA)},
                         ensure_ascii=True, indent=1))
        return CODIGO[total]
    print('REGLAS de alerta -- %s   (%d alerta(s) en %d archivo(s); %d de registro no cuentan)' % (
        total, len(alertas), len(archivos), registro))
    if not alertas:
        print('  Ninguna alerta leida: cero alertas no es OK.')
    print('  Cobertura minima:')
    for clave, dicho, _, _ in COBERTURA:
        c = cobertura[clave]
        print('    %-24s %-10s %s' % (dicho, c['estado'], c['detalle']))
    if problemas:
        print('  Por alerta:')
        for p in problemas:
            print('    %-24s %-10s %s (%s)' % (p['alerta'], p['estado'], p['detalle'], p['archivo']))
    print('  %d de %d alerta(s) con severidad, runbook y for.' % (len(alertas) - len(problemas), len(alertas)))
    for i in ilegibles:
        print('  %-26s %-10s %s' % (i['archivo'], i['estado'], i['detalle']))
    print('  Lo que este script NO mira: ' + '; '.join(NO_MIRA) + '.')
    return CODIGO[total]


if __name__ == '__main__':
    try:
        if hasattr(sys.stdout, 'reconfigure'):
            sys.stdout.reconfigure(errors='replace')
        sys.exit(main())
    except Exception as e:
        print('SIN DATOS -- error del script: %s: %s' % (type(e).__name__, e))
        sys.exit(SIN_DATOS)
