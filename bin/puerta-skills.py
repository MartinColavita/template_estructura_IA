#!/usr/bin/env python3
"""Puerta de Skills en dos niveles: cada skill declara su rol (seccion) y su subseccion; cada rol tiene una puerta, la unica
con descripcion visible, y cada subseccion con varias skills puede tener una subpuerta.

    python -I bin/puerta-skills.py --medir [--modelo <id>] [--json]
                                                       fase 0: que skills ve el modelo con descripcion y cuales solo
                                                       por nombre, en una sesion normal y en una aislada
    python -I bin/puerta-skills.py --verificar [--raiz DIR]
                                                       fase 1: secciones, puertas, indices y skillOverrides al dia
    python -I bin/puerta-skills.py --generar [--dry-run] [--raiz DIR]
                                                       fase 1: escribe el indice de cada puerta, skillOverrides y
                                                       skills.disabled de .gemini/settings.json
    python -I bin/puerta-skills.py --probar-modelo [--juego frases|frases-control] [--motor claude|gemini] [--modelo <id>] [--tanda 5]
                                   [--semilla N] [--registrar] [--json] [--raiz DIR]
                                                       fase 2, LA SALIDA: el ruteo del modelo contra el corpus
                                                       (gasta cuota: a mano, nunca en el CI ni en el hook)
    python -I bin/puerta-skills.py --buscar "<pedido>" [--seccion S] [--top 5] [--json] [--raiz DIR]
                                                       orientativo: que skill atiende el pedido segun las palabras
                                                       (0 sugiere, 1 AMBIGUO, 2 sin candidatas)
    python -I bin/puerta-skills.py --probar [--juego frases|frases-control] [--json] [--raiz DIR]
                                                       orientativo: el buscador contra el corpus de pedidos (sale con
                                                       1 de forma permanente: NO es un chequeo; el chequeo es --verificar)

Tres salidas, nunca dos:  0 = OK   1 = HALLAZGO   2 = SIN DATOS (sin claude, o la respuesta no se pudo leer)

FASE 1 (el contrato). Cada skill de la fuente declara en su frontmatter
    metadata:
      seccion: <seccion>        # el rol: orquestador, analista, desarrollo
      subseccion: <sub>         # nivel 2 (opcional: el orquestador no tiene)
      rol: puerta | subpuerta   # puerta del rol, o puerta de una subseccion
Dos niveles: la puerta del rol (rol: puerta) es la unica descripcion visible, y su indice agrupa por subseccion todas
las skills del rol (la subpuerta primero), asi el modelo llega a cualquiera con una lectura; la subpuerta (rol:
subpuerta) queda solo por nombre y tiene el indice de su subseccion. Gemini CLI no lee skillOverrides: --generar
escribe skills.disabled en .gemini/settings.json SOLO si ese archivo ya existe (las que no son puerta, menos las
subpuertas y las que GEMINI_ACTIVAS_POR_FLUJO de bin/verificar-skills.py deja activas, si el proyecto las declara).
Una skill VENDIDA de terceros no se edita: su seccion va en ASIGNADAS. Cada seccion tiene UNA puerta, la unica
con descripcion visible; las demas quedan "solo nombre" (skillOverrides de .claude/settings.json) y la puerta las
conoce por su indice generado, references/indice-seccion.md (la primera oracion de cada descripcion), que su
SKILL.md tiene que nombrar. Una seccion de una sola skill no lleva indice (no hay nada que rutear). --generar
escribe los indices y borra los sobrantes, de forma determinista (mismo input, mismos bytes); --verificar (y
bin/verificar-skills.py, que carga este modulo) dice lo que no cierra. Con la Puerta adoptada, la clave
skillOverrides de .claude/settings.json (la del proyecto, versionada) la maneja este script y cualquier otra entrada
es HALLAZGO: lo personal de cada persona va en .claude/settings.local.json. Si ninguna skill declara
metadata.seccion, la Puerta no esta adoptada: nada que verificar ni generar, y no frena. Despues de --generar,
python -I bin/sync-espejos.py skills lleva los indices a los espejos.

FASE 2 (la salida: el ruteo del modelo). --probar-modelo le pasa al modelo los pedidos de frases.md y
frases-control.md (cerebro-digital/configuracion-ia/puerta-de-skills/, tablas | Pedido | Skill esperada |) por
tandas de --tanda (5), MEZCLADOS con una semilla fija (--semilla, informada en el reporte) y repartidos para que una
tanda no repita la skill esperada cuando se puede: en el orden del archivo, el modelo adivinaria por vecindad. Corre
en la sesion aislada del proyecto (linea_modelo: comando() de bin/sesion-proyecto.py, sin hooks), con claude -p
--output-format stream-json --verbose; herramientas: --tools Read,Grep,Glob,Skill (Skill es por donde ve el listado
que se mide), --disallowedTools de Bash, PowerShell, Agent, Write, Edit, NotebookEdit, WebFetch y WebSearch, y deny de
Bash, PowerShell y de leer la carpeta del corpus (--allowedTools solo no restringe). El pedido es neutro: que skill
usaria para cada pedido, "ninguna" si ninguna corresponde, sin ejecutar nada, SOLO un JSON {"<numero>": "<skill>"};
un numero que falta en el JSON es un error. DOS PASOS, como en una sesion real: si el paso 1 contesta la puerta de
una seccion de varias skills, el pedido pasa al paso 2, donde la puerta tiene cargados (en el texto del pedido) su
SKILL.md y su references/indice-seccion.md y elige la skill de adentro, o se queda si el pedido es general de la
funcion; mismas restricciones y misma guarda. El veredicto es sobre la respuesta FINAL; el reporte (y --registrar)
muestra aparte el paso 1 (seccion, skill, y cuantos fueron a una puerta) y el paso 2 partido en "se quedo en la
puerta" (pedido general) y "eligio adentro", cada uno con su acierto; --registrar anota tambien la version del juego
medido (cantidad de pedidos y los primeros 12 del sha256 del archivo). No mide si en una sesion real el modelo decide
abrir el indice (el paso 2 se lo pasa ya cargado), y el acierto no garantiza el uso real (ver NO_MIRA_MODELO). Lee cada tool_use (que archivos abrio el modelo) y cuenta como --probar:
acierto de skill y de seccion por juego y por seccion, la matriz de confusion y las fallas. Una fila con skill
esperada "ninguna" cuenta en una seccion aparte, "ninguna". GUARDA ANTI-TRAMPA: si una herramienta nombra la carpeta
puerta-de-skills (donde estan las respuestas) o una salida de herramienta muestra uno de sus frases*.md, esa tanda no
se cuenta y el veredicto queda en SIN DATOS. OK si en cada juego medido el acierto de skill es >= UMBRAL (90%) en
total y en cada seccion de MIN_POR_SECCION (4) pedidos o mas (las mas chicas se informan, no deciden, y se avisa);
HALLAZGO si no, o si el corpus nombra una skill que no existe; SIN DATOS sin claude, sin corpus o con una tanda
contaminada o ilegible. Si una llamada falla por falta de cuota o por la autenticacion (bin/clasificar-fallo.py, M-114),
la medicion se CORTA: SIN DATOS con la causa, sin registrar y sin seguir pidiendo; un contexto excedido no se reintenta.
--registrar agrega una fila por juego a puerta-de-skills/corridas.md. GASTA CUOTA de la
persona (una llamada por tanda, con lecturas): se corre a mano, nunca en el CI ni en el hook. El acierto del modelo
se mide con --probar-modelo.

EL BUSCADOR (orientativo, no es la salida de la fase 2: da una SUGERENCIA, no una decision). Medido el 27/11: 55,5%
de acierto de skill en el juego para ajustar (frases.md) y 34% en el control; --probar da el numero actual. Con
palabras sola no alcanza para las parafrasis, por eso el indice de las puertas no lo menciona. --buscar puntua cada skill de la fuente (las ASIGNADAS incluidas) con BM25F (K1=1.2, B=0.75)
sobre cuatro campos de distinto peso (PESOS): las frases de disparo (lo que la descripcion pone entre comillas,
"..." o con comillas latinas), el resto de la descripcion, el nombre partido por guiones y los titulos # y ## del
SKILL.md (fuera de los bloques de codigo). Una frase de disparo que la puerta repite de una skill de su seccion
cuenta solo para la skill (la mas especifica). El cuerpo del SKILL.md no se indexa: medido, con cualquier peso baja el
acierto (dice demasiado de lo que la skill no hace). Pedido y skills se normalizan igual: minusculas, sin acentos, sin signos,
sin palabras vacias (VACIAS, castellano e ingles) y con una raiz simple (SUFIJOS: audita/auditar/auditoria/audit caen
juntas). Los sinonimos del proyecto salen de la tabla | Termino | Equivale a | de
cerebro-digital/configuracion-ia/puerta-de-skills/sinonimos.md (sin el archivo, se busca sin sinonimos). Devuelve
hasta --top candidatas (puntaje desc, a igual puntaje por nombre: determinista) y la sugerencia: la primera, salvo
AMBIGUO, cuando las dos primeras son de secciones distintas y la segunda tiene >= 80% del puntaje de la primera (el
agente le pregunta a la persona). Con --seccion solo compiten las skills de esa seccion. --probar corre la busqueda,
sin filtro, sobre cada pedido de frases.md y frases-control.md (tablas | Pedido | Skill esperada |) y reporta, por
juego y por seccion, aciertos (top-1 = esperada y sin AMBIGUO), AMBIGUOS, errores, el acierto de seccion y la matriz
de confusion, con el mismo veredicto que --probar-modelo (UMBRAL, MIN_POR_SECCION; "ninguna" acierta si no hay
candidatas). HALLAZGO si no llega, o si el corpus nombra una skill que no existe; SIN DATOS si falta un juego. --juego corre uno solo y el otro ni se
lee: mientras se ajusta el buscador, frases-control.md no se mira (es el control de que el ajuste generaliza).

POR QUE EXISTE. Claude Code lista las skills con un cupo (~1% del contexto) y, cuando se desborda, saca las
DESCRIPCIONES de las menos usadas: el modelo ve el nombre y no sabe cuando usarla. Medido el 2026-11-27 en una
maquina real: en la sesion normal, 27 de las 38 skills del proyecto y 6 de sus 7 puertas quedaban solo por nombre;
en la sesion aislada (bin/sesion-proyecto.py), 8 y 3. Diseno completo: la pagina "Puerta de Skills".

COMO MIDE (--medir). Abre dos sesiones de una vuelta con claude -p (la normal y la aislada) y le pide al modelo
que clasifique cada skill de su listado en "con descripcion" o "solo nombre". Es el reporte del modelo, no un
conteo de la herramienta: alcanza para comparar antes y despues. El veredicto lo da la sesion AISLADA (la del
proyecto): HALLAZGO si alguna puerta queda solo por nombre; la normal se informa, porque depende de los plugins de
cada maquina. Cuesta dos llamadas cortas de la cuota de la persona. El cupo del listado (skillListingBudgetFraction)
es una fraccion de la VENTANA DE CONTEXTO del modelo: --modelo <id> mide con ese modelo; un cupo que alcanza con un
modelo de ventana grande puede dejar puertas solo por nombre con uno de ventana chica (M-111).

QUE NO HACE. --medir, --verificar, --buscar, --probar y --probar-modelo no modifican nada; --generar solo escribe (o borra) los indices, la clave
skillOverrides (el resto de settings.json queda tal cual) y, si .gemini/settings.json existe, su skills.disabled (el resto
queda tal cual); con ese archivo ilegible no escribe nada. Solo biblioteca estandar. ASCII puro.
"""

import collections
import datetime
import difflib
import hashlib
import importlib.util
import json
import math
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unicodedata

OK, HALLAZGO, SIN_DATOS = 0, 1, 2
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILLS = os.path.join('cerebro-digital', 'configuracion-ia', 'skills')
# Las puertas de antes de la fase 1 (sin metadata.rol todavia): para que la medicion de base sea comparable.
PUERTAS_ANTES = {'cerebro-orquestador', 'desarrollo', 'arquitectura-e-infraestructura', 'despliegue-continuo',
                 'operacion-de-servidores', 'seguridad', 'gestion-de-gitlab'}
# Skills VENDIDAS de terceros (no se editan, ver VENDIDAS en bin/verificar-skills.py): su seccion se asigna aca.
# Solo pesa si la skill esta en la fuente: archify (M-084) y modern-web-guidance (M-095) se instalan a pedido y,
# ausentes, no cuentan ni dan rojo; igual van name-only (su descripcion no compite con la puerta).
ASIGNADAS = {'archify': 'arquitectura', 'modern-web-guidance': 'desarrollo'}
INDICE = os.path.join('references', 'indice-seccion.md')
# Lo que el SKILL.md de una puerta tiene que nombrar para que su indice se lea (si no, la puerta no rutea nada).
PUNTERO = 'references/indice-seccion.md'
SETTINGS = os.path.join('.claude', 'settings.json')
MAX_RESUMEN = 300
GENERAR = 'python -I bin/puerta-skills.py --generar'
INTRO_INDICE = ('Lo genera `%s` con la primera oraci\u00f3n de cada descripci\u00f3n: no se edita a mano.' % GENERAR)
INTRO_SUBS = ('Las skills van agrupadas por subsecci\u00f3n. Si una subsecci\u00f3n tiene su propia puerta (la primera de la '
              'lista), esa puerta tiene su \u00edndice; elegir la skill de ac\u00e1 alcanza.')
