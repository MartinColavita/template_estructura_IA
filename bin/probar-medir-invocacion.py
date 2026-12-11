#!/usr/bin/env python3
"""Prueba SIN RED de bin/medir-invocacion.py: el parser del stream-json de claude -p y el veredicto por caso, con
lineas grabadas (formato observado el 2026-12-02). Nunca lanza claude.
Se corre:  python -B bin/probar-medir-invocacion.py   -> OK o FALLA, con el detalle de cada caso."""

import importlib.util
import json
import os
import sys
import tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(AQUI, 'medir-invocacion.py')
CASOS = []


def caso(nombre, ok, detalle=''):
    CASOS.append(ok)
    print('  %s %s%s' % ('ok  ' if ok else 'FALLA', nombre, ('  -- ' + detalle) if (detalle and not ok) else ''))


def cargar():
    spec = importlib.util.spec_from_file_location('probar_invocacion', SCRIPT)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def uso(nombre, entrada):
    return json.dumps({'type': 'assistant', 'message': {'role': 'assistant', 'content': [
        {'type': 'thinking', 'thinking': ''}, {'type': 'tool_use', 'id': 'toolu_1', 'name': nombre, 'input': entrada}]}})


def salida(texto):
    return json.dumps({'type': 'user', 'message': {'role': 'user', 'content': [
        {'type': 'tool_result', 'tool_use_id': 'toolu_1', 'content': texto}]}})


INIT = json.dumps({'type': 'system', 'subtype': 'init', 'cwd': '.'})
FIN = json.dumps({'type': 'result', 'subtype': 'error_max_turns', 'is_error': True})
TEXTO = json.dumps({'type': 'assistant', 'message': {'content': [{'type': 'text', 'text': 'Voy a hacerlo directo.'}]}})

SECS = {
    'conocimiento': {'puerta': 'cerebro-orquestador', 'skills': ['cerebro-orquestador', 'mejorar-ecosistema']},
    'seguridad': {'puerta': 'seguridad', 'skills': ['seguridad']},
    'tickets': {'puerta': 'tickets', 'skills': ['tickets', 'redactar-tarea']},
}


