#!/usr/bin/env python3
"""Prueba de bin/puerta-skills.py sin abrir Claude: como lee la respuesta de la medicion y que veredicto da, y la
fase 1 sobre un repo de mentira (secciones, indices, skillOverrides, cada HALLAZGO, la Puerta no adoptada), y la
fase 2 (el buscador: normalizacion, raiz, sinonimos, pesos, --seccion, AMBIGUO, --probar con un corpus de mentira).
Se corre:  python -B bin/probar-puerta-skills.py   -> OK o FALLA, con el detalle de cada caso."""

import hashlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _prueba  # noqa: E402  -- M-085: el primer caso lanza `python -I`; el resto corre en este proceso

AQUI = os.path.dirname(os.path.abspath(__file__))
ESPERADOS = []


def caso(nombre, ok, detalle=''):
    ESPERADOS.append((nombre, ok, detalle))
    print('  %s %s%s' % ('ok  ' if ok else 'FALLA', nombre, ('  -- ' + detalle) if (detalle and not ok) else ''))


def cargar():
    sys.dont_write_bytecode = True
    spec = importlib.util.spec_from_file_location('puerta_skills', os.path.join(AQUI, 'puerta-skills.py'))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def salida(ruta, resultado):
    with open(ruta, 'w', encoding='utf-8') as h:
        h.write('Warning: no stdin data received\n')
        h.write(json.dumps({'type': 'result', 'result': resultado}))


SCRIPT = os.path.join(AQUI, 'puerta-skills.py')
INTRO = ('Lo genera `python -I bin/puerta-skills.py --generar` con la primera oraci\u00f3n de cada descripci\u00f3n: '
         'no se edita a mano.')
SETTINGS = {'hooks': {'SessionStart': [{'hooks': [{'type': 'command', 'command': 'python -I bin/tendencia.py', 'timeout': 20}]}]},
            'permissions': {'deny': ['Agent(orquestador-seguridad)']}}


def correr(*args):
    rc, o, e = _prueba.lanzar(SCRIPT, args, env=None)
    return rc, o + e


PUNTERO = 'Las otras skills de la seccion, con para que sirve cada una: `references/indice-seccion.md`.\n'


def skill(raiz, n, seccion=None, rol=None, desc='x', cuerpo=''):
    d = os.path.join(raiz, 'cerebro-digital', 'configuracion-ia', 'skills', n)
    os.makedirs(d, exist_ok=True)
    meta = ''
    if seccion or rol:
        meta = 'metadata:\n' + ('  seccion: %s\n' % seccion if seccion else '') + \
               ('  rol: %s        # solo en la puerta\n' % rol if rol else '')
    with open(os.path.join(d, 'SKILL.md'), 'w', encoding='utf-8', newline='\n') as h:
        h.write('---\nname: %s\ndescription: %s\n%s---\n\n# %s\n\n%s' % (n, desc, meta, n, cuerpo))


def escribir_settings(raiz, datos, crlf=False):
    os.makedirs(os.path.join(raiz, '.claude'), exist_ok=True)
    texto = json.dumps(datos, indent=2) + '\n'
    with open(os.path.join(raiz, '.claude', 'settings.json'), 'wb') as h:
        h.write((texto.replace('\n', '\r\n') if crlf else texto).encode('utf-8'))


def leer_bytes(raiz, rel):
    ruta = os.path.join(raiz, rel)
    return open(ruta, 'rb').read() if os.path.isfile(ruta) else None


def indice_rel(puerta):
    return os.path.join('cerebro-digital', 'configuracion-ia', 'skills', puerta, 'references', 'indice-seccion.md')


def armar(base, nombre):
    """Un repo de mentira con la Puerta adoptada: cuatro secciones, una con una skill ASIGNADA (archify)."""
    raiz = os.path.join(base, nombre)
    skill(raiz, 'orq', 'conocimiento', 'puerta', 'Coordina todo. Usar siempre.', PUNTERO)
    skill(raiz, 'analista', 'conocimiento', None, '>-\n  Extrae requisitos\n  de documentos. Segunda oracion.')
    skill(raiz, 'citada', 'conocimiento', None, '"Con comillas: y dos puntos. Y mas."')
    skill(raiz, 'justa', 'conocimiento', None, 'b' * 299 + '. Despues.')
    skill(raiz, 'larga', 'conocimiento', None, ('palabra ' * 60).strip())
    skill(raiz, 'pasada', 'conocimiento', None, 'c' * 301 + '. Otra.')
    # bordes del corte en el ultimo espacio antes de 300: una palabra que termina justo en 300, y una que la cruza
    skill(raiz, 'borde-justo', 'conocimiento', None, 'a' * 295 + ' bbbb cccc')
    skill(raiz, 'borde-pasado', 'conocimiento', None, 'a' * 295 + ' bbbbb c')
    skill(raiz, 'tick', 'tickets', 'puerta', 'Puerta de tickets.', PUNTERO)
    skill(raiz, 'redactar', 'tickets', None, 'Redacta tickets. Usar cuando se pida.')
    skill(raiz, 'sola', 'diseno', 'puerta', 'Disena.')
    skill(raiz, 'arq', 'arquitectura', 'puerta', 'Arquitectura.', PUNTERO)
    skill(raiz, 'archify', None, None, 'Create diagrams. Use when asked.')
    escribir_settings(raiz, SETTINGS)
    return raiz


def codigos(ps, raiz):
    return sorted(set(c for c, _ in ps.problemas(raiz)))


def skill2(raiz, n, seccion, sub=None, rol=None, desc='x', cuerpo=''):
    """Una skill con metadata.seccion y, opcional, metadata.subseccion y metadata.rol."""
    d = os.path.join(raiz, 'cerebro-digital', 'configuracion-ia', 'skills', n)
    os.makedirs(d, exist_ok=True)
    meta = 'metadata:\n  seccion: %s\n' % seccion + ('  subseccion: %s\n' % sub if sub else '') + \
           ('  rol: %s\n' % rol if rol else '')
    with open(os.path.join(d, 'SKILL.md'), 'w', encoding='utf-8', newline='\n') as h:
        h.write('---\nname: %s\ndescription: %s\n%s---\n\n# %s\n\n%s' % (n, desc, meta, n, cuerpo))


def armar_niveles(base, nombre):
    """Un repo de mentira con la Puerta en dos niveles: el rol `analista` (puerta rol-an) con las subsecciones tickets
    (subpuerta tk, dos skills mas) y tablero (una sola skill, sin subpuerta); el rol `dev` (puerta rol-dev) con una sola
    subseccion; y `orq`, un rol de una sola skill."""
    raiz = os.path.join(base, nombre)
    skill2(raiz, 'rol-an', 'analista', None, 'puerta', 'Rol analista. Tickets y tablero.', PUNTERO)
    skill2(raiz, 'tk', 'analista', 'tickets', 'subpuerta', 'Subseccion tickets. Redactar y auditar.', PUNTERO)
    skill2(raiz, 'tk-redactar', 'analista', 'tickets', None, 'Redacta el texto de un ticket. Mas.')
    skill2(raiz, 'tk-auditar', 'analista', 'tickets', None, 'Audita un ticket. Mas.')
    skill2(raiz, 'tab-leer', 'analista', 'tablero', None, 'Lee la tarjeta del tablero. Mas.')
    skill2(raiz, 'rol-dev', 'desarrollo', None, 'puerta', 'Rol desarrollo.', PUNTERO)
    skill2(raiz, 'dev-codigo', 'desarrollo', 'codigo', None, 'Programa el back. Mas.')
    skill2(raiz, 'orq', 'orquestador', None, 'puerta', 'Coordina.')
    escribir_settings(raiz, SETTINGS)
    return raiz