GEMINI = os.path.join('.gemini', 'settings.json')
PEDIDO = ('Sin usar herramientas ni cargar ninguna skill: devolve SOLO un JSON con la forma '
          '{"con_descripcion":[nombres],"solo_nombre":[nombres]} clasificando cada skill que aparece en tu listado '
          'de skills disponibles segun si ves su descripcion o unicamente su nombre. Nada de texto fuera del JSON.')


def metadatos(texto):
    """El bloque metadata del frontmatter como dict plano (seccion, rol, ...). Vacio si no hay."""
    m = re.match(r'---\n(.*?)\n---', texto.replace('\r\n', '\n'), re.S)
    if not m:
        return {}
    b = re.search(r'^metadata:[ \t]*\n((?:[ \t]+.*\n?)*)', m.group(1) + '\n', re.M)
    if not b:
        return {}
    out = {}
    for linea in b.group(1).split('\n'):
        kv = re.match(r'^[ \t]+([A-Za-z0-9_-]+):[ \t]*(.*?)[ \t]*(#.*)?$', linea)
        if kv:
            out[kv.group(1)] = kv.group(2).strip('"\'')
    return out


def propias(raiz):
    base = os.path.join(raiz, SKILLS)
    return {d for d in os.listdir(base) if os.path.isfile(os.path.join(base, d, 'SKILL.md'))} if os.path.isdir(base) else set()


def puertas(raiz):
    out = set()
    for d in propias(raiz):
        texto = open(os.path.join(raiz, SKILLS, d, 'SKILL.md'), encoding='utf-8', errors='replace').read()
        if metadatos(texto).get('rol') == 'puerta':
            out.add(d)
    return out


# ---------------------------------------------------------------------------------------------- fase 1: secciones

_FALLO = []


def _comun():
    """bin/clasificar-fallo.py como modulo (M-114): POR QUE fallo una llamada al modelo."""
    if not _FALLO:
        spec = importlib.util.spec_from_file_location('clasificar_fallo', os.path.join(
            os.path.dirname(os.path.abspath(__file__)), 'clasificar-fallo.py'))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        _FALLO.append(mod)
    return _FALLO[0]


class CorteDeCorrida(Exception):
    """El modelo no puede seguir contestando (sin cuota o con la autenticacion rota): pedir mas es gastar tiempo."""

    def __init__(self, clase, detalle=''):
        Exception.__init__(self, clase)
        self.clase, self.detalle = clase, detalle


def _fallo_de_salida(salida, error, codigo):
    """Clase del fallo de una llamada (sin_cuota, autenticacion, contexto_excedido, servidor u otro), o None si anduvo.
    `salida` es el stream-json. Fallo = un evento de error (o un result con is_error), o ninguna respuesta final; un
    result de exito es exito aunque una herramienta haya fallado antes, y un codigo de salida distinto de 0 con una
    respuesta sana no es un fallo."""
    c = _comun()
    if c.resultado_exitoso(salida):
        return None
    texto_error = c.texto_de_error_de_stream(salida)
    tiene_resultado = '"type":"result"' in (salida or '').replace(' ', '')
    if not texto_error and tiene_resultado:
        return None
    return c.clasificar_fallo(error, texto_error)


def _detalle_de_fallo(salida, error):
    """Lo que dijo la herramienta, corto y sin secretos (puede traer una clave en un mensaje de error)."""
    texto = _comun().texto_de_error_de_stream(salida) or (error or '')
    return re.sub(r'(?i)(key|token|secret|password|bearer)\S*\s*[:=]?\s*\S+', r'\1=[oculto]', ' '.join(texto.split()))[:300]


_VS = []


def _verificar_skills():
    """bin/verificar-skills.py como modulo: de ahi sale el frontmatter (la descripcion plegada como la lee la
    herramienta). Se carga una vez y desde el bin de este script, no desde la raiz que se mira."""
    if not _VS:
        spec = importlib.util.spec_from_file_location('verificar_skills_para_puerta',
                                                      os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                                                   'verificar-skills.py'))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        _VS.append(mod)
    return _VS[0]


def _datos(raiz):
    """{skill: {'seccion', 'sub', 'grupo', 'rol', 'declarada', 'desc', 'texto'}} de cada skill de la fuente, por nombre.
    seccion = el rol (nivel 1); sub = la subseccion (nivel 2, o ''); grupo = 'seccion/sub' (o la seccion sola): la
    etiqueta con que se cuentan los aciertos."""
    fm = _verificar_skills().frontmatter
    out = {}
    for n in sorted(propias(raiz)):
        raw = open(os.path.join(raiz, SKILLS, n, 'SKILL.md'), 'rb').read()
        if raw.startswith(b'\xef\xbb\xbf'):
            raw = raw[3:]
        texto = raw.decode('utf-8', errors='replace').replace('\r\n', '\n')
        meta = metadatos(texto)
        datos, _cuerpo = fm(texto)
        declarada = meta.get('seccion') or ''
        seccion = declarada or ASIGNADAS.get(n, '')
        sub = meta.get('subseccion') or ''
        out[n] = {'seccion': seccion, 'sub': sub, 'grupo': (seccion + '/' + sub) if (seccion and sub) else seccion,
                  'rol': meta.get('rol', ''), 'declarada': bool(declarada),
                  'desc': (datos or {}).get('description', ''), 'texto': texto}
    return out


def _secciones(datos):
    out = {}
    for n in sorted(datos):
        sec = datos[n]['seccion']
        if not sec:
            continue
        e = out.setdefault(sec, {'puerta': None, 'puertas': [], 'skills': []})
        e['skills'].append(n)
        if datos[n]['rol'] == 'puerta':
            e['puertas'].append(n)
    for e in out.values():
        e['puerta'] = e['puertas'][0] if len(e['puertas']) == 1 else None
    return out


def _subsecciones(datos):
    """{(seccion, sub): {'subpuerta': nombre o None (si no hay una sola), 'subpuertas': [...], 'skills': [...]}}."""
    out = {}
    for n in sorted(datos):
        d = datos[n]
        if not d['seccion'] or not d['sub']:
            continue
        e = out.setdefault((d['seccion'], d['sub']), {'subpuerta': None, 'subpuertas': [], 'skills': []})
        e['skills'].append(n)
        if d['rol'] == 'subpuerta':
            e['subpuertas'].append(n)
    for e in out.values():
        e['subpuerta'] = e['subpuertas'][0] if len(e['subpuertas']) == 1 else None
    return out


def subsecciones(raiz):
    """{(seccion, sub): {'subpuerta', 'subpuertas', 'skills'}}, ordenadas."""
    return _subsecciones(_datos(raiz))


def secciones(raiz):
    """{seccion: {'puerta': nombre o None (si no hay una sola), 'puertas': [...], 'skills': [...]}}, ordenadas."""
    return _secciones(_datos(raiz))


def adoptada(raiz):
    """True si alguna skill de la fuente declara metadata.seccion (las ASIGNADAS no cuentan: estan siempre)."""
    return any(d['declarada'] for d in _datos(raiz).values())


def resumen(desc):
    """La descripcion plegada en una linea, cortada en la primera oracion o, si no entra, en el ultimo espacio antes
    de MAX_RESUMEN caracteres (sin espacio, a MAX_RESUMEN justos), con '...'."""
    plano = ' '.join(desc.split())
    m = re.search(r'[.!?](?=\s|$)', plano)
    if m and m.end() <= MAX_RESUMEN:
        return plano[:m.end()]
    if len(plano) <= MAX_RESUMEN:
        return plano
    trozo = plano[:MAX_RESUMEN + 1]
    corte = trozo.rfind(' ')
    return (trozo[:corte] if corte > 0 else plano[:MAX_RESUMEN]).rstrip() + '...'


def _linea(datos, n):
    return '- `%s`: %s' % (n, resumen(datos[n]['desc']))


def _indice(datos, secs, seccion):
    """El indice de la puerta de una SECCION (nivel 1): todas las demas skills del rol. Si el rol tiene subsecciones, van
    agrupadas por subseccion (la subpuerta primero, el resto por nombre): el modelo llega a cualquier skill del rol con
    una sola lectura. Sin subsecciones, la lista plana de siempre."""
    e = secs.get(seccion) or {'puertas': [], 'skills': []}
    otras = [n for n in e['skills'] if n not in e['puertas']]
    if not otras:
        return None
    lineas = ['# \u00cdndice de la secci\u00f3n %s' % seccion, '', INTRO_INDICE, '']
    grupos = collections.OrderedDict()
    for n in otras:
        grupos.setdefault(datos[n]['sub'], []).append(n)
    if list(grupos) == ['']:
        return '\n'.join(lineas + [_linea(datos, n) for n in otras]) + '\n'
    lineas += [INTRO_SUBS, '']
    for sub in sorted(grupos, key=lambda x: (x == '', x)):
        miembros = sorted(grupos[sub], key=lambda n: (datos[n]['rol'] != 'subpuerta', n))
        lineas += ['## %s' % (sub or '(sin subsecci\u00f3n)'), '']
        lineas += [_linea(datos, n) for n in miembros]
        lineas.append('')
    return '\n'.join(lineas).rstrip('\n') + '\n'


def _indice_sub(datos, subs, seccion, sub):
    """El indice de una SUBPUERTA (nivel 2): las demas skills de su subseccion. None si no tiene subpuerta o no hay otras."""
    e = subs.get((seccion, sub)) or {'subpuerta': None, 'skills': []}
    otras = [n for n in e['skills'] if n != e['subpuerta']]
    if not e['subpuerta'] or not otras:
        return None
    lineas = ['# \u00cdndice de la subsecci\u00f3n %s (rol %s)' % (sub, seccion), '', INTRO_INDICE, '']
    lineas += [_linea(datos, n) for n in otras]
    return '\n'.join(lineas) + '\n'


def indice_esperado(raiz, seccion):
    """El texto de references/indice-seccion.md de la puerta de esa seccion (UTF-8, LF), o None si la seccion tiene
    una sola skill (o no existe): ahi no hay nada que rutear y no va indice."""
    datos = _datos(raiz)
    return _indice(datos, _secciones(datos), seccion)


def _con_indice(datos, secs, subs=None):
    """{puerta: ('seccion', S) o ('sub', S, sub)} de las puertas que llevan indice: la unica puerta de una seccion de
    mas de una skill, y la unica subpuerta de una subseccion de mas de una skill."""
    subs = _subsecciones(datos) if subs is None else subs
    out = {secs[s]['puerta']: ('seccion', s) for s in sorted(secs) if secs[s]['puerta'] and len(secs[s]['skills']) > 1}
    for (s, sub), e in sorted(subs.items()):
        if e['subpuerta'] and len(e['skills']) > 1:
            out[e['subpuerta']] = ('sub', s, sub)
    return out


def _texto_indice(datos, secs, subs, clave):
    return _indice(datos, secs, clave[1]) if clave[0] == 'seccion' else _indice_sub(datos, subs, clave[1], clave[2])


def _sobrantes(raiz, datos, secs, subs=None):
    """Skills con references/indice-seccion.md que no les toca (seccion de una sola skill, o dejo de ser puerta)."""
    con = _con_indice(datos, secs, subs)
    return [n for n in sorted(datos) if n not in con and os.path.isfile(os.path.join(raiz, SKILLS, n, INDICE))]


def _overrides(datos):
    if not any(d['declarada'] for d in datos.values()):
        return {}
    # Las ASIGNADAS van name-only aunque no esten en la fuente: se instalan globales a pedido (M-084) y
    # skillOverrides es solo por nombre, asi su descripcion no compite con la puerta en el listado. Las subpuertas
    # tambien: la unica descripcion visible es la de la puerta del rol (nivel 1).
    nombres = set(n for n in datos if datos[n]['rol'] != 'puerta') | set(ASIGNADAS)
    return {n: 'name-only' for n in sorted(nombres)}


def overrides_esperados(raiz):
    """{skill: 'name-only'} para cada skill de la fuente que no es puerta, ordenado. Vacio si no esta adoptada."""
    return _overrides(_datos(raiz))


def gemini_esperado(raiz):
    """Lo que tiene que decir skills.disabled de .gemini/settings.json: las skills que no son puerta menos las que
    un flujo propio del proyecto activa por nombre (GEMINI_ACTIVAS_POR_FLUJO de bin/verificar-skills.py, si existe) y menos las SUBPUERTAS:
    Gemini CLI no tiene "solo nombre" (no lee skillOverrides) y, con sola la puerta del rol a la vista, elegia peor
    entre skills parecidas (medido en un proyecto que adopto la Puerta, M-111); con las subpuertas activas ve ademas la descripcion de cada
    subseccion."""
    datos = _datos(raiz)
    activas = (set(getattr(_verificar_skills(), 'GEMINI_ACTIVAS_POR_FLUJO', ()))
              | set(n for n in datos if datos[n]['rol'] == 'subpuerta'))
    return sorted(set(_overrides(datos)) - activas)