def main():
    if not os.path.isfile(SCRIPT):
        print('FALLA -- no existe %s' % SCRIPT)
        return 1
    m = cargar()

    # 1. el formato observado: orquestador primero, despues la puerta
    real = '\n'.join([INIT, uso('Skill', {'skill': 'cerebro-orquestador', 'args': 'x'}),
                      salida('Launching skill: cerebro-orquestador'),
                      uso('Skill', {'skill': 'seguridad', 'args': 'y'}), salida('Launching skill: seguridad'), FIN])
    ev = m.leer_eventos(real)
    caso('lee las dos invocaciones de Skill en orden', ev['skills'] == ['cerebro-orquestador', 'seguridad'], str(ev))
    est, dec = m.veredicto(ev, 'seguridad', SECS)
    caso('orquestador y despues la puerta esperada -> OK', est == 'OK' and dec == 'seguridad', '%s %s' % (est, dec))

    # 2. otra puerta -> HALLAZGO
    ev = m.leer_eventos('\n'.join([INIT, uso('Skill', {'skill': 'tickets'}), FIN]))
    est, dec = m.veredicto(ev, 'seguridad', SECS)
    caso('invoca otra puerta -> HALLAZGO', est == 'HALLAZGO' and dec == 'tickets', '%s %s' % (est, dec))

    # 3. una skill de la seccion (no la puerta) -> OK
    ev = m.leer_eventos('\n'.join([INIT, uso('Skill', {'skill': '/redactar-tarea'}), FIN]))
    caso('skill de la seccion, con barra -> OK', m.veredicto(ev, 'tickets', SECS)[0] == 'OK')

    # 4. sin evento Skill -> SIN DATOS, nunca OK (premortem causa 5)
    ev = m.leer_eventos('\n'.join([INIT, uso('Read', {'file_path': 'AGENTS.md'}), TEXTO, FIN]))
    est, _ = m.veredicto(ev, 'seguridad', SECS)
    caso('sin evento Skill -> SIN DATOS', est == 'SIN DATOS', est)
    caso('salida vacia -> SIN DATOS', m.veredicto(m.leer_eventos(''), 'seguridad', SECS)[0] == 'SIN DATOS')

    # 5. eventos malformados: linea rota, Skill sin input.skill, input no dict -> no cuentan
    mal = '\n'.join([INIT, '{"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Sk',
                     uso('Skill', {'args': 'sin nombre'}), uso('Skill', 'seguridad'),
                     json.dumps({'type': 'assistant', 'message': 'no es dict'}), '[1, 2]', FIN])
    ev = m.leer_eventos(mal)
    caso('malformados: ninguna skill leida', ev['skills'] == [], str(ev['skills']))
    caso('malformados: se cuentan', ev['malformados'] >= 2, str(ev['malformados']))
    caso('malformados -> SIN DATOS', m.veredicto(ev, 'seguridad', SECS)[0] == 'SIN DATOS')

    # 6. solo el orquestador, esperando otra seccion -> SIN DATOS (no llego a la puerta en los turnos)
    ev = m.leer_eventos('\n'.join([INIT, uso('Skill', {'skill': 'cerebro-orquestador'}), FIN]))
    caso('solo el orquestador, otra seccion -> SIN DATOS', m.veredicto(ev, 'seguridad', SECS)[0] == 'SIN DATOS')
    est = m.veredicto(ev, 'conocimiento', SECS)[0]
    caso('solo el orquestador, seccion conocimiento -> OK no discriminante', est == 'OK NO DISCRIMINANTE', est)
    ev = m.leer_eventos('\n'.join([INIT, uso('Skill', {'skill': 'cerebro-orquestador'}),
                                   uso('Skill', {'skill': 'tickets'}), FIN]))
    est = m.veredicto(ev, 'conocimiento', SECS)[0]
    caso('orquestador > tickets en conocimiento -> HALLAZGO', est == 'HALLAZGO', est)
    ev = m.leer_eventos('\n'.join([INIT, uso('Skill', {'skill': 'cerebro-orquestador'}),
                                   uso('Skill', {'skill': 'mejorar-ecosistema'}), FIN]))
    caso('orquestador > skill de conocimiento -> OK', m.veredicto(ev, 'conocimiento', SECS)[0] == 'OK')
    nd = [{'estado': 'OK'}, {'estado': 'OK NO DISCRIMINANTE'}]
    caso('no discriminante: exit 0 y fuera del porcentaje', m.codigo(nd) == 0 and '1/1 OK' in m.resumen(
        [dict(r, seccion='s', invoco=[], nota='') for r in nd]), m.resumen([dict(r, seccion='s', invoco=[], nota='')
                                                                         for r in nd]))
    # secuencia de herramientas y subtype del resultado
    ev = m.leer_eventos(real)
    caso('secuencia y subtype', ev['secuencia'] == ['Skill:cerebro-orquestador', 'Skill:seguridad'] and
         ev['resultado'] == 'error_max_turns', str(ev))
    # un intento denegado (tool_result con is_error) no cuenta como corrido
    negado = json.dumps({'type': 'user', 'message': {'role': 'user', 'content': [
        {'type': 'tool_result', 'tool_use_id': 'toolu_1', 'is_error': True, 'content': 'permiso denegado'}]}})
    ev = m.leer_eventos('\n'.join([INIT, uso('Bash', {'command': 'ls'}), negado,
                                   uso('Skill', {'skill': 'seguridad'}), FIN]))
    caso('intento denegado -> Bash(denegado)', ev['secuencia'] == ['Bash(denegado)', 'Skill:seguridad'], str(ev['secuencia']))
    # contaminacion por lo que DEVUELVE una herramienta
    ev = m.leer_eventos('\n'.join([INIT, uso('Glob', {'pattern': '**/*.md'}),
                                   salida('cerebro-digital/configuracion-ia/puerta-de-skills/invocacion.md'),
                                   uso('Skill', {'skill': 'seguridad'}), FIN]))
    caso('una salida muestra la carpeta de los casos -> SIN DATOS', m.veredicto(ev, 'seguridad', SECS)[0] == 'SIN DATOS')

    # 7. contaminacion: leer la carpeta de los casos invalida el caso
    ev = m.leer_eventos('\n'.join([INIT, uso('Glob', {'pattern': 'cerebro-digital/configuracion-ia/puerta-de-skills/**'}),
                                   uso('Skill', {'skill': 'seguridad'}), FIN]))
    caso('lee la carpeta de los casos -> SIN DATOS', m.veredicto(ev, 'seguridad', SECS)[0] == 'SIN DATOS')

    # 8. seccion desconocida en el caso -> SIN DATOS
    ev = m.leer_eventos('\n'.join([INIT, uso('Skill', {'skill': 'seguridad'}), FIN]))
    caso('seccion esperada que no existe -> SIN DATOS', m.veredicto(ev, 'nada', SECS)[0] == 'SIN DATOS')

    # 9. casos y resumen
    d = tempfile.mkdtemp()
    ruta = os.path.join(d, 'invocacion.md')
    with open(ruta, 'w', encoding='utf-8') as h:
        h.write('# x\n\n## Casos\n\n| Pedido | Seccion |\n|---|---|\n| hola \\| chau | seguridad |\n'
                '| armame la historia | tickets |\n\n## Corridas\n\n| a | b |\n|---|---|\n| no | es caso |\n')
    cs = m.leer_casos(ruta)
    caso('lee solo la tabla de Casos', cs == [('hola | chau', 'seguridad'), ('armame la historia', 'tickets')], str(cs))
    res = [{'estado': 'OK'}, {'estado': 'HALLAZGO'}, {'estado': 'SIN DATOS'}]
    caso('codigo de salida: HALLAZGO gana', m.codigo(res) == 1)
    caso('codigo de salida: SIN DATOS sin HALLAZGO', m.codigo([{'estado': 'OK'}, {'estado': 'SIN DATOS'}]) == 2)
    caso('codigo de salida: todo OK', m.codigo([{'estado': 'OK'}]) == 0)
    caso('codigo de salida: sin casos -> SIN DATOS', m.codigo([]) == 2)

    # 10. corrida de punta a punta con un ejecutor de mentira (sin red), y el registro
    respuestas = {'hola | chau': real, 'armame la historia': ''}
    res = m.medir(cs, SECS, lambda p: respuestas[p])
    caso('medir: OK y SIN DATOS', [r['estado'] for r in res] == ['OK', 'SIN DATOS'], str(res))
    m.registrar(ruta, res, '2026-12-02', 'prueba')
    txt = open(ruta, encoding='utf-8').read()
    caso('registrar agrega la fila con fecha y porcentaje', '| 2026-12-02 |' in txt and '1/2' in txt, txt[-400:])
    caso('salida ASCII del resumen', all(ord(c) < 128 for c in m.resumen(res)))

    # M-114: sin cuota (o sin autenticacion) se corta: ese caso y los que faltan quedan SIN DATOS y no se piden
    limite = '\n'.join([INIT, json.dumps({'type': 'result', 'subtype': 'success', 'is_error': True,
                                            'result': 'Claude AI usage limit reached|1760000000', 'api_error_status': 429})])
    pedidos = []

    def ej(p):
        pedidos.append(p)
        return limite
    res = m.medir([('uno', 'seguridad'), ('dos', 'tickets'), ('tres', 'tickets')], SECS, ej)
    caso('sin cuota en el 1er caso: corta, una sola llamada y los tres SIN DATOS con la causa',
         pedidos == ['uno'] and [r['estado'] for r in res] == ['SIN DATOS'] * 3 and 'sin_cuota' in res[0]['nota']
         and 'se corto' in res[2]['nota'], str(res))
    pedidos[:] = []
    res = m.medir([('uno', 'seguridad'), ('dos', 'tickets')], SECS, lambda p: pedidos.append(p) or FIN)
    caso('un result de error que no es cuota ni autenticacion (max turns) no corta', pedidos == ['uno', 'dos'], str(res))
    pedidos[:] = []
    res = m.medir([('uno', 'seguridad'), ('dos', 'tickets')], SECS,
                  lambda p: pedidos.append(p) or ('', 'Invalid API key \u00b7 Please run /login'))
    caso('salida vacia y el aviso solo por stderr (sin login): corta por autenticacion',
         pedidos == ['uno'] and 'autenticacion' in res[0]['nota'] and [r['estado'] for r in res] == ['SIN DATOS'] * 2, str(res))
    pedidos[:] = []
    res = m.medir([('uno', 'seguridad'), ('dos', 'tickets')], SECS, lambda p: pedidos.append(p) or ('', 'algo raro'))
    caso('salida vacia con un stderr sin causa conocida: SIN DATOS (fallo el proceso) y no corta',
         pedidos == ['uno', 'dos'] and res[0]['nota'] == 'fallo el proceso', str(res))

    # Una opcion desconocida o --help nunca lanza una medicion (gasta cuota).
    import subprocess
    for args, esperado in ((['--bogus'], 2), (['--help'], 0), (['--seco', '-x'], 2), (['--caso'], 2), (['--turnos'], 2),
                           (['--turnos', 'x'], 2), (['--caso', '--seco'], 2)):
        r = subprocess.run([sys.executable, '-I', '-B', SCRIPT] + args, capture_output=True, text=True, timeout=30)
        caso('%s: sale %d sin medir' % (' '.join(args), esperado), r.returncode == esperado and 'Uso:' in r.stdout, r.stdout[-200:])

    ok = all(CASOS)
    print('OK' if ok else 'FALLA')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
