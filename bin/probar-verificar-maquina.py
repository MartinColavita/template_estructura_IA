#!/usr/bin/env python3
"""Prueba SIN RED de bin/verificar-maquina.py (M-114): se reemplazan los puntos de contacto (programas, archivos de
configuracion, variables) por datos de mentira y se mira cada estado. Nunca lee la configuracion real de la persona: HOME,
CLAUDE_CONFIG_DIR y la raiz apuntan a carpetas temporales.
Se corre:  python -B bin/probar-verificar-maquina.py   -> OK o FALLA, con el detalle de cada caso."""

import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(AQUI, 'verificar-maquina.py')
CASOS = []


def caso(nombre, ok, detalle=''):
    CASOS.append(bool(ok))
    print('  %s %s%s' % ('ok  ' if ok else 'FALLA', nombre, ('  -- ' + str(detalle)) if (detalle and not ok) else ''))


def cargar():
    spec = importlib.util.spec_from_file_location('verificar_maquina', SCRIPT)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def escribir(ruta, datos):
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    with open(ruta, 'w', encoding='utf-8') as h:
        h.write(datos if isinstance(datos, str) else json.dumps(datos))


def estados(res, que=None):
    return [r.estado for r in res if que is None or que in r.que]


def main():
    m = cargar()
    tmp = tempfile.mkdtemp(prefix='probar-maquina-')
    guardado_env = dict(os.environ)
    try:
        casa, raiz = os.path.join(tmp, 'casa'), os.path.join(tmp, 'repo')
        os.makedirs(casa)
        os.makedirs(raiz)
        for k in list(os.environ):
            if k.upper() in ('HOME', 'USERPROFILE', 'CLAUDE_CONFIG_DIR') or k in m.VARIABLES_DE_DESVIO + m.VARIABLES_DE_PROXY:
                del os.environ[k]
        os.environ['HOME'] = os.environ['USERPROFILE'] = casa
        m._home = lambda: casa

        print('== 1. herramientas')
        instaladas = {'git': (0, 'git version 2.45.1'), 'bash': (0, 'GNU bash, version 5.2.26'), 'node': (0, 'v24.19.0'),
                      'claude': (0, '2.1.345 (Claude Code)'), 'gemini': (None, 'no esta en el PATH')}
        m.ejecutar = lambda cmd, timeout=30: instaladas[cmd[0]]
        r = m.revisar_herramientas()
        caso('instaladas: OK con su version; una herramienta de IA opcional que falta es AVISO',
             estados(r, 'git') == ['OK'] and estados(r, 'gemini') == ['AVISO'] and 'herramienta de IA' not in [x.que for x in r])
        instaladas['bash'] = (None, 'no esta en el PATH')
        caso('falta bash (obligatoria): HALLAZGO', estados(m.revisar_herramientas(), 'bash') == ['HALLAZGO'])
        instaladas['bash'] = (0, 'x 5.2')
        instaladas['claude'] = (None, 'no esta en el PATH')
        caso('sin ninguna herramienta de IA: HALLAZGO', 'HALLAZGO' in estados(m.revisar_herramientas(), 'herramienta de IA'))
        instaladas['claude'] = (3, 'boom')
        caso('una herramienta que no responde: SIN DATOS (no OK) y no se acusa falta de IA',
             estados(m.revisar_herramientas(), 'claude') == ['SIN DATOS']
             and 'herramienta de IA' not in [x.que for x in m.revisar_herramientas()])
        instaladas['claude'] = (0, '2.1')

        print('== 2. MCP')
        os.environ['TOKEN_DEFINIDO'] = 'valor-secreto-123456'
        conf_claude = {'mcpServers': {
            'bien': {'command': 'npx', 'env': {'GITLAB_PERSONAL_ACCESS_TOKEN': '${TOKEN_DEFINIDO}', 'GITLAB_PERMISSION_MODE': 'readonly'}},
            'literal': {'command': 'npx', 'env': {'AZURE_DEVOPS_PAT': 'abcdefghijklmnopqrstuvwxyz0123456789abcdefghijklmnop'}},
            'rota': {'command': 'npx', 'env': {'API_KEY': '${NO_EXISTE_ESTA_VARIABLE}'}},
            'encabezado': {'type': 'http', 'url': 'https://x', 'headers': {'Authorization': 'Bearer ${NO_EXISTE_TAMPOCO}'}},
            'merge': {'command': 'npx', 'env': {'GITLAB_PERMISSION_MODE': 'modify', 'GITLAB_TOOLS': 'create_merge_request,merge_merge_request'}},
            'regex': {'command': 'npx', 'env': {'GITLAB_PERMISSION_MODE': 'modify',
                                                'GITLAB_DENIED_TOOLS_REGEX': '^(unapprove_merge_request|merge_merge_request)$'}},
            'regex-rota': {'command': 'npx', 'env': {'GITLAB_PERMISSION_MODE': 'modify', 'GITLAB_DENIED_TOOLS_REGEX': '(['}},
            'todo': {'command': 'npx', 'env': {'GITLAB_PERMISSION_MODE': 'readonly', 'GITLAB_TOOLSETS': 'core,all'}},
            'programa': {'command': 'node', 'args': [os.path.join(tmp, 'no-existe.js')]},
            'confiado': {'command': 'npx', 'trust': True},
        }}
        escribir(os.path.join(casa, '.claude.json'), conf_claude)
        sc, lc, ec = m.servidores_claude(raiz)
        res = m.revisar_mcp('Claude Code', True, sc, lc, ec)
        por = lambda n: [x for x in res if x.que == 'Claude Code: ' + n]
        caso('secreto como referencia a una variable definida: OK', estados(por('bien')) == ['OK'], [x.detalle for x in por('bien')])
        caso('secreto escrito en el archivo: AVISO, y el texto no muestra el valor',
             estados(por('literal')) == ['AVISO'] and 'abcdefghij' not in json.dumps([x.como_dict() for x in res]))
        caso('referencia a una variable que no existe: HALLAZGO (env y encabezado)',
             estados(por('rota')) == ['HALLAZGO'] and estados(por('encabezado')) == ['HALLAZGO'])
        caso('GitLab con merge_merge_request en GITLAB_TOOLS: HALLAZGO (GATE de GITLAB)', 'HALLAZGO' in estados(por('merge')))
        caso('la regex con "unapprove_merge_request" NO niega approve_merge_request (fullmatch): HALLAZGO',
             any('approve_merge_request' in x.detalle and x.estado == 'HALLAZGO' for x in por('regex')),
             [x.detalle for x in por('regex')])
        caso('una regex que no compila: HALLAZGO', 'HALLAZGO' in estados(por('regex-rota')))
        caso('GITLAB_TOOLSETS con all: HALLAZGO', 'HALLAZGO' in estados(por('todo')))
        caso('el programa .js del MCP que no existe: HALLAZGO', 'HALLAZGO' in estados(por('programa')))
        caso('trust=true: AVISO', estados(por('confiado')) == ['AVISO'])
        caso('herramientas_sin_negar: nombre entero', m.herramientas_sin_negar('approve_merge_request', ['approve_merge_request', 'unapprove_merge_request']) == ['unapprove_merge_request'])
        escribir(os.path.join(raiz, '.mcp.json'), {'mcpServers': {'bien': {'command': 'npx', 'env': {'X': '1'}}}})
        sc, lc, ec = m.servidores_claude(raiz)
        caso('el .mcp.json del proyecto pisa al de usuario (alcance mas especifico)', sc['bien']['env'] == {'X': '1'})
        escribir(os.path.join(raiz, '.mcp.json'), '{ roto')
        sc, lc, ec = m.servidores_claude(raiz)
        caso('un .mcp.json que no es JSON: SIN DATOS de ese archivo', estados(m.revisar_mcp('Claude Code', True, sc, lc, ec)).count('SIN DATOS') == 1)
        os.remove(os.path.join(raiz, '.mcp.json'))
        caso('herramienta no instalada y sin configuracion: SALTEADO', estados(m.revisar_mcp('Gemini CLI', False, {}, [], [])) == ['SALTEADO'])
        caso('instalada y sin ninguna configuracion de MCP: AVISO, no SIN DATOS', estados(m.revisar_mcp('Gemini CLI', True, {}, [], [])) == ['AVISO'])
        dif = m.comparar_herramientas({'g': {'env': {'GITLAB_API_URL': 'a', 'GITLAB_TOKEN': 'x'}}},
                                      {'g': {'env': {'GITLAB_API_URL': 'b', 'GITLAB_TOKEN': 'y'}}})
        caso('el mismo MCP distinto en Claude y en Gemini: AVISO que nombra la variable, y no compara secretos',
             len(dif) == 1 and 'GITLAB_API_URL' in dif[0].detalle and 'GITLAB_TOKEN' not in dif[0].detalle, [d.detalle for d in dif])

        print('== 3. a donde van los pedidos')
        caso('_host: sin usuario ni clave en ningun formato', all(m._host(v) == 'proxy.example' for v in (
            'http://usuario:clave@proxy.example:8080', 'usuario:clave@proxy.example:8080', 'https://proxy.example/x?t=a@b',
            'proxy.example')), [m._host(v) for v in ('http://usuario:clave@proxy.example:8080', 'usuario:clave@proxy.example:8080')])
        caso('_host: "usuario:12345" sin esquema ni @ no se muestra', m._host('usuario:12345') == m.SIN_DESTINO)
        caso('_host: lo que no se entiende no se repite', m._host('http://ho st/') == m.SIN_DESTINO and m._host('') == m.SIN_DESTINO)
        caso('sin variables: OK', estados(m.revisar_destino(raiz)) == ['OK'])
        os.environ['https_proxy'] = 'http://yo:miclave@proxy.example:3128'
        d = m.revisar_destino(raiz)
        caso('un proxy (en minusculas tambien): AVISO con el host y sin usuario ni clave',
             estados(d) == ['AVISO'] and 'proxy.example' in d[0].detalle and 'miclave' not in d[0].detalle and 'yo:' not in d[0].detalle)
        del os.environ['https_proxy']
        os.environ['CLAUDE_CODE_USE_BEDROCK'] = '0'
        caso('CLAUDE_CODE_USE_BEDROCK=0 esta apagada: OK', estados(m.revisar_destino(raiz)) == ['OK'])
        os.environ['CLAUDE_CODE_USE_BEDROCK'] = '1'
        caso('CLAUDE_CODE_USE_BEDROCK=1: HALLAZGO', estados(m.revisar_destino(raiz)) == ['HALLAZGO'])
        del os.environ['CLAUDE_CODE_USE_BEDROCK']
        escribir(os.path.join(raiz, '.claude', 'settings.local.json'), {'env': {'ANTHROPIC_BASE_URL': 'http://u:p@intermediario.example:9000'}})
        d = m.revisar_destino(raiz)
        caso('ANTHROPIC_BASE_URL en un settings: HALLAZGO con el host, sin la clave',
             estados(d) == ['HALLAZGO'] and 'intermediario.example' in d[0].detalle and 'u:p' not in d[0].detalle)
        os.remove(os.path.join(raiz, '.claude', 'settings.local.json'))
        escribir(os.path.join(casa, '.gemini', '.env'), 'export GOOGLE_GEMINI_BASE_URL="https://otro.example"\n')
        caso('el .env de usuario de Gemini tambien cuenta', estados(m.revisar_destino(raiz)) == ['HALLAZGO'])
        os.remove(os.path.join(casa, '.gemini', '.env'))

        print('== el armado y la salida')
        def explota(*a):
            raise RuntimeError('valor-secreto-123456')
        r = m._guardado('b', 'x', explota)
        caso('un chequeo que explota: SIN DATOS con el TIPO, sin el mensaje (podria traer un valor)',
             r[0].estado == 'SIN DATOS' and 'RuntimeError' in r[0].detalle and 'valor-secreto' not in r[0].detalle)
        R = m.Resultado
        caso('codigo: HALLAZGO gana; SIN DATOS sin HALLAZGO es 2; AVISO y SALTEADO no cambian el 0',
             m.codigo_de_salida([R('b', 'x', 'HALLAZGO'), R('b', 'y', 'SIN DATOS')]) == 1
             and m.codigo_de_salida([R('b', 'x', 'OK'), R('b', 'y', 'SIN DATOS')]) == 2
             and m.codigo_de_salida([R('b', 'x', 'OK'), R('b', 'y', 'AVISO'), R('b', 'z', 'SALTEADO')]) == 0)
        real = m.revisar_herramientas
        m.revisar_todo = lambda raiz=None: (_ for _ in ()).throw(KeyError('x'))
        caso('una excepcion que se escapa: sale 2 (SIN DATOS), nunca 1', m.main([]) == 2)
        m.revisar_herramientas = real
        p = subprocess.run([sys.executable, '-I', SCRIPT, '--json'], capture_output=True, text=True, encoding='utf-8',
                           errors='replace', timeout=300, env=dict(os.environ, HOME=casa, USERPROFILE=casa, CLAUDE_CONFIG_DIR=casa))
        try:
            j = json.loads(p.stdout)
        except ValueError:
            j = {}
        caso('proceso real con --json: un codigo 0/1/2 coherente con sus resultados y sin el token de prueba en la salida',
             p.returncode in (0, 1, 2) and j.get('codigo') == p.returncode and 'valor-secreto-123456' not in p.stdout
             and 'abcdefghijklmnop' not in p.stdout, (p.returncode, p.stdout[-300:], p.stderr[-300:]))
        with open(SCRIPT, 'rb') as h:
            caso('verificar-maquina.py es ASCII puro', all(b < 128 for b in h.read()))
    finally:
        os.environ.clear()
        os.environ.update(guardado_env)
        shutil.rmtree(tmp, ignore_errors=True)
    fallas = CASOS.count(False)
    print()
    print('%s -- %d de %d casos dieron lo esperado.' % ('OK' if not fallas else 'FALLA', len(CASOS) - fallas, len(CASOS)))
    return 1 if fallas else 0


if __name__ == '__main__':
    sys.exit(main())