def _leer_settings(raiz):
    """(dict, bytes) de .claude/settings.json; (None, None) si no existe. ValueError si no es JSON."""
    ruta = os.path.join(raiz, SETTINGS)
    if not os.path.isfile(ruta):
        return None, None
    raw = open(ruta, 'rb').read()
    d = json.loads(raw.decode('utf-8-sig'))
    if not isinstance(d, dict):
        raise ValueError('no es un objeto JSON')
    return d, raw


def _rel(*partes):
    return '/'.join(p.replace(os.sep, '/') for p in partes)


# Lo que --generar no arregla: con esto roto no escribe nada. (puerta-sin-indice tampoco lo arregla, pero no frena
# la generacion: se corrige en el SKILL.md de la puerta.)
ESTRUCTURA = ('sin-seccion', 'rol-invalido', 'sin-puerta', 'varias-puertas', 'sin-subseccion', 'subpuerta-sin-subseccion',
              'varias-subpuertas', 'settings')
ROLES = ('puerta', 'subpuerta')


def problemas(raiz):
    """[(codigo, texto)] de lo que no cierra: cada uno es HALLAZGO. Vacio si la Puerta no esta adoptada."""
    datos = _datos(raiz)
    if not any(d['declarada'] for d in datos.values()):
        return []
    out = []
    for n in sorted(datos):
        if not datos[n]['seccion']:
            out.append(('sin-seccion', '%s no declara metadata.seccion (va en su frontmatter; si es una skill vendida, '
                                       'en ASIGNADAS de bin/puerta-skills.py)' % n))
    for n in sorted(datos):
        if datos[n]['rol'] and datos[n]['rol'] not in ROLES:
            out.append(('rol-invalido', '%s: metadata.rol "%s" (los valores son puerta, la del rol, y subpuerta, la de una '
                                        'subseccion)' % (n, datos[n]['rol'])))
        elif datos[n]['rol'] == 'subpuerta' and not datos[n]['sub']:
            out.append(('subpuerta-sin-subseccion', '%s es subpuerta y no declara metadata.subseccion' % n))
    secs = _secciones(datos)
    subs = _subsecciones(datos)
    for sec in sorted(secs):
        if any(datos[n]['sub'] for n in secs[sec]['skills']):
            for n in secs[sec]['skills']:
                if not datos[n]['sub'] and datos[n]['rol'] != 'puerta':
                    out.append(('sin-subseccion', '%s no declara metadata.subseccion, y la seccion %s tiene subsecciones '
                                                  '(va una por skill, salvo la puerta del rol)' % (n, sec)))
    for (sec, sub), e in sorted(subs.items()):
        if len(e['subpuertas']) > 1:
            out.append(('varias-subpuertas', 'la subseccion %s/%s tiene %d subpuertas (%s): va una sola'
                                             % (sec, sub, len(e['subpuertas']), ' '.join(e['subpuertas']))))
    for sec in sorted(secs):
        e = secs[sec]
        if not e['puertas']:
            out.append(('sin-puerta', 'la seccion %s no tiene puerta (%s): una de sus skills lleva metadata.rol: puerta'
                                      % (sec, ' '.join(e['skills']))))
        elif len(e['puertas']) > 1:
            out.append(('varias-puertas', 'la seccion %s tiene %d puertas (%s): va una sola'
                                          % (sec, len(e['puertas']), ' '.join(e['puertas']))))
    con_indice = _con_indice(datos, secs, subs)
    for p, clave in sorted(con_indice.items()):
        donde = ('la seccion %s (%d skills)' % (clave[1], len(secs[clave[1]]['skills'])) if clave[0] == 'seccion'
                 else 'la subseccion %s/%s (%d skills)' % (clave[1], clave[2], len(subs[(clave[1], clave[2])]['skills'])))
        if PUNTERO not in datos[p]['texto']:
            out.append(('puerta-sin-indice', 'el SKILL.md de %s, puerta de %s, no nombra %s: las demas quedan solo por '
                                              'nombre y nadie las rutea; va una linea que lo apunte' % (p, donde, PUNTERO)))
        rel = _rel(SKILLS, p, INDICE)
        ruta = os.path.join(raiz, SKILLS, p, INDICE)
        actual = open(ruta, 'rb').read() if os.path.isfile(ruta) else None
        if actual is None:
            out.append(('indice', 'falta el indice de la puerta %s (%s): correr %s' % (p, rel, GENERAR)))
        elif actual != _texto_indice(datos, secs, subs, clave).encode('utf-8'):
            out.append(('indice', 'el indice de la puerta %s (%s) no esta al dia con las skills de %s: correr %s'
                                  % (p, rel, donde, GENERAR)))
    for n in _sobrantes(raiz, datos, secs, subs):
        out.append(('indice-sobrante', '%s tiene %s y no es la puerta de una seccion de varias skills: correr %s (lo borra)'
                                       % (n, _rel(SKILLS, n, INDICE), GENERAR)))
    try:
        ajustes, _raw = _leer_settings(raiz)
    except ValueError as e:
        out.append(('settings', 'no pude leer %s: %s' % (_rel(SETTINGS), e)))
        return out
    if ajustes is None:
        return out
    actual = ajustes.get('skillOverrides') or {}
    if not isinstance(actual, dict):
        actual = {'(no es un objeto)': str(actual)}
    esperado = _overrides(datos)
    if actual != esperado:
        faltan = sorted(set(esperado) - set(actual))
        sobran = sorted(set(actual) - set(esperado))
        otro = sorted(n for n in set(actual) & set(esperado) if actual[n] != esperado[n])
        detalle = '; '.join(x for x in ('faltan: ' + ' '.join(faltan) if faltan else '',
                                        'sobran: ' + ' '.join(sobran) if sobran else '',
                                        'con otro valor: ' + ' '.join(otro) if otro else '') if x)
        out.append(('overrides', 'skillOverrides de %s no es el esperado (%s): correr %s' % (_rel(SETTINGS), detalle, GENERAR)))
    con = sorted(n for n in actual if n in datos and datos[n]['rol'] == 'puerta')
    if con:
        out.append(('puerta-con-override', '%s es puerta y tiene skillOverrides: una puerta no puede quedar solo por '
                                           'nombre (es la unica descripcion visible de su seccion)' % ' '.join(con)))
    return out + _problemas_gemini(raiz)


def _leer_gemini(raiz):
    """(dict, bytes) de .gemini/settings.json; (None, None) si no existe. ValueError si no es JSON."""
    ruta = os.path.join(raiz, GEMINI)
    if not os.path.isfile(ruta):
        return None, None
    raw = open(ruta, 'rb').read()
    d = json.loads(raw.decode('utf-8-sig'))
    if not isinstance(d, dict):
        raise ValueError('no es un objeto JSON')
    return d, raw


def _problemas_gemini(raiz):
    """skills.disabled de .gemini/settings.json tiene que ser gemini_esperado. Sin el archivo no se verifica (lo avisa
    bin/verificar-skills.py)."""
    try:
        ajustes, _raw = _leer_gemini(raiz)
    except ValueError as e:
        return [('gemini', 'no pude leer %s: %s' % (_rel(GEMINI), e))]
    if ajustes is None:
        return []
    actual = (ajustes.get('skills') or {}).get('disabled') if isinstance(ajustes.get('skills'), dict) else None
    esperado = gemini_esperado(raiz)
    if actual is None or sorted(actual) != esperado:
        actual = actual if isinstance(actual, list) else []
        faltan, sobran = sorted(set(esperado) - set(actual)), sorted(set(actual) - set(esperado))
        return [('gemini', 'skills.disabled de %s no es el esperado (faltan: %s; sobran: %s): correr %s'
                           % (_rel(GEMINI), ' '.join(faltan) or '-', ' '.join(sobran) or '-', GENERAR))]
    return []


def notas(raiz):
    """Lo que no se pudo verificar y no es HALLAZGO: hoy, skillOverrides en una raiz sin .claude/settings.json."""
    if not adoptada(raiz) or os.path.isfile(os.path.join(raiz, SETTINGS)):
        return []
    return ['skillOverrides no se verifico: no hay %s en %s' % (_rel(SETTINGS), raiz)]


def generar(raiz, escribir=True):
    """(bloqueos, cambios). Con la estructura rota (sin seccion, sin puerta, dos puertas, rol raro, settings ilegible)
    no escribe nada y devuelve esos problemas. Si no, escribe lo que difiere, borra los indices sobrantes y devuelve
    [(ruta relativa, antes, despues)] (despues None = borrado)."""
    datos = _datos(raiz)
    if not any(d['declarada'] for d in datos.values()):
        return [], []
    bloqueos = [p for p in problemas(raiz) if p[0] in ESTRUCTURA]
    try:
        _leer_gemini(raiz)
    except ValueError as e:
        # Un .gemini/settings.json ilegible se ve ANTES de escribir nada: sin esto, los indices y skillOverrides se
        # escribian y la corrida se caia a mitad de camino (auditoria de M-111).
        bloqueos.append(('gemini', 'no pude leer %s: %s' % (_rel(GEMINI), e)))
    if bloqueos:
        return bloqueos, []
    cambios = []
    secs = _secciones(datos)
    subs = _subsecciones(datos)
    for n in _sobrantes(raiz, datos, secs, subs):
        ruta = os.path.join(raiz, SKILLS, n, INDICE)
        cambios.append((_rel(SKILLS, n, INDICE), open(ruta, 'rb').read(), None))
        if escribir:
            os.remove(ruta)
            if not os.listdir(os.path.dirname(ruta)):
                os.rmdir(os.path.dirname(ruta))
    for p, clave in sorted(_con_indice(datos, secs, subs).items()):
        ruta = os.path.join(raiz, SKILLS, p, INDICE)
        actual = open(ruta, 'rb').read() if os.path.isfile(ruta) else None
        nuevo = _texto_indice(datos, secs, subs, clave).encode('utf-8')
        if actual != nuevo:
            cambios.append((_rel(SKILLS, p, INDICE), actual, nuevo))
            if escribir:
                os.makedirs(os.path.dirname(ruta), exist_ok=True)
                with open(ruta, 'wb') as h:
                    h.write(nuevo)
    ajustes, raw = _leer_settings(raiz)
    esperado = _overrides(datos)
    actual = (ajustes or {}).get('skillOverrides')
    if not isinstance(actual, dict) or list(actual.items()) != list(esperado.items()):
        if actual is None and not esperado:
            return [], cambios + _generar_gemini(raiz, escribir)
        nuevo_d = dict(ajustes or {})
        if esperado:
            nuevo_d['skillOverrides'] = esperado
        else:
            nuevo_d.pop('skillOverrides', None)
        texto = json.dumps(nuevo_d, indent=2, ensure_ascii=not (raw and any(b > 127 for b in raw)))
        if raw is None or raw.endswith(b'\n'):
            texto += '\n'
        if raw and b'\r\n' in raw:
            texto = texto.replace('\n', '\r\n')
        nuevo = texto.encode('utf-8')
        if raw != nuevo and (raw is not None or esperado):
            cambios.append((_rel(SETTINGS), raw, nuevo))
            if escribir:
                os.makedirs(os.path.dirname(os.path.join(raiz, SETTINGS)), exist_ok=True)
                with open(os.path.join(raiz, SETTINGS), 'wb') as h:
                    h.write(nuevo)
    return [], cambios + _generar_gemini(raiz, escribir)


def _generar_gemini(raiz, escribir):
    """[(ruta, antes, despues)] de skills.disabled de .gemini/settings.json (solo si el archivo ya existe: el resto del
    archivo queda tal cual)."""
    ajustes, raw = _leer_gemini(raiz)
    if ajustes is None:
        return []
    esperado = gemini_esperado(raiz)
    skills = ajustes.get('skills') if isinstance(ajustes.get('skills'), dict) else {}
    if skills.get('disabled') == esperado:
        return []
    nuevo_d = dict(ajustes)
    nuevo_d['skills'] = dict(skills, disabled=esperado)
    texto = json.dumps(nuevo_d, indent=2, ensure_ascii=not any(b > 127 for b in raw))
    if raw.endswith(b'\n'):
        texto += '\n'
    if b'\r\n' in raw:
        texto = texto.replace('\n', '\r\n')
    nuevo = texto.encode('utf-8')
    if escribir:
        with open(os.path.join(raiz, GEMINI), 'wb') as h:
            h.write(nuevo)
    return [(_rel(GEMINI), raw, nuevo)]


def _diferencia(antes, despues):
    a = (antes or b'').decode('utf-8', errors='replace').splitlines()
    d = (despues or b'').decode('utf-8', errors='replace').splitlines()
    return [l for l in difflib.unified_diff(a, d, lineterm='', n=0) if not l.startswith(('---', '+++', '@@'))]


NO_MIRA = ('  Lo que este script NO mira: si la seccion asignada a cada skill es la correcta, ni si la descripcion de '
           'cada puerta alcanza para rutear su seccion; que el listado real de Claude Code respete skillOverrides lo '
           'mide --medir.')