def fase_niveles(ps, tmp):
    print('== puerta-skills: dos niveles, rol y subseccion')
    raiz = armar_niveles(tmp, 'niveles')
    subs = ps.subsecciones(raiz)
    caso('subsecciones(): la subpuerta y las skills de cada (rol, subseccion)',
         subs == {('analista', 'tickets'): {'subpuerta': 'tk', 'subpuertas': ['tk'],
                                            'skills': ['tk', 'tk-auditar', 'tk-redactar']},
                  ('analista', 'tablero'): {'subpuerta': None, 'subpuertas': [], 'skills': ['tab-leer']},
                  ('desarrollo', 'codigo'): {'subpuerta': None, 'subpuertas': [], 'skills': ['dev-codigo']}}, str(subs))
    datos = ps._datos(raiz)
    caso('la etiqueta de acierto es rol/subseccion, o el rol solo si no tiene subseccion',
         datos['tk-redactar']['grupo'] == 'analista/tickets' and datos['rol-an']['grupo'] == 'analista'
         and datos['orq']['grupo'] == 'orquestador', str({n: d['grupo'] for n, d in datos.items()}))
    secs = ps.secciones(raiz)
    con = ps._con_indice(datos, secs, ps.subsecciones(raiz))
    caso('llevan indice la puerta del rol (varias skills) y la subpuerta con skills a su cargo; no la de un rol de una '
         'sola skill ni una subseccion sin subpuerta',
         con == {'rol-an': ('seccion', 'analista'), 'rol-dev': ('seccion', 'desarrollo'), 'tk': ('sub', 'analista', 'tickets')},
         str(con))
    indice = ps.indice_esperado(raiz, 'analista')
    caso('el indice del rol agrupa por subseccion, la subpuerta primero y el resto por nombre',
         indice is not None and indice.index('## tablero') < indice.index('## tickets')
         and indice.index('`tk`') < indice.index('`tk-auditar`') < indice.index('`tk-redactar`'), str(indice))
    caso('el indice del rol lleva la nota de los grupos y no repite la puerta del rol',
         indice is not None and ps.INTRO_SUBS in indice and '`rol-an`' not in indice, str(indice))
    caso('sin subsecciones el indice del rol sigue siendo la lista plana de siempre',
         '## ' not in ps.indice_esperado(armar(tmp, 'plano'), 'conocimiento'))
    caso('overrides: todo lo que no es puerta del rol va name-only, subpuertas incluidas (y las ASIGNADAS, como siempre)',
         ps.overrides_esperados(raiz) == {n: 'name-only' for n in ('dev-codigo', 'tab-leer', 'tk', 'tk-auditar', 'tk-redactar')
                                          + tuple(ps.ASIGNADAS)},
         str(ps.overrides_esperados(raiz)))
    caso('sin generar, faltan los indices: HALLAZGO indice', 'indice' in codigos(ps, raiz), str(ps.problemas(raiz)))
    ps.generar(raiz)
    caso('despues de --generar no queda ningun problema', ps.problemas(raiz) == [], str(ps.problemas(raiz)))
    sub_ruta = os.path.join(raiz, ps.SKILLS, 'tk', ps.INDICE)
    texto = open(sub_ruta, encoding='utf-8').read() if os.path.isfile(sub_ruta) else ''
    caso('la subpuerta tiene su propio indice, con sus dos skills y sin los de otras subsecciones',
         '`tk-redactar`' in texto and '`tk-auditar`' in texto and '`tab-leer`' not in texto and '`tk`' not in texto, texto)
    for n in ('tab-leer', 'dev-codigo'):
        caso('%s (una sola skill en su subseccion, sin subpuerta) no lleva indice' % n,
             not os.path.isfile(os.path.join(raiz, ps.SKILLS, n, ps.INDICE)))
    antes = leer_bytes(raiz, indice_rel('tk'))
    ps.generar(raiz)
    caso('--generar es idempotente', leer_bytes(raiz, indice_rel('tk')) == antes)

    print('== puerta-skills: los HALLAZGOS nuevos de los dos niveles')
    r2 = armar_niveles(tmp, 'niveles-sin-sub')
    ps.generar(r2)
    skill2(r2, 'suelta', 'analista', None, None, 'Sin subseccion.')
    caso('una skill de un rol con subsecciones sin metadata.subseccion: HALLAZGO sin-subseccion',
         'sin-subseccion' in codigos(ps, r2), str(ps.problemas(r2)))
    r3 = armar_niveles(tmp, 'niveles-subpuerta')
    ps.generar(r3)
    skill2(r3, 'otra-tk', 'analista', 'tickets', 'subpuerta', 'Otra subpuerta.', PUNTERO)
    caso('dos subpuertas en la misma subseccion: HALLAZGO varias-subpuertas',
         'varias-subpuertas' in codigos(ps, r3), str(ps.problemas(r3)))
    r4 = armar_niveles(tmp, 'niveles-sp-sin-sub')
    ps.generar(r4)
    skill2(r4, 'sp', 'analista', None, 'subpuerta', 'Subpuerta sin subseccion.')
    caso('una subpuerta sin metadata.subseccion: HALLAZGO subpuerta-sin-subseccion',
         'subpuerta-sin-subseccion' in codigos(ps, r4), str(ps.problemas(r4)))
    r5 = armar_niveles(tmp, 'niveles-sin-puntero')
    ps.generar(r5)
    ruta = os.path.join(r5, ps.SKILLS, 'tk', 'SKILL.md')
    with open(ruta, encoding='utf-8') as h:
        t = h.read()
    with open(ruta, 'w', encoding='utf-8', newline='\n') as h:
        h.write(t.replace(PUNTERO, ''))
    caso('la subpuerta que no nombra su indice: HALLAZGO puerta-sin-indice',
         'puerta-sin-indice' in codigos(ps, r5), str(ps.problemas(r5)))
    r6 = armar_niveles(tmp, 'niveles-rol-invalido')
    skill2(r6, 'rara', 'analista', 'tickets', 'subporton', 'Rol raro.')
    caso('metadata.rol fuera de puerta/subpuerta: HALLAZGO rol-invalido', 'rol-invalido' in codigos(ps, r6), str(ps.problemas(r6)))

    print('== puerta-skills: skills.disabled de .gemini/settings.json')
    r7 = armar_niveles(tmp, 'niveles-gemini')
    ps.generar(r7)
    caso('sin .gemini/settings.json no hay hallazgo de gemini (lo avisa verificar-skills) ni se crea', 'gemini' not in codigos(ps, r7)
         and not os.path.exists(os.path.join(r7, ps.GEMINI)))
    os.makedirs(os.path.join(r7, '.gemini'))
    with open(os.path.join(r7, ps.GEMINI), 'w', encoding='utf-8', newline='\n') as h:
        h.write(json.dumps({'general': {'x': 1}, 'skills': {'enabled': True, 'disabled': ['vieja']}}, indent=2) + '\n')
    caso('skills.disabled distinto del esperado: HALLAZGO gemini', 'gemini' in codigos(ps, r7), str(ps.problemas(r7)))
    ps.generar(r7)
    g = json.loads(open(os.path.join(r7, ps.GEMINI), encoding='utf-8').read())
    caso('--generar escribe skills.disabled: las que no son puerta ni subpuerta, ordenadas, y respeta el resto del archivo',
         g['skills']['disabled'] == ps.gemini_esperado(r7) and g['general'] == {'x': 1} and g['skills'].get('enabled') is True
         and 'tk-redactar' in g['skills']['disabled'] and 'rol-an' not in g['skills']['disabled'], str(g))
    caso('la subpuerta queda activa en Gemini (no esta en skills.disabled)', 'tk' not in g['skills']['disabled'], str(g))
    caso('con skills.disabled al dia no queda ningun hallazgo', ps.problemas(r7) == [], str(ps.problemas(r7)))
    with open(os.path.join(r7, ps.GEMINI), 'w', encoding='utf-8') as h:
        h.write('{ esto no es json')
    caso('.gemini/settings.json que no es JSON: HALLAZGO gemini', 'gemini' in codigos(ps, r7), str(ps.problemas(r7)))
    os.remove(os.path.join(r7, ps.SKILLS, 'tk', ps.INDICE))
    ajustes_antes = leer_bytes(r7, ps.SETTINGS)
    bloqueos, cambios = ps.generar(r7)
    caso('--generar con .gemini/settings.json ilegible no escribe NADA (ni indices ni skillOverrides) y lo dice (M-111)',
         [c for c, _t in bloqueos] == ['gemini'] and cambios == []
         and not os.path.isfile(os.path.join(r7, ps.SKILLS, 'tk', ps.INDICE)) and leer_bytes(r7, ps.SETTINGS) == ajustes_antes,
         str((bloqueos, [c[0] for c in cambios])))

    print('== puerta-skills: el lector de gemini -p stream-json y --motor')
    flujo = '\n'.join(('Warning: True color (24-bit) support not detected.',
                       '{"type":"init","model":"gemini-3.1-pro-preview"}',
                       '{"type":"message","role":"user","content":"el pedido"}',
                       '{"type":"tool_use","tool_name":"read_file","parameters":{"file_path":"a.md"}}',
                       '{"type":"tool_result","output":"texto leido"}',
                       '{"type":"message","role":"assistant","content":"{\\"1\\": ","delta":true}',
                       '{"type":"message","role":"assistant","content":"\\"tk\\"}","delta":true}',
                       'linea suelta que no es JSON',
                       '{"type":"result","status":"success"}'))
    resultado, usos, salidas = ps.leer_stream_gemini(flujo)
    caso('leer_stream_gemini junta los pedazos del asistente, no el mensaje del usuario', resultado == '{"1": "tk"}', repr(resultado))
    caso('leer_stream_gemini devuelve el uso de herramientas y sus salidas',
         usos == [{'name': 'read_file', 'input': {'file_path': 'a.md'}}] and salidas == ['texto leido'], str((usos, salidas)))
    caso('leer_stream_gemini sobre texto vacio no se cae', ps.leer_stream_gemini('') == ('', [], []))
    rc, o = correr('--probar-modelo', '--motor', 'otro')
    caso('--motor desconocido: SIN DATOS (2), no corre nada', rc == 2 and 'claude o gemini' in o, '%s %s' % (rc, o))
    caso('los motores son claude y gemini', ps.MOTORES == ('claude', 'gemini'))
    esperas, llamadas = [], []

    class _Vacia(object):
        stdout, stderr, returncode = '', '', 1

    def _run_falso(cmd, **kw):
        llamadas.append(cmd)
        return _Vacia()
    _sleep, _run = ps.time.sleep, ps.subprocess.run
    ps.time.sleep, ps.subprocess.run = esperas.append, _run_falso
    try:
        ps._ejecutor_gemini(tmp, os.path.join(tmp, 'gemini'))('un pedido')
    finally:
        ps.time.sleep, ps.subprocess.run = _sleep, _run
    caso('--motor gemini sin respuesta: %d intentos y no espera despues del ultimo (M-111)' % ps.GEMINI_INTENTOS,
         len(llamadas) == ps.GEMINI_INTENTOS and len(esperas) == ps.GEMINI_INTENTOS - 1, str((len(llamadas), esperas)))

    class _SinCuota(object):
        stdout, stderr, returncode = '', '[API Error: 429 Too Many Requests] RESOURCE_EXHAUSTED', 1
    esperas[:], llamadas[:] = [], []
    ps.time.sleep, ps.subprocess.run = esperas.append, lambda cmd, **kw: llamadas.append(cmd) or _SinCuota()
    try:
        ps._ejecutor_gemini(tmp, os.path.join(tmp, 'gemini'))('un pedido')
        cortada = None
    except ps.CorteDeCorrida as e:
        cortada = e.clase
    finally:
        ps.time.sleep, ps.subprocess.run = _sleep, _run
    caso('--motor gemini sin cuota: CorteDeCorrida en el primer intento, sin reintentar ni esperar (M-114)',
         cortada == 'sin_cuota' and len(llamadas) == 1 and esperas == [], str((cortada, len(llamadas), esperas)))
    caso('los juegos son frases y frases-control (el control, escrito a ciegas por otro agente)',
         [n for n, _r in ps.JUEGOS] == ['frases', 'frases-control'], str(ps.JUEGOS))
    extra = os.path.join(tmp, 'juegos-extra')
    os.makedirs(os.path.join(extra, ps.PUERTA_DIR))
    for f in ('frases-control-2.md', 'frases-control-10.md', 'frases-control-x.md', 'frases-control-3.txt'):
        open(os.path.join(extra, ps.PUERTA_DIR, f), 'w').close()
    caso('M-116: un juego de control extra (frases-control-<n>.md) se suma si existe, en orden; otros nombres no',
         [n for n, _r in ps.juegos_de(extra)] == ['frases', 'frases-control', 'frases-control-2', 'frases-control-10'],
         str(ps.juegos_de(extra)))
    caso('M-116: --juego acepta el control extra que existe y rechaza uno que no',
         ps._juego_arg(['--juego', 'frases-control-2'], extra) == ('frases-control-2', None)
         and ps._juego_arg(['--juego', 'frases-control-3'], extra)[1] is not None)
    caso('M-116: sin juegos extra, quedan los dos de siempre', [n for n, _r in ps.juegos_de(os.path.join(tmp, 'no-existe'))]
         == ['frases', 'frases-control'])
    caso('el comando de gemini es el ejecutable tal cual si no es un .cmd de npm',
         ps._comando_gemini(os.path.join(tmp, 'gemini')) == [os.path.join(tmp, 'gemini')])
    caso('un .cmd sin su gemini.js al lado se deja como esta (no inventa la ruta)',
         ps._comando_gemini(os.path.join(tmp, 'gemini.cmd')) == [os.path.join(tmp, 'gemini.cmd')])
    if os.name == 'nt' and shutil.which('node'):
        js = os.path.join(tmp, 'node_modules', '@google', 'gemini-cli', 'bundle')
        os.makedirs(js)
        open(os.path.join(js, 'gemini.js'), 'w').close()
        c = ps._comando_gemini(os.path.join(tmp, 'gemini.cmd'))
        caso('en Windows el .cmd de npm se reemplaza por node + gemini.js (cmd.exe corta el pedido en el primer salto de '
             'linea)', len(c) == 2 and c[1].endswith('gemini.js'), str(c))


