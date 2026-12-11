#!/usr/bin/env python3
"""Prueba de invocacion real (M-056): que skill INVOCA el modelo ante un pedido por funcion, no cual diria que usaria
(eso es puerta-skills.py --probar-modelo, M-069).

Por cada caso de cerebro-digital/configuracion-ia/puerta-de-skills/invocacion.md (tabla | Pedido | Seccion |, un
pedido por seccion de la Puerta de Skills) lanza UNA vez
    claude -p "<pedido>" --output-format stream-json --verbose --max-turns 3
en la sesion aislada de puerta-skills.py (linea_modelo: proyecto, sin conectores, sin hooks, --tools Read,Grep,Glob,
Skill, sin Bash/PowerShell/escritura, y deny de leer la carpeta puerta-de-skills donde estan los casos), lee los
eventos y busca la invocacion de la herramienta Skill.

FORMATO OBSERVADO (2026-12-02, claude -p stream-json --verbose): una linea JSON por evento. La invocacion es
    {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Skill",
                                                    "input": {"skill": "<nombre>", "args": "..."}}]}}
seguida de {"type": "user", ... {"type": "tool_result", "content": "Launching skill: <nombre>"}}. El modelo invoca
primero cerebro-orquestador (AGENTS.md instruccion 6) y despues la puerta. Al cortar por --max-turns termina con
{"type": "result", "subtype": "error_max_turns"} y el proceso sale con 1: eso es esperado, no una falla.

VEREDICTO por caso: en TODAS las secciones se saltean las invocaciones iniciales de cerebro-orquestador (el router
obligatorio, instruccion 6); la primera invocacion que queda decide. OK si es una skill de la seccion esperada (la
puerta u otra de su seccion); HALLAZGO si es otra; SIN DATOS si no hubo ningun evento Skill legible, si solo invoco
el orquestador fuera de conocimiento, si el modelo nombro la carpeta de los casos o una herramienta devolvio uno de
sus archivos, o si fallo el proceso. NUNCA OK sin evento. Solo el orquestador en la seccion conocimiento es
OK NO DISCRIMINANTE: no es un error (es su puerta) pero no prueba nada (lo invoca siempre); no cuenta en el
porcentaje ni cambia el codigo de salida. La nota de cada caso lleva la secuencia de herramientas y el subtype del
result; el stream crudo queda en borrador/invocacion/<fecha>/<seccion>.jsonl (no se versiona).

Se corre:  python -I bin/medir-invocacion.py [--registrar] [--seco] [--caso <seccion>]... [--turnos N]
  --seco       lista los casos, sin lanzar claude
  --caso       corre solo esa seccion (repetible): corrida PARCIAL
  --turnos     --max-turns de claude -p (3 por defecto)
  --registrar  agrega la corrida, con fecha, a la tabla Corridas de invocacion.md
Sin --caso, una seccion de la Puerta sin caso es SIN DATOS (2).
GASTA CUOTA: un claude -p por caso (unos diez). Correrlo una vez y registrar.
Salida: 0 = todos OK   1 = algun HALLAZGO   2 = SIN DATOS (sin claude, sin casos, o algun caso sin datos)

Lo que este script NO mira: si la skill invocada hizo bien el trabajo (corta en 3 turnos); la variacion entre
corridas (una sola corrida por caso); pedidos ambiguos entre dos secciones.
"""

import datetime
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys

OK, HALLAZGO, SIN_DATOS, OK_ND = 'OK', 'HALLAZGO', 'SIN DATOS', 'OK NO DISCRIMINANTE'
ARCHIVO_CORPUS = re.compile(r'puerta-de-skills/+(frases|invocacion)')
AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
CASOS = os.path.join('cerebro-digital', 'configuracion-ia', 'puerta-de-skills', 'invocacion.md')
ROUTER = 'cerebro-orquestador'
CARPETA_CORPUS = 'puerta-de-skills'
TURNOS = '3'