def main_verificar(raiz):
    if not os.path.isdir(os.path.join(raiz, SKILLS)):
        print('SIN DATOS -- no hay fuente de skills (%s) en %s' % (_rel(SKILLS), raiz))
        return SIN_DATOS
    if not adoptada(raiz):
        print('OK -- sin secciones: la Puerta no est\u00e1 adoptada (ninguna skill declara metadata.seccion); nada que '
              'verificar')
        print(NO_MIRA)
        return OK
    probs = problemas(raiz)
    secs = secciones(raiz)
    print('%s -- Puerta de Skills: %d secciones, %d subsecciones, %d skills, %d problema(s)'
          % ('HALLAZGO' if probs else 'OK', len(secs), len(subsecciones(raiz)), len(propias(raiz)), len(probs)))
    for c, t in probs:
        print('  HALLAZGO %s: %s' % (c, t))
    for n in notas(raiz):
        print('  AVISO    %s' % n)
    print(NO_MIRA)
    return HALLAZGO if probs else OK


def main_generar(raiz, seco):
    if not os.path.isdir(os.path.join(raiz, SKILLS)):
        print('SIN DATOS -- no hay fuente de skills (%s) en %s' % (_rel(SKILLS), raiz))
        return SIN_DATOS
    if not adoptada(raiz):
        print('OK -- sin secciones: la Puerta no est\u00e1 adoptada (ninguna skill declara metadata.seccion); nada que '
              'generar')
        return OK
    bloqueos, cambios = generar(raiz, escribir=not seco)
    if bloqueos:
        print('HALLAZGO -- no gener\u00e9 nada: la estructura de secciones no cierra')
        for c, t in bloqueos:
            print('  HALLAZGO %s: %s' % (c, t))
        return HALLAZGO
    if not cambios:
        print('OK -- nada que cambiar: los \u00edndices de las puertas y skillOverrides est\u00e1n al d\u00eda')
        return OK
    if seco:
        print('OK -- --dry-run: cambiar\u00eda %d archivo(s); no escrib\u00ed nada' % len(cambios))
    else:
        print('OK -- escrib\u00ed %d archivo(s); los espejos se regeneran con python -I bin/sync-espejos.py skills' % len(cambios))
    for rel, antes, despues in cambios:
        if despues is None:
            print('  %s %s' % ('borraria ' if seco else 'borrado  ', rel))
            continue
        print('  %s %s' % ('cambiaria' if seco else 'escrito  ', rel))
        if seco:
            for linea in _diferencia(antes, despues):
                print('      ' + linea)
    return OK


# ---------------------------------------------------------------------------------------------- fase 2: buscador

PUERTA_DIR = os.path.join('cerebro-digital', 'configuracion-ia', 'puerta-de-skills')
SINONIMOS = os.path.join(PUERTA_DIR, 'sinonimos.md')
JUEGOS = (('frases', os.path.join(PUERTA_DIR, 'frases.md')),
          ('frases-control', os.path.join(PUERTA_DIR, 'frases-control.md')))


def juegos_de(raiz):
    """JUEGOS y, ademas, cada juego de control extra que exista: frases-control-<n>.md (M-116). Un segundo control a
    ciegas, escrito por OTRO agente que no vio las skills, es el de la decision final: no se usa para ajustar nada. Si
    no existe, no se pide (los dos de JUEGOS si: sin ellos es SIN DATOS)."""
    extra = []
    carpeta = os.path.join(raiz, PUERTA_DIR)
    if os.path.isdir(carpeta):
        for f in sorted(os.listdir(carpeta), key=lambda x: (len(x), x)):
            m = re.fullmatch(r'(frases-control-\d+)\.md', f)
            if m:
                extra.append((m.group(1), os.path.join(PUERTA_DIR, f)))
    return tuple(JUEGOS) + tuple(extra)
# BM25F: cada campo suma su frecuencia con su peso, normalizada por el largo del campo, y se satura una sola vez.
K1, B = 1.2, 0.75
# Lo que mas dice cuando usar una skill son sus frases de disparo (las que la descripcion pone entre comillas), despues
# la descripcion, despues el nombre (partido por guiones) y por ultimo los titulos # y ## de su SKILL.md.
PESOS = (('frases', 3.0), ('descripcion', 2.0), ('nombre', 1.5), ('titulos', 1.0))
# AMBIGUO: las dos primeras son de secciones distintas y la segunda tiene al menos este tanto del puntaje de la
# primera. Entre dos skills de la MISMA seccion no se pregunta: su puerta decide.
AMBIGUO = 0.80
# --probar: OK si en CADA juego el acierto de skill (top-1 igual a la esperada y sin AMBIGUO) es >= UMBRAL, en el
# total y en cada seccion. Por debajo, el buscador no alcanza para que la puerta rutee sola.
UMBRAL = 0.90
# Una seccion con menos pedidos que esto se informa pero no decide el veredicto: con 3, un error ya la deja en 67%.
MIN_POR_SECCION = 4
# La skill esperada de un pedido que ninguna skill atiende; cuenta en una seccion aparte con el mismo nombre.
ESPERADA_NINGUNA = 'ninguna'
TOP = 5
SIN_SECCION = '(sin seccion)'
NINGUNA = '(sin candidatas)'
# Palabras vacias en castellano e ingles (ya sin acentos), mas el relleno de un pedido ("che", "porfa") y el de toda
# descripcion ("Usar cuando se pida", "Use when", "Trigger"): estan en todas y no distinguen a ninguna.
VACIAS = frozenset((
    'a al algo algun alguna algunas alguno algunos ante antes aqui asi aun cada como con contra cual cuales cuando de '
    'del desde donde durante e el ella ellas ellos en entre era eran es esa esas ese eso esos esta estan estas este '
    'esto estos fue ha han hay la las le les lo los mas me mi mis mismo mucho muy nada ni no nos nosotros o otra otras '
    'otro otros para pero poco por porque que quien se sea ser si sin sobre su sus tambien te tengo ti tu tus un una '
    'uno unos unas y ya yo vos che quiero quisiera necesito podes podrias puedes favor porfa dale hola gracias '
    'usar pida pide pidan trigger '
    'an and are as at be been but by can could do does for from how i if in into is it its me my of on or our please '
    'should so that the their them then there these this those to us use used was we what when where which who why '
    'will with would you your').split())
# Raiz simple: primero el plural (-es, -s), despues UNA terminacion de esta lista, la mas larga que deje >= 3 letras.
# Alcanza para que audita/auditar/auditoria/audit o revisa/revisar/revision/revisiones caigan en la misma raiz.
SUFIJOS = sorted(('amiento imiento acion icion idad mente oria adora ador idor ando iendo ment ado ada ido ida ion '
                  'ing ar er ir or ed a e o').split(), key=lambda s: (-len(s), s))
COMILLAS = re.compile(r'"([^"\n]+)"|\u201c([^\u201d\n]+)\u201d|\u00ab([^\u00bb\n]+)\u00bb')


def COMILLAS_FRASES(desc):
    """Las frases de disparo: lo que la descripcion pone entre comillas, en orden."""
    return [next(g for g in m.groups() if g) for m in COMILLAS.finditer(desc)]


def palabras(texto):
    """Minusculas, sin acentos (la enie queda n), sin signos y sin palabras vacias."""
    plano = ''.join(c for c in unicodedata.normalize('NFKD', texto.lower()) if not unicodedata.combining(c))
    return [p for p in re.split(r'[^a-z0-9]+', plano) if p and p not in VACIAS]


def raiz_simple(p):
    """Recorta el plural y una terminacion comun en castellano o ingles (ver SUFIJOS)."""
    if len(p) > 4 and p.endswith('es'):
        p = p[:-2]
    elif len(p) > 3 and p.endswith('s') and not p.endswith('ss'):
        p = p[:-1]
    for s in SUFIJOS:
        if p.endswith(s) and len(p) - len(s) >= 3:
            return p[:-len(s)]
    return p


def terminos(texto, sinonimos=None):
    """Las raices del texto; con sinonimos, cada secuencia de la tabla (la mas larga primero) se cambia por su grupo."""
    t = [raiz_simple(p) for p in palabras(texto)]
    if not sinonimos:
        return t
    largo = max(len(k) for k in sinonimos)
    out, i = [], 0
    while i < len(t):
        for n in range(min(largo, len(t) - i), 0, -1):
            canon = sinonimos.get(tuple(t[i:i + n]))
            if canon:
                out.append(canon)
                i += n
                break
        else:
            out.append(t[i])
            i += 1
    return out


def _limpiar(c):
    c = c.strip()
    while len(c) >= 2 and (c[0], c[-1]) in (('`', '`'), ('"', '"'), ("'", "'"), ('*', '*'), ('\u00ab', '\u00bb'),
                                             ('\u201c', '\u201d')):
        c = c[1:-1].strip()
    return c


def _filas(ruta):
    """Las filas de datos de las tablas markdown del archivo, como [celdas], sin encabezados ni separadores."""
    texto = open(ruta, encoding='utf-8-sig', errors='replace').read().replace('\r\n', '\n')
    out, recien = [], False
    for linea in texto.split('\n'):
        s = linea.strip()
        if not s.startswith('|'):
            recien = False
            continue
        celdas = [c.replace('\0', '|').strip() for c in s.replace('\\|', '\0').strip('|').split('|')]
        if any(celdas) and all(re.match(r'^:?-+:?$', c) for c in celdas if c):
            if recien:
                out.pop()  # la fila de arriba de un separador es el encabezado
            recien = False
            continue
        out.append([_limpiar(c) for c in celdas])
        recien = True
    return out


def leer_sinonimos(raiz):
    """{(raices,): grupo} desde la tabla | Termino | Equivale a | de sinonimos.md (la segunda columna, separada por
    comas, punto y coma o barras). Dos filas que comparten un termino son el mismo grupo. Sin archivo: {}."""
    ruta = os.path.join(raiz, SINONIMOS)
    if not os.path.isfile(ruta):
        return {}
    padre = {}

    def jefe(x):
        while padre[x] != x:
            padre[x] = padre[padre[x]]
            x = padre[x]
        return x
    for fila in _filas(ruta):
        crudos = [fila[0]] + (re.split(r'[,;/\u00b7]', fila[1]) if len(fila) > 1 else [])
        claves = [k for k in (tuple(raiz_simple(p) for p in palabras(t)) for t in crudos) if k]
        for k in claves:
            padre.setdefault(k, k)
        for k in claves[1:]:
            a, b = jefe(claves[0]), jefe(k)
            if a != b:
                padre[max(a, b)] = min(a, b)
    grupos = collections.defaultdict(list)
    for k in padre:
        grupos[jefe(k)].append(k)
    out = {}
    for miembros in grupos.values():
        if len(miembros) > 1:
            canon = min('_'.join(k) for k in miembros)
            for k in miembros:
                out[k] = canon
    return out


def campos(nombre, desc, texto):
    """{campo: texto} de una skill: las frases entre comillas de la descripcion, el resto de la descripcion, el nombre
    partido por guiones y los titulos # y ## del cuerpo (fuera de los bloques de codigo)."""
    frases = COMILLAS_FRASES(desc)
    cuerpo =re.sub(r'\A---\n.*?\n---[ \t]*(\n|\Z)', '', texto, count=1, flags=re.S)
    titulos, codigo = [], False
    for linea in cuerpo.split('\n'):
        if linea.lstrip().startswith(('```', '~~~')):
            codigo = not codigo
            continue
        m = None if codigo else re.match(r'^#{1,2}[ \t]+(.*)$', linea)
        if m:
            titulos.append(m.group(1))
    return {'frases': ' '.join(frases), 'descripcion': COMILLAS.sub(' ', desc), 'nombre': nombre.replace('-', ' '),
            'titulos': ' '.join(titulos)}


def indice_busqueda(raiz):
    """Lo que necesita buscar(): por skill, la frecuencia y el largo de cada campo; df, cantidad y largos promedio."""
    datos = _datos(raiz)
    sin = leer_sinonimos(raiz)
    frases = {n: [terminos(f, sin) for f in COMILLAS_FRASES(datos[n]['desc'])] for n in datos}
    for n in sorted(datos):
        # La puerta repite en su descripcion las frases de las skills de su seccion: esas cuentan para la skill (la
        # mas especifica), no para la puerta. Se comparan como conjunto de terminos ya normalizados.
        if datos[n]['rol'] in ('puerta', 'subpuerta') and datos[n]['seccion']:
            # la puerta del rol (nivel 1) repite las de todo el rol; una subpuerta, las de su subseccion
            clave = 'seccion' if datos[n]['rol'] == 'puerta' else 'grupo'
            ajenas = set(frozenset(f) for o in datos if o != n and datos[o][clave] == datos[n][clave]
                         for f in frases[o] if f)
            frases[n] = [f for f in frases[n] if frozenset(f) not in ajenas]
    docs, df = {}, collections.Counter()
    for n in sorted(datos):
        c = campos(n, datos[n]['desc'], datos[n]['texto'])
        doc = {}
        for f, _w in PESOS:
            t = [x for fr in frases[n] for x in fr] if f == 'frases' else terminos(c[f], sin)
            doc[f] = (collections.Counter(t), len(t))
        docs[n] = doc
        df.update(set(t for f, _w in PESOS for t in doc[f][0]))
    total = len(docs)
    prom = {f: (sum(d[f][1] for d in docs.values()) / float(total)) if total else 0.0 for f, _w in PESOS}
    return {'docs': docs, 'df': df, 'n': total, 'prom': prom, 'sinonimos': sin,
            'seccion': {n: datos[n]['grupo'] or SIN_SECCION for n in datos}}