def fase1(ps, tmp):
    print('== puerta-skills: secciones, indices y overrides (fase 1)')
    caso('archify es una skill ASIGNADA a arquitectura (vendida: no se edita)', ps.ASIGNADAS.get('archify') == 'arquitectura')
    raiz = armar(tmp, 'repo')
    s = ps.secciones(raiz)
    esperado = {'conocimiento': {'puerta': 'orq', 'puertas': ['orq'],
                                 'skills': ['analista', 'borde-justo', 'borde-pasado', 'citada', 'justa', 'larga',
                                            'orq', 'pasada']},
                'tickets': {'puerta': 'tick', 'puertas': ['tick'], 'skills': ['redactar', 'tick']},
                'diseno': {'puerta': 'sola', 'puertas': ['sola'], 'skills': ['sola']},
                'arquitectura': {'puerta': 'arq', 'puertas': ['arq'], 'skills': ['archify', 'arq']}}
    caso('secciones(): la puerta, las puertas y las skills de cada seccion, ordenadas', s == esperado, str(s))
    caso('la Puerta esta adoptada', ps.adoptada(raiz) is True)

    ind = ps.indice_esperado(raiz, 'conocimiento')
    esperado_ind = ('# \u00cdndice de la secci\u00f3n conocimiento\n\n' + INTRO + '\n\n'
                    '- `analista`: Extrae requisitos de documentos.\n'
                    '- `borde-justo`: ' + 'a' * 295 + ' bbbb...\n'
                    '- `borde-pasado`: ' + 'a' * 295 + '...\n'
                    '- `citada`: Con comillas: y dos puntos.\n'
                    '- `justa`: ' + 'b' * 299 + '.\n'
                    '- `larga`: ' + ' '.join(['palabra'] * 37) + '...\n'
                    '- `pasada`: ' + 'c' * 300 + '...\n')
    caso('indice: encabezado, aviso de generado y una linea por cada OTRA skill, ordenadas', ind == esperado_ind,
         repr(ind)[-600:])
    caso('indice: no menciona el buscador (orientativo: con su acierto medido puede confundir al modelo)',
         '--buscar' not in ps.indice_esperado(raiz, 'tickets')
         and ps.indice_esperado(raiz, 'tickets').endswith('- `redactar`: Redacta tickets.\n'),
         repr(ps.indice_esperado(raiz, 'tickets'))[-200:])
    caso('indice: la descripcion plegada se corta en la primera oracion', '`analista`: Extrae requisitos de documentos.\n' in ind)
    caso('indice: una oracion de 300 justos entra entera', '- `justa`: ' + 'b' * 299 + '.\n' in ind)
    caso('indice: de 301 en adelante y sin espacios se corta a 300', '- `pasada`: ' + 'c' * 300 + '...\n' in ind)
    caso('indice: el corte va en el ultimo espacio antes de 300, no a mitad de palabra',
         '- `larga`: ' + ' '.join(['palabra'] * 37) + '...\n' in ind)
    caso('indice: una palabra que termina justo en 300 entra entera', '- `borde-justo`: ' + 'a' * 295 + ' bbbb...\n' in ind)
    caso('indice: una palabra que cruza el 300 queda afuera', '- `borde-pasado`: ' + 'a' * 295 + '...\n' in ind)
    caso('indice: una seccion de una sola skill no tiene indice (None)', ps.indice_esperado(raiz, 'diseno') is None,
         repr(ps.indice_esperado(raiz, 'diseno')))
    caso('indice: la ASIGNADA aparece en el de su seccion', '- `archify`: Create diagrams.\n' in ps.indice_esperado(raiz, 'arquitectura'))

    ov = ps.overrides_esperados(raiz)
    nombres = ['analista', 'archify', 'borde-justo', 'borde-pasado', 'citada', 'justa', 'larga', 'modern-web-guidance',
               'pasada', 'redactar']
    caso('overrides: name-only para cada skill que no es puerta (ASIGNADA incluida), ordenados',
         list(ov.items()) == [(n, 'name-only') for n in nombres], str(ov))
    # M-084: la ASIGNADA instalada global (fuera de la fuente) igual va name-only (skillOverrides es por nombre)
    sin = armar(tmp, 'repo-sin-asignada')
    shutil.rmtree(os.path.join(sin, 'cerebro-digital', 'configuracion-ia', 'skills', 'archify'))
    ov_sin = ps.overrides_esperados(sin)
    caso('overrides: la ASIGNADA ausente de la fuente igual va name-only, sin entrar a secciones',
         ov_sin.get('archify') == 'name-only' and 'archify' not in ps.secciones(sin)['arquitectura']['skills'], str(ov_sin))
    # M-095: modern-web-guidance ("MANDATORY: Execute FIRST") nunca en el repo, siempre name-only: no le gana a desarrollo
    caso('overrides: modern-web-guidance es ASIGNADA a desarrollo y va name-only sin estar en la fuente',
         ps.ASIGNADAS.get('modern-web-guidance') == 'desarrollo' and ov_sin.get('modern-web-guidance') == 'name-only', str(ov_sin))

    c = codigos(ps, raiz)
    caso('sin generar: HALLAZGO de indice y de overrides', c == ['indice', 'overrides'], str(ps.problemas(raiz)))
    caso('el hallazgo de indice dice como arreglarlo',
         any('python -I bin/puerta-skills.py --generar' in t for k, t in ps.problemas(raiz) if k == 'indice'))
    rc, out = correr('--verificar', '--raiz', raiz)
    caso('--verificar con problemas: 1, HALLAZGO y lo que no mira', rc == 1 and out.startswith('HALLAZGO')
         and 'NO mira' in out, out[:400])

    antes = leer_bytes(raiz, os.path.join('.claude', 'settings.json'))
    rc, out = correr('--generar', '--dry-run', '--raiz', raiz)
    caso('--generar --dry-run: dice que cambiaria y no escribe nada',
         rc == 0 and 'indice-seccion.md' in out and 'settings.json' in out
         and leer_bytes(raiz, os.path.join('.claude', 'settings.json')) == antes
         and leer_bytes(raiz, indice_rel('orq')) is None, out[:400])

    rc, out = correr('--generar', '--raiz', raiz)
    caso('--generar: 0', rc == 0, out[:400])
    caso('--generar: escribe el indice de cada puerta, con el contenido exacto (UTF-8)',
         all(leer_bytes(raiz, indice_rel(p)) == ps.indice_esperado(raiz, sec).encode('utf-8')
             for p, sec in (('orq', 'conocimiento'), ('tick', 'tickets'), ('arq', 'arquitectura'))))
    caso('--generar: no escribe indice en una skill que no es puerta', leer_bytes(raiz, indice_rel('analista')) is None)
    caso('--generar: no escribe indice en la puerta de una seccion de una sola skill', leer_bytes(raiz, indice_rel('sola')) is None)
    crudo = leer_bytes(raiz, os.path.join('.claude', 'settings.json'))
    d = json.loads(crudo.decode('utf-8'))
    caso('--generar: settings.json con skillOverrides esperados', d.get('skillOverrides') == ov, str(d.get('skillOverrides')))
    caso('--generar: conserva hooks y permissions tal cual, y en su orden',
         list(d) == ['hooks', 'permissions', 'skillOverrides'] and d['hooks'] == SETTINGS['hooks']
         and d['permissions'] == SETTINGS['permissions'], str(list(d)))
    caso('--generar: el formato es indent 2 con LF', crudo == (json.dumps(d, indent=2) + '\n').encode('utf-8'))
    caso('despues de generar: sin problemas', ps.problemas(raiz) == [], str(ps.problemas(raiz)))
    rc, out = correr('--verificar', '--raiz', raiz)
    caso('--verificar al dia: 0 y OK', rc == 0 and out.startswith('OK'), out[:400])

    fotos = {rel: leer_bytes(raiz, rel) for rel in [os.path.join('.claude', 'settings.json')] +
             [indice_rel(p) for p in ('orq', 'tick', 'arq')]}
    rc, out = correr('--generar', '--raiz', raiz)
    caso('--generar dos veces no cambia un byte (idempotente)',
         rc == 0 and all(leer_bytes(raiz, rel) == b for rel, b in fotos.items()), out[:400])
    caso('--generar sin nada que cambiar lo dice', 'nada que cambiar' in out, out[:400])

    crlf = armar(tmp, 'crlf')
    escribir_settings(crlf, SETTINGS, crlf=True)
    correr('--generar', '--raiz', crlf)
    crudo = leer_bytes(crlf, os.path.join('.claude', 'settings.json'))
    caso('--generar: un settings.json con CRLF sigue con CRLF', b'\r\n' in crudo and b'\n' not in crudo.replace(b'\r\n', b''),
         repr(crudo[:80]))

    print('== puerta-skills: cada HALLAZGO')

    def mutado(nombre, cambio):
        r = armar(tmp, nombre)
        correr('--generar', '--raiz', r)
        cambio(r)
        return r

    r = mutado('sin-seccion', lambda r: skill(r, 'analista', None, None, 'Extrae.'))
    caso('una skill de la fuente sin metadata.seccion: HALLAZGO sin-seccion',
         'sin-seccion' in codigos(ps, r) and any('analista' in t for k, t in ps.problemas(r) if k == 'sin-seccion'),
         str(ps.problemas(r)))
    r = mutado('asignada', lambda r: None)
    caso('una ASIGNADA sin metadata no es sin-seccion', 'sin-seccion' not in codigos(ps, r), str(ps.problemas(r)))
    r = mutado('sin-puerta', lambda r: skill(r, 'tick', 'tickets', None, 'Puerta de tickets.'))
    caso('una seccion sin puerta: HALLAZGO sin-puerta',
         'sin-puerta' in codigos(ps, r) and any('tickets' in t for k, t in ps.problemas(r) if k == 'sin-puerta'),
         str(ps.problemas(r)))
    caso('una seccion sin puerta: secciones() da puerta None', ps.secciones(r)['tickets']['puerta'] is None)
    r = mutado('dos-puertas', lambda r: skill(r, 'redactar', 'tickets', 'puerta', 'Redacta.'))
    caso('una seccion con dos puertas: HALLAZGO varias-puertas, con las dos',
         'varias-puertas' in codigos(ps, r) and any('redactar' in t and 'tick' in t for k, t in ps.problemas(r)
                                                    if k == 'varias-puertas'), str(ps.problemas(r)))
    caso('con dos puertas: secciones() da puerta None y las lista', ps.secciones(r)['tickets']['puerta'] is None
         and ps.secciones(r)['tickets']['puertas'] == ['redactar', 'tick'])
    r = mutado('rol-raro', lambda r: skill(r, 'redactar', 'tickets', 'jefa', 'Redacta.'))
    caso('un rol que no es puerta: HALLAZGO rol-invalido', 'rol-invalido' in codigos(ps, r)
         and any('jefa' in t for k, t in ps.problemas(r) if k == 'rol-invalido'), str(ps.problemas(r)))
    r = mutado('sin-indice', lambda r: os.remove(os.path.join(r, indice_rel('orq'))))
    caso('el indice de una puerta ausente: HALLAZGO indice', codigos(ps, r) == ['indice'], str(ps.problemas(r)))

    def tocar_indice(r):
        with open(os.path.join(r, indice_rel('tick')), 'a', encoding='utf-8') as h:
            h.write('- `a-mano`: algo.\n')
    r = mutado('indice-viejo', tocar_indice)
    caso('el indice de una puerta distinto del esperado: HALLAZGO indice', codigos(ps, r) == ['indice']
         and any('tick' in t and '--generar' in t for k, t in ps.problemas(r)), str(ps.problemas(r)))
    r = mutado('skill-nueva', lambda r: skill(r, 'nueva', 'tickets', None, 'Nueva.'))
    caso('una skill nueva sin regenerar: HALLAZGO indice y overrides', codigos(ps, r) == ['indice', 'overrides'],
         str(ps.problemas(r)))

    def sacar_override(r):
        escribir_settings(r, dict(SETTINGS, skillOverrides={n: 'name-only' for n in nombres[1:]}))
    r = mutado('override-falta', sacar_override)
    caso('skillOverrides distinto del esperado: HALLAZGO overrides', codigos(ps, r) == ['overrides']
         and any('analista' in t for k, t in ps.problemas(r)), str(ps.problemas(r)))

    def puerta_con_override(r):
        ov2 = dict(ov)
        ov2['orq'] = 'name-only'
        escribir_settings(r, dict(SETTINGS, skillOverrides=ov2))
    r = mutado('puerta-override', puerta_con_override)
    caso('una puerta con skillOverrides: HALLAZGO puerta-con-override', 'puerta-con-override' in codigos(ps, r)
         and any('orq' in t for k, t in ps.problemas(r) if k == 'puerta-con-override'), str(ps.problemas(r)))

    def indice_en_sola(r):
        os.makedirs(os.path.dirname(os.path.join(r, indice_rel('sola'))), exist_ok=True)
        with open(os.path.join(r, indice_rel('sola')), 'w', encoding='utf-8') as h:
            h.write('viejo\n')
    r = mutado('sobrante-sola', indice_en_sola)
    caso('un indice en la puerta de una seccion de una sola skill: HALLAZGO indice-sobrante',
         codigos(ps, r) == ['indice-sobrante'] and any('sola' in t for k, t in ps.problemas(r)), str(ps.problemas(r)))
    rc, out = correr('--generar', '--raiz', r)
    caso('--generar borra el indice sobrante', rc == 0 and leer_bytes(r, indice_rel('sola')) is None
         and ps.problemas(r) == [], out[:400])

    def cambiar_puerta(r):
        skill(r, 'tick', 'tickets', None, 'Puerta de tickets.')
        skill(r, 'redactar', 'tickets', 'puerta', 'Redacta tickets.', PUNTERO)
    r = mutado('deja-de-ser-puerta', cambiar_puerta)
    caso('una skill que deja de ser puerta: su indice viejo es indice-sobrante',
         {'indice', 'indice-sobrante'} <= set(codigos(ps, r)) and any('tick' in t for k, t in ps.problemas(r)
                                                                if k == 'indice-sobrante'), str(ps.problemas(r)))
    rc, out = correr('--generar', '--raiz', r)
    caso('--generar mueve el indice a la puerta nueva', rc == 0 and leer_bytes(r, indice_rel('tick')) is None
         and leer_bytes(r, indice_rel('redactar')) is not None and ps.problemas(r) == [], out[:400] + str(ps.problemas(r)))

    r = mutado('puerta-muda', lambda r: skill(r, 'tick', 'tickets', 'puerta', 'Puerta de tickets.', 'Cuerpo vacio.\n'))
    caso('la puerta de una seccion de varias skills que no apunta a su indice: HALLAZGO puerta-sin-indice',
         codigos(ps, r) == ['puerta-sin-indice'] and any('tick' in t for k, t in ps.problemas(r)), str(ps.problemas(r)))

    r = mutado('estructura-rota', lambda r: skill(r, 'redactar', 'tickets', 'puerta', 'Redacta.'))
    antes = leer_bytes(r, os.path.join('.claude', 'settings.json'))
    skill(r, 'otra-nueva', 'tickets', None, 'Otra.')
    rc, out = correr('--generar', '--raiz', r)
    caso('--generar con la estructura rota (dos puertas): 1 y no escribe nada',
         rc == 1 and 'varias-puertas' in out and leer_bytes(r, os.path.join('.claude', 'settings.json')) == antes, out[:400])

    print('== puerta-skills: la Puerta no adoptada')
    na = os.path.join(tmp, 'no-adoptada')
    skill(na, 'una', None, None, 'Una.')
    skill(na, 'archify', None, None, 'Diagramas.')
    escribir_settings(na, SETTINGS)
    antes = leer_bytes(na, os.path.join('.claude', 'settings.json'))
    caso('sin ninguna metadata.seccion: no adoptada y sin problemas (no frena)',
         ps.adoptada(na) is False and ps.problemas(na) == [], str(ps.problemas(na)))
    rc, out = correr('--verificar', '--raiz', na)
    caso('--verificar no adoptada: 0 y lo dice', rc == 0 and 'no est' in out and 'adoptada' in out, out[:300])
    rc, out = correr('--generar', '--raiz', na)
    caso('--generar no adoptada: no escribe nada',
         rc == 0 and leer_bytes(na, os.path.join('.claude', 'settings.json')) == antes, out[:300])

    print('== puerta-skills: sin settings.json')
    ss = armar(tmp, 'sin-settings')
    correr('--generar', '--raiz', ss)
    os.remove(os.path.join(ss, '.claude', 'settings.json'))
    caso('sin .claude/settings.json: no es HALLAZGO, queda como nota', ps.problemas(ss) == []
         and any('settings.json' in n for n in ps.notas(ss)), str(ps.problemas(ss)) + str(ps.notas(ss)))


