#!/usr/bin/env python3
"""Prueba de bin/vista-arquitectura.py sobre un Cerebro plantado en una carpeta TEMPORAL y sobre el del template.
Se corre:  python -B bin/probar-vista-arquitectura.py   -> OK o FALLA, con el detalle de cada caso."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _prueba  # noqa: E402  -- M-085: el primer caso lanza `python -I`; el resto corre en este proceso

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ_REPO = os.path.dirname(AQUI)
SCRIPT = os.path.join(AQUI, 'vista-arquitectura.py')
ESPERADOS = []

CAB_CTX = ('| Actor o sistema externo | Tipo (persona, sistema propio, sistema de terceros) | Qu\u00e9 hace con el sistema | '
           'C\u00f3mo se conecta | Fuente (`DEC`, ficha o `archivo:l\u00ednea`) | Estado |\n|---|---|---|---|---|---|\n')
MOLDE_CTX = ('| `<rol de usuario>` | persona | `<para qu\u00e9 lo usa>` | `<navegador, app>` | `<ficha funcional>` o '
             '`\u26a0 supuesto` | `\u26a0 a confirmar` |\n')
OPERADOR = '| Operador de mesa | persona | carga pedidos | navegador | `funcional/flujo-pedidos.md` | confirmado |\n'
FACTURACION = ('| Sistema de facturaci\u00f3n | sistema de terceros | recibe las facturas | HTTPS | `\u26a0 supuesto` | '
               '`\u26a0 a confirmar` |\n')
CAB_CONT = ('| Contenedor | Tecnolog\u00eda (la fija `DEC-003`) | Responsabilidad | Habla con | Protocolo | Repositorio (en '
            '`back/`, `front/` o `infra/`) | Fuente (`DEC`, ficha o `archivo:l\u00ednea`) | Estado |\n'
            '|---|---|---|---|---|---|---|---|\n')
MOLDE_CONT = ('| `<la API>` | `<stack>` | `<qu\u00e9 hace>` | `<la base>` | `<HTTPS, SQL>` | `<back/nombre-del-repo>` | '
              '`DEC-003` o `\u26a0 supuesto` | `\u26a0 a confirmar` |\n')
WEB = '| Aplicaci\u00f3n web | stack del front | las pantallas | API de pedidos | HTTPS | `front/app-web` | `DEC-003` | confirmado |\n'
API = '| API de pedidos | stack del back | las reglas | Base de pedidos | HTTPS | `back/api-pedidos` | `DEC-003` | confirmado |\n'
BASE = '| Base de pedidos | motor | guarda los pedidos | \u2014 | SQL | `infra/infra-pedidos` | `DEC-007` | confirmado |\n'
DIAGRAMA = ('```mermaid\nflowchart LR\n  subgraph sistema["El sistema"]\n'
            '    web["Aplicaci\u00f3n web"] -->|usa| api["API de pedidos"]\n'
            '    api --> base[("Base de pedidos")]\n  end\n'
            '  operador["Operador de mesa"] --> web\n'
            '  api -- factura --> fact["Sistema de facturaci\u00f3n"]\n```\n')
DIAGRAMA_C4 = ('```mermaid\nC4Container\n    title Contenedores de la aplicacion\n'
               '    Person(operador, "Operador de mesa", "carga pedidos")\n'
               '    System_Boundary(app, "La aplicacion") {\n'
               '        Container(web, "Aplicaci\u00f3n web", "front", "pantallas")\n'
               '        Container(api, "API de pedidos", "back", "reglas")\n'
               '        ContainerDb(base, "Base de pedidos", "motor", "guarda")\n    }\n'
               '    System_Ext(fact, "Sistema de facturaci\u00f3n", "factura")\n'
               '    Rel(operador, web, "usa", "HTTPS")\n    Rel(api, fact, "factura", "HTTPS")\n```\n')
DIAGRAMA_MOLDE = ('```mermaid\nflowchart LR\n  usuario["rol de usuario"] --> web["la aplicaci\u00f3n web"]\n'
                  '  web --> api["la API"]\n  api --> base[("la base")]\n```\n')


def vista(ctx=OPERADOR + FACTURACION, cont=WEB + API + BASE, diagrama=DIAGRAMA):
    return ('---\nid: vista-c4\n---\n\n# Vista C4\n\n> Nace vac\u00eda, con una fila de molde entre `<...>`.\n\n'
            '## Contexto: qui\u00e9n usa el sistema\n\n' + CAB_CTX + MOLDE_CTX + ctx +
            '\n## Contenedores: las piezas que se despliegan\n\n' + CAB_CONT + MOLDE_CONT + cont +
            '\n## Diagrama\n\n' + diagrama)


DEC_PEND = ('# Decisiones\n\n## DEC-001 \u2014 El c\u00f3digo no vive ac\u00e1\n\n**Estado:** Confirmado (viene con el template)\n\n'
            '## DEC-002 \u2014 M\u00f3dulos con capas\n\n**Estado:** **Confirmado (2026-11-02).**\n\n'
            '## DEC-003 \u2014 Stack\n\n**Estado:** \u26a0 **A definir por el equipo.**\n\n'
            '## DEC-007 \u2014 Infraestructura\n\n**Estado:** \u26a0 **A decidir: propuesta del template.**\n')
DEC_OK = DEC_PEND.replace('\u26a0 **A definir por el equipo.**', 'Confirmado (2026-11-20).').replace(
    '\u26a0 **A decidir: propuesta del template.**', 'Confirmado (2026-11-21).')
ESQ_VACIO = ('# Esqueletos\n\n## 1. Contexto y objetivos t\u00e9cnicos\n\n<completar: qu\u00e9 se va a\nconstruir, con qu\u00e9 restricciones.>\n\n'
             '### Repositorios objetivo\n\n| Repositorio | Carpeta |\n|---|---|\n| `<repo-back>` | `back/<repo-back>` |\n\n'
             '## 3. Esqueleto del back\n\n### Convenciones de c\u00f3digo\n\n- \u26a0 **C8:** <anotaciones permitidas y\n  prohibidas>\n\n'
             '## 4. Entornos\n\n<completar>\n')
ESQ_OK = ESQ_VACIO.replace('<completar: qu\u00e9 se va a\nconstruir, con qu\u00e9 restricciones.>', 'Un sistema de pedidos para la mesa de atenci\u00f3n.').replace(
    '- \u26a0 **C8:** <anotaciones permitidas y\n  prohibidas>', '- **C8:** inyecci\u00f3n por constructor; sin anotaciones m\u00e1gicas.')
INFRA_VACIA = ('# Infraestructura\n\n## Vista de despliegue\n\n| Elemento | Tipo | Tecnolog\u00eda | Fuente | Estado |\n'
               '|---|---|---|---|---|\n| `<app>` | `<contenedor>` | `<completar>` | `<DEC>` | `\u26a0 supuesto` |\n')
INFRA_OK = INFRA_VACIA + '| API de pedidos | contenedor | servicio administrado | `DEC-007` | confirmado |\n'
DEUDA_VACIA = ('# Deuda\n\n## Abiertas\n\n| # | Qu\u00e9 | D\u00f3nde | Por qu\u00e9 se acept\u00f3 |\n|---|---|---|---|\n'
               '| DT-001 | <qu\u00e9 est\u00e1 mal> | `<modulo>/...` | <la raz\u00f3n> |\n')
DEUDA_OK = DEUDA_VACIA + '| DT-002 | sin reintentos al facturar | `back/api-pedidos` | plazo de la primera entrega |\n'
TABLA_SIMPLE = '# {t}\n\n| Qu\u00e9 | Detalle |\n|---|---|\n| {f} | dato cargado |\n'


def caso(nombre, ok, detalle=''):
    ESPERADOS.append((nombre, bool(ok), detalle))
    print('  %s %s%s' % ('ok  ' if ok else 'FALLA', nombre, ('  -- ' + str(detalle)) if (detalle and not ok) else ''))


def correr(*args):
    rc, o, e = _prueba.lanzar(SCRIPT, args, env=None)
    return rc, o + e


def escribir(ruta, texto):
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    with open(ruta, 'wb') as h:
        h.write(texto.encode('utf-8'))


def cerebro(raiz, modulo='modulo-a', vista_c4=None, decisiones=DEC_PEND, esqueleto=ESQ_VACIO, infra=INFRA_VACIA,
            deuda=DEUDA_VACIA, extra=None):
    """Un Cerebro plantado: <raiz>/cerebro-digital/<modulo>/... Devuelve la raiz."""
    m = os.path.join(raiz, 'cerebro-digital', modulo)
    escribir(os.path.join(m, 'arquitectura', 'index.md'), '# Arquitectura\n')
    if vista_c4 is not None:
        escribir(os.path.join(m, 'arquitectura', 'vista-c4.md'), vista_c4)
    for rel, texto in (('arquitectura/decisiones.md', decisiones), ('arquitectura/esqueleto-proyectos.md', esqueleto),
                       ('arquitectura/infraestructura.md', infra), ('aplicacion/deuda.md', deuda)):
        if texto is not None:
            escribir(os.path.join(m, *rel.split('/')), texto)
    for rel, texto in (extra or {}).items():
        escribir(os.path.join(m, *rel.split('/')), texto)
    return raiz


def nuevo(tmp, nombre, **kw):
    return cerebro(os.path.join(tmp, nombre), **kw)


def con_json(*args):
    rc, out = correr(*(list(args) + ['--json']))
    try:
        return rc, json.loads(out), out
    except ValueError:
        return rc, {}, out


def arc(j, numero):
    for s in j.get('arc42', []):
        if s.get('numero') == numero:
            return s
    return {}


def fotografia(raiz):
    res = []
    for d, _, archivos in os.walk(raiz):
        for a in archivos:
            p = os.path.join(d, a)
            st = os.stat(p)
            res.append((os.path.relpath(p, raiz), st.st_size, st.st_mtime))
    return sorted(res)


def main():
    print('== vista-arquitectura')
    tmp = tempfile.mkdtemp(prefix='probar-vista-arq-')

    # ---- el template recien clonado
    rc, j, out = con_json('--raiz', RAIZ_REPO, '--modulo', 'modulo-ejemplo')
    caso('el template recien clonado: SIN DATOS (2), nunca OK', rc == 2 and j.get('estado') == 'SIN DATOS', out[:400])
    caso('el template: ninguna seccion de arc42 de la vista C4 sale cargada (3 y 5 vacias)',
         arc(j, 3).get('estado') == 'vacia' and arc(j, 5).get('estado') == 'vacia', [arc(j, 3), arc(j, 5)])
    caso('el template: introduccion (1) y conceptos transversales (8) vacias (el molde <completar: ...> ocupa dos lineas)',
         arc(j, 1).get('estado') == 'vacia' and arc(j, 8).get('estado') == 'vacia', [arc(j, 1), arc(j, 8)])
    caso('el template: ejecucion (6), calidad (10) y glosario (12) no tienen ficha y dicen donde se propone',
         all(arc(j, n).get('estado') == 'sin ficha' and arc(j, n).get('donde') for n in (6, 10, 12)),
         [arc(j, n) for n in (6, 10, 12)])
    caso('el template: decisiones (9) vacia (solo las DEC que trae el template, sin las del ecosistema y del proceso)',
         arc(j, 9).get('estado') == 'vacia' and 'template' in arc(j, 9).get('detalle', ''), arc(j, 9))
    rc, out = correr('--raiz', RAIZ_REPO)
    caso('sin --modulo, en el template va al unico modulo y da SIN DATOS (2)', rc == 2 and 'modulo-ejemplo' in out, out[:300])

    # ---- lo que falta para empezar
    r = nuevo(tmp, 'sin-vista')
    rc, j, out = con_json('--raiz', r)
    caso('sin vista-c4.md: SIN DATOS (2), y la seccion 3 de arc42 es "sin ficha"',
         rc == 2 and arc(j, 3).get('estado') == 'sin ficha', out[:400])
    r = nuevo(tmp, 'solo-molde', vista_c4=vista(ctx='', cont='', diagrama=DIAGRAMA_MOLDE))
    rc, out = correr('--raiz', r)
    caso('vista con solo las filas de molde: SIN DATOS (2), no HALLAZGO por el diagrama de molde',
         rc == 2 and 'SIN DATOS' in out.splitlines()[0], out[:500])
    r = nuevo(tmp, 'solo-contexto', vista_c4=vista(cont='', diagrama=''))
    rc, out = correr('--raiz', r)
    caso('contexto cargado y contenedores solo con el molde: SIN DATOS (2)', rc == 2, out[:500])
    rc, out = correr('--raiz', os.path.join(tmp, 'no-existe'))
    caso('una raiz sin cerebro-digital/: SIN DATOS (2)', rc == 2 and 'SIN DATOS' in out, out[:300])

    # ---- la vista cargada y coherente
    r = nuevo(tmp, 'ok', vista_c4=vista())
    antes = fotografia(r)
    rc, out = correr('--raiz', r)
    caso('C4 cargada y coherente (flowchart con subgraph y etiquetas en las flechas): OK (0)',
         rc == 0 and out.startswith('VISTA DE ARQUITECTURA -- OK'), out[:900])
    caso('cuenta las filas cargadas sin la de molde (2 de contexto, 3 contenedores)',
         '2 filas cargadas' in out and '3 filas cargadas' in out, out[:900])
    caso('el reporte termina con "Lo que este script NO mira"',
         out.strip().splitlines()[-1].strip().startswith('Lo que este script NO mira:'), out[-300:])
    caso('nunca escribe nada (la carpeta queda igual)', fotografia(r) == antes)
    r = nuevo(tmp, 'ok-c4', vista_c4=vista(diagrama=DIAGRAMA_C4))
    rc, out = correr('--raiz', r)
    caso('C4 cargada con diagrama C4Container (el System_Boundary no cuenta como elemento): OK (0)', rc == 0, out[:900])
    r = nuevo(tmp, 'sin-diagrama', vista_c4=vista(diagrama=''))
    rc, out = correr('--raiz', r)
    caso('sin diagrama: AVISO, no HALLAZGO (las tablas mandan)', rc == 0 and 'aviso' in out.lower(), out[:900])
    r = nuevo(tmp, 'falta-en-diagrama', vista_c4=vista(diagrama=DIAGRAMA.replace(
        '  operador["Operador de mesa"] --> web\n', '')))
    rc, out = correr('--raiz', r)
    caso('un elemento de la tabla que falta en el diagrama: AVISO, no HALLAZGO', rc == 0 and 'Operador de mesa' in out, out[:900])

    # ---- las inconsistencias reales
    r = nuevo(tmp, 'sin-repo', vista_c4=vista(cont=WEB + API.replace('`back/api-pedidos`', '') + BASE))
    rc, out = correr('--raiz', r)
    caso('un contenedor sin repositorio: HALLAZGO (1) que lo nombra',
         rc == 1 and 'API de pedidos' in out and 'repositorio' in out.lower(), out[:900])
    r = nuevo(tmp, 'repo-molde', vista_c4=vista(cont=WEB + API.replace('`back/api-pedidos`', '`<back/nombre-del-repo>`') + BASE))
    rc, out = correr('--raiz', r)
    caso('un contenedor con el repositorio del molde: HALLAZGO (1)', rc == 1 and 'repositorio' in out.lower(), out[:900])
    r = nuevo(tmp, 'repo-raro', vista_c4=vista(cont=WEB + API.replace('`back/api-pedidos`', '`api-pedidos`') + BASE))
    rc, out = correr('--raiz', r)
    caso('un repositorio fuera de back/, front/ o infra/: AVISO, no HALLAZGO', rc == 0 and 'api-pedidos' in out, out[:900])
    r = nuevo(tmp, 'sin-fuente', vista_c4=vista(ctx=OPERADOR.replace('`funcional/flujo-pedidos.md`', '') + FACTURACION))
    rc, out = correr('--raiz', r)
    caso('una fila sin fuente ni supuesto: HALLAZGO (1) que la nombra',
         rc == 1 and 'Operador de mesa' in out and 'fuente' in out.lower(), out[:900])
    r = nuevo(tmp, 'supuesto-en-estado', vista_c4=vista(ctx=OPERADOR.replace('`funcional/flujo-pedidos.md`', '').replace(
        'confirmado', '\u26a0 supuesto') + FACTURACION))
    rc, out = correr('--raiz', r)
    caso('FP: una fila sin fuente pero con "\u26a0 supuesto" en el estado: no es HALLAZGO', rc == 0, out[:900])
    r = nuevo(tmp, 'fuente-molde', vista_c4=vista(cont=WEB + API.replace('| `DEC-003` | confirmado', '| `DEC-003` o `\u26a0 supuesto` | confirmado') + BASE))
    rc, out = correr('--raiz', r)
    caso('una fuente que quedo como la del molde ("DEC-003 o \u26a0 supuesto"): HALLAZGO (1)', rc == 1 and 'API de pedidos' in out, out[:900])
    r = nuevo(tmp, 'de-mas', vista_c4=vista(diagrama=DIAGRAMA[:-4] + '  api --> cola["Cola de avisos"]\n```\n'))
    rc, out = correr('--raiz', r)
    caso('el diagrama nombra algo que no esta en las tablas: HALLAZGO (1) que lo nombra',
         rc == 1 and 'Cola de avisos' in out, out[:900])
    r = nuevo(tmp, 'de-mas-c4', vista_c4=vista(diagrama=DIAGRAMA_C4.replace(
        '    Rel(', '    ContainerQueue(cola, "Cola de avisos", "cola", "avisos")\n    Rel(', 1)))
    rc, out = correr('--raiz', r)
    caso('C4Container con un contenedor que no esta en las tablas: HALLAZGO (1)', rc == 1 and 'Cola de avisos' in out, out[:900])
    r = nuevo(tmp, 'sistema-c4', vista_c4=vista(diagrama=DIAGRAMA_C4.replace(
        '    Rel(', '    System(propio, "El sistema de pedidos", "el sistema")\n    Rel(', 1)))
    rc, out = correr('--raiz', r)
    caso('un System() que no esta en las tablas (puede ser el sistema mismo): AVISO, no HALLAZGO', rc == 0 and 'El sistema de pedidos' in out, out[:900])
    r = nuevo(tmp, 'diagrama-molde', vista_c4=vista(diagrama=DIAGRAMA_MOLDE))
    rc, out = correr('--raiz', r)
    caso('tablas cargadas y el diagrama de molde que quedo: HALLAZGO (1)', rc == 1 and 'la API' in out, out[:900])
    r = nuevo(tmp, 'otro-diagrama', vista_c4=vista(diagrama='```mermaid\nsequenceDiagram\n  A->>B: hola\n```\n'))
    rc, out = correr('--raiz', r)
    caso('un diagrama de un tipo que no se lee (sequenceDiagram): SIN DATOS (2), nunca OK', rc == 2, out[:900])
    r = nuevo(tmp, 'acentos', vista_c4=vista(diagrama=DIAGRAMA.replace('Aplicaci\u00f3n web', 'aplicacion  WEB')))
    rc, out = correr('--raiz', r)
    caso('FP: el nombre se compara normalizado (sin acentos, mayusculas ni espacios de mas)', rc == 0, out[:900])

    # ---- lo que marco la revision independiente
    bs, al = chr(92), chr(0x26A0)
    try:
        sys.path.insert(0, AQUI)
        from operacion import inventario
        partida = inventario.celdas('| a ' + bs + '| b | c |')
    except Exception as e:  # noqa: BLE001
        partida = 'no carga: %s' % e
    caso('celdas() no parte en una barra escapada y la devuelve como barra', partida == ['a | b', 'c'], partida)
    api_esc = API.replace('| HTTPS | `back/api-pedidos` | `DEC-003` |', '| HTTPS ' + bs + '| gRPC | `back/api-pedidos` | |')
    r = nuevo(tmp, 'barra-escapada', vista_c4=vista(cont=WEB + api_esc + BASE))
    rc, out = correr('--raiz', r)
    caso('una barra escapada en Protocolo no corre las columnas: la fila sin fuente es HALLAZGO (1), no OK',
         rc == 1 and 'API de pedidos' in out and 'fuente' in out.lower(), out[:900])
    r = nuevo(tmp, 'celdas-de-mas', vista_c4=vista(cont=WEB + API.replace('| HTTPS |', '| HTTPS | gRPC |') + BASE))
    rc, out = correr('--raiz', r)
    caso('una fila con otra cantidad de celdas que el encabezado: SIN DATOS (2), nunca OK', rc == 2 and 'celdas' in out, out[:900])
    r = nuevo(tmp, 'br', vista_c4=vista(diagrama=DIAGRAMA.replace('api["API de pedidos"]', 'api["API de pedidos<br/>Java 21"]')))
    rc, out = correr('--raiz', r)
    caso('FP: una etiqueta con <br/> en el diagrama se compara por lo de antes del salto: OK (0)', rc == 0, out[:900])
    cola = '| Cola<Evento> | cola | avisos | API de pedidos | AMQP | `infra/infra-pedidos` | `DEC-007` | confirmado |\n'
    gen = API.replace('`DEC-003` | confirmado', '`PedidoRepo.java:12 (List<Pedido>)` | confirmado')
    r = nuevo(tmp, 'generico', vista_c4=vista(cont=WEB + gen + BASE + cola))
    rc, out = correr('--raiz', r)
    caso('FP: un generico en codigo (List<Pedido>, Cola<Evento>) no es molde: OK (0) y la fila cuenta',
         rc == 0 and '4 filas cargadas' in out, out[:900])
    una = ('```mermaid\nflowchart LR; operador["Operador de mesa"] --> web["Aplicacion web"]; web --> api["API de pedidos"]; '
           'api --> base[("Base de pedidos")]; api --> fact["Sistema de facturacion"]\n```\n')
    r = nuevo(tmp, 'una-linea', vista_c4=vista(diagrama=una))
    rc, out = correr('--raiz', r)
    caso('un flowchart en una sola linea separada por ";": OK (0) y sin avisos de elementos que faltan',
         rc == 0 and 'no en el diagrama' not in out, out[:900])
    r = nuevo(tmp, 'una-linea-de-mas', vista_c4=vista(diagrama=una.replace('\n```', '; api --> cola["Cola de avisos"]\n```')))
    rc, out = correr('--raiz', r)
    caso('un flowchart en una sola linea con un nodo de mas: HALLAZGO (1)', rc == 1 and 'Cola de avisos' in out, out[:900])
    r = nuevo(tmp, 'repo-pendiente', vista_c4=vista(cont=WEB + API.replace('`back/api-pedidos`', '`' + al + ' back/api-pedidos`') + BASE))
    rc, out = correr('--raiz', r)
    caso('un repositorio marcado pendiente con ruta en back/: dice pendiente, no "fuera de back/"',
         rc == 0 and 'pendiente' in out and 'no esta en back/' not in out, out[:900])
    borr = os.path.join(tmp, 'borrador', 'vista-c4.md')
    escribir(borr, vista())
    rc, j, out = con_json('--ficha', borr)
    caso('--ficha mide un vista-c4.md suelto (el borrador): OK (0) y sin arc42', rc == 0 and j.get('arc42') == [], out[:600])
    borr2 = os.path.join(tmp, 'borrador', 'vista-c4-mal.md')
    escribir(borr2, vista(cont=WEB + API.replace('`back/api-pedidos`', '') + BASE))
    rc, out = correr('--ficha', borr2)
    caso('--ficha con un contenedor sin repositorio: HALLAZGO (1)', rc == 1 and 'repositorio' in out.lower(), out[:600])
    rc, out = correr('--ficha', os.path.join(tmp, 'borrador', 'no-existe.md'))
    caso('--ficha que no existe: SIN DATOS (2)', rc == 2 and 'SIN DATOS' in out, out[:300])

    # ---- la cobertura de arc42
    r = nuevo(tmp, 'arc-vacio', vista_c4=vista())
    rc, j, out = con_json('--raiz', r)
    caso('arc42: 12 secciones, numeradas del 1 al 12', [s.get('numero') for s in j.get('arc42', [])] == list(range(1, 13)),
         [s.get('numero') for s in j.get('arc42', [])])
    caso('arc42 con la C4 cargada: contexto (3) y bloques (5) cargadas', arc(j, 3).get('estado') == 'cargada'
         and arc(j, 5).get('estado') == 'cargada', [arc(j, 3), arc(j, 5)])
    caso('arc42: una ficha que nace vacia es "vacia", no HALLAZGO (1, 7, 8, 11 vacias y la salida no es 1)',
         all(arc(j, n).get('estado') == 'vacia' for n in (1, 7, 8, 11)) and rc == 0, [arc(j, n) for n in (1, 7, 8, 11)])
    caso('arc42: restricciones (2) y estrategia (4) vacias mientras DEC-007 y DEC-003 esten en \u26a0, y dice cual',
         arc(j, 2).get('estado') == 'vacia' and 'DEC-007' in arc(j, 2).get('detalle', '')
         and arc(j, 4).get('estado') == 'vacia' and 'DEC-003' in arc(j, 4).get('detalle', ''), [arc(j, 2), arc(j, 4)])
    caso('arc42: decisiones (9) vacia si solo estan decididas las del template y las del ecosistema (DEC-001, DEC-002)',
         arc(j, 9).get('estado') == 'vacia', arc(j, 9))
    dec_parrafo = DEC_OK.replace('Confirmado (2026-11-20).', 'Confirmado (2026-11-20).\n' + chr(0x26A0) + ' el front sigue sin decidir.')
    r2 = nuevo(tmp, 'dec-parrafo', vista_c4=vista(), decisiones=dec_parrafo)
    rc2, j2, out2 = con_json('--raiz', r2)
    caso('arc42: un pendiente en la segunda linea del Estado cuenta (estrategia 4 vacia y dice DEC-003)',
         arc(j2, 4).get('estado') == 'vacia' and 'DEC-003' in arc(j2, 4).get('detalle', ''), arc(j2, 4))
    r2 = nuevo(tmp, 'dec-molde', vista_c4=vista(), decisiones=DEC_OK.replace('Confirmado (2026-11-21).', 'Confirmado (<fecha>).'))
    rc2, j2, out2 = con_json('--raiz', r2)
    caso('arc42: un molde en el Estado es pendiente (restricciones 2 vacia y dice DEC-007)',
         arc(j2, 2).get('estado') == 'vacia' and 'DEC-007' in arc(j2, 2).get('detalle', ''), arc(j2, 2))
    r = nuevo(tmp, 'arc-lleno', vista_c4=vista(), decisiones=DEC_OK, esqueleto=ESQ_OK, infra=INFRA_OK, deuda=DEUDA_OK,
              extra={'arquitectura/ejecucion.md': TABLA_SIMPLE.format(t='Ejecucion', f='alta de un pedido'),
                     'arquitectura/calidad.md': TABLA_SIMPLE.format(t='Calidad', f='rendimiento'),
                     'funcional/glosario.md': TABLA_SIMPLE.format(t='Glosario', f='pedido')})
    rc, j, out = con_json('--raiz', r)
    caso('arc42 con todo cargado: las 12 secciones "cargada"', [s.get('estado') for s in j.get('arc42', [])] == ['cargada'] * 12,
         [(s.get('numero'), s.get('estado')) for s in j.get('arc42', [])])
    r = nuevo(tmp, 'arc-propuesta-vacia', vista_c4=vista(),
              extra={'arquitectura/calidad.md': TABLA_SIMPLE.format(t='Calidad', f='`<atributo>`')})
    rc, j, out = con_json('--raiz', r)
    caso('arc42: la ficha propuesta que existe con solo el molde es "vacia"', arc(j, 10).get('estado') == 'vacia', arc(j, 10))
    r = nuevo(tmp, 'arc-sin-decisiones', vista_c4=vista(), decisiones=None)
    rc, j, out = con_json('--raiz', r)
    caso('arc42: sin decisiones.md, 2, 4 y 9 son "sin ficha"', all(arc(j, n).get('estado') == 'sin ficha' for n in (2, 4, 9)),
         [arc(j, n) for n in (2, 4, 9)])
    rc, out = correr('--raiz', r)
    caso('el reporte de texto lista la cobertura de arc42 seccion por seccion', 'arc42' in out and 'Glosario' in out, out[:1500])

    # ---- --json
    r = nuevo(tmp, 'json', vista_c4=vista(cont=WEB + API.replace('`back/api-pedidos`', '') + BASE))
    rc, j, out = con_json('--raiz', r)
    caso('--json: estado, modulo, hallazgos con linea, arc42 y lo que no mira',
         rc == 1 and j.get('estado') == 'HALLAZGO' and j.get('modulo') == 'modulo-a' and j.get('hallazgos')
         and all(h.get('linea') for h in j.get('hallazgos', [])) and len(j.get('arc42', [])) == 12 and j.get('no_mira'), out[:600])
    caso('--json: sale en ASCII puro', bool(j) and all(ord(ch) < 128 for ch in out))

    # ---- que modulo
    r = os.path.join(tmp, 'dos')
    cerebro(r, modulo='modulo-a', vista_c4=vista())
    cerebro(r, modulo='modulo-b', vista_c4=vista(cont=WEB + API.replace('`back/api-pedidos`', '') + BASE))
    rc, out = correr('--raiz', r)
    caso('con dos modulos y sin --modulo: SIN DATOS (2), no elige', rc == 2 and '--modulo' in out, out[:300])
    rc, out = correr('--raiz', r, '--modulo', 'modulo-b')
    caso('con --modulo va a ese', rc == 1, out[:300])
    rc, out = correr('--raiz', r, '--modulo', 'no-existe')
    caso('un --modulo que no existe: SIN DATOS (2)', rc == 2, out[:300])

    try:
        with open(SCRIPT, 'rb') as h:
            datos = h.read()
        caso('vista-arquitectura.py es ASCII puro', bool(datos) and all(b < 128 for b in datos))
    except OSError as e:
        caso('vista-arquitectura.py es ASCII puro', False, e)

    shutil.rmtree(tmp, ignore_errors=True)
    fallas = [n for n, ok, _ in ESPERADOS if not ok]
    print()
    print('%s -- %d casos, %d fallas' % ('FALLA' if fallas else 'OK', len(ESPERADOS), len(fallas)))
    return 1 if fallas else 0


if __name__ == '__main__':
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(errors='replace')
    sys.exit(main())
