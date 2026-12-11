#!/usr/bin/env python3
"""Verificador de la MAQUINA: revisa en una corrida, sin red, que la maquina de la persona este lista para trabajar con el
ecosistema y que nada de su configuracion de IA exponga un secreto o mande los pedidos a otro lado. SOLO LECTURA.

    python -I bin/verificar-maquina.py [--json]

Tres salidas, nunca dos:  0 = OK (los AVISO no cambian el codigo)   1 = HALLAZGO (algo roto, con su arreglo; gana)
                          2 = SIN DATOS (algo no se pudo mirar: eso NO es un OK)

POR QUE EXISTE. instalar.py deja el repo listo (hook, espejos, especificacion de las skills) y el Doctor mira la salud del
PROYECTO; ninguno mira la maquina: que esten las herramientas, que los MCP de la persona no tengan un token escrito en el
archivo ni una variable que no existe, que un MCP de GitLab no pueda mergear ni aprobar (GATE de GITLAB), y que ninguna
variable ni setting desvie los pedidos de la IA por un proxy que ve todo el codigo. Metodo traido de un proyecto que uso
este template (M-114). Se llama "maquina" y no "entorno" a proposito: en este template un ambiente o entorno es donde corre
la aplicacion (inventario, escanear-ambiente.py), no la computadora de la persona.

QUE MIRA, EN TRES BLOQUES
  1. Herramientas: Python, git y bash (frenan); Node (lo usan los MCP), Claude Code y Gemini CLI (avisan; sin ninguna de
     las dos herramientas de IA, frena).
  2. MCP de Claude Code (usuario y proyecto: ~/.claude.json o $CLAUDE_CONFIG_DIR/.claude.json, y .mcp.json) y de Gemini
     CLI (~/.gemini/settings.json y .gemini/settings.json). En cada servidor:
       - un secreto (env o encabezado con nombre de secreto) tiene que ir como referencia a una variable (${VAR}), y la
         variable definida: escrito en el archivo es AVISO (el archivo se copia y se respalda), referencia a una variable
         que no existe es HALLAZGO;
       - el programa del MCP (un .js local) y el certificado (NODE_EXTRA_CA_CERTS) existen;
       - un MCP de GitLab: ni GITLAB_TOOLSETS=all ni el conjunto api; ninguna herramienta de mergear o aprobar habilitada
         en GITLAB_TOOLS, y si hay GITLAB_DENIED_TOOLS_REGEX, que niegue las dos (se prueba el NOMBRE ENTERO de cada
         herramienta con re.fullmatch: "unapprove_merge_request" contiene "approve_merge_request" y no la niega);
       - trust=true (Gemini no pide confirmacion antes de usar el MCP) es AVISO;
       - el mismo MCP configurado distinto en las dos herramientas es AVISO.
  3. A donde van los pedidos de la IA: ANTHROPIC_BASE_URL, CLAUDE_CODE_USE_BEDROCK/VERTEX/FOUNDRY, GOOGLE_GEMINI_BASE_URL y
     parientes, en el entorno, en el env de los settings de Claude Code y en los .env de Gemini: HALLAZGO (un intermediario
     ve todo lo que se lee y se escribe; tiene que ser una decision). Un proxy de salida (HTTPS_PROXY, https_proxy,
     ALL_PROXY...) es AVISO: en una red corporativa es lo normal, pero hay que confirmar que es el de la organizacion. Una
     CLAUDE_CODE_USE_* en 0, false o vacia esta apagada.

LECCIONES DE SEGURIDAD QUE RESPETA (traidas con el metodo):
  - Nunca muestra un token ni la clave o el usuario de un proxy: de un proxy dice solo el HOST (_host), y si no lo puede
    separar con certeza dice un texto fijo. Del valor de un secreto dice que esta definido, nunca cual es.
  - No usa la red. Probar un token contra el servicio lo hacen verificar-sello.py (Azure DevOps) y auditar-gitlab.py
    (GitLab), que NO siguen redirecciones y mandan el token como encabezado no redirigible: urllib reenvia un
    Authorization al host al que apunta un 302.
  - Cualquier excepcion dentro de un chequeo es SIN DATOS (2) de ese chequeo, nunca HALLAZGO; solo se nombra su tipo,
    nunca su mensaje (podria traer un valor).

QUE NO HACE. No instala, no arregla, no escribe nada. No mira el repo (eso es bin/instalar.py) ni la salud del proyecto
(el Doctor). Solo biblioteca estandar. ASCII puro.
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OK, AVISO, HALLAZGO, SIN_DATOS, SALTEADO = 'OK', 'AVISO', 'HALLAZGO', 'SIN DATOS', 'SALTEADO'
BLOQUES = ['1. Herramientas', '2. MCP', '3. A donde van los pedidos de la IA']

VARIABLES_DE_DESVIO = ['ANTHROPIC_BASE_URL', 'ANTHROPIC_BEDROCK_BASE_URL', 'ANTHROPIC_VERTEX_BASE_URL',
                       'CLAUDE_CODE_USE_BEDROCK', 'CLAUDE_CODE_USE_VERTEX', 'CLAUDE_CODE_USE_FOUNDRY',
                       'GOOGLE_GEMINI_BASE_URL', 'GOOGLE_VERTEX_BASE_URL']
VARIABLES_DE_PROXY = ['HTTPS_PROXY', 'HTTP_PROXY', 'ALL_PROXY', 'https_proxy', 'http_proxy', 'all_proxy']
VALORES_APAGADOS = ('', '0', 'false', 'no', 'off')
REFERENCIA = re.compile(r'^\$\{?([A-Za-z_][A-Za-z0-9_]*)\}?$|^%([A-Za-z_][A-Za-z0-9_]*)%$')
SECRETO = re.compile(r'(TOKEN|SECRET|PASSWORD|PASSWD|API_?KEY|APIKEY|ACCESS_?KEY|PRIVATE_?KEY|CREDENTIAL|AUTHORIZATION|'
                     r'(^|_)PAT$|PAIRING)', re.I)
# Herramientas de un MCP de GitLab que la IA no usa nunca (GATE de GITLAB: no mergea ni aprueba).
PROHIBIDAS_GITLAB = ('merge_merge_request', 'approve_merge_request')
SIN_DESTINO = '(destino que no se pudo leer)'


class Resultado(object):
    def __init__(self, bloque, que, estado, detalle='', arreglo=''):
        self.bloque, self.que, self.estado, self.detalle, self.arreglo = bloque, que, estado, detalle, arreglo

    def como_dict(self):
        return {'bloque': self.bloque, 'que': self.que, 'estado': self.estado, 'detalle': self.detalle,
                'arreglo': self.arreglo}


# --------------------------------------------------------------------------- contacto con el mundo (las pruebas lo cambian)

def ejecutar(cmd, timeout=30):
    """(codigo, salida) de correr un programa; (None, motivo) si no se pudo. Solo stdout (si esta vacio, stderr)."""
    exe = shutil.which(cmd[0])
    if not exe:
        return None, 'no esta en el PATH'
    try:
        r = subprocess.run([exe] + list(cmd[1:]), capture_output=True, text=True, timeout=timeout, encoding='utf-8',
                           errors='replace', stdin=subprocess.DEVNULL)
    except (OSError, subprocess.SubprocessError) as e:
        return None, type(e).__name__
    return r.returncode, ((r.stdout or '').strip() or (r.stderr or '').strip())


def leer_json(ruta):
    """El JSON del archivo, None si no existe, o la excepcion si no se pudo leer."""
    if not os.path.isfile(ruta):
        return None
    try:
        with open(ruta, encoding='utf-8-sig') as h:
            return json.load(h)
    except (OSError, ValueError) as e:
        return e


def leer_env(ruta):
    """Los pares CLAVE=valor de un archivo .env ({} si no existe o no se puede leer)."""
    pares = {}
    try:
        with open(ruta, encoding='utf-8-sig') as h:
            for linea in h:
                linea = linea.strip()
                if not linea or linea.startswith('#') or '=' not in linea:
                    continue
                if linea.startswith('export '):
                    linea = linea[7:].lstrip()
                clave, _, valor = linea.partition('=')
                pares[clave.strip()] = valor.strip().strip('"\'')
    except OSError:
        pass
    return pares


def _home():
    return os.path.expanduser('~')


# --------------------------------------------------------------------------- 1. Herramientas

def _version(texto):
    m = re.search(r'\d+\.\d+(\.\d+)?', texto or '')
    return m.group(0) if m else ((texto or '').splitlines() or ['?'])[0][:40]


def revisar_herramientas():
    b = BLOQUES[0]
    res = []
    v = sys.version_info
    res.append(Resultado(b, 'Python', OK if v >= (3, 8) else HALLAZGO, '%d.%d.%d' % (v.major, v.minor, v.micro),
                         '' if v >= (3, 8) else 'Instala Python 3.8 o mas nuevo (los scripts de bin/ lo piden)'))
    de_ia = 0
    for prog, obligatorio, para in (('git', True, 'todo el flujo'),
                                    ('bash', True, 'el hook pre-commit y los .sh de bin/ (en Windows, Git Bash)'),
                                    ('node', False, 'los MCP corren con Node'),
                                    ('claude', False, 'Claude Code'),
                                    ('gemini', False, 'Gemini CLI')):
        codigo, salida = ejecutar([prog, '--version'])
        if codigo == 0:
            res.append(Resultado(b, prog, OK, _version(salida)))
            de_ia += prog in ('claude', 'gemini')
        elif codigo is None and salida == 'no esta en el PATH':
            res.append(Resultado(b, prog, HALLAZGO if obligatorio else AVISO,
                                 'no esta instalado o no esta en el PATH (sirve para %s)' % para,
                                 'Instalalo y abri una terminal nueva'))
        else:
            res.append(Resultado(b, prog, SIN_DATOS, 'no respondio a --version'))
    if de_ia == 0 and not any(r.que in ('claude', 'gemini') and r.estado == SIN_DATOS for r in res):
        res.append(Resultado(b, 'herramienta de IA', HALLAZGO, 'no hay ni Claude Code ni Gemini CLI',
                             'Instala al menos una (INSTALACION.md)'))
    return res


# --------------------------------------------------------------------------- 2. MCP

def _misma_ruta(a, b):
    n = lambda x: os.path.normcase(os.path.normpath(str(x).replace('/', os.sep)))
    return n(a) == n(b)


def servidores_claude(raiz=RAIZ):
    """(servidores, leidos, errores). Alcances de Claude Code de menor a mayor: usuario, proyecto (.mcp.json) y local
    (los de este proyecto dentro de .claude.json): gana el mas especifico."""
    base = os.environ.get('CLAUDE_CONFIG_DIR') or _home()
    usuario, local, proyecto, leidos, errores = {}, {}, {}, [], []
    config = os.path.join(base, '.claude.json')
    d = leer_json(config)
    if isinstance(d, Exception):
        errores.append('la configuracion de usuario de Claude Code no se pudo leer (%s)' % type(d).__name__)
    elif isinstance(d, dict):
        leidos.append(config)
        usuario.update(d.get('mcpServers') or {})
        for ruta, conf in (d.get('projects') or {}).items():
            if _misma_ruta(ruta, raiz) and isinstance(conf, dict):
                local.update(conf.get('mcpServers') or {})
    d = leer_json(os.path.join(raiz, '.mcp.json'))
    if isinstance(d, Exception):
        errores.append('.mcp.json no se pudo leer (%s)' % type(d).__name__)
    elif isinstance(d, dict):
        leidos.append('.mcp.json')
        proyecto.update(d.get('mcpServers') or {})
    serv = {}
    for alcance in (usuario, proyecto, local):
        serv.update(alcance)
    return serv, leidos, errores


def servidores_gemini(raiz=RAIZ):
    serv, leidos, errores = {}, [], []
    for ruta in (os.path.join(_home(), '.gemini', 'settings.json'), os.path.join(raiz, '.gemini', 'settings.json')):
        d = leer_json(ruta)
        if isinstance(d, Exception):
            errores.append('%s no se pudo leer (%s)' % ('el settings.json de usuario de Gemini' if ruta.startswith(_home())
                                                       and not ruta.startswith(raiz) else '.gemini/settings.json',
                                                       type(d).__name__))
        elif isinstance(d, dict):
            leidos.append(ruta)
            serv.update(d.get('mcpServers') or {})
    return serv, leidos, errores


def es_secreto(nombre):
    return bool(SECRETO.search(str(nombre)))


def herramientas_sin_negar(regex, herramientas):
    """Las `herramientas` que la expresion NO niega (nombre ENTERO, re.fullmatch), o None si no compila."""
    try:
        patron = re.compile(regex)
    except re.error:
        return None
    return [h for h in herramientas if not patron.fullmatch(h)]


def _referencia_o_literal(valor):
    """('ref', variable) si el valor es ${VAR}, %VAR% o $VAR; ('ref-en-texto', variable) si la trae adentro
    (p. ej. "Bearer ${TOKEN}"); ('literal', None) si es un valor escrito."""
    s = str(valor).strip()
    m = REFERENCIA.match(s)
    if m:
        return 'ref', m.group(1) or m.group(2)
    m = re.search(r'\$\{([A-Za-z_][A-Za-z0-9_]*)\}|%([A-Za-z_][A-Za-z0-9_]*)%', s)
    if m:
        return 'ref', m.group(1) or m.group(2)
    return 'literal', None


def revisar_servidor(bloque, herramienta, nombre, conf):
    etiqueta = '%s: %s' % (herramienta, nombre)
    if not isinstance(conf, dict):
        return [Resultado(bloque, etiqueta, SIN_DATOS, 'la entrada del MCP no es un objeto')]
    env = conf.get('env') if isinstance(conf.get('env'), dict) else {}
    headers = conf.get('headers') if isinstance(conf.get('headers'), dict) else {}
    problemas, avisos = [], []
    args = conf.get('args') if isinstance(conf.get('args'), list) else []
    script = next((a for a in args if isinstance(a, str) and a.endswith(('.js', '.mjs', '.cjs'))), None)
    if script and not REFERENCIA.match(script) and not os.path.isfile(script):
        problemas.append(('no existe el programa del MCP (un .js local)', 'Reinstalalo (ver la guia del MCP)'))
    ca = env.get('NODE_EXTRA_CA_CERTS')
    if ca and not REFERENCIA.match(str(ca)) and not os.path.isfile(str(ca)):
        problemas.append(('no existe el certificado de NODE_EXTRA_CA_CERTS', 'Corregi la ruta al .pem de la autoridad interna'))
    for donde, pares in (('env', env), ('encabezado', headers)):
        for clave, valor in pares.items():
            if not es_secreto(clave) or valor in (None, ''):
                continue
            tipo, var = _referencia_o_literal(valor)
            if tipo == 'ref':
                if not os.environ.get(var):
                    problemas.append(('%s %s apunta a la variable %s, que no esta definida' % (donde, clave, var),
                                      'Defini %s (sin mostrarla) y abri una terminal nueva' % var))
            else:
                avisos.append(('%s %s esta escrito en el archivo, no como referencia a una variable' % (donde, clave),
                               'Reemplazalo por "${VARIABLE}": el archivo se copia y se respalda, y el token viaja con el'))
    es_gitlab = any(str(k).upper().startswith('GITLAB_') for k in env) or 'gitlab' in str(nombre).lower()
    if es_gitlab:
        toolsets = [t.strip().lower() for t in str(env.get('GITLAB_TOOLSETS') or '').split(',') if t.strip()]
        if 'all' in toolsets or 'api' in toolsets:
            problemas.append(('GITLAB_TOOLSETS habilita %s: su herramienta de pedidos libres saltea las barreras'
                              % ' y '.join(x for x in ('all', 'api') if x in toolsets),
                              'Deja solo los conjuntos que hacen falta (integracion-gitlab-mcp/00-index.md)'))
        tools = [t.strip() for t in str(env.get('GITLAB_TOOLS') or '').split(',') if t.strip()]
        habilitadas = [h for h in PROHIBIDAS_GITLAB if h in tools]
        if habilitadas:
            problemas.append(('GITLAB_TOOLS habilita %s: la IA no mergea ni aprueba (GATE de GITLAB)' % ', '.join(habilitadas),
                              'Sacalas de GITLAB_TOOLS'))
        if 'GITLAB_DENIED_TOOLS_REGEX' in env:
            faltan = herramientas_sin_negar(str(env.get('GITLAB_DENIED_TOOLS_REGEX') or ''), PROHIBIDAS_GITLAB)
            if faltan is None:
                problemas.append(('GITLAB_DENIED_TOOLS_REGEX no es una expresion regular valida',
                                  'Corregila: sin ella no estan negados el merge ni la aprobacion'))
            elif faltan:
                problemas.append(('GITLAB_DENIED_TOOLS_REGEX no niega %s' % ' ni '.join(faltan),
                                  'Agregalas a la expresion (se prueba el nombre entero de cada herramienta)'))
        if not env.get('GITLAB_PERMISSION_MODE') and not headers:
            avisos.append(('no declara GITLAB_PERMISSION_MODE', 'Ponele readonly si es de lectura (integracion-gitlab-mcp)'))
    if conf.get('trust') is True:
        avisos.append(('tiene trust=true: Gemini no pide confirmacion antes de usar sus herramientas',
                       'Saca trust o ponelo en false'))
    res = [Resultado(bloque, etiqueta, HALLAZGO, d, a) for d, a in problemas]
    res += [Resultado(bloque, etiqueta, AVISO, d, a) for d, a in avisos]
    return res or [Resultado(bloque, etiqueta, OK, 'sin secretos escritos ni referencias rotas')]


def revisar_mcp(herramienta, instalada, servidores, leidos, errores):
    b = BLOQUES[1]
    if not instalada:
        return [Resultado(b, herramienta, SALTEADO, 'no esta instalada')]
    res = [Resultado(b, herramienta, SIN_DATOS, e) for e in errores]
    if not leidos:
        if not errores:
            res.append(Resultado(b, herramienta, AVISO, 'no encontre ninguna configuracion de MCP',
                                 'Si vas a usar el tablero o GitLab por MCP: integracion-azure-mcp/ e integracion-gitlab-mcp/'))
        return res
    if not servidores:
        res.append(Resultado(b, herramienta, OK, 'sin servidores MCP configurados'))
    for nombre in sorted(servidores):
        res.extend(_guardado(b, '%s: %s' % (herramienta, nombre), revisar_servidor, b, herramienta, nombre, servidores[nombre]))
    return res


def comparar_herramientas(claude, gemini):
    res = []
    for nombre in sorted(set(claude) & set(gemini)):
        a, b = claude.get(nombre), gemini.get(nombre)
        if not isinstance(a, dict) or not isinstance(b, dict):
            continue
        ea = a.get('env') if isinstance(a.get('env'), dict) else {}
        eb = b.get('env') if isinstance(b.get('env'), dict) else {}
        distintas = sorted(k for k in set(ea) | set(eb) if not es_secreto(k) and str(ea.get(k, '')) != str(eb.get(k, '')))
        if distintas:
            res.append(Resultado(BLOQUES[1], 'Claude y Gemini: ' + nombre, AVISO,
                                 'configurado distinto en las dos herramientas (%s)' % ', '.join(distintas),
                                 'Igualalos: la IA no tiene que ver cosas distintas segun la herramienta'))
    return res


# --------------------------------------------------------------------------- 3. A donde van los pedidos

def _host(valor):
    """Solo el host de una URL o de un proxy. NUNCA usuario ni clave. Si no se puede separar con certeza, un texto fijo."""
    resto = str(valor).strip()
    con_esquema = '://' in resto
    if con_esquema:
        resto = resto.split('://', 1)[1]
    resto = re.split(r'[/?#]', resto, maxsplit=1)[0]   # un @ despues de la ruta o la consulta no separa usuario de host
    if not con_esquema and '@' not in resto and ':' in resto:
        return SIN_DESTINO                            # "usuario:12345" no se distingue de "host:puerto"
    resto = resto.rsplit('@', 1)[-1]
    if resto.startswith('['):
        fin = resto.find(']')
        return resto[1:fin] if fin > 1 else SIN_DESTINO
    if ':' in resto:
        host, _, puerto = resto.rpartition(':')
        if not puerto.isdigit() or ':' in host:
            return SIN_DESTINO
        resto = host
    return resto if resto and re.fullmatch(r'[A-Za-z0-9._-]+', resto) else SIN_DESTINO


def _activa(var, valor):
    if valor is None or not str(valor).strip():
        return False
    if var.upper().startswith('CLAUDE_CODE_USE_'):
        return str(valor).strip().lower() not in VALORES_APAGADOS
    return True


def revisar_destino(raiz=RAIZ):
    b = BLOQUES[2]
    vistas, desvios, proxys = set(), [], []

    def anotar(donde, var, valor):
        if (var in VARIABLES_DE_DESVIO or var in VARIABLES_DE_PROXY) and _activa(var, valor):
            clave = (donde, var.upper())
            if clave in vistas:                  # en Windows HTTPS_PROXY y https_proxy son la misma
                return
            vistas.add(clave)
            (proxys if var in VARIABLES_DE_PROXY else desvios).append((donde, var, str(valor)))

    for var in VARIABLES_DE_DESVIO + VARIABLES_DE_PROXY:
        anotar('el entorno', var, os.environ.get(var))
    base = os.environ.get('CLAUDE_CONFIG_DIR') or os.path.join(_home(), '.claude')
    for etiqueta, ruta in (('el settings.json de usuario de Claude Code', os.path.join(base, 'settings.json')),
                           ('.claude/settings.json', os.path.join(raiz, '.claude', 'settings.json')),
                           ('.claude/settings.local.json', os.path.join(raiz, '.claude', 'settings.local.json'))):
        d = leer_json(ruta)
        if isinstance(d, dict) and isinstance(d.get('env'), dict):
            for var, v in d['env'].items():
                anotar(etiqueta, var, v)
    for etiqueta, ruta in (('el .env de usuario de Gemini', os.path.join(_home(), '.gemini', '.env')),
                           ('.gemini/.env', os.path.join(raiz, '.gemini', '.env'))):
        for var, v in leer_env(ruta).items():
            anotar(etiqueta, var, v)
    res = []
    for donde, var, v in desvios:
        destino = _host(v) if var.endswith('_URL') else 'activado'
        res.append(Resultado(b, var, HALLAZGO, 'en %s: los pedidos de la IA van a %s, no directo al proveedor; lo que pasa '
                                               'por ahi ve el codigo y lo que se lee del Cerebro' % (donde, destino),
                             'Si no es un intermediario aprobado por la organizacion, sacalo'))
    for donde, var, v in proxys:
        res.append(Resultado(b, var, AVISO, 'en %s: hay un proxy de salida (%s); en una red corporativa es lo normal, pero '
                                            've todo lo que manda la IA' % (donde, _host(v)),
                             'Confirma que es el proxy de la organizacion y no uno ajeno'))
    return res or [Resultado(b, 'Destino', OK, 'ninguna variable ni setting desvia los pedidos: van directo al proveedor')]


# --------------------------------------------------------------------------- armado

def _guardado(bloque, que, funcion, *args):
    """Corre un chequeo; si se rompe por dentro es SIN DATOS (no pudo mirar), nunca HALLAZGO. Solo el TIPO de la
    excepcion: su mensaje podria traer un valor."""
    try:
        return funcion(*args)
    except Exception as e:  # noqa: BLE001
        return [Resultado(bloque, que, SIN_DATOS, 'no se pudo revisar (fallo interno: %s)' % type(e).__name__)]


def revisar_todo(raiz=RAIZ):
    res = _guardado(BLOQUES[0], 'Herramientas', revisar_herramientas)
    instalada = dict((r.que, r.estado == OK) for r in res if r.que in ('claude', 'gemini'))
    try:
        sc, lc, ec = servidores_claude(raiz)
    except Exception as e:  # noqa: BLE001
        sc, lc, ec = {}, [], ['no se pudo leer (%s)' % type(e).__name__]
    try:
        sg, lg, eg = servidores_gemini(raiz)
    except Exception as e:  # noqa: BLE001
        sg, lg, eg = {}, [], ['no se pudo leer (%s)' % type(e).__name__]
    res += _guardado(BLOQUES[1], 'MCP de Claude Code', revisar_mcp, 'Claude Code', instalada.get('claude', False) or bool(lc),
                     sc, lc, ec)
    res += _guardado(BLOQUES[1], 'MCP de Gemini CLI', revisar_mcp, 'Gemini CLI', instalada.get('gemini', False) or bool(lg),
                     sg, lg, eg)
    if lc and lg:
        res += _guardado(BLOQUES[1], 'Claude y Gemini', comparar_herramientas, sc, sg)
    res += _guardado(BLOQUES[2], 'Destino', revisar_destino, raiz)
    return res


def codigo_de_salida(resultados):
    estados = set(r.estado for r in resultados)
    return 1 if HALLAZGO in estados else (2 if SIN_DATOS in estados else 0)


def contar(resultados):
    return dict((e, sum(1 for r in resultados if r.estado == e)) for e in (OK, AVISO, HALLAZGO, SIN_DATOS, SALTEADO))


def texto(resultados):
    lineas = ['Verificador de la maquina (solo lectura: no cambia nada y no muestra secretos)', '']
    for bloque in BLOQUES:
        propios = [r for r in resultados if r.bloque == bloque]
        if not propios:
            continue
        lineas.append(bloque)
        for r in propios:
            lineas.append('  %-10s %s%s' % (r.estado, r.que, (' -- ' + r.detalle) if r.detalle else ''))
            if r.arreglo and r.estado in (HALLAZGO, AVISO, SIN_DATOS):
                lineas.append('  %-10s -> %s' % ('', r.arreglo))
        lineas.append('')
    n = contar(resultados)
    lineas.append('Resumen: %d OK, %d aviso(s), %d hallazgo(s), %d sin datos, %d salteado(s)'
                  % (n[OK], n[AVISO], n[HALLAZGO], n[SIN_DATOS], n[SALTEADO]))
    lineas.append({0: 'Todo en orden (los avisos no frenan).',
                   1: 'Hay algo roto: arreglalo con lo que dice cada flecha y volve a correr bin/verificar-maquina.py.',
                   2: 'Algo no se pudo mirar: eso NO es un OK. Revisa los SIN DATOS.'}[codigo_de_salida(resultados)])
    lineas.append('Lo que este script NO mira: la red ni si un token sirve (verificar-sello.py, auditar-gitlab.py), el repo '
                  '(instalar.py), la salud del proyecto (el Doctor).')
    return '\n'.join(lineas)


def _main(argv=None):
    try:
        sys.stdout.reconfigure(errors='backslashreplace')
    except (AttributeError, ValueError):
        pass
    p = argparse.ArgumentParser(prog='verificar-maquina', description='Revisa que la maquina este lista. Solo lectura.')
    p.add_argument('--json', action='store_true', help='el resultado como JSON')
    a = p.parse_args(argv)
    resultados = revisar_todo()
    if a.json:
        print(json.dumps({'codigo': codigo_de_salida(resultados), 'resumen': contar(resultados),
                          'resultados': [r.como_dict() for r in resultados]}, ensure_ascii=True, indent=1))
    else:
        print(texto(resultados))
    return codigo_de_salida(resultados)


def main(argv=None):
    """Cualquier excepcion que se escape sale con 2 (SIN DATOS), nunca con el 1 de "hay algo roto"."""
    try:
        return _main(argv)
    except SystemExit:
        raise
    except Exception as e:  # noqa: BLE001
        print('SIN DATOS -- el verificador fallo por dentro (%s) y no pudo terminar. Eso NO es un OK.' % type(e).__name__)
        return 2


if __name__ == '__main__':
    sys.exit(main())