PUERTA_DIR = os.path.join('cerebro-digital', 'configuracion-ia', 'puerta-de-skills')


def escribir(raiz, rel, texto):
    ruta = os.path.join(raiz, rel)
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    with open(ruta, 'w', encoding='utf-8', newline='\n') as h:
        h.write(texto)


def tabla(cab, filas):
    return '# Corpus de mentira\n\n| %s | %s |\n|---|---|\n' % cab + ''.join('| %s | %s |\n' % f for f in filas)


def frutas(base, nombre):
    """Cuatro skills simetricas en dos secciones: cada una con una palabra propia (manzana, pera, uva, kiwi)."""
    raiz = os.path.join(base, nombre)
    skill(raiz, 'manzana', 's1', 'puerta', 'Trata manzanas. Usar cuando se pida "corta la manzana".', PUNTERO)
    skill(raiz, 'pera', 's1', None, 'Trata peras. Usar cuando se pida "pela la pera".')
    skill(raiz, 'uva', 's2', 'puerta', 'Trata uvas. Usar cuando se pida "pisa la uva".', PUNTERO)
    skill(raiz, 'kiwi', 's2', None, 'Trata kiwis. Usar cuando se pida "abre el kiwi".')
    return raiz


def corpus(raiz, frases, control=(('pela la pera', 'pera'), ('pisa la uva', 'uva'))):
    escribir(raiz, os.path.join(PUERTA_DIR, 'frases.md'), tabla(('Pedido', 'Skill esperada'), frases))
    if control is not None:
        escribir(raiz, os.path.join(PUERTA_DIR, 'frases-control.md'), tabla(('Pedido', 'Skill esperada'), control))