def leer_eventos(texto):
    """{'skills': [nombres invocados, en orden], 'malformados': n, 'contaminado': [..], 'resultado': subtype}."""
    out = {'skills': [], 'malformados': 0, 'contaminado': [], 'resultado': None, 'secuencia': []}
    pos = {}  # tool_use_id -> indice en la secuencia, para marcar los intentos denegados
    for linea in (texto or '').splitlines():
        linea = linea.strip()
        if not linea:
            continue
        try:
            d = json.loads(linea)
        except ValueError:
            out['malformados'] += 1
            continue
        if not isinstance(d, dict):
            out['malformados'] += 1
            continue
        if d.get('type') == 'result':
            out['resultado'] = d.get('subtype')
        msg = d.get('message')
        if msg is not None and not isinstance(msg, dict):
            out['malformados'] += 1
            continue
        contenido = msg.get('content') if isinstance(msg, dict) else None
        for c in contenido if isinstance(contenido, list) else []:
            if isinstance(c, dict) and c.get('type') == 'tool_result':
                if ARCHIVO_CORPUS.search(json.dumps(c.get('content'), ensure_ascii=False).replace('\\\\', '/')):
                    out['contaminado'].append('salida de herramienta')
                i = pos.pop(c.get('tool_use_id'), None)
                if c.get('is_error') is True and i is not None and not out['secuencia'][i].startswith('Skill:'):
                    out['secuencia'][i] += '(denegado)'
                continue
            if not isinstance(c, dict) or c.get('type') != 'tool_use':
                continue
            entrada = c.get('input')
            if CARPETA_CORPUS in json.dumps(entrada, ensure_ascii=False).replace('\\\\', '/'):
                out['contaminado'].append(str(c.get('name')))
            if c.get('name') != 'Skill':
                if isinstance(c.get('id'), str):
                    pos[c['id']] = len(out['secuencia'])
                out['secuencia'].append(str(c.get('name')))
                continue
            nombre = entrada.get('skill') if isinstance(entrada, dict) else None
            if not isinstance(nombre, str) or not nombre.strip():
                out['malformados'] += 1
                out['secuencia'].append('Skill:?')
                continue
            out['skills'].append(nombre.strip().lstrip('/').split(':')[-1])
            out['secuencia'].append('Skill:' + out['skills'][-1])
    return out


def veredicto(ev, seccion, secs):
    """(estado, skill que decidio o None)."""
    if seccion not in secs:
        return SIN_DATOS, None
    if ev['contaminado']:
        return SIN_DATOS, None
    skills = list(ev['skills'])
    while skills and skills[0] == ROUTER:
        skills.pop(0)
    if not skills:
        # Solo el orquestador: en su propia seccion no es un error (es su puerta), pero tampoco prueba nada, porque
        # lo invoca siempre (instruccion 6). Queda fuera del porcentaje y no cambia el codigo de salida.
        if ev['skills'] and ROUTER in secs[seccion]['skills']:
            return OK_ND, ROUTER
        return SIN_DATOS, None
    decisiva = skills[0]
    return (OK if decisiva in secs[seccion]['skills'] else HALLAZGO), decisiva


def _celdas(linea):
    partes = re.split(r'(?<!\\)\|', linea.strip())[1:-1]
    return [p.strip().replace('\\|', '|') for p in partes]


def leer_casos(ruta):
    """[(pedido, seccion)] de la tabla bajo '## Casos'."""
    casos, dentro = [], False
    for linea in open(ruta, encoding='utf-8', errors='replace'):
        if linea.startswith('## '):
            dentro = linea.strip().lower() == '## casos'
            continue
        if not dentro or not linea.lstrip().startswith('|'):
            continue
        c = _celdas(linea)
        if len(c) < 2 or not c[0] or set(c[0]) <= set('-: ') or c[0].lower() == 'pedido':
            continue
        casos.append((c[0], c[1]))
    return casos


_FALLO = []


def _fallo():
    """bin/clasificar-fallo.py como modulo (M-114)."""
    if not _FALLO:
        spec = importlib.util.spec_from_file_location('clasificar_fallo', os.path.join(AQUI, 'clasificar-fallo.py'))
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        _FALLO.append(m)
    return _FALLO[0]