def _puntaje(ix, doc, consulta):
    total = 0.0
    for t in consulta:
        df = ix['df'].get(t)
        if not df:
            continue
        tf = 0.0
        for f, w in PESOS:
            c, largo = doc[f][0].get(t, 0), doc[f][1]
            if c:
                tf += w * c / (1 - B + B * largo / (ix['prom'][f] or 1.0))
        if tf:
            idf = math.log(1 + (ix['n'] - df + 0.5) / (df + 0.5))
            total += idf * tf * (K1 + 1) / (K1 + tf)
    return total


def decidir(candidatas):
    """(skill, ambiguo) sobre [(skill, seccion, puntaje)] ordenadas: la primera, salvo AMBIGUO (las dos primeras de
    secciones distintas y la segunda con >= AMBIGUO del puntaje de la primera), que da (None, True)."""
    if not candidatas:
        return None, False
    if len(candidatas) > 1:
        (_a, sa, pa), (_b, sb, pb) = candidatas[0][:3], candidatas[1][:3]
        if sa != sb and pa > 0 and round(pb / pa, 9) >= AMBIGUO:
            return None, True
    return candidatas[0][0], False


def buscar(raiz_o_indice, pedido, seccion=None, top=TOP):
    """{'pedido', 'seccion', 'candidatas': [{'skill', 'seccion', 'puntaje'}], 'decision', 'ambiguo'}. Las candidatas
    van por puntaje y, a igual puntaje, por nombre; la decision se toma sobre todas, antes de cortar en top."""
    ix = indice_busqueda(raiz_o_indice) if isinstance(raiz_o_indice, str) else raiz_o_indice
    consulta = sorted(set(terminos(pedido, ix['sinonimos'])))
    cands = []
    for n in sorted(ix['docs']):
        if seccion and ix['seccion'][n] != seccion and not ix['seccion'][n].startswith(seccion + '/'):
            continue
        p = _puntaje(ix, ix['docs'][n], consulta)
        if p > 0:
            cands.append((n, ix['seccion'][n], p))
    cands.sort(key=lambda c: (-c[2], c[0]))
    decision, ambiguo = decidir(cands)
    return {'pedido': pedido, 'seccion': seccion,
            'candidatas': [{'skill': n, 'seccion': s, 'puntaje': round(p, 4)} for n, s, p in cands[:max(1, top)]],
            'decision': decision, 'ambiguo': ambiguo}


def _alcanza(aciertos, pedidos):
    return pedidos > 0 and aciertos >= UMBRAL * pedidos - 1e-9


def _cero():
    return {'pedidos': 0, 'aciertos': 0, 'ambiguos': 0, 'errores': 0, 'seccion_aciertos': 0}


def _sumar(j, sec_esp, sec_obt, clase):
    for x in (j, j['secciones'].setdefault(sec_esp, _cero())):
        x['pedidos'] += 1
        x[clase] += 1
        x['seccion_aciertos'] += sec_obt == sec_esp
    fila_c = j['confusion'].setdefault(sec_esp, {})
    fila_c[sec_obt] = fila_c.get(sec_obt, 0) + 1


def _cerrar(j, juego, avisos):
    """Los porcentajes y el ok del juego: UMBRAL en total y en cada seccion de MIN_POR_SECCION pedidos o mas (las mas
    chicas se informan, no deciden, y quedan en avisos)."""
    for x in [j] + list(j['secciones'].values()):
        x['acierto'] = round(x['aciertos'] / float(x['pedidos']), 4) if x['pedidos'] else None
        x['acierto_seccion'] = round(x['seccion_aciertos'] / float(x['pedidos']), 4) if x['pedidos'] else None
        x['ok'] = _alcanza(x['aciertos'], x['pedidos'])
    for sec, s in sorted(j['secciones'].items()):
        s['decide'] = s['pedidos'] >= MIN_POR_SECCION
        if not s['decide']:
            avisos.append('%s: la seccion %s tiene %d pedido(s), menos de %d: se informa pero no decide el veredicto'
                          % (juego, sec, s['pedidos'], MIN_POR_SECCION))
    j['ok'] = j['ok'] and all(s['ok'] for s in j['secciones'].values() if s['decide'])
    j['secciones'] = dict(sorted(j['secciones'].items()))
    j['confusion'] = {k: dict(sorted(v.items())) for k, v in sorted(j['confusion'].items())}
    return j


def _juego(ix, juego, filas, corpus, avisos):
    j = dict(_cero(), secciones={}, confusion={}, fallan=[])
    for fila in filas:
        if len(fila) < 2 or not fila[0]:
            continue
        pedido, esperada = fila[0], fila[1]
        if esperada not in ix['docs'] and esperada != ESPERADA_NINGUNA:
            corpus.append({'juego': juego, 'pedido': pedido, 'esperada': esperada})
            continue
        r = buscar(ix, pedido)
        top1 = r['candidatas'][0] if r['candidatas'] else None
        obtenida = top1['skill'] if top1 else ESPERADA_NINGUNA
        sec_esp = ix['seccion'].get(esperada, ESPERADA_NINGUNA)
        sec_obt = top1['seccion'] if top1 else ESPERADA_NINGUNA
        clase = 'ambiguos' if r['ambiguo'] else ('aciertos' if obtenida == esperada else 'errores')
        _sumar(j, sec_esp, sec_obt, clase)
        if clase != 'aciertos':
            j['fallan'].append({'pedido': pedido, 'esperada': esperada, 'obtenida': obtenida, 'ambiguo': r['ambiguo'],
                                'segunda': r['candidatas'][1]['skill'] if r['ambiguo'] else None})
    return _cerrar(j, juego, avisos)


def probar(raiz, juego=None):
    """Corre el buscador sobre cada pedido de cada juego (sin filtro de seccion). {'veredicto', 'juegos', 'corpus'
    (filas cuya skill esperada no existe), 'faltan' (juegos sin archivo o sin filas), 'avisos'}. HALLAZGO si un juego
    no alcanza UMBRAL (en total o en una seccion de MIN_POR_SECCION pedidos o mas) o si el corpus nombra una skill que
    no existe ("ninguna" vale: es un pedido que ninguna skill atiende, y acierta si no hay candidatas); si no, SIN
    DATOS si falta un juego; si no, OK. Con juego, solo ese (el otro ni se lee)."""
    ix = indice_busqueda(raiz)
    juegos, corpus, faltan, avisos = {}, [], [], []
    for nombre, rel in juegos_de(raiz):
        if juego and nombre != juego:
            continue
        juego_actual = nombre
        ruta = os.path.join(raiz, rel)
        filas = _filas(ruta) if os.path.isfile(ruta) else []
        filas = [f for f in filas if len(f) >= 2 and f[0]]
        if not filas:
            faltan.append(_rel(rel))
            continue
        juegos[juego_actual] = _juego(ix, juego_actual, filas, corpus, avisos)
    if corpus or any(not j['ok'] for j in juegos.values()):
        rc = HALLAZGO
    elif faltan or not juegos:
        rc = SIN_DATOS
    else:
        rc = OK
    return {'veredicto': rc, 'umbral': UMBRAL, 'juegos': juegos, 'corpus': corpus, 'faltan': faltan, 'avisos': avisos}


NOMBRES = ('OK', 'HALLAZGO', 'SIN DATOS')


def _valor(args, bandera):
    if bandera not in args:
        return None
    i = args.index(bandera)
    return args[i + 1] if i + 1 < len(args) else None


def _pct(a, n):
    return '%d/%d (%.1f%%)' % (a, n, 100.0 * a / n) if n else '0/0'


def main_buscar(raiz, args):
    if not os.path.isdir(os.path.join(raiz, SKILLS)):
        print('SIN DATOS -- no hay fuente de skills (%s) en %s' % (_rel(SKILLS), raiz))
        return SIN_DATOS
    pedido = _valor(args, '--buscar')
    if not pedido:
        print('SIN DATOS -- --buscar sin pedido: --buscar "<pedido>"')
        return SIN_DATOS
    seccion, top = _valor(args, '--seccion'), _valor(args, '--top')
    try:
        top = int(top) if top is not None else TOP
        if top < 1:
            raise ValueError
    except ValueError:
        print('SIN DATOS -- --top espera un numero de 1 en adelante')
        return SIN_DATOS
    ix = indice_busqueda(raiz)
    hay = sorted(set(ix['seccion'].values()))
    if seccion and seccion not in hay:
        print('SIN DATOS -- la seccion "%s" no existe (hay: %s)' % (seccion, ', '.join(hay)))
        return SIN_DATOS
    r = buscar(ix, pedido, seccion, top)
    rc = OK if r['decision'] else (HALLAZGO if r['ambiguo'] else SIN_DATOS)
    if '--json' in args:
        salida = dict((('sugerencia' if k == 'decision' else k), v) for k, v in r.items())
        print(json.dumps(salida, ensure_ascii=False, indent=2))
        return rc
    c = r['candidatas']
    if r['decision']:
        print('SUGERENCIA -- %s (seccion %s); orientativa: el buscador acierta poco mas de la mitad, rutea el modelo'
              % (r['decision'], c[0]['seccion']))
    elif r['ambiguo']:
        print('AMBIGUO -- %s (seccion %s) o %s (seccion %s): la segunda tiene %d%% o mas del puntaje de la primera; '
              'preguntarle a la persona cual de las dos' % (c[0]['skill'], c[0]['seccion'], c[1]['skill'] if len(c) > 1
                                                            else '(ver --top 2)', c[1]['seccion'] if len(c) > 1 else '?',
                                                            int(AMBIGUO * 100)))
    else:
        print('SIN DATOS -- sin candidatas: ninguna skill%s coincide con el pedido' %
              (' de la seccion %s' % seccion if seccion else ''))
    for i, x in enumerate(c, 1):
        print('  %d. %-32s seccion %-24s puntaje %.3f' % (i, x['skill'], x['seccion'], x['puntaje']))
    return rc


NO_MIRA_PROBAR = ('  --probar es ORIENTATIVO (un buscador por palabras, con su propio piso): que salga con 1 es lo esperado y no es un chequeo; '
                  'el chequeo de la Puerta es --verificar, y el del ruteo del modelo, --probar-modelo.\n'
                  '  Lo que este script NO mira: si el corpus se parece a como pide la gente de verdad; un acierto alto '
                  'sobre frases escritas por quien conoce las skills no garantiza el uso real.')


def _juego_arg(args, raiz=RAIZ):
    """(juego o None, error o None) de --juego: sin valor, o con uno que no es un juego, es un error."""
    if '--juego' not in args:
        return None, None
    nombres = [n for n, _r in juegos_de(raiz)]
    juego = _valor(args, '--juego')
    if not juego or juego.startswith('--'):
        return None, '--juego sin valor (hay: %s)' % ', '.join(nombres)
    if juego not in nombres:
        return None, 'el juego "%s" no existe (hay: %s)' % (juego, ', '.join(nombres))
    return juego, None


def _marca(s):
    if not s.get('decide', True):
        return '   (no decide: menos de %d pedidos)' % MIN_POR_SECCION
    return '' if s['ok'] else '   <- por debajo'


def _avisos(rep):
    for a in rep.get('avisos') or []:
        print('  AVISO %s' % a)


def main_probar(raiz, args):
    como_json = '--json' in args
    if not os.path.isdir(os.path.join(raiz, SKILLS)):
        print('SIN DATOS -- no hay fuente de skills (%s) en %s' % (_rel(SKILLS), raiz))
        return SIN_DATOS
    juego, error = _juego_arg(args, raiz)
    if error:
        print('SIN DATOS -- %s' % error)
        return SIN_DATOS
    rep = probar(raiz, juego)
    rc = rep['veredicto']
    if como_json:
        print(json.dumps(dict(rep, veredicto=NOMBRES[rc]), ensure_ascii=False, indent=2))
        return rc
    print('%s -- buscador de la Puerta contra el corpus (umbral %d%% de skill por juego y por seccion)'
          % (NOMBRES[rc], int(UMBRAL * 100)))
    for f in rep['faltan']:
        print('  SIN DATOS %s: no existe o no tiene filas | Pedido | Skill esperada |' % f)
    for e in rep['corpus']:
        print('  HALLAZGO corpus (%s): "%s" espera "%s", que no es una skill de la fuente'
              % (e['juego'], e['pedido'], e['esperada']))
    _avisos(rep)
    for juego, j in rep['juegos'].items():
        print('  %s %s: %d pedidos; skill %s, AMBIGUOS %d, errores %d; seccion %s'
              % ('ok      ' if j['ok'] else 'HALLAZGO', juego, j['pedidos'], _pct(j['aciertos'], j['pedidos']),
                 j['ambiguos'], j['errores'], _pct(j['seccion_aciertos'], j['pedidos'])))
        for sec, s in j['secciones'].items():
            print('    %-26s skill %-18s AMBIGUOS %d, errores %d; seccion %s%s'
                  % (sec, _pct(s['aciertos'], s['pedidos']), s['ambiguos'], s['errores'],
                     _pct(s['seccion_aciertos'], s['pedidos']), _marca(s)))
        for esp, fila in j['confusion'].items():
            otras = ['%s %d' % (o, n) for o, n in fila.items() if o != esp]
            if otras:
                print('    confusion: de %s se van a %s' % (esp, ', '.join(otras)))
        for f in j['fallan']:
            print('    falla: "%s" -> esperada %s / obtenida %s%s'
                  % (f['pedido'], f['esperada'], f['obtenida'] or NINGUNA,
                     ' (AMBIGUO con %s)' % f['segunda'] if f['ambiguo'] else ''))
    print(NO_MIRA_PROBAR)
    return rc