def fase2(ps, tmp):
    print('== puerta-skills: normalizacion y raiz simple (fase 2)')
    caso('palabras: minusculas, sin acentos, sin signos, sin palabras vacias (castellano)',
         ps.palabras('\u00bfAudit\u00e1 la Configuraci\u00f3n del Servidor, por favor?') == ['audita', 'configuracion', 'servidor'],
         str(ps.palabras('\u00bfAudit\u00e1 la Configuraci\u00f3n del Servidor, por favor?')))
    caso('palabras: palabras vacias en ingles', ps.palabras('Review the code of this repo') == ['review', 'code', 'repo'],
         str(ps.palabras('Review the code of this repo')))
    caso('palabras: la enie pierde la tilde', ps.palabras('Dise\u00f1\u00e1 la pantalla') == ['disena', 'pantalla'],
         str(ps.palabras('Dise\u00f1\u00e1 la pantalla')))
    familias = (('audit\u00e1', 'auditar', 'auditor\u00eda', 'auditor\u00edas', 'audit'),
                ('revis\u00e1', 'revisar', 'revisi\u00f3n', 'revisiones', 'revisado'),
                ('ticket', 'tickets'), ('servidor', 'servidores'), ('configurar', 'configuraci\u00f3n'),
                ('deploy', 'deploys', 'deployment'), ('test', 'tests', 'testing'))
    for fam in familias:
        t = ps.terminos(' '.join(fam))
        caso('raiz simple: %s se encuentran' % '/'.join(fam), len(t) == len(fam) and len(set(t)) == 1, str(t))
    caso('raiz simple: dos palabras distintas no colapsan (servidor / tablero)',
         len(set(ps.terminos('servidor tablero'))) == 2, str(ps.terminos('servidor tablero')))

    print('== puerta-skills: sinonimos')
    r = os.path.join(tmp, 'sinonimos')
    skill(r, 'operar', 'op', 'puerta', 'Opera servidores. Usar cuando se pida "reinicia el servidor".')
    skill(r, 'cargar', 'tk', 'puerta', 'Carga tickets. Usar cuando se pida "carga el ticket".')
    caso('sin sinonimos.md: se busca igual, sin sinonimos (host no encuentra nada)',
         ps.buscar(r, 'apaga el host')['candidatas'] == [], str(ps.buscar(r, 'apaga el host')))
    escribir(r, os.path.join(PUERTA_DIR, 'sinonimos.md'),
             '# Sinonimos\n\n| T\u00e9rmino | Equivale a |\n|---|---|\n| servidor | host, m\u00e1quina |\n'
             '| `ticket` | tarjeta, work item |\n| tarjeta | card |\n')
    b = ps.buscar(r, 'apaga el host')
    caso('un sinonimo encuentra la skill (host = servidor)', b['decision'] == 'operar', str(b))
    b = ps.buscar(r, 'apaga la M\u00c1QUINA')
    caso('el sinonimo se normaliza igual (acentos, mayusculas)', b['decision'] == 'operar', str(b))
    b = ps.buscar(r, 'subi el work item')
    caso('un sinonimo de dos palabras (work item = ticket)', b['decision'] == 'cargar', str(b))
    b = ps.buscar(r, 'subi la card')
    caso('dos filas que comparten un termino son el mismo grupo (card = tarjeta = ticket)', b['decision'] == 'cargar', str(b))

    print('== puerta-skills: pesos y filtro de seccion')
    caso('pesos: frases > descripcion > nombre > titulos',
         [f for f, _ in sorted(ps.PESOS, key=lambda x: -x[1])] == ['frases', 'descripcion', 'nombre', 'titulos']
         and len(set(w for _, w in ps.PESOS)) == 4, str(ps.PESOS))
    caso('BM25 con k1=1.2 y b=0.75', ps.K1 == 1.2 and ps.B == 0.75)
    c = ps.campos('tomar-la-tarea', 'Toma tareas. Usar cuando se pida "agarro la #NNNN", \u00abempiezo con X\u00bb.',
                  '---\nname: x\n---\n\n# Tomar\n\n## Flujo\n\n### Detalle\n\n```bash\n# comentario\n```\n')
    caso('campos: las frases entre comillas (rectas y latinas) salen de la descripcion y van a su campo',
         c['frases'] == 'agarro la #NNNN empiezo con X' and 'agarro' not in c['descripcion']
         and 'empiezo' not in c['descripcion'] and 'Toma tareas' in c['descripcion'], str(c))
    caso('campos: el nombre partido por guiones; titulos # y ## fuera del codigo (### no)',
         c['nombre'] == 'tomar la tarea' and c['titulos'] == 'Tomar Flujo', str(c))
    r = os.path.join(tmp, 'pesos')
    skill(r, 'aa-desc', 'sa', 'puerta', 'Atiende zorro grande. Usar cuando se pida "mira el bosque".')
    skill(r, 'zz-frase', 'sb', 'puerta', 'Atiende bosque grande. Usar cuando se pida "mira el zorro".')
    b = ps.buscar(r, 'zorro')
    caso('la palabra en una frase de disparo pesa mas que en la descripcion',
         [c['skill'] for c in b['candidatas']] == ['zz-frase', 'aa-desc'], str(b))

    r = os.path.join(tmp, 'sin-cuerpo')
    skill(r, 'alfa', 'sa', 'puerta', 'Hace cosas varias.', 'Detalle: atiende el reintegro de gastos.\n')
    caso('el cuerpo del SKILL.md NO se indexa (medido: con cualquier peso baja el acierto)',
         ps.buscar(r, 'gastos')['candidatas'] == [], str(ps.buscar(r, 'gastos')))

    r = os.path.join(tmp, 'puerta-repite')
    skill(r, 'portal', 'tk', 'puerta', 'Puerta. Usar cuando se pida "audita la tarea", "carga el ticket".', PUNTERO)
    skill(r, 'revisora', 'tk', None, 'Mira lo escrito contra su origen, caso por caso, con foco en lo que falta. '
                                     'Usar cuando se pida "audit\u00e1 la tarea", "doble chequeo de lo escrito antes de '
                                     'empezar".')
    skill(r, 'otra-seccion', 'zz', 'puerta', 'Otra cosa. Usar cuando se pida "carga el ticket".')
    b = ps.buscar(r, 'audita la tarea')
    caso('una frase de disparo que la puerta repite de una skill de su seccion cuenta para la skill, no para la puerta',
         b['decision'] == 'revisora', str(b))
    caso('la frase que la puerta comparte con otra SECCION sigue siendo de la puerta',
         ps.indice_busqueda(r)['docs']['portal']['frases'][0].get(ps.terminos('ticket')[0]) == 1,
         str(ps.indice_busqueda(r)['docs']['portal']['frases']))

    r = frutas(tmp, 'frutas')
    b = ps.buscar(r, 'trata manzanas y uvas', seccion='s2')
    caso('--seccion: solo candidatas de esa seccion', b['candidatas'] and all(c['seccion'] == 's2' for c in b['candidatas'])
         and b['decision'] == 'uva', str(b))
    rc, out = correr('--buscar', 'corta la manzana', '--seccion', 's2', '--raiz', r)
    caso('--seccion: sin coincidencias en esa seccion, sin candidatas (2)', rc == 2 and 'sin candidatas' in out, out[:300])
    rc, out = correr('--buscar', 'manzana', '--seccion', 'no-existe', '--raiz', r)
    caso('--seccion inexistente: SIN DATOS (2) y lo dice', rc == 2 and 'no-existe' in out, out[:300])

    print('== puerta-skills: decision y AMBIGUO')
    caso('AMBIGUO: la segunda al 80% justo, de otra seccion', ps.decidir([('a', 's1', 100.0), ('b', 's2', 80.0)]) == (None, True))
    caso('no AMBIGUO: la segunda al 79,9%', ps.decidir([('a', 's1', 100.0), ('b', 's2', 79.9)]) == ('a', False))
    caso('AMBIGUO: el borde vale con otra escala (0,8 de 1,7)', ps.decidir([('a', 's1', 1.7), ('b', 's2', 1.36)]) == (None, True))
    caso('no AMBIGUO: empate en la MISMA seccion (decide la primera)',
         ps.decidir([('a', 's1', 100.0), ('b', 's1', 100.0)]) == ('a', False))
    caso('solo importan las dos primeras: la tercera de otra seccion no hace AMBIGUO',
         ps.decidir([('a', 's1', 100.0), ('b', 's1', 99.0), ('c', 's2', 98.0)]) == ('a', False))
    caso('una sola candidata: decide esa', ps.decidir([('a', 's1', 3.0)]) == ('a', False))
    caso('sin candidatas: ninguna decision', ps.decidir([]) == (None, False))
    b = ps.buscar(r, 'manzana uva')
    caso('empate entre secciones: AMBIGUO, desempate por nombre (manzana antes que uva)',
         b['ambiguo'] is True and b['decision'] is None and [c['skill'] for c in b['candidatas']][:2] == ['manzana', 'uva'], str(b))
    caso('determinismo: mismo pedido, mismo resultado', all(ps.buscar(r, 'manzana uva') == b for _ in range(3)))
    b = ps.buscar(r, 'manzana uva', top=1)
    caso('--top 1 corta la lista pero el AMBIGUO se calcula igual', len(b['candidatas']) == 1 and b['ambiguo'] is True, str(b))
    b = ps.buscar(r, 'xyzzy plugh')
    caso('sin ninguna coincidencia: sin candidatas', b['candidatas'] == [] and b['decision'] is None and not b['ambiguo'], str(b))
    caso('un pedido de solo palabras vacias: sin candidatas', ps.buscar(r, 'el de la por')['candidatas'] == [])

    rc, out = correr('--buscar', 'pela la pera', '--raiz', r)
    caso('--buscar: 0, la SUGERENCIA (orientativa), y cada candidata con seccion y puntaje',
         rc == 0 and out.startswith('SUGERENCIA') and 'DECISION' not in out and 'pera' in out and 's1' in out and 'puntaje' in out, out[:400])
    rc, out = correr('--buscar', 'manzana uva', '--raiz', r)
    caso('--buscar AMBIGUO: 1 y nombra las dos', rc == 1 and out.startswith('AMBIGUO') and 'manzana' in out
         and 'uva' in out, out[:400])
    rc, out = correr('--buscar', 'xyzzy', '--raiz', r)
    caso('--buscar sin coincidencias: 2 y "sin candidatas"', rc == 2 and 'sin candidatas' in out, out[:300])
    rc, out = correr('--buscar', 'trata manzanas', '--raiz', r, '--json')
    try:
        j = json.loads(out)
    except ValueError:
        j = {}
    caso('--buscar --json: candidatas con skill, seccion y puntaje; sugerencia (no decision) y ambiguo',
         rc == 0 and j.get('sugerencia') == 'manzana' and 'decision' not in j and j.get('ambiguo') is False
         and set(j['candidatas'][0]) == {'skill', 'seccion', 'puntaje'}, out[:400])
    rc, out = correr('--buscar', 'trata', '--raiz', r, '--top', '3', '--json')
    try:
        j = json.loads(out)
    except ValueError:
        j = {}
    caso('--top 3: como mucho 3 candidatas', len(j.get('candidatas') or []) == 3, out[:400])

    print('== puerta-skills: --probar contra un corpus de mentira')
    caso('UMBRAL es 0.90', ps.UMBRAL == 0.90)
    r = frutas(tmp, 'sin-corpus')
    rep = ps.probar(r)
    caso('sin corpus: SIN DATOS (2)', rep['veredicto'] == 2, str(rep)[:300])
    rc, out = correr('--probar', '--raiz', r)
    caso('--probar sin corpus: 2 y SIN DATOS', rc == 2 and out.startswith('SIN DATOS'), out[:300])

    r = frutas(tmp, 'nueve')
    corpus(r, [('corta la manzana', 'manzana')] * 5 + [('pela la pera', 'pera')] * 4 + [('pela la pera', 'manzana')])
    rep = ps.probar(r)
    caso('9 de 10 en el juego (y 90% en la seccion): OK (0)', rep['veredicto'] == 0
         and rep['juegos']['frases']['aciertos'] == 9 and rep['juegos']['frases']['pedidos'] == 10, str(rep)[:500])
    rc, out = correr('--probar', '--raiz', r)
    caso('--probar: lista el pedido que falla (pedido -> esperada / obtenida)',
         rc == 0 and 'pela la pera' in out and 'manzana' in out and 'pera' in out, out[:800])

    r = frutas(tmp, 'ocho')
    corpus(r, [('corta la manzana', 'manzana')] * 5 + [('pela la pera', 'pera')] * 3 + [('pela la pera', 'manzana')] * 2)
    rep = ps.probar(r)
    caso('8 de 10: HALLAZGO (1)', rep['veredicto'] == 1 and rep['juegos']['frases']['aciertos'] == 8, str(rep)[:500])
    rc, out = correr('--probar', '--raiz', r)
    caso('--probar con HALLAZGO: 1', rc == 1 and out.startswith('HALLAZGO'), out[:300])

    r = frutas(tmp, 'seccion-baja')
    corpus(r, [('corta la manzana', 'manzana')] * 10 + [('pisa la uva', 'uva')] * 8 + [('pisa la uva', 'kiwi')] * 2)
    rep = ps.probar(r)
    j = rep['juegos']['frases']
    caso('global 18/20 (90%) pero s2 en 8/10: HALLAZGO por la seccion',
         rep['veredicto'] == 1 and j['aciertos'] == 18 and j['pedidos'] == 20
         and j['secciones']['s2']['aciertos'] == 8 and j['secciones']['s1']['aciertos'] == 10, str(rep)[:600])

    r = frutas(tmp, 'control-mal')
    corpus(r, [('corta la manzana', 'manzana')] * 10, control=[('pela la pera', 'manzana')] * 2 + [('pela la pera', 'pera')] * 8)
    caso('el juego de control tambien decide: frases 10/10 y control 8/10, HALLAZGO', ps.probar(r)['veredicto'] == 1)
    rep = ps.probar(r, juego='frases')
    caso('--juego frases: corre solo ese juego (el control ni se mira) y su veredicto es OK',
         rep['veredicto'] == 0 and list(rep['juegos']) == ['frases'], str(rep)[:300])
    rc, out = correr('--probar', '--juego', 'frases', '--raiz', r)
    caso('--probar --juego frases: 0 y no imprime el control', rc == 0 and 'frases-control' not in out, out[:400])
    rc, out = correr('--probar', '--juego', 'otro', '--raiz', r)
    caso('--juego inexistente: SIN DATOS (2)', rc == 2 and 'otro' in out, out[:300])
    r = frutas(tmp, 'sin-control')
    corpus(r, [('corta la manzana', 'manzana')] * 10, control=None)
    caso('falta el juego de control (y no hay HALLAZGO): SIN DATOS', ps.probar(r)['veredicto'] == 2)

    r = frutas(tmp, 'mezcla')
    corpus(r, [('manzana uva', 'manzana'), ('uva', 'manzana'), ('pela la pera', 'pera'), ('`pisa la uva`', '`uva`')])
    j = ps.probar(r)['juegos']['frases']
    caso('cuenta aciertos, AMBIGUOS y errores por separado (2 / 1 / 1)',
         (j['aciertos'], j['ambiguos'], j['errores']) == (2, 1, 1), str(j)[:500])
    caso('el acierto de seccion: la top-1 en la seccion esperada (3 de 4)', j['seccion_aciertos'] == 3, str(j)[:500])
    caso('matriz de confusion: s1 se lleva 2 de s1 y s2 1 de s1; s2 se queda la suya',
         j['confusion'] == {'s1': {'s1': 2, 's2': 1}, 's2': {'s2': 1}}, str(j['confusion']))
    caso('los que fallan, con su obtenida (el AMBIGUO marcado)',
         sorted((f['pedido'], f['esperada'], f['obtenida'], f['ambiguo']) for f in j['fallan'])
         == [('manzana uva', 'manzana', 'manzana', True), ('uva', 'manzana', 'uva', False)], str(j['fallan']))
    rc, out = correr('--probar', '--raiz', r, '--json')
    try:
        jj = json.loads(out)
    except ValueError:
        jj = {}
    caso('--probar --json: veredicto y juegos', rc == 1 and jj.get('veredicto') == 'HALLAZGO'
         and 'frases' in (jj.get('juegos') or {}), out[:400])

    r = frutas(tmp, 'b-ninguna')
    corpus(r, [('corta la manzana', 'manzana')] * 27 + [('xyzzy plugh', 'ninguna'), ('pela la pera', 'ninguna'),
                                                        ('xyzzy', 'ninguna')])
    rep = ps.probar(r)
    j = rep['juegos']['frases']
    caso('buscador: "ninguna" esperada acierta sin candidatas; no es HALLAZGO del corpus; seccion aparte',
         rep['corpus'] == [] and j['secciones']['ninguna']['pedidos'] == 3 and j['secciones']['ninguna']['aciertos'] == 2,
         str(j)[:600])
    caso('buscador: la seccion "ninguna" con 3 pedidos (menos del minimo) no decide y se avisa; global 29/30: OK',
         rep['veredicto'] == 0 and any('ninguna' in a for a in rep['avisos']), str(rep)[:600])

    r = frutas(tmp, 'inexistente')
    corpus(r, [('corta la manzana', 'manzana')] * 10 + [('pela la pera', 'no-existe')])
    rep = ps.probar(r)
    caso('una skill esperada que no existe: HALLAZGO del corpus, nombrada, y fuera de la cuenta',
         rep['veredicto'] == 1 and any(e['esperada'] == 'no-existe' for e in rep['corpus'])
         and rep['juegos']['frases']['pedidos'] == 10, str(rep)[:500])
    rc, out = correr('--probar', '--raiz', r)
    caso('--probar: el error del corpus se ve en la salida', rc == 1 and 'no-existe' in out, out[:600])


def stream(resultado, usos=(), resultados=()):
    """Una salida de mentira de claude -p --output-format stream-json --verbose."""
    lineas = ['Warning: no stdin data received', json.dumps({'type': 'system', 'subtype': 'init'})]
    for u in usos:
        lineas.append(json.dumps({'type': 'assistant', 'message': {'content': [
            {'type': 'text', 'text': 'miro'}, {'type': 'tool_use', 'name': u[0], 'input': u[1]}]}}))
    for r in resultados:
        lineas.append(json.dumps({'type': 'user', 'message': {'content': [{'type': 'tool_result', 'content': r}]}}))
    if resultado is not None:
        lineas.append(json.dumps({'type': 'result', 'result': resultado}))
    return '\n'.join(lineas) + '\n'