def medir(casos, secs, ejecutar):
    """ejecutar(pedido) -> salida stream-json, o None si fallo el proceso. Si una llamada sin ninguna skill invocada falla
    por falta de cuota o por la autenticacion (bin/clasificar-fallo.py, M-114), se CORTA: ese caso y los que faltan quedan
    SIN DATOS con la causa, y no se piden (fallarian igual)."""
    res = []
    corte = None
    for pedido, seccion in casos:
        if corte:
            res.append({'pedido': pedido, 'seccion': seccion, 'estado': SIN_DATOS, 'invoco': [], 'decisiva': None,
                        'nota': 'no se pidio: la corrida se corto (%s)' % corte})
            continue
        salida = ejecutar(pedido)
        salida, error = salida if isinstance(salida, tuple) else (salida, '')
        if not salida and error:
            f = _fallo()
            clase = f.clasificar_fallo(error)
            if clase in f.CORTA_LA_CORRIDA:
                corte = clase
                res.append({'pedido': pedido, 'seccion': seccion, 'estado': SIN_DATOS, 'invoco': [], 'decisiva': None,
                            'nota': 'la llamada fallo: %s; se corta la corrida' % clase})
                continue
            salida = None
        if salida is None:
            res.append({'pedido': pedido, 'seccion': seccion, 'estado': SIN_DATOS, 'invoco': [], 'decisiva': None,
                        'nota': 'fallo el proceso'})
            continue
        ev = leer_eventos(salida)
        if not ev['skills']:
            f = _fallo()
            texto = f.texto_de_error_de_stream(salida)
            clase = (f.clasificar_fallo(error, texto) if (texto or error) and not f.resultado_exitoso(salida)
                     else None)
            if clase in f.CORTA_LA_CORRIDA:
                corte = clase
                res.append({'pedido': pedido, 'seccion': seccion, 'estado': SIN_DATOS, 'invoco': [], 'decisiva': None,
                            'nota': 'la llamada fallo: %s; se corta la corrida' % clase})
                continue
        est, dec = veredicto(ev, seccion, secs)
        nota = 'leyo la carpeta de los casos; ' if ev['contaminado'] else ('sin evento Skill; ' if not ev['skills'] else '')
        nota += '%s [%s]' % (' > '.join(ev['secuencia']) or 'sin herramientas', ev['resultado'] or 'sin result')
        res.append({'pedido': pedido, 'seccion': seccion, 'estado': est, 'invoco': ev['skills'], 'decisiva': dec,
                    'nota': nota})
    return res


def codigo(res):
    if not res:
        return 2
    estados = [r['estado'] for r in res]
    return 1 if HALLAZGO in estados else (2 if SIN_DATOS in estados else 0)


def _ascii(s):
    return str(s).encode('ascii', 'replace').decode('ascii')


def _cuenta(res):
    """(ok, n) sin los OK no discriminantes."""
    medidos = [r for r in res if r['estado'] != OK_ND]
    return sum(1 for r in medidos if r['estado'] == OK), len(medidos)