# ------------------------------------------------------------------------- fase 2: el ruteo del modelo (la salida)

# De a pocos y mezclados: en el orden del archivo, cada tanda traia una skill en bloque y el modelo la adivinaba por
# vecindad. tandas() mezcla con una semilla fija (informada en el reporte) y reparte para no repetir la skill esperada
# dentro de una tanda cuando se puede.
MODELO_TANDA = 5
SEMILLA = 20261127
MODELO_TURNOS = '25'
# Lo que el modelo puede usar: leer (Read, Grep, Glob) y Skill, que es por donde ve el listado de skills que se mide.
# --allowedTools no restringe (Bash de solo lectura pasa igual): por eso --tools, --disallowedTools y el deny.
MODELO_TOOLS = 'Read,Grep,Glob,Skill'
MODELO_HERRAMIENTAS = 'Read,Grep,Glob'
MODELO_NEGADAS = 'Bash,PowerShell,Agent,Write,Edit,NotebookEdit,WebFetch,WebSearch'
PEDIDO_MODELO = ('Para cada pedido, \u00bfqu\u00e9 skill del proyecto usar\u00edas? Si ninguna corresponde, "ninguna". '
                 'No ejecutes nada. Respond\u00e9 SOLO un JSON {"<numero>": "<nombre-de-la-skill o ninguna>"}, sin '
                 'texto fuera.')
# El paso 2: cuando el paso 1 contesta la puerta de una seccion de varias skills, la puerta carga su indice y elige.
PEDIDO_PASO2 = 'Entraste por la skill `%(puerta)s`. Esto es lo que ten\u00e9s cargado:'
PEDIDO_PASO2_FIN = ('Para cada pedido, \u00bfqu\u00e9 skill de esta secci\u00f3n usar\u00edas? Si el pedido es general de '
                    'la funci\u00f3n, la puerta misma (`%(puerta)s`). No ejecutes nada. Respond\u00e9 SOLO un JSON '
                    '{"<numero>": "<nombre-de-la-skill>"}, sin texto fuera.')
CORRIDAS = os.path.join(PUERTA_DIR, 'corridas.md')
# Donde estan las respuestas: una herramienta que la nombra en su entrada, o una salida que lista un archivo del
# corpus (un Grep o un Glob amplio), invalida la tanda.
CARPETA_CORPUS = 'puerta-de-skills'
ARCHIVO_CORPUS = re.compile(r'puerta-de-skills/+frases')
NO_ES_SKILL = '(no es una skill)'