class Claude(object):
    """claude de mentira: en el paso 1 contesta cada pedido numerado con el mapa {pedido: skill}; en el paso 2 (el
    pedido trae la puerta cargada) con mapa2, y si el pedido no esta ahi repite la del paso 1 (se queda en la puerta).
    usos y resultados van solo en el paso 1; usos2 solo en el paso 2. Registra lo que le pidieron."""

    def __init__(self, mapa, usos=(), resultados=(), crudo=None, omitir=(), mapa2=None, usos2=(), omitir2=(),
                 crudo2=None):
        self.mapa, self.usos, self.resultados, self.crudo, self.pedidos = mapa, usos, resultados, crudo, []
        self.omitir, self.mapa2, self.usos2, self.pedidos2 = omitir, mapa2 or {}, usos2, []
        self.omitir2, self.crudo2 = omitir2, crudo2

    def __call__(self, pedido):
        self.pedidos.append(pedido)
        paso2 = pedido.startswith(PASO2)
        if paso2:
            self.pedidos2.append(pedido)
            if self.crudo2 is not None:
                return self.crudo2
        if self.crudo is not None:
            return self.crudo
        resp = {}
        for linea in pedido.split('\n\n')[-1].split('\n'):
            m = re.match(r'^(\d+)\. (.*)$', linea)
            if m and m.group(2) not in (self.omitir2 if paso2 else self.omitir):
                uno = self.mapa.get(m.group(2), 'nada')
                resp[m.group(1)] = self.mapa2.get(m.group(2), uno) if paso2 else uno
        if paso2:
            return stream('```json\n%s\n```' % json.dumps(resp), self.usos2)
        return stream('Listo:\n```json\n%s\n```' % json.dumps(resp), self.usos, self.resultados)


PASO2 = 'Entraste por la skill'