def resumen(res):
    ok, n = _cuenta(res)
    lineas = ['%-9s %-14s %s' % (r['estado'], r['seccion'], ' > '.join(r['invoco']) or '-') +
              ('  (%s)' % r['nota'] if r['nota'] else '') for r in res]
    lineas.append('Resumen: %d/%d OK (%d%%), %d HALLAZGO, %d SIN DATOS, %d OK no discriminante (fuera del %%)' % (
        ok, n, (100 * ok // n) if n else 0, sum(1 for r in res if r['estado'] == HALLAZGO),
        sum(1 for r in res if r['estado'] == SIN_DATOS), sum(1 for r in res if r['estado'] == OK_ND)))
    return _ascii('\n'.join(lineas))


def registrar(ruta, res, fecha, nota):
    ok, n = _cuenta(res)
    detalle = '; '.join('%s: %s (%s)' % (r['seccion'], r['estado'], r['nota']) for r in res)
    fila = '| %s | %s | %d/%d (%d%%) | %d | %d | %s |\n' % (
        fecha, nota, ok, n, (100 * ok // n) if n else 0, sum(1 for r in res if r['estado'] == HALLAZGO),
        sum(1 for r in res if r['estado'] == SIN_DATOS), detalle.replace('|', '\\|'))
    previo = open(ruta, encoding='utf-8').read()
    with open(ruta, 'a', encoding='utf-8', newline='\n') as h:
        h.write(('' if previo.endswith('\n') else '\n') + fila)


def _puerta_skills():
    spec = importlib.util.spec_from_file_location('puerta_skills', os.path.join(AQUI, 'puerta-skills.py'))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _ejecutor(exe, extra, turnos, crudos, seccion_de):
    """Corre claude -p y guarda el stream crudo en crudos/<seccion>.jsonl (borrador/, no se versiona)."""
    def correr(pedido):
        try:
            r = subprocess.run([exe, '-p', pedido, '--output-format', 'stream-json', '--verbose', '--max-turns',
                                turnos] + extra, cwd=RAIZ, capture_output=True, text=True, encoding='utf-8',
                               errors='replace', stdin=subprocess.DEVNULL, timeout=600)
        except (OSError, subprocess.TimeoutExpired):
            return None
        os.makedirs(crudos, exist_ok=True)
        with open(os.path.join(crudos, '%s.jsonl' % seccion_de[pedido]), 'w', encoding='utf-8', newline='\n') as h:
            h.write(_secretos().tapar_todo(r.stdout or ''))   # lo que se guarda sale sin secretos (M-114)
        sys.stderr.write('.')
        sys.stderr.flush()
        return (r.stdout or None, r.stderr or '')   # el stderr, para saber por que fallo (M-114)
    return correr


def _secretos():
    sys.path.insert(0, AQUI)
    from auditoria import secretos
    return secretos


def _valores(args, bandera):
    return [args[i + 1] for i, a in enumerate(args[:-1]) if a == bandera]


def main(args):
    # Una opcion desconocida (o --help) nunca arranca una medicion: gasta cuota.
    conocidas, valor = {'--seco', '--registrar'}, {'--caso', '--turnos'}
    i = 0
    while i < len(args):
        if args[i] in valor:
            v = args[i + 1] if i + 1 < len(args) else ''
            if not v or v.startswith('-') or (args[i] == '--turnos' and not v.isdigit()):
                print('Uso: python -I bin/medir-invocacion.py [--seco] [--registrar] [--caso <seccion>]... [--turnos N]')
                print('SIN DATOS -- %s sin valor valido (no se lanzo ninguna medicion)' % args[i])
                return 2
            i += 2
            continue
        if args[i] not in conocidas:
            print('Uso: python -I bin/medir-invocacion.py [--seco] [--registrar] [--caso <seccion>]... [--turnos N]')
            if args[i] not in ('-h', '--help'):
                print('SIN DATOS -- opcion desconocida: %s (no se lanzo ninguna medicion)' % _ascii(args[i]))
                return 2
            return 0
        i += 1
    ruta = os.path.join(RAIZ, CASOS)
    if not os.path.isfile(ruta):
        print('SIN DATOS -- no existe %s' % CASOS)
        return 2
    casos = leer_casos(ruta)
    ps = _puerta_skills()
    secs = ps.secciones(RAIZ)
    filtro = _valores(args, '--caso')
    turnos = (_valores(args, '--turnos') or [TURNOS])[-1]
    if filtro:
        desconocidas = sorted(set(filtro) - set(s for _p, s in casos))
        if desconocidas:
            print('SIN DATOS -- --caso sin caso en %s: %s' % (CASOS, ', '.join(desconocidas)))
            return 2
        casos = [c for c in casos if c[1] in filtro]
    else:
        faltan = sorted(set(secs) - set(s for _p, s in casos))
        if faltan:
            print('SIN DATOS -- secciones sin caso: %s' % ', '.join(faltan))
            return 2
    if '--seco' in args:
        for p, s in casos:
            print(_ascii('%-14s %s' % (s, p)))
        return 0
    exe = shutil.which('claude')
    if not exe:
        print('SIN DATOS -- no se encontro el comando claude en el PATH')
        return 2
    hoy = datetime.date.today().isoformat()
    crudos = os.path.join(RAIZ, 'borrador', 'invocacion', hoy)
    res = medir(casos, secs, _ejecutor(exe, ps.linea_modelo(RAIZ), turnos, crudos, dict(casos)))
    sys.stderr.write('\n')
    print(resumen(res))
    if '--registrar' in args:
        registrar(ruta, res, hoy, '%smax-turns %s, sesion aislada' % ('PARCIAL (%s), ' % ', '.join(filtro)
                                                                        if filtro else '', turnos))
        print('Registrado en %s' % CASOS.replace(os.sep, '/'))
    print('Lo que este script NO mira: si la skill hizo bien el trabajo; la variacion entre corridas.')
    return codigo(res)


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