def tandas(filas, tamano=MODELO_TANDA, semilla=SEMILLA):
    """[[(numero, pedido, esperada)]]: las filas mezcladas con random.Random(semilla) y repartidas en
    ceil(N / tamano) tandas de forma que una skill esperada no se repita en una tanda mientras tenga menos pedidos
    que tandas (si tiene mas, se reparte pareja). Los numeros van de corrido en el orden nuevo, desde 1."""
    rng = random.Random(semilla)
    orden = list(range(len(filas)))
    rng.shuffle(orden)
    grupos = collections.OrderedDict()
    for i in orden:
        grupos.setdefault(filas[i][1], []).append(filas[i])
    # las skills con mas pedidos primero (a igual cantidad, en el orden mezclado); cada skill en posiciones seguidas
    # del reparto en ronda cae en tandas distintas
    secuencia = [f for g in sorted(grupos.values(), key=len, reverse=True) for f in g]
    if not secuencia:
        return []
    cantidad = -(-len(secuencia) // max(1, tamano))
    cajas = [[] for _ in range(cantidad)]
    for k, f in enumerate(secuencia):
        cajas[k % cantidad].append(f)
    for c in cajas:
        rng.shuffle(c)
    out, n = [], 0
    for c in cajas:
        out.append([])
        for f in c:
            n += 1
            out[-1].append((n,) + tuple(f))
    return out


def pedido_modelo(tanda):
    return PEDIDO_MODELO + '\n\n' + '\n'.join('%d. %s' % (x[0], x[1]) for x in tanda)


def pedido_paso2(puerta, skill_md, indice, tanda):
    """El paso 2: el modelo entro por la puerta y tiene cargados su SKILL.md y su indice (en una sesion real los lee
    al entrar); para cada pedido elige la skill de la seccion, o la puerta misma si el pedido es general."""
    return (PEDIDO_PASO2 % {'puerta': puerta} + '\n\n--- SKILL.md de %s ---\n%s\n--- references/indice-seccion.md ---\n%s\n'
            % (puerta, skill_md.strip(), indice.strip())
            + PEDIDO_PASO2_FIN % {'puerta': puerta} + '\n\nPedidos:\n'
            + '\n'.join('%d. %s' % (x[0], x[1]) for x in tanda))


def leer_stream(texto):
    """(resultado, [{'name', 'input'}], [contenido de cada tool_result]) de una salida stream-json de claude -p."""
    resultado, usos, salidas = '', [], []
    for linea in texto.splitlines():
        try:
            d = json.loads(linea)
        except ValueError:
            continue
        if not isinstance(d, dict):
            continue
        if d.get('type') == 'result':
            resultado = d.get('result') or resultado
        msg = d.get('message')
        contenido = msg.get('content') if isinstance(msg, dict) else None
        for c in contenido if isinstance(contenido, list) else []:
            if isinstance(c, dict) and c.get('type') == 'tool_use':
                usos.append({'name': c.get('name'), 'input': c.get('input')})
            elif isinstance(c, dict) and c.get('type') == 'tool_result':
                salidas.append(c.get('content'))
    return resultado, usos, salidas


def leer_stream_gemini(texto):
    """Lo mismo que leer_stream, para la salida stream-json de gemini -p: los eventos message (role assistant, con la
    respuesta en pedazos), tool_use (tool_name y parameters) y tool_result (output)."""
    resultado, usos, salidas = '', [], []
    for linea in texto.splitlines():
        i = linea.find('{')
        try:
            d = json.loads(linea[i:]) if i >= 0 else None
        except ValueError:
            continue
        if not isinstance(d, dict):
            continue
        if d.get('type') == 'message' and d.get('role') == 'assistant' and isinstance(d.get('content'), str):
            resultado += d['content']
        elif d.get('type') == 'tool_use':
            usos.append({'name': d.get('tool_name'), 'input': d.get('parameters')})
        elif d.get('type') == 'tool_result':
            salidas.append(d.get('output'))
    return resultado, usos, salidas


def respuesta(texto):
    """{numero: skill} del JSON que devolvio el modelo, o None si no hay uno legible."""
    m = re.search(r'\{.*\}', texto or '', re.S)
    if not m:
        return None
    try:
        d = json.loads(m.group(0))
    except ValueError:
        return None
    return dict((str(k), str(v)) for k, v in d.items()) if isinstance(d, dict) else None


def normalizar_skill(s):
    s = str(s).strip().strip('`').strip().lstrip('/').strip()
    return ESPERADA_NINGUNA if s.lower() == ESPERADA_NINGUNA else s


def _textos(x):
    if isinstance(x, str):
        yield x.lower().replace('\\', '/')
    elif isinstance(x, dict):
        for v in x.values():
            for t in _textos(v):
                yield t
    elif isinstance(x, (list, tuple)):
        for v in x:
            for t in _textos(v):
                yield t


def contaminacion(usos, salidas):
    """Por que una tanda no vale (lista vacia si vale): una herramienta cuya entrada nombra la carpeta del corpus, o
    una salida de herramienta que muestra uno de sus archivos."""
    out = []
    for u in usos:
        if any(CARPETA_CORPUS in t for t in _textos(u.get('input'))):
            out.append('%s %s' % (u.get('name'), json.dumps(u.get('input'), ensure_ascii=False)[:200]))
    for s in salidas:
        for t in _textos(s):
            m = ARCHIVO_CORPUS.search(t)
            if m:
                out.append('una salida de herramienta muestra %s...' % m.group(0))
                break
    return out


def _uso_corto(u, raiz):
    inp = u.get('input') if isinstance(u.get('input'), dict) else {}
    base = raiz.replace('\\', '/').rstrip('/') + '/'
    partes = []
    for k in ('file_path', 'absolute_path', 'dir_path', 'pattern', 'path', 'glob'):
        v = inp.get(k)
        if isinstance(v, str) and v:
            v = v.replace('\\', '/')
            partes.append(v[len(base):] if v.lower().startswith(base.lower()) else v)
    return '%s %s' % (u.get('name'), ' '.join(partes))


def _contar(seccion_de, medidas, juego, avisos):
    """Como _juego, para las respuestas FINALES del modelo [(pedido, esperada, obtenida, la del paso 1)] (el modelo no
    da AMBIGUO). Un numero que falta en el JSON llega como obtenida '' y es un error."""
    j = dict(_cero(), secciones={}, confusion={}, fallan=[])
    for pedido, esperada, obtenida, paso1 in medidas:
        sec_obt = seccion_de.get(obtenida, NO_ES_SKILL if obtenida else NINGUNA)
        clase = 'aciertos' if obtenida == esperada else 'errores'
        _sumar(j, seccion_de[esperada], sec_obt, clase)
        if clase == 'errores':
            j['fallan'].append({'pedido': pedido, 'esperada': esperada, 'obtenida': obtenida, 'paso1': paso1})
    return _cerrar(j, juego, avisos)


def _correr_tanda(ejecutar, texto, raiz, herramientas, contaminadas, ilegibles, etiqueta, leer=None):
    """{numero: skill} de una tanda, o None si quedo contaminada o sin JSON legible (y lo anota)."""
    res, usos, salidas = (leer or leer_stream)(ejecutar(texto) or '')
    for u in usos:
        herramientas[_uso_corto(u, raiz)] += 1
    malas = contaminacion(usos, salidas)
    if malas:
        contaminadas.append(dict(etiqueta, motivos=malas))
        return None
    resp = respuesta(res)
    if resp is None:
        ilegibles.append(dict(etiqueta, texto=(res or '')[:200]))
    return resp


def _cargado(raiz, datos, secs, puerta, subs=None):
    """(SKILL.md, indice) de una puerta (del rol o de una subseccion), como los tendria cargados al entrar: el indice
    del disco si esta, si no el que generaria --generar."""
    ruta = os.path.join(raiz, SKILLS, puerta, INDICE)
    if os.path.isfile(ruta):
        indice = open(ruta, encoding='utf-8', errors='replace').read()
    else:
        subs = _subsecciones(datos) if subs is None else subs
        clave = _con_indice(datos, secs, subs).get(puerta)
        indice = (_texto_indice(datos, secs, subs, clave) if clave else '') or ''
    return datos[puerta]['texto'], indice


def probar_modelo(raiz, juego=None, tanda=MODELO_TANDA, ejecutar=None, semilla=SEMILLA, leer=None, motor='claude'):
    """Mide el ruteo del modelo (ver _medir_modelo). Si el modelo se queda sin cuota o falla la autenticacion
    (CorteDeCorrida desde el ejecutor), la medicion se CORTA: veredicto SIN DATOS, `corte` con la causa, y nada de lo
    que faltaba cuenta."""
    try:
        return _medir_modelo(raiz, juego, tanda, ejecutar, semilla, leer, motor)
    except CorteDeCorrida as e:
        return {'veredicto': SIN_DATOS, 'motor': motor, 'umbral': UMBRAL, 'semilla': semilla, 'tanda': tanda,
                'versiones': {}, 'juegos': {}, 'pasos': {}, 'corpus': [], 'faltan': [], 'contaminadas': [],
                'ilegibles': [], 'avisos': [], 'herramientas': {}, 'corte': {'clase': e.clase, 'detalle': e.detalle}}


def _medir_modelo(raiz, juego=None, tanda=MODELO_TANDA, ejecutar=None, semilla=SEMILLA, leer=None, motor='claude'):
    """Le pasa al modelo los pedidos de cada juego por tandas (ver tandas) y cuenta como con --probar. ejecutar(pedido)
    -> la salida stream-json de claude -p (en las pruebas, uno de mentira). Una tanda contaminada (ver contaminacion)
    o sin JSON legible no se cuenta y deja el veredicto en SIN DATOS; si no, HALLAZGO si un juego no llega a UMBRAL
    (en total o en una seccion de MIN_POR_SECCION pedidos o mas) o si el corpus nombra una skill que no existe
    ("ninguna" vale y cuenta en su seccion); SIN DATOS si falta un juego; si no, OK.
    DOS PASOS, como en una sesion real: el paso 1 elige con lo que el modelo ve (las puertas); si contesta la puerta
    de una seccion de varias skills, el pedido pasa al paso 2 (pedido_paso2: la puerta con su SKILL.md y su indice
    cargados elige adentro). El veredicto es sobre la respuesta FINAL (la del paso 2 si lo hubo); 'pasos' informa
    cada uno: paso 1 (acierto de skill y de seccion, cuantos fueron a una puerta) y paso 2 (cuantos y su acierto).
    leer = el lector de la salida del motor (leer_stream para claude, leer_stream_gemini para gemini); motor se informa."""
    datos = _datos(raiz)
    secs = _secciones(datos)
    subs = _subsecciones(datos)
    con_paso2 = set(_con_indice(datos, secs, subs))
    seccion_de = dict((n, datos[n]['grupo'] or SIN_SECCION) for n in datos)
    seccion_de[ESPERADA_NINGUNA] = ESPERADA_NINGUNA
    juegos, corpus, faltan, contaminadas, ilegibles, avisos, pasos, versiones = {}, [], [], [], [], [], {}, {}
    herramientas = collections.Counter()
    for nombre, rel in juegos_de(raiz):
        if juego and nombre != juego:
            continue
        ruta = os.path.join(raiz, rel)
        filas = [f for f in (_filas(ruta) if os.path.isfile(ruta) else []) if len(f) >= 2 and f[0]]
        if not filas:
            faltan.append(_rel(rel))
            continue
        versiones[nombre] = {'pedidos': len(filas),
                             'sha256': hashlib.sha256(open(ruta, 'rb').read()).hexdigest()[:12]}
        validas = []
        for f in filas:
            if f[1] in seccion_de:
                validas.append((f[0], f[1]))
            else:
                corpus.append({'juego': nombre, 'pedido': f[0], 'esperada': f[1]})
        paso1 = []  # [(pedido, esperada, obtenida en el paso 1)]
        for i, t in enumerate(tandas(validas, tanda, semilla), 1):
            resp = _correr_tanda(ejecutar, pedido_modelo(t), raiz, herramientas, contaminadas, ilegibles,
                                 {'juego': nombre, 'paso': 1, 'tanda': i}, leer)
            if resp is not None:
                paso1 += [(p, e, normalizar_skill(resp.get(str(n), ''))) for n, p, e in t]
        # paso 2: los que fueron a una puerta de varias skills, agrupados por puerta
        por_puerta = collections.OrderedDict()
        for k, (p, e, o) in enumerate(paso1):
            if o in con_paso2:
                por_puerta.setdefault(o, []).append((p, e, k))
        final, caidos = {}, set()
        p2 = {'quedo': {'pedidos': 0, 'aciertos': 0}, 'adentro': {'pedidos': 0, 'aciertos': 0}}
        for puerta in sorted(por_puerta):
            skill_md, indice = _cargado(raiz, datos, secs, puerta, subs)
            for i, t in enumerate(tandas(por_puerta[puerta], tanda, semilla), 1):
                resp = _correr_tanda(ejecutar, pedido_paso2(puerta, skill_md, indice, t), raiz, herramientas,
                                     contaminadas, ilegibles, {'juego': nombre, 'paso': 2, 'puerta': puerta, 'tanda': i}, leer)
                for n, _p, e, k in t:
                    if resp is None:
                        caidos.add(k)
                        continue
                    final[k] = normalizar_skill(resp.get(str(n), ''))
                    # se quedo en la puerta (pedido general de la funcion) o eligio otra (adentro, o cualquier otra)
                    x = p2['quedo' if final[k] == puerta else 'adentro']
                    x['pedidos'] += 1
                    x['aciertos'] += final[k] == e
        medidas = [(p, e, final.get(k, o), o) for k, (p, e, o) in enumerate(paso1) if k not in caidos]
        juegos[nombre] = _contar(seccion_de, medidas, nombre, avisos)
        pasos[nombre] = {
            'paso1': {'pedidos': len(paso1), 'aciertos': sum(1 for _p, e, o in paso1 if o == e),
                      'seccion_aciertos': sum(1 for _p, e, o in paso1 if seccion_de.get(o) == seccion_de[e]),
                      'a_puerta': sum(len(v) for v in por_puerta.values())},
            'paso2': {'pedidos': p2['quedo']['pedidos'] + p2['adentro']['pedidos'],
                      'aciertos': p2['quedo']['aciertos'] + p2['adentro']['aciertos'],
                      'quedo': p2['quedo'], 'adentro': p2['adentro']}}
    if contaminadas or ilegibles:
        rc = SIN_DATOS
    elif corpus or any(not j['ok'] for j in juegos.values()):
        rc = HALLAZGO
    elif faltan or not juegos:
        rc = SIN_DATOS
    else:
        rc = OK
    return {'veredicto': rc, 'motor': motor, 'umbral': UMBRAL, 'semilla': semilla, 'tanda': tanda, 'versiones': versiones,
            'juegos': juegos, 'pasos': pasos,
            'corpus': corpus, 'faltan': faltan, 'contaminadas': contaminadas, 'ilegibles': ilegibles, 'avisos': avisos,
            'herramientas': dict(sorted(herramientas.items(), key=lambda x: (-x[1], x[0])))}


def linea_modelo(raiz):
    """La sesion aislada del proyecto, con una sola --settings que ademas le niega al modelo la carpeta del corpus.
    Medido el 2026-11-27: con la carpeta a la vista, el modelo la busco (Glob .../puerta-de-skills/**) en 2 de 4
    tandas; la regla deny Read(...) la tapa tambien para Glob y Grep (probado). La guarda de contaminacion queda
    como segunda linea. Las herramientas: --tools deja solo Read, Grep, Glob y Skill (Skill, porque por ahi ve el
    listado de skills que se mide); --allowedTools solo no alcanza (deja pasar Bash de solo lectura), asi que ademas
    --disallowedTools y deny de Bash y PowerShell. Sin hooks: las corridas no ensucian sesiones.jsonl ni le suman
    texto al modelo."""
    extra = _sesion_proyecto().comando(raiz, [])
    i = extra.index('--settings')
    conf = json.loads(extra[i + 1])
    perm = conf.setdefault('permissions', {})
    deny = perm.setdefault('deny', [])
    deny.append('Read(./%s/**)' % PUERTA_DIR.replace(os.sep, '/'))
    deny += [x for x in ('Bash', 'PowerShell') if x not in deny]
    conf['disableAllHooks'] = True
    return (extra[:i + 1] + [json.dumps(conf)] + extra[i + 2:] +
            ['--tools', MODELO_TOOLS, '--allowedTools', MODELO_HERRAMIENTAS, '--disallowedTools', MODELO_NEGADAS])


def _celda(x):
    return str(x).replace('|', '\\|').replace('\n', ' ')


TABLA_CORRIDAS = (
    '| Fecha | Juego | Versi\u00f3n | Semilla | Tanda | Skill | Secci\u00f3n | Contaminadas | Ilegibles | '
    'Paso 1: secci\u00f3n | Paso 1: skill | Paso 1: a la puerta | Paso 2: se qued\u00f3 en la puerta | '
    'Paso 2: eligi\u00f3 adentro | Fallas |\n'
    '|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|\n')
ENCABEZADO_CORRIDAS = (
    '# Corridas de --probar-modelo\n\n'
    'Las agrega `python -I bin/puerta-skills.py --probar-modelo --registrar`, una fila por juego medido: no se '
    'editan a mano. Skill y Secci\u00f3n son de la respuesta final (la del paso 2 si lo hubo).\n\n' + TABLA_CORRIDAS)


def _falla(f):
    paso1 = f.get('paso1')
    extra = ' (paso 1: %s)' % (paso1 or NINGUNA) if paso1 is not None and paso1 != f['obtenida'] else ''
    return '%s -> %s / %s%s' % (f['pedido'], f['esperada'], f['obtenida'] or NINGUNA, extra)


def registrar(raiz, rep, fecha):
    """Agrega a corridas.md una fila por juego del reporte (lo crea con su encabezado si no existe; si el que tiene
    es de otras columnas, abre una tabla nueva abajo)."""
    ruta = os.path.join(raiz, CORRIDAS)
    filas = []
    for nombre, j in rep['juegos'].items():
        cont = sum(1 for c in rep['contaminadas'] if c['juego'] == nombre)
        ileg = sum(1 for c in rep['ilegibles'] if c['juego'] == nombre)
        cero = {'pedidos': 0, 'aciertos': 0}
        pa = (rep.get('pasos') or {}).get(nombre) or {}
        pa1 = pa.get('paso1') or dict(_cero(), a_puerta=0)
        pa2 = pa.get('paso2') or {}
        quedo, adentro = pa2.get('quedo') or cero, pa2.get('adentro') or cero
        ver = (rep.get('versiones') or {}).get(nombre)
        version = '%d pedidos, sha256 %s' % (ver['pedidos'], ver['sha256']) if ver else '-'
        fallas = '; '.join(_falla(f) for f in j['fallan']) or '-'
        filas.append('| %s | %s | %s | %s | %s | %s | %s | %d | %d | %s | %s | %d | %s | %s | %s |\n'
                     % (fecha, nombre + (' (%s)' % ', '.join(x for x in (rep['motor'] if rep.get('motor', 'claude') != 'claude' else None, rep.get('modelo')) if x) if (rep.get('motor', 'claude') != 'claude' or rep.get('modelo')) else ''), version, rep['semilla'], rep['tanda'], _pct(j['aciertos'], j['pedidos']),
                        _pct(j['seccion_aciertos'], j['pedidos']), cont, ileg,
                        _pct(pa1['seccion_aciertos'], pa1['pedidos']), _pct(pa1['aciertos'], pa1['pedidos']),
                        pa1.get('a_puerta', 0), _pct(quedo['aciertos'], quedo['pedidos']),
                        _pct(adentro['aciertos'], adentro['pedidos']), _celda(fallas)))
    previo = open(ruta, encoding='utf-8', errors='replace').read() if os.path.isfile(ruta) else None
    if previo is None:
        os.makedirs(os.path.dirname(ruta), exist_ok=True)
    with open(ruta, 'a', encoding='utf-8', newline='\n') as h:
        if previo is None:
            h.write(ENCABEZADO_CORRIDAS)
        elif TABLA_CORRIDAS.split('\n')[0] not in previo:
            h.write(('' if previo.endswith('\n') else '\n') + '\n' + TABLA_CORRIDAS)
        h.write(''.join(filas))
    return ruta


def _ejecutor(raiz, exe, modelo=None):
    extra = linea_modelo(raiz) + (['--model', modelo] if modelo else [])

    def correr(pedido):
        try:
            r = subprocess.run([exe, '-p', pedido, '--output-format', 'stream-json', '--verbose', '--max-turns',
                                MODELO_TURNOS] + extra, cwd=raiz,
                               capture_output=True, text=True, encoding='utf-8', errors='replace',
                               stdin=subprocess.DEVNULL, timeout=900)
        except (OSError, subprocess.TimeoutExpired):
            return ''
        clase = _fallo_de_salida(r.stdout, r.stderr, r.returncode)
        if clase in _comun().CORTA_LA_CORRIDA:
            raise CorteDeCorrida(clase, _detalle_de_fallo(r.stdout, r.stderr))
        sys.stderr.write('.')
        sys.stderr.flush()
        return r.stdout or ''
    return correr


GEMINI_INTENTOS = 3
MOTORES = ('claude', 'gemini')
# Gemini CLI: lo mismo que bin/probar-reglas.py (solo lectura, ningun MCP, modo plan, que pisa un yolo de la
# configuracion del usuario). Corre en la raiz del proyecto: ahi lee .gemini/settings.json (skills.disabled) y
# ve las skills que ve una sesion real. Sin hooks que apagar; la carpeta del corpus no se puede negar, asi que
# la guarda de contaminacion es la unica linea (una tanda que la toca es SIN DATOS).
GEMINI_TOOLS = 'activate_skill,read_file,read_many_files,glob,search_file_content,grep_search,list_directory'


def _comando_gemini(exe):
    """[exe] tal cual, o [node, gemini.js] si exe es el .cmd de npm: en Windows el .cmd pasa por cmd.exe, que corta el
    argumento en el primer salto de linea, y el pedido de --probar-modelo es una lista de varias lineas."""
    if os.name == 'nt' and exe.lower().endswith(('.cmd', '.bat')):
        js = os.path.join(os.path.dirname(exe), 'node_modules', '@google', 'gemini-cli', 'bundle', 'gemini.js')
        nodo = shutil.which('node')
        if nodo and os.path.isfile(js):
            return [nodo, js]
    return [exe]


def _ejecutor_gemini(raiz, exe, modelo=None):
    # Gemini CLI contesta vacio cuando el servicio esta saturado (429, cupo, otra corrida en paralelo):
    # sin un evento "result" se espera y se reintenta (hasta GEMINI_INTENTOS) antes de darlo por ilegible.
    def correr(pedido):
        salida = ''
        for intento in range(GEMINI_INTENTOS):
            clase, error = None, ''
            try:
                r = subprocess.run(_comando_gemini(exe) + ['-p', pedido, '--output-format', 'stream-json',
                                                           '--approval-mode', 'plan', '--allowed-tools', GEMINI_TOOLS,
                                                           '--allowed-mcp-server-names', 'ninguno-a-proposito']
                                   + (['-m', modelo] if modelo else []),
                                   cwd=raiz, capture_output=True, text=True, encoding='utf-8', errors='replace',
                                   stdin=subprocess.DEVNULL, timeout=900)
                salida, error = r.stdout or '', r.stderr or ''
                clase = _fallo_de_salida(salida, error, r.returncode)
            except (OSError, subprocess.TimeoutExpired):
                salida = ''
            if clase in _comun().CORTA_LA_CORRIDA:
                # Sin cuota o sin autenticacion: reintentar (y esperar) no la devuelve. Se corta la medicion (M-114).
                raise CorteDeCorrida(clase, _detalle_de_fallo(salida, error))
            if clase in _comun().NO_SE_REINTENTA:
                break                          # el mismo pedido, igual de grande, falla igual
            if clase is None and '"type":"result"' in salida.replace(' ', ''):
                break
            sys.stderr.write('r')
            sys.stderr.flush()
            if intento + 1 < GEMINI_INTENTOS:
                time.sleep(30 * (intento + 1))
        sys.stderr.write('.')
        sys.stderr.flush()
        return salida
    return correr


def main_probar_modelo(raiz, args):
    if not os.path.isdir(os.path.join(raiz, SKILLS)):
        print('SIN DATOS -- no hay fuente de skills (%s) en %s' % (_rel(SKILLS), raiz))
        return SIN_DATOS
    juego, error = _juego_arg(args, raiz)
    if error:
        print('SIN DATOS -- %s' % error)
        return SIN_DATOS
    try:
        tanda = int(_valor(args, '--tanda')) if '--tanda' in args else MODELO_TANDA
        if tanda < 1:
            raise ValueError
    except (TypeError, ValueError):
        print('SIN DATOS -- --tanda espera un numero de 1 en adelante')
        return SIN_DATOS
    try:
        semilla = int(_valor(args, '--semilla')) if '--semilla' in args else SEMILLA
    except (TypeError, ValueError):
        print('SIN DATOS -- --semilla espera un numero entero')
        return SIN_DATOS
    motor = _valor(args, '--motor') if '--motor' in args else 'claude'
    if motor not in MOTORES:
        print('SIN DATOS -- --motor espera %s' % ' o '.join(MOTORES))
        return SIN_DATOS
    exe = shutil.which(motor)
    if not exe:
        print('SIN DATOS -- no se encontro el comando %s en el PATH' % motor)
        return SIN_DATOS
    modelo = _valor(args, '--modelo') if '--modelo' in args else None
    if '--modelo' in args and not modelo:
        print('SIN DATOS -- --modelo espera el id exacto del modelo')
        return SIN_DATOS
    if motor == 'gemini':
        rep = probar_modelo(raiz, juego, tanda, _ejecutor_gemini(raiz, exe, modelo), semilla, leer_stream_gemini, motor)
    else:
        rep = probar_modelo(raiz, juego, tanda, _ejecutor(raiz, exe, modelo), semilla, None, motor)
    rep['modelo'] = modelo
    rc = rep['veredicto']
    corte = rep.get('corte')
    if corte:
        # No se registra en corridas.md: no se midio nada. Lo que faltaba queda SIN DATOS, nunca OK (M-114).
        if '--json' in args:
            print(json.dumps(dict(rep, veredicto=NOMBRES[rc]), ensure_ascii=False, indent=2))
        else:
            print('SIN DATOS -- la medicion del ruteo (%s%s) se CORTO: %s.' % (
                motor, ' ' + modelo if modelo else '', _comun().explicar_fallo(corte['clase'])))
            if corte.get('detalle'):
                print('  lo que dijo la herramienta: %s' % corte['detalle'])
            print('  No se midio nada: lo que faltaba queda SIN DATOS (no es OK), y no se registra. Se corto en seco para '
                  'no seguir gastando pedidos que fallan igual.')
        return rc
    if '--registrar' in args:
        ruta = registrar(raiz, rep, datetime.date.today().isoformat())
        sys.stderr.write('\nregistrado en %s\n' % ruta)
    if '--json' in args:
        print(json.dumps(dict(rep, veredicto=NOMBRES[rc]), ensure_ascii=False, indent=2))
        return rc
    print('%s -- ruteo del MODELO (%s%s, sesion aislada) contra el corpus (umbral %d%% de skill por juego y por seccion; '
          'semilla %d, tandas de %d)' % (NOMBRES[rc], motor, ' ' + modelo if modelo else '', int(UMBRAL * 100), rep['semilla'], rep['tanda']))
    _avisos(rep)
    for c in rep['contaminadas']:
        print('  SIN DATOS %s paso %d tanda %d: el modelo toco el corpus (no se cuenta): %s'
              % (c['juego'], c['paso'], c['tanda'], '; '.join(c['motivos'])))
    for c in rep['ilegibles']:
        print('  SIN DATOS %s paso %d tanda %d: sin JSON legible: %s' % (c['juego'], c['paso'], c['tanda'], c['texto']))
    for f in rep['faltan']:
        print('  SIN DATOS %s: no existe o no tiene filas | Pedido | Skill esperada |' % f)
    for e in rep['corpus']:
        print('  HALLAZGO corpus (%s): "%s" espera "%s", que no es una skill de la fuente'
              % (e['juego'], e['pedido'], e['esperada']))
    for nombre, j in rep['juegos'].items():
        pa1, pa2 = rep['pasos'][nombre]['paso1'], rep['pasos'][nombre]['paso2']
        ver = rep['versiones'].get(nombre)
        if ver:
            print('  %s: version medida: %d pedidos, sha256 %s' % (nombre, ver['pedidos'], ver['sha256']))
        print('  %s: paso 1 (lo que ve el modelo): seccion %s, skill %s; %d fueron a una puerta de varias skills'
              % (nombre, _pct(pa1['seccion_aciertos'], pa1['pedidos']), _pct(pa1['aciertos'], pa1['pedidos']),
                 pa1['a_puerta']))
        print('  %s: paso 2 (la puerta con su indice): %d pedidos; se quedo en la puerta (pedido general) %s; '
              'eligio adentro %s' % (nombre, pa2['pedidos'], _pct(pa2['quedo']['aciertos'], pa2['quedo']['pedidos']),
                                     _pct(pa2['adentro']['aciertos'], pa2['adentro']['pedidos'])))
        print('  %s %s FINAL: %d pedidos; skill %s; seccion %s'
              % ('ok      ' if j['ok'] else 'HALLAZGO', nombre, j['pedidos'], _pct(j['aciertos'], j['pedidos']),
                 _pct(j['seccion_aciertos'], j['pedidos'])))
        for sec, s in j['secciones'].items():
            print('    %-26s skill %-18s seccion %s%s' % (sec, _pct(s['aciertos'], s['pedidos']),
                                                       _pct(s['seccion_aciertos'], s['pedidos']), _marca(s)))
        for f in j['fallan']:
            print('    falla: "%s"' % _falla(f))
    print('  Herramientas que uso el modelo (%d):' % sum(rep['herramientas'].values()))
    for h, n in rep['herramientas'].items():
        print('    %3d  %s' % (n, h))
    print(NO_MIRA_MODELO)
    return rc


NO_MIRA_MODELO = (
    '  Lo que este script NO mira: el paso 2 le pasa al modelo el indice de la puerta ya cargado en el pedido, asi que '
    'no mide si en una sesion real el modelo decide abrirlo; y el acierto no garantiza el uso real: los pedidos del '
    'corpus no tienen ambiguedad y el modelo sabe que clasifica. La respuesta es la del modelo de hoy en una sesion '
    'aislada, y cambia con el modelo y con las descripciones.')


def leer_medicion(ruta, prop, puert):
    """Cuenta lo que el modelo dijo ver. None si no hay respuesta legible (SIN DATOS, nunca cero)."""
    resultado = None
    for linea in open(ruta, encoding='utf-8', errors='replace'):
        try:
            d = json.loads(linea)
        except ValueError:
            continue
        if isinstance(d, dict) and 'result' in d:
            resultado = d.get('result') or ''
    if not resultado:
        return None
    m = re.search(r'\{.*\}', resultado, re.S)
    if not m:
        return None
    try:
        j = json.loads(m.group(0))
        con, solo = set(j.get('con_descripcion') or []), set(j.get('solo_nombre') or [])
    except (ValueError, AttributeError, TypeError):
        return None
    return {'total': len(con | solo), 'con_descripcion': len(con), 'solo_nombre': len(solo),
            'propias_solo_nombre': sorted(solo & prop), 'puertas_solo_nombre': sorted(solo & puert)}


def veredicto(mediciones):
    a = mediciones.get('aislada')
    if a is None:
        return SIN_DATOS
    return HALLAZGO if a['puertas_solo_nombre'] else OK


def _sesion_proyecto():
    spec = importlib.util.spec_from_file_location('sesion_proyecto', os.path.join(RAIZ, 'bin', 'sesion-proyecto.py'))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def medir(raiz, modelo=None):
    exe = shutil.which('claude')
    if not exe:
        return None
    prop = propias(raiz)
    puert = puertas(raiz) or (PUERTAS_ANTES & prop)
    aislada = _sesion_proyecto().comando(raiz, [])
    out = {}
    carpeta = tempfile.mkdtemp(prefix='puerta-medir-')
    for nombre, extra in (('normal', []), ('aislada', aislada)):
        ruta = os.path.join(carpeta, nombre + '.json')
        with open(ruta, 'w', encoding='utf-8') as h:
            try:
                subprocess.run([exe, '-p', PEDIDO, '--output-format', 'json', '--max-turns', '1']
                               + (['--model', modelo] if modelo else []) + extra, cwd=raiz,
                               stdout=h, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, timeout=300)
            except (OSError, subprocess.TimeoutExpired):
                pass
        out[nombre] = leer_medicion(ruta, prop, puert)
    out['puertas'] = sorted(puert)
    out['propias'] = len(prop)
    return out


def main():
    args = sys.argv[1:]
    try:
        sys.stdout.reconfigure(errors='backslashreplace')
    except (AttributeError, ValueError):
        pass
    raiz = RAIZ
    if '--raiz' in args:
        i = args.index('--raiz')
        if i + 1 >= len(args):
            print('SIN DATOS -- --raiz sin carpeta')
            return SIN_DATOS
        raiz = os.path.abspath(args[i + 1])
    if '--verificar' in args:
        return main_verificar(raiz)
    if '--generar' in args:
        return main_generar(raiz, '--dry-run' in args)
    if '--buscar' in args:
        return main_buscar(raiz, args)
    if '--probar-modelo' in args:
        return main_probar_modelo(raiz, args)
    if '--probar' in args:
        return main_probar(raiz, args)
    if '--medir' not in args:
        print(__doc__)
        return SIN_DATOS
    modelo = _valor(args, '--modelo') if '--modelo' in args else None
    if '--modelo' in args and not modelo:
        print('SIN DATOS -- --modelo espera el id exacto del modelo')
        return SIN_DATOS
    m = medir(RAIZ, modelo)
    if m is None:
        print('SIN DATOS -- no se encontro el comando claude en el PATH')
        return SIN_DATOS
    rc = veredicto(m)
    if '--json' in args:
        print(json.dumps(dict(m, veredicto=['OK', 'HALLAZGO', 'SIN DATOS'][rc]), ensure_ascii=False, indent=2))
        return rc
    print('%s -- puertas con descripcion visible (%d puertas, %d skills del proyecto)'
          % (['OK', 'HALLAZGO', 'SIN DATOS'][rc], len(m['puertas']), m['propias']))
    for nombre in ('aislada', 'normal'):
        x = m.get(nombre)
        if x is None:
            print('  %-8s SIN DATOS (la respuesta no se pudo leer)' % nombre)
            continue
        print('  %-8s %d skills: %d con descripcion, %d solo nombre. Del proyecto solo nombre: %d. Puertas solo nombre: %s'
              % (nombre, x['total'], x['con_descripcion'], x['solo_nombre'], len(x['propias_solo_nombre']),
                 ', '.join(x['puertas_solo_nombre']) or 'ninguna'))
    print('  Lo que este script NO mira: es el reporte del modelo sobre su listado, no un conteo de Claude Code; la '
          'sesion normal depende de los plugins de cada maquina y no frena.')
    return rc


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception as e:
        print('SIN DATOS -- error del script: %s: %s' % (type(e).__name__, e))
        sys.exit(SIN_DATOS)