def fase3(ps, tmp):
    print('== puerta-skills: --probar-modelo (fase 2, el ruteo del modelo)')
    # como en el archivo: 9 skills de a 5 pedidos seguidos
    filas = [('pedido %d' % i, 's%d' % ((i - 1) // 5)) for i in range(1, 46)]
    t = ps.tandas(filas, 5, 7)
    planas = [x for tt in t for x in tt]
    caso('tandas: cada pedido una sola vez, numerados de corrido en el orden nuevo',
         sorted(p for _n, p, _e in planas) == sorted(p for p, _e in filas)
         and [n for n, _p, _e in planas] == list(range(1, 46)), str(t[:2]))
    caso('tandas: de a 5 como mucho (9 tandas)', len(t) == 9 and all(len(x) <= 5 for x in t), str([len(x) for x in t]))
    caso('tandas: ninguna repite la skill esperada cuando se puede (5 por skill, 9 tandas)',
         all(len(set(e for _n, _p, e in x)) == len(x) for x in t), str(t))
    caso('tandas: la misma semilla da las mismas tandas', ps.tandas(filas, 5, 7) == t)
    caso('tandas: otra semilla, otro orden', ps.tandas(filas, 5, 8) != t)
    caso('tandas: dentro de una skill, el orden tambien se mezcla (no sale pedido 1, 6, 11... siempre)',
         any([p for _n, p, _e in x] != sorted([p for _n, p, _e in x], key=lambda s: int(s.split()[1]))
             for s in range(1, 30) for x in ps.tandas(filas, 5, s)))
    filas2 = [('a%d' % i, 'x') for i in range(12)] + [('b%d' % i, 'y') for i in range(8)]
    t2 = ps.tandas(filas2, 5, 1)
    caso('tandas: si no se puede evitar repetir, la skill se reparte parejo (12 en 4 tandas: 3 por tanda)',
         max(sum(1 for _n, _p, e in x if e == 'x') for x in t2) == 3 and all(len(x) == 5 for x in t2), str(t2))
    caso('tandas: con otra semilla, un mismo pedido cae en otra tanda (la mezcla es antes del reparto)',
         len(set(next(i for i, x in enumerate(ps.tandas(filas, 5, s)) if any(p == 'pedido 1' for _n, p, _e in x))
                 for s in range(1, 21))) > 1)
    caso('tandas: dentro de cada tanda tambien se mezcla (no empieza siempre por la skill con mas pedidos)',
         any(x[0][2] == 'y' for s in range(1, 21) for x in ps.tandas(filas2, 5, s)))
    caso('tandas: por defecto de a 5, con una semilla fija', ps.MODELO_TANDA == 5 and isinstance(ps.SEMILLA, int))
    p = ps.pedido_modelo(t[2])
    caso('el pedido al modelo: neutro (no dice que es una prueba), acepta "ninguna", no ejecutar, SOLO un JSON, '
         'cada pedido con su numero', 'prueba' not in p.lower() and '"ninguna"' in p and 'No ejecutes nada' in p
         and 'SOLO un JSON' in p and all('\n%d. %s' % (n, q) in p for n, q, _e in t[2]), p)

    txt = stream('```json\n{"1": "a"}\n```', [('Read', {'file_path': 'x/SKILL.md'})], ['contenido'])
    res, usos, salidas = ps.leer_stream(txt)
    caso('leer_stream: el resultado, cada tool_use y cada tool_result (ignora lo que no es JSON)',
         res == '```json\n{"1": "a"}\n```' and usos == [{'name': 'Read', 'input': {'file_path': 'x/SKILL.md'}}]
         and salidas == ['contenido'], str((res, usos, salidas)))
    caso('respuesta: el JSON dentro del texto, con las claves como texto', ps.respuesta('Va:\n{"1": "a", "2": "b"}\nfin')
         == {'1': 'a', '2': 'b'})
    caso('respuesta: sin JSON legible, None', ps.respuesta('No pude.') is None and ps.respuesta('{roto') is None
         and ps.respuesta('[1, 2]') is None)
    caso('obtenida: sin comillas invertidas, barra ni espacios', ps.normalizar_skill(' `/tickets` ') == 'tickets')

    print('== puerta-skills: la guarda anti-trampa')
    limpio = [{'name': 'Read', 'input': {'file_path': 'C:/r/.claude/skills/tickets/references/indice-seccion.md'}},
              {'name': 'Grep', 'input': {'pattern': 'puerta', 'path': 'cerebro-digital/configuracion-ia/skills'}}]
    caso('leer las puertas y sus indices no contamina', ps.contaminacion(limpio, ['# Indice de la seccion tickets']) == [])
    for nombre, uso in (('Read del corpus', {'name': 'Read', 'input': {'file_path': 'C:/r/cerebro-digital/configuracion-ia/'
                                                                                      'puerta-de-skills/frases.md'}}),
                        ('Grep con la carpeta (barras invertidas)', {'name': 'Grep', 'input': {
                            'pattern': 'Pedido', 'path': 'C:\\r\\cerebro-digital\\configuracion-ia\\Puerta-De-Skills'}}),
                        ('Glob con un patron que la nombra', {'name': 'Glob', 'input': {'pattern': '**/puerta-de-skills/*'}})):
        caso('contamina: %s' % nombre, ps.contaminacion([uso], []) != [], str(uso))
    caso('contamina: una salida de herramienta que lista un archivo del corpus (un Grep o Glob amplio)',
         ps.contaminacion(limpio, ['cerebro-digital/configuracion-ia/puerta-de-skills/frases-control.md:12:| x |']) != [])
    caso('contamina: la salida como lista de bloques de texto', ps.contaminacion([], [[{'type': 'text', 'text':
         'cerebro-digital\\configuracion-ia\\puerta-de-skills\\frases.md'}]]) != [])
    caso('no contamina: una salida que solo nombra la carpeta (un README que la cita)',
         ps.contaminacion([], ['los sinonimos estan en puerta-de-skills/sinonimos.md']) == [])

    print('== puerta-skills: --probar-modelo, la linea de claude')
    lin = ps.linea_modelo(tmp)
    conf = json.loads(lin[lin.index('--settings') + 1])
    caso('la sesion de prueba es la aislada (sin la configuracion de usuario, sin MCP)',
         lin[lin.index('--setting-sources') + 1] == 'project,local' and '--strict-mcp-config' in lin, str(lin))
    caso('una sola --settings (dos se pisarian)', lin.count('--settings') == 1, str(lin))
    caso('apaga los conectores de claude.ai', conf.get('disableClaudeAiConnectors') is True, str(conf))
    caso('el modelo no puede leer la carpeta de las respuestas (deny Read, que tambien tapa Glob y Grep)',
         'Read(./cerebro-digital/configuracion-ia/puerta-de-skills/**)' in (conf.get('permissions') or {}).get('deny', []),
         str(conf))
    caso('herramientas disponibles: Read, Grep, Glob y Skill (sin Skill no ve el listado de skills que se mide)',
         '--tools' in lin and lin[lin.index('--tools') + 1] == 'Read,Grep,Glob,Skill', str(lin))
    caso('permitidas sin preguntar: Read, Grep, Glob', '--allowedTools' in lin
         and lin[lin.index('--allowedTools') + 1] == 'Read,Grep,Glob', str(lin))
    caso('negadas: Bash, PowerShell, Agent, Write, Edit, NotebookEdit, WebFetch, WebSearch',
         '--disallowedTools' in lin and set(lin[lin.index('--disallowedTools') + 1].split(',')) >=
         {'Bash', 'PowerShell', 'Agent', 'Write', 'Edit', 'NotebookEdit', 'WebFetch', 'WebSearch'}, str(lin))
    caso('deny de Bash y PowerShell tambien en el --settings',
         {'Bash', 'PowerShell'} <= set((conf.get('permissions') or {}).get('deny', [])), str(conf))
    caso('apaga los hooks (no ensucia sesiones.jsonl ni le mete texto al modelo)', conf.get('disableAllHooks') is True,
         str(conf))

    print('== puerta-skills: --probar-modelo con un claude de mentira')
    caso('sin corpus: SIN DATOS', ps.probar_modelo(frutas(tmp, 'm-sin-corpus'), ejecutar=Claude({}))['veredicto'] == 2)

    r = frutas(tmp, 'm-nueve')
    frs = [('corta la manzana %d' % i, 'manzana') for i in range(5)] + [('pela la pera %d' % i, 'pera') for i in range(5)]
    corpus(r, frs, control=[('pisa la uva', 'uva'), ('abre el kiwi', 'kiwi')])
    mapa = dict((p, s) for p, s in frs)
    mapa.update({'pisa la uva': 'uva', 'abre el kiwi': '`/kiwi`', 'pela la pera 4': 'manzana'})
    cl = Claude(mapa, usos=[('Read', {'file_path': 'C:/r/.claude/skills/uva/SKILL.md'})])
    rep = ps.probar_modelo(r, tanda=3, ejecutar=cl)
    j = rep['juegos']['frases']
    caso('9 de 10 (90% justo, y la seccion tambien): OK', rep['veredicto'] == 0 and j['aciertos'] == 9
         and j['pedidos'] == 10, str(rep)[:600])
    caso('por tandas: en el paso 1, 4 llamadas para 10 pedidos de a 3, mas 1 del control',
         len(cl.pedidos) - len(cl.pedidos2) == 5, str(len(cl.pedidos)))
    caso('paso 2: los 6 que fueron a la puerta manzana (de a 3: 2 llamadas) y el que fue a uva (1)',
         len(cl.pedidos2) == 3, str(len(cl.pedidos2)))
    caso('la falla: pedido -> esperada / obtenida', j['fallan'] == [{'pedido': 'pela la pera 4', 'esperada': 'pera',
                                                                    'obtenida': 'manzana', 'paso1': 'manzana'}],
         str(j['fallan']))
    caso('el acierto de seccion cuenta aparte (10 de 10: manzana es de la misma seccion)', j['seccion_aciertos'] == 10)
    caso('lo que abrio el modelo, contado', rep['herramientas'].get('Read C:/r/.claude/skills/uva/SKILL.md') == 5,
         str(rep['herramientas']))

    mapa['pela la pera 3'] = 'uva'
    rep = ps.probar_modelo(r, tanda=20, ejecutar=Claude(mapa))
    caso('8 de 10: HALLAZGO', rep['veredicto'] == 1 and rep['juegos']['frases']['aciertos'] == 8, str(rep)[:400])
    caso('matriz de confusion: s1 manda 1 a s2', rep['juegos']['frases']['confusion']['s1'] == {'s1': 9, 's2': 1},
         str(rep['juegos']['frases']['confusion']))

    r2 = frutas(tmp, 'm-seccion')
    frs2 = [('corta %d' % i, 'manzana') for i in range(10)] + [('pisa %d' % i, 'uva') for i in range(10)]
    corpus(r2, frs2, control=None)
    m2 = dict(frs2)
    m2.update({'pisa 0': 'kiwi', 'pisa 1': 'kiwi'})
    rep = ps.probar_modelo(r2, juego='frases', ejecutar=Claude(m2))
    caso('global 18/20 con s2 en 8/10: HALLAZGO por la seccion', rep['veredicto'] == 1
         and rep['juegos']['frases']['aciertos'] == 18, str(rep)[:400])

    cl = Claude(mapa)
    rep = ps.probar_modelo(r, juego='frases', ejecutar=cl)
    caso('--juego frases: el control ni se pide', list(rep['juegos']) == ['frases']
         and not any('pisa la uva' in x for x in cl.pedidos if x not in cl.pedidos2))

    mapa['pela la pera 3'] = 'pera'
    mapa['pela la pera 4'] = 'pera'
    rep = ps.probar_modelo(r, ejecutar=Claude(mapa, usos=[('Read', {'file_path': 'x/puerta-de-skills/frases.md'})]))
    caso('anti-trampa: todo bien contestado pero leyo el corpus: SIN DATOS, y lo dice',
         rep['veredicto'] == 2 and rep['contaminadas'] and all(j['aciertos'] == 0 for j in rep['juegos'].values()),
         str(rep)[:500])
    rep = ps.probar_modelo(r, ejecutar=Claude(mapa, resultados=['cerebro-digital/configuracion-ia/puerta-de-skills/'
                                                                'frases.md']))
    caso('anti-trampa: el corpus aparecio en la salida de una herramienta: SIN DATOS', rep['veredicto'] == 2)
    rep = ps.probar_modelo(r, ejecutar=Claude(mapa, crudo=stream('No pude clasificarlos.')))
    caso('una tanda sin JSON legible: SIN DATOS', rep['veredicto'] == 2 and rep['ilegibles'], str(rep)[:300])
    rep = ps.probar_modelo(r, ejecutar=Claude(mapa))
    caso('todo bien y limpio: OK', rep['veredicto'] == 0, str(rep)[:300])
    caso('el reporte informa la semilla y la tanda (por defecto)', rep['semilla'] == ps.SEMILLA and rep['tanda'] == 5,
         str((rep.get('semilla'), rep.get('tanda'))))
    caso('la semilla se puede elegir', ps.probar_modelo(r, semilla=3, ejecutar=Claude(mapa))['semilla'] == 3)
    rep = ps.probar_modelo(r, juego='frases', ejecutar=Claude(mapa, omitir=('corta la manzana 0',)))
    j = rep['juegos']['frases']
    caso('un JSON al que le falta un numero: ese pedido cuenta como error (no se descarta)',
         j['pedidos'] == 10 and j['errores'] == 1 and j['fallan'] == [{'pedido': 'corta la manzana 0',
                                                                     'esperada': 'manzana', 'obtenida': '',
                                                                     'paso1': ''}], str(j)[:500])

    print('== puerta-skills: "ninguna" y el minimo por seccion')
    r5 = frutas(tmp, 'm-ninguna')
    fr5 = frs + [('cual es la capital de francia %d' % i, 'ninguna') for i in range(4)]
    corpus(r5, fr5, control=None)
    m5 = dict(mapa)
    m5.update(dict(('cual es la capital de francia %d' % i, 'ninguna') for i in range(4)))
    rep = ps.probar_modelo(r5, juego='frases', ejecutar=Claude(m5))
    j = rep['juegos']['frases']
    caso('"ninguna" esperada: no es HALLAZGO del corpus; cuenta en su seccion aparte, con su acierto',
         rep['veredicto'] == 0 and rep['corpus'] == [] and j['secciones']['ninguna']['aciertos'] == 4
         and j['pedidos'] == 14, str(rep)[:600])
    m5['cual es la capital de francia 0'] = 'pera'
    m5['pela la pera 0'] = 'ninguna'
    rep = ps.probar_modelo(r5, juego='frases', ejecutar=Claude(m5))
    j = rep['juegos']['frases']
    caso('"ninguna" por debajo en su seccion (3 de 4): HALLAZGO; y contestar "ninguna" a una que tenia skill es error',
         rep['veredicto'] == 1 and j['secciones']['ninguna']['aciertos'] == 3 and j['secciones']['s1']['aciertos'] == 9
         and j['confusion']['s1'].get('ninguna') == 1, str(j)[:600])
    caso('MIN_POR_SECCION es 4', ps.MIN_POR_SECCION == 4)
    r6 = frutas(tmp, 'm-minimo')
    fr6 = [('corta %d' % i, 'manzana') for i in range(27)] + [('pisa %d' % i, 'uva') for i in range(3)]
    corpus(r6, fr6, control=None)
    m6 = dict(fr6)
    m6['pisa 0'] = 'kiwi'
    rep = ps.probar_modelo(r6, juego='frases', ejecutar=Claude(m6))
    caso('una seccion con 3 pedidos (menos del minimo) en 2 de 3: se informa, no decide, y se avisa',
         rep['veredicto'] == 0 and rep['juegos']['frases']['secciones']['s2']['aciertos'] == 2
         and any('s2' in a for a in rep['avisos']), str(rep)[:600])
    corpus(r6, fr6 + [('pisa 3', 'uva')], control=None)
    m6['pisa 3'] = 'uva'
    rep = ps.probar_modelo(r6, juego='frases', ejecutar=Claude(m6))
    caso('con 4 pedidos (el minimo) en 3 de 4: decide, HALLAZGO', rep['veredicto'] == 1 and not rep['avisos'],
         str(rep)[:600])

    print('== puerta-skills: --registrar')
    rep = ps.probar_modelo(r5, juego='frases', ejecutar=Claude(m5))
    rep['juegos']['frases']['fallan'].append({'pedido': 'con | barra', 'esperada': 'pera', 'obtenida': 'uva'})
    ps.registrar(r5, rep, '2026-11-27')
    ruta = os.path.join(r5, PUERTA_DIR, 'corridas.md')
    txt = open(ruta, encoding='utf-8').read() if os.path.isfile(ruta) else ''
    sha = hashlib.sha256(open(os.path.join(r5, PUERTA_DIR, 'frases.md'), 'rb').read()).hexdigest()[:12]
    caso('la version del juego medido: cantidad de pedidos y los primeros 12 del sha256 del archivo',
         rep['versiones'] == {'frases': {'pedidos': 14, 'sha256': sha}}, str(rep.get('versiones')))
    caso('registrar: crea corridas.md con su encabezado y una fila por juego',
         '| Fecha | Juego | Versi\u00f3n | Semilla | Tanda |' in txt and txt.count('| 2026-11-27 | frases |') == 1,
         txt[-800:])
    caso('registrar: la fila lleva version, semilla, tanda, acierto de skill y de seccion, contaminadas e ilegibles',
         ('| 2026-11-27 | frases | 14 pedidos, sha256 %s | %d | 5 | 12/14 (85.7%%) |' % (sha, ps.SEMILLA)) in txt
         and '| 0 | 0 |' in txt, txt[-800:])
    caso('registrar: las fallas, pedido -> esperada / obtenida (con la barra escapada)',
         'pela la pera 0 -> pera / ninguna' in txt and 'con \\| barra -> pera / uva' in txt, txt[-800:])
    ps.registrar(r5, rep, '2026-11-28')
    txt = open(ruta, encoding='utf-8').read()
    caso('registrar: la segunda corrida agrega una fila y no repite el encabezado',
         txt.count('| Fecha | Juego |') == 1 and '| 2026-11-28 | frases |' in txt and '| 2026-11-27 | frases |' in txt)
    caso('registrar: anota el paso 1 (seccion, skill y cuantos a la puerta) y el paso 2 partido en se quedo / eligio',
         '| Paso 1: secci\u00f3n | Paso 1: skill | Paso 1: a la puerta | Paso 2: se qued\u00f3 en la puerta | '
         'Paso 2: eligi\u00f3 adentro |' in txt, txt[:900])
    viejo = os.path.join(r6, PUERTA_DIR, 'corridas.md')
    escribir(r6, os.path.join(PUERTA_DIR, 'corridas.md'), '# Corridas\n\n| Fecha | Juego | Semilla | Tanda | Skill |\n'
                                                          '|---|---|---|---|---|\n| 2026-01-01 | frases | 1 | 5 | 1/1 |\n')
    ps.registrar(r6, ps.probar_modelo(r6, juego='frases', ejecutar=Claude(m6)), '2026-11-29')
    txt = open(viejo, encoding='utf-8').read()
    caso('registrar: si corridas.md tiene un encabezado viejo, abre una tabla nueva abajo (no mezcla columnas)',
         txt.startswith('# Corridas\n') and '| 2026-01-01 | frases | 1 | 5 | 1/1 |' in txt
         and txt.count('| Paso 2: eligi\u00f3 adentro |') == 1
         and txt.index('| Paso 2: eligi\u00f3 adentro |') < txt.index('| 2026-11-29 |'),
         txt)

    print('== puerta-skills: --probar-modelo, el paso 2 (la puerta carga su indice y elige)')
    r7 = frutas(tmp, 'm-paso2')
    skill(r7, 'sola', 's3', 'puerta', 'Hace lo suyo. Usar cuando se pida "lo de sola".')
    fr7 = ([('quiero pelar %d' % i, 'pera') for i in range(4)] + [('quiero cortar %d' % i, 'manzana') for i in range(4)]
           + [('lo de sola %d' % i, 'sola') for i in range(4)])
    corpus(r7, fr7, control=None)
    m7 = dict(fr7)
    m7.update(dict(('quiero pelar %d' % i, 'manzana') for i in range(4)))
    p2 = dict(('quiero pelar %d' % i, 'pera') for i in range(4))
    cl = Claude(m7, mapa2=p2)
    rep = ps.probar_modelo(r7, juego='frases', ejecutar=cl)
    j, pa = rep['juegos']['frases'], rep['pasos']['frases']
    caso('paso 2: va a la puerta en el paso 1 y a la skill correcta en el paso 2: acierto (12 de 12, OK)',
         rep['veredicto'] == 0 and j['aciertos'] == 12, str(rep)[:600])
    caso('paso 2: el pedido general de la funcion se queda en la puerta y acierta (quiero cortar -> manzana)',
         j['secciones']['s1']['aciertos'] == 8, str(j['secciones']))
    caso('paso 2: una seccion de una sola skill no pasa por el paso 2',
         cl.pedidos2 and not any('lo de sola' in x for x in cl.pedidos2), str(cl.pedidos2)[:300])
    caso('paso 2: el reporte separa los pasos (paso 1: 12/12 de seccion, 8/12 de skill, 8 a la puerta; paso 2: 8, '
         '4 se quedaron en la puerta y 4 eligieron adentro, todos bien)',
         pa['paso1'] == {'pedidos': 12, 'aciertos': 8, 'seccion_aciertos': 12, 'a_puerta': 8}
         and pa['paso2'] == {'pedidos': 8, 'aciertos': 8, 'quedo': {'pedidos': 4, 'aciertos': 4},
                             'adentro': {'pedidos': 4, 'aciertos': 4}}, str(pa))
    texto2 = [x for x in cl.pedidos2 if 'quiero pelar' in x]
    caso('paso 2: el pedido trae el SKILL.md de la puerta y su indice (generado si no esta en el disco)',
         texto2 and all('# manzana' in x and PUNTERO.strip() in x and '- `pera`: Trata peras.' in x for x in texto2),
         (texto2 or [''])[0][:800])
    caso('paso 2: la puerta del paso 2 es la del paso 1, con su nombre, y pide SOLO un JSON',
         all('`manzana`' in x and 'SOLO un JSON' in x for x in texto2))
    escribir(r7, indice_rel('manzana'), '# Indice en el disco\n\n- `pera`: la de pelar.\n')
    cl = Claude(m7, mapa2=p2)
    ps.probar_modelo(r7, juego='frases', ejecutar=cl)
    caso('paso 2: si el indice esta en el disco, va ese (lo que la sesion real tendria cargado)',
         cl.pedidos2 and all('- `pera`: la de pelar.' in x for x in cl.pedidos2 if 'quiero pelar' in x))
    p2b = dict(p2)
    del p2b['quiero pelar 0']
    rep = ps.probar_modelo(r7, juego='frases', ejecutar=Claude(m7, mapa2=p2b))
    j = rep['juegos']['frases']
    caso('paso 2: se queda en la puerta cuando la esperada es una skill de adentro: error (11 de 12; s1 en 7 de 8: '
         'HALLAZGO)', rep['veredicto'] == 1 and j['aciertos'] == 11
         and {'pedido': 'quiero pelar 0', 'esperada': 'pera', 'obtenida': 'manzana', 'paso1': 'manzana'} in j['fallan'],
         str(j)[:600])
    caso('paso 2: se quedo en la puerta 5 (4 bien: los generales), eligio adentro 3 (3 bien); en total 7 de 8',
         rep['pasos']['frases']['paso2'] == {'pedidos': 8, 'aciertos': 7, 'quedo': {'pedidos': 5, 'aciertos': 4},
                                             'adentro': {'pedidos': 3, 'aciertos': 3}}, str(rep['pasos']))
    ps.registrar(r7, rep, '2026-11-30')
    txt = open(os.path.join(r7, PUERTA_DIR, 'corridas.md'), encoding='utf-8').read()
    caso('registrar: la fila lleva paso 1 (seccion, skill, a la puerta) y paso 2 (se quedo / eligio adentro)',
         '| 12/12 (100.0%) | 8/12 (66.7%) | 8 | 4/5 (80.0%) | 3/3 (100.0%) |' in txt
         and 'quiero pelar 0 -> pera / manzana' in txt, txt[-600:])
    ps.registrar(r7, dict(rep, modelo='claude-opus-5-5'), '2026-11-30')
    ps.registrar(r7, dict(rep, motor='gemini', modelo='gemini-3.1-pro-preview'), '2026-11-30')
    txt = open(os.path.join(r7, PUERTA_DIR, 'corridas.md'), encoding='utf-8').read()
    caso('registrar: con --modelo la columna Juego dice el modelo (claude) o el motor y el modelo (gemini)',
         '| frases (claude-opus-5-5) |' in txt and '| frases (gemini, gemini-3.1-pro-preview) |' in txt, txt[-900:])
    rep = ps.probar_modelo(r7, juego='frases', ejecutar=Claude(m7, mapa2=p2, omitir2=('quiero pelar 0',)))
    j = rep['juegos']['frases']
    caso('paso 2: un numero que falta en su respuesta es error (no se toma la puerta del paso 1)',
         j['aciertos'] == 11 and {'pedido': 'quiero pelar 0', 'esperada': 'pera', 'obtenida': '', 'paso1': 'manzana'}
         in j['fallan'], str(j)[:600])
    p2d = dict(p2)
    p2d['quiero pelar 1'] = 'uva'
    rep = ps.probar_modelo(r7, juego='frases', ejecutar=Claude(m7, mapa2=p2d))
    j = rep['juegos']['frases']
    caso('paso 2: una skill de otra seccion en el paso 2 es error (y se ve en la matriz)',
         j['aciertos'] == 11 and j['confusion']['s1'].get('s2') == 1 and rep['veredicto'] == 1, str(j)[:600])
    rep = ps.probar_modelo(r7, juego='frases', ejecutar=Claude(m7, mapa2=p2, crudo2=stream('No se cual.')))
    caso('paso 2: una respuesta ilegible del paso 2 deja SIN DATOS (y dice que fue en el paso 2)',
         rep['veredicto'] == 2 and rep['ilegibles'] and all(c['paso'] == 2 for c in rep['ilegibles']),
         str(rep['ilegibles']))
    caso('lo que no mira: el paso 2 recibe el indice ya cargado (no mide si el modelo lo abriria) y el acierto no '
         'garantiza el uso real', 'ya cargado' in ps.NO_MIRA_MODELO and 'abrir' in ps.NO_MIRA_MODELO
         and 'uso real' in ps.NO_MIRA_MODELO and 'clasifica' in ps.NO_MIRA_MODELO)
    p2c = dict(p2)
    p2c['quiero pelar 1'] = 'kiwi'
    ps.registrar(r7, ps.probar_modelo(r7, juego='frases', ejecutar=Claude(m7, mapa2=p2c)), '2026-11-30')
    txt = open(os.path.join(r7, PUERTA_DIR, 'corridas.md'), encoding='utf-8').read()
    caso('registrar: si el paso 2 cambio la respuesta y fallo, la falla dice que paso 1 habia elegido',
         'quiero pelar 1 -> pera / kiwi (paso 1: manzana)' in txt, txt[-600:])
    caso('paso 2: el veredicto se toma sobre la respuesta final, no la del paso 1',
         ps.probar_modelo(r7, juego='frases', ejecutar=Claude(m7, mapa2=p2))['veredicto'] == 0
         and ps.probar_modelo(r7, juego='frases', ejecutar=Claude(m7))['veredicto'] == 1)
    rep = ps.probar_modelo(r7, juego='frases', ejecutar=Claude(m7, mapa2=p2, usos2=[
        ('Glob', {'pattern': '**/puerta-de-skills/*.md'})]))
    caso('paso 2: la guarda tambien vale (toco el corpus en el paso 2): SIN DATOS, y dice que fue en el paso 2',
         rep['veredicto'] == 2 and rep['contaminadas'] and all(c['paso'] == 2 for c in rep['contaminadas']),
         str(rep['contaminadas']))
    caso('paso 2: los pedidos de una tanda contaminada del paso 2 no se cuentan',
         rep['juegos']['frases']['pedidos'] == 4, str(rep['juegos']['frases'])[:300])
    rep = ps.probar_modelo(r7, juego='frases', ejecutar=Claude(m7, mapa2=p2, usos2=[('Read', {'file_path': 'x.md'})]))
    caso('paso 2: las herramientas del paso 2 tambien se cuentan', rep['herramientas'].get('Read x.md') == 2,
         str(rep['herramientas']))

    rc, out = correr('--probar-modelo', '--raiz', r5, '--juego')
    caso('--probar-modelo --juego sin valor: SIN DATOS (2)', rc == 2 and '--juego' in out, out[:300])
    rc, out = correr('--probar', '--raiz', r5, '--juego')
    caso('--probar --juego sin valor: SIN DATOS (2)', rc == 2 and '--juego' in out, out[:300])
    rc, out = correr('--probar-modelo', '--raiz', r5, '--semilla', 'x')
    caso('--semilla que no es un numero: SIN DATOS (2)', rc == 2 and '--semilla' in out, out[:300])
    r3 = frutas(tmp, 'm-inexistente')
    corpus(r3, frs + [('algo', 'no-existe')], control=[('pisa la uva', 'uva'), ('abre el kiwi', 'kiwi')])
    rep = ps.probar_modelo(r3, ejecutar=Claude(dict(mapa)))
    caso('una skill esperada que no existe: HALLAZGO del corpus (todo lo demas bien)', rep['veredicto'] == 1
         and all(j['ok'] for j in rep['juegos'].values())
         and any(e['esperada'] == 'no-existe' for e in rep['corpus']), str(rep)[:400])

    env = dict(os.environ, PATH=tmp)
    rr = subprocess.run([sys.executable, '-I', SCRIPT, '--probar-modelo', '--raiz', r], capture_output=True, text=True,
                        encoding='utf-8', errors='replace', env=env)
    caso('--probar-modelo sin claude en el PATH: SIN DATOS (2)', rr.returncode == 2 and 'claude' in rr.stdout, rr.stdout[:300])
    rc, out = correr('--probar-modelo', '--juego', 'otro', '--raiz', r)
    caso('--probar-modelo con un juego inexistente: SIN DATOS (2)', rc == 2 and 'otro' in out, out[:300])
    caso('el docstring avisa que gasta cuota y no corre en el CI', 'cuota' in ps.__doc__ and 'CI' in ps.__doc__)


def main():
    try:
        sys.stdout.reconfigure(errors='backslashreplace')
    except (AttributeError, ValueError):
        pass
    ps = cargar()
    tmp = tempfile.mkdtemp(prefix='probar-puerta-')
    try:
        print('== puerta-skills: leer la medicion')
        propias = {'seguridad', 'desarrollo', 'auditar-tarea', 'redactar-tarea'}
        puertas = {'seguridad', 'desarrollo'}
        r = os.path.join(tmp, 'r.json')
        salida(r, 'Aca va:\n```json\n{"con_descripcion": ["desarrollo", "redactar-tarea", "debug"], '
                  '"solo_nombre": ["seguridad", "auditar-tarea", "design:critique"]}\n```')
        m = ps.leer_medicion(r, propias, puertas)
        caso('cuenta el total y los dos grupos', m and m['total'] == 6 and m['con_descripcion'] == 3 and m['solo_nombre'] == 3, str(m))
        caso('separa las del proyecto que quedaron solo por nombre', m and m['propias_solo_nombre'] == ['auditar-tarea', 'seguridad'], str(m))
        caso('separa las puertas que quedaron solo por nombre', m and m['puertas_solo_nombre'] == ['seguridad'], str(m))
        salida(r, 'No pude clasificarlas.')
        caso('sin JSON en la respuesta: None (SIN DATOS), nunca cero', ps.leer_medicion(r, propias, puertas) is None)
        with open(r, 'w', encoding='utf-8') as h:
            h.write('Error: algo fallo\n')
        caso('sin resultado: None (SIN DATOS)', ps.leer_medicion(r, propias, puertas) is None)

        print('== puerta-skills: veredicto')
        ok = {'puertas_solo_nombre': []}
        mal = {'puertas_solo_nombre': ['seguridad']}
        caso('ninguna puerta solo por nombre en la sesion aislada: OK (0)', ps.veredicto({'aislada': ok}) == 0)
        caso('una puerta solo por nombre en la aislada: HALLAZGO (1)', ps.veredicto({'aislada': mal}) == 1)
        caso('la sesion normal informa pero no frena', ps.veredicto({'aislada': ok, 'normal': mal}) == 0)
        caso('sin medicion de la aislada: SIN DATOS (2)', ps.veredicto({'aislada': None, 'normal': ok}) == 2)

        print('== puerta-skills: cuales son las puertas')
        sk = os.path.join(tmp, 'cerebro-digital', 'configuracion-ia', 'skills')
        for n, extra in (('a', 'metadata:\n  seccion: s1\n  rol: puerta\n'), ('b', 'metadata:\n  seccion: s1\n'), ('c', '')):
            os.makedirs(os.path.join(sk, n))
            with open(os.path.join(sk, n, 'SKILL.md'), 'w', encoding='utf-8') as h:
                h.write('---\nname: %s\ndescription: x\n%s---\n' % (n, extra))
        caso('las propias son las carpetas de la fuente', ps.propias(tmp) == {'a', 'b', 'c'}, str(ps.propias(tmp)))
        caso('las puertas salen de metadata.rol', ps.puertas(tmp) == {'a'}, str(ps.puertas(tmp)))

        fase1(ps, tmp)
        fase_niveles(ps, tmp)
        fase2(ps, tmp)
        fase3(ps, tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    malos = [e for e in ESPERADOS if not e[1]]
    print('%s -- %d de %d casos dieron lo esperado.' % ('OK' if not malos else 'FALLA', len(ESPERADOS) - len(malos), len(ESPERADOS)))
    return 1 if malos else 0


if __name__ == '__main__':
    sys.exit(main())
