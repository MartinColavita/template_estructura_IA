#!/usr/bin/env python3
"""Prueba de bin/tablero-local.py sobre un tablero temporal.
Se corre:  python -B bin/probar-tablero-local.py   -> OK o FALLA, con el detalle de cada caso."""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(AQUI, 'tablero-local.py')
ESPERADOS = []


def caso(nombre, ok, detalle=''):
    ESPERADOS.append((nombre, ok, detalle))
    print('  %s %s%s' % ('ok  ' if ok else 'FALLA', nombre, ('  -- ' + str(detalle)) if (detalle and not ok) else ''))


def correr(tablero, *args):
    r = subprocess.run([sys.executable, '-I', SCRIPT, '--tablero', tablero] + list(args), capture_output=True, text=True, encoding='utf-8', errors='replace')
    return r.returncode, r.stdout + r.stderr


def ver_cuerpo(tablero, i):
    rc, out = correr(tablero, 'ver', str(i), '--json')
    try:
        return rc, json.loads(out)['cuerpo']
    except (ValueError, KeyError):
        return rc, out.encode('ascii', 'replace').decode()


DEC006_SOLO = ('\n## DEC-006 — Modo de trabajo y tablero\n\n'
               '**Estado:** **Confirmado al instanciar (2026-11-13): modo solo, tablero local, autor yo.**\n')


def cfg(tablero):
    rc, out = correr(tablero, 'config', 'ver', '--json')
    try:
        return rc, json.loads(out)
    except ValueError:
        return rc, {'crudo': out[:300]}


def estado_de(tablero, i):
    rc, out = correr(tablero, 'ver', str(i), '--json')
    try:
        return json.loads(out)['campos'].get('estado')
    except (ValueError, KeyError):
        return None


def probar_config(tmp, dec):
    """M-100: columnas propias con su grupo; toda barrera mira el grupo, no el nombre (premortem M-100)."""
    print('== M-100 configuracion del tablero')
    with open(dec, 'w', encoding='utf-8') as h:
        h.write(DEC006_SOLO)
    tb = os.path.join(tmp, 'b3')
    cinco = [('New', 'inicial'), ('Active', 'en_curso'), ('Resolved', 'terminal'), ('Closed', 'terminal'), ('Removed', 'eliminado')]
    rc, out = correr(tb, 'crear', '--tipo', 'Tarea', '--titulo', 'Uno', '--json')
    rc, c = cfg(tb)
    caso('sin tablero.json: los cinco de siempre, con aviso', rc == 0 and
         [(x.get('nombre'), x.get('grupo')) for x in c.get('columnas', [])] == cinco and c.get('aviso'), c)
    with open(os.path.join(tb, 'tablero.json'), 'w', encoding='utf-8') as h:
        h.write('{"columnas": [roto')
    rc, c = cfg(tb)
    caso('tablero.json roto: los cinco de siempre, con aviso (no deja el tablero sin columnas)',
         rc == 0 and [(x.get('nombre'), x.get('grupo')) for x in c.get('columnas', [])] == cinco and 'tablero.json' in str(c.get('aviso')), c)
    rc, out = correr(tb, 'estado', '1', 'Active', '--json')
    caso('con el archivo roto, las tarjetas se siguen moviendo con los cinco de siempre', rc == 0, out[:300])
    rc, out = correr(tb, 'config', 'columna-agregar', '--nombre', 'Otra', '--grupo', 'en_curso')
    caso('config sobre un archivo roto: FRENA (no lo pisa)', rc == 1 and 'roto' in out.lower(), out[:300])
    with open(os.path.join(tb, 'tablero.json'), 'w', encoding='utf-8') as h:
        h.write(json.dumps({'columnas': [{'nombre': 'A', 'grupo': 'en_curso'}, {'nombre': 'B', 'grupo': 'terminal'}]}))
    rc, c = cfg(tb)
    caso('tablero.json sin estado inicial: los cinco de siempre, con aviso', [x.get('nombre') for x in c.get('columnas', [])] ==
         [n for n, _ in cinco] and 'inicial' in str(c.get('aviso')), c)
    os.remove(os.path.join(tb, 'tablero.json'))
    rc, out = correr(tb, 'config', 'iniciar')
    rc2, c = cfg(tb)
    blo = [x for x in c.get('columnas', []) if x.get('nombre') == 'Bloqueado']
    caso('config iniciar: la de fabrica trae Bloqueado (en curso, pide motivo), sin aviso',
         rc == 0 and blo and blo[0].get('grupo') == 'en_curso' and blo[0].get('pide_motivo') is True and not c.get('aviso'), (out, c))
    # causa 1: un terminal y un eliminado de nombre nuevo piden confirmacion
    rc, out = correr(tb, 'config', 'columna-agregar', '--nombre', 'Cancelado', '--grupo', 'terminal')
    rc2, out2 = correr(tb, 'config', 'columna-agregar', '--nombre', 'Descartado', '--grupo', 'eliminado')
    caso('agregar Cancelado (terminal) y Descartado (eliminado)', rc == 0 and rc2 == 0, out + out2)
    rc, out = correr(tb, 'estado', '1', 'Cancelado')
    caso('pasar a Cancelado (terminal de nombre nuevo) sin --confirmado: FRENA y no se mueve',
         rc == 1 and 'confirmado' in out and estado_de(tb, 1) == 'Active', out[:300])
    rc, out = correr(tb, 'estado', '1', 'Descartado')
    caso('pasar a Descartado (eliminado de nombre nuevo) sin --confirmado: FRENA', rc == 1 and estado_de(tb, 1) == 'Active', out[:300])
    rc, out = correr(tb, 'estado', '1', 'Inexistente', '--confirmado')
    caso('un estado que no esta en la configuracion: FRENA', rc == 1 and estado_de(tb, 1) == 'Active', out[:300])
    # Bloqueado pide motivo y deja el comentario
    rc, out = correr(tb, 'estado', '1', 'Bloqueado')
    caso('pasar a Bloqueado sin --motivo: FRENA y no se mueve', rc == 1 and 'motivo' in out and estado_de(tb, 1) == 'Active', out[:300])
    rc, out = correr(tb, 'estado', '1', 'Bloqueado', '--motivo', 'espera el contrato del back')
    rc2, out2 = correr(tb, 'ver', '1')
    caso('pasar a Bloqueado con --motivo: se mueve y el motivo queda como comentario',
         rc == 0 and estado_de(tb, 1) == 'Bloqueado' and 'espera el contrato del back' in out2, out + out2[-300:])
    rc, out = correr(tb, 'estado', '1', 'Bloqueado', '--motivo', 'a' + chr(10) + 'estado: Closed')
    caso('un motivo con salto de linea: FRENA (no inyecta)', rc == 1 and 'salto de linea' in out, out[:300])
    # tomar: la de otro fuera del grupo inicial frena (Bloqueado es en curso)
    correr(tb, 'editar', '1', '--campo', 'asignado', '--valor', 'ana')
    rc, out = correr(tb, 'tomar', '1', '--quien', 'beto')
    caso('tomar la de otro en Bloqueado (grupo en curso): FRENA', rc == 1 and 'coordinar' in out, out[:300])
    # pase a Azure/GitLab: el equivalente sale del grupo, nunca el nombre propio
    correr(tb, 'crear', '--tipo', 'Tarea', '--titulo', 'Dos')
    correr(tb, 'estado', '2', 'Cancelado', '--confirmado')
    rc, out = correr(tb, 'listar', '--json')
    filas = dict((f['id'], f) for f in json.loads(out)) if rc == 0 else {}
    caso('listar --json da grupo y equivalente de Azure por grupo (Bloqueado -> Active, Cancelado -> Closed)',
         filas.get(1, {}).get('grupo') == 'en_curso' and filas.get(1, {}).get('equivalente') == 'Active' and
         filas.get(2, {}).get('grupo') == 'terminal' and filas.get(2, {}).get('equivalente') == 'Closed', filas)
    rc, out = correr(tb, 'ver', '1', '--json')
    caso('ver --json da el equivalente', rc == 0 and json.loads(out).get('equivalente') == 'Active', out[:300])
    rc, c = cfg(tb)
    caso('config ver: el equivalente de cada columna sale de su grupo',
         c.get('equivalentes') == {'inicial': 'New', 'en_curso': 'Active', 'terminal': 'Closed', 'eliminado': 'Removed'} and
         all(x.get('equivalente') for x in c.get('columnas', [])), c)
    rc, out = correr(tb, 'listar', '--abiertos', '--json')
    caso('listar --abiertos: inicial y en curso (no la Cancelada)', rc == 0 and [f['id'] for f in json.loads(out)] == [1], out[:300])
    rc, out = correr(tb, 'buscar', 'Dos', '--abiertos', '--json')
    caso('buscar --abiertos excluye un terminal de nombre nuevo', rc == 0 and json.loads(out) == [], out[:300])
    # causa 2: renombrar mueve las tarjetas en el mismo paso; sacar pide adonde y confirmacion
    rc, out = correr(tb, 'config', 'columna-renombrar', '--nombre', 'Bloqueado', '--nuevo', 'Trabado')
    caso('renombrar una columna con tarjetas sin --confirmado: FRENA, muestra ANTES y DESPUES y no cambia',
         rc == 1 and 'ANTES' in out and 'DESPUES' in out and estado_de(tb, 1) == 'Bloqueado', out[:400])
    rc, out = correr(tb, 'config', 'columna-renombrar', '--nombre', 'Bloqueado', '--nuevo', 'Trabado', '--confirmado')
    rc2, c = cfg(tb)
    tr = [x for x in c.get('columnas', []) if x.get('nombre') == 'Trabado']
    caso('renombrar con --confirmado: la columna y sus tarjetas pasan juntas (y conserva pide_motivo)',
         rc == 0 and estado_de(tb, 1) == 'Trabado' and tr and tr[0].get('pide_motivo') is True and
         not [x for x in c['columnas'] if x.get('nombre') == 'Bloqueado'], (out, c))
    rc, out = correr(tb, 'config', 'columna-renombrar', '--nombre', 'Trabado', '--nuevo', 'active', '--confirmado')
    caso('renombrar a un nombre que ya existe (sin distinguir mayusculas): FRENA', rc == 1, out[:300])
    rc, out = correr(tb, 'config', 'columna-sacar', '--nombre', 'Trabado')
    caso('sacar una columna con tarjetas sin --mover-a: FRENA y no cambia', rc == 1 and 'mover-a' in out and estado_de(tb, 1) == 'Trabado', out[:300])
    rc, out = correr(tb, 'config', 'columna-sacar', '--nombre', 'Trabado', '--mover-a', 'Active')
    caso('sacar con --mover-a pero sin --confirmado: FRENA con ANTES y DESPUES',
         rc == 1 and 'ANTES' in out and 'DESPUES' in out and estado_de(tb, 1) == 'Trabado', out[:400])
    rc, out = correr(tb, 'config', 'columna-sacar', '--nombre', 'Trabado', '--mover-a', 'Trabado', '--confirmado')
    caso('sacar moviendo a la misma columna: FRENA', rc == 1, out[:300])
    rc, out = correr(tb, 'config', 'columna-sacar', '--nombre', 'Trabado', '--mover-a', 'Active', '--confirmado')
    rc2, c = cfg(tb)
    caso('sacar con --mover-a y --confirmado: las tarjetas pasan y la columna se va',
         rc == 0 and estado_de(tb, 1) == 'Active' and 'Trabado' not in [x.get('nombre') for x in c.get('columnas', [])], (out, c))
    rc, out = correr(tb, 'config', 'columna-sacar', '--nombre', 'Descartado')
    caso('sacar una columna vacia: sin preguntar adonde', rc == 0, out[:300])
    rc, out = correr(tb, 'config', 'columna-sacar', '--nombre', 'New', '--mover-a', 'Active', '--confirmado')
    caso('sacar el estado inicial: FRENA (siempre hay exactamente uno)', rc == 1 and 'inicial' in out, out[:300])
    rc, out = correr(tb, 'config', 'columna-agregar', '--nombre', 'Otro inicio', '--grupo', 'inicial')
    caso('agregar un segundo estado inicial: FRENA', rc == 1 and 'inicial' in out, out[:300])
    correr(tb, 'config', 'columna-sacar', '--nombre', 'Resolved')
    correr(tb, 'config', 'columna-sacar', '--nombre', 'Closed')
    rc, out = correr(tb, 'config', 'columna-sacar', '--nombre', 'Cancelado', '--mover-a', 'Active', '--confirmado')
    caso('sacar el ultimo estado terminal: FRENA (no se podria cerrar nada)', rc == 1 and 'terminal' in out, out[:300])
    rc, out = correr(tb, 'config', 'columna-mover', '--nombre', 'Cancelado', '--posicion', '1')
    rc2, c = cfg(tb)
    caso('mover una columna de lugar', rc == 0 and c.get('columnas', [{}])[0].get('nombre') == 'Cancelado', (out, c))
    # nombres validados
    for nombre, valor in (('salto de linea', 'Uno' + chr(10) + 'estado: Closed'), ('demasiado largo', 'x' * 41),
                          ('corchete (lo leeria como lista)', '[a, b]'), ('vacio', '   '), ('repetido', 'new')):
        rc, out = correr(tb, 'config', 'columna-agregar', '--nombre', valor, '--grupo', 'en_curso')
        caso('columna con nombre %s: FRENA' % nombre, rc == 1, out[:200])
    rc, out = correr(tb, 'config', 'columna-agregar', '--nombre', 'En revisión', '--grupo', 'en_curso', '--posicion', '3')
    caso('una columna con tilde y espacio: ok', rc == 0, out[:300])
    rc, out = correr(tb, 'config', 'columna-agregar', '--nombre', 'Raro', '--grupo', 'cualquiera')
    caso('un grupo que no existe: rechazado', rc != 0, out[:200])
    # nombre del tablero y logo (causa 4)
    rc, out = correr(tb, 'config', 'nombre', '--valor', 'Reservas de salas')
    rc2, c = cfg(tb)
    caso('nombre del tablero', rc == 0 and c.get('nombre') == 'Reservas de salas', (out, c))
    rc, out = correr(tb, 'config', 'nombre', '--valor', 'a' + chr(10) + 'b')
    caso('nombre con salto de linea: FRENA', rc == 1, out[:200])
    svg = os.path.join(tmp, 'logo.svg')
    with open(svg, 'w', encoding='utf-8') as h:
        h.write('<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>')
    falso = os.path.join(tmp, 'falso-logo.png')
    with open(falso, 'w', encoding='utf-8') as h:
        h.write('no soy una imagen')
    grande = os.path.join(tmp, 'logo-grande.png')
    with open(grande, 'wb') as h:
        h.write(b'\x89PNG\r\n\x1a\n' + b'\x00' * (1024 * 1024))
    gif = os.path.join(tmp, 'logo.gif')
    with open(gif, 'wb') as h:
        h.write(b'GIF89a' + b'\x00' * 30)
    for nombre, ruta in (('un SVG', svg), ('un .png que es texto', falso), ('mas de 1 MB', grande), ('un GIF', gif)):
        rc, out = correr(tb, 'config', 'logo', '--desde', ruta)
        caso('logo %s: FRENA y no se guarda' % nombre, rc == 1 and not cfg(tb)[1].get('logo'), out[:200])
    png = os.path.join(tmp, 'logo.png')
    with open(png, 'wb') as h:
        h.write(b'\x89PNG\r\n\x1a\n' + b'\x01' * 64)
    rc, out = correr(tb, 'config', 'logo', '--desde', png)
    rc2, c = cfg(tb)
    caso('logo PNG: se guarda dentro del backlog, con el aviso de no subir fotos de personas',
         rc == 0 and c.get('logo') and os.path.isfile(os.path.join(tb, c['logo'])) and 'personas' in out, (out, c))
    rc, out = correr(tb, 'config', 'logo', '--quitar')
    rc2, c = cfg(tb)
    caso('logo --quitar', rc == 0 and not c.get('logo'), (out, c))
    caso('config no deja temporales', not [f for f in os.listdir(tb) if '.tmp-' in f], os.listdir(tb))
    # causa 7: un proyecto con tarjetas en un estado que la configuracion ya no tiene no las pierde
    with open(os.path.join(tb, 'tablero.json'), encoding='utf-8') as h:
        c = json.load(h)
    c['columnas'] = [x for x in c['columnas'] if x['nombre'] != 'Active']
    c.pop('alias', None)   # a mano se saca tambien el alias que apuntaba a Active (si no, el archivo no vale)
    with open(os.path.join(tb, 'tablero.json'), 'w', encoding='utf-8') as h:
        json.dump(c, h)
    rc, c2 = cfg(tb)
    caso('una tarjeta en un estado que la configuracion no tiene: se avisa (huerfana) y la columna se sigue viendo',
         'Active' in [x.get('nombre') for x in c2.get('columnas_con_huerfanas', [])] and 'Active' in str(c2.get('aviso')), c2)
    # crear nace en el estado inicial configurado
    correr(tb, 'config', 'columna-renombrar', '--nombre', 'New', '--nuevo', 'Por hacer', '--confirmado')
    rc, out = correr(tb, 'crear', '--tipo', 'Tarea', '--titulo', 'Tres', '--json')
    caso('crear nace en el estado inicial de la configuracion (Por hacer)', rc == 0 and estado_de(tb, json.loads(out)['id']) == 'Por hacer', out[:300])


def escribir_json(tb, datos):
    with open(os.path.join(tb, 'tablero.json'), 'w', encoding='utf-8') as h:
        h.write(datos if isinstance(datos, str) else json.dumps(datos))


def probar_auditoria(tmp, dec):
    """Auditoria independiente de M-100: A1, M1, M2, M3, B1, B2, B3, B6."""
    print('== M-100 auditoria')
    with open(dec, 'w', encoding='utf-8') as h:
        h.write(DEC006_SOLO)
    tb = os.path.join(tmp, 'b4')
    for t in ('Uno', 'Dos', 'Tres'):
        correr(tb, 'crear', '--tipo', 'Tarea', '--titulo', t)
    correr(tb, 'config', 'iniciar')
    # A1 y B3: espacios al borde, dobles, imitaciones y nombres de fabrica en otro grupo
    for nombre, valor, grupo in (('"Closed " en curso', 'Closed ', 'en_curso'), ('"Removed " en curso', 'Removed ', 'en_curso'),
                                 ('"Bloqueado " terminal', 'Bloqueado ', 'terminal'), ('" Hecho" (espacio al inicio)', ' Hecho', 'terminal'),
                                 ('"En  curso" (doble espacio)', 'En  curso', 'en_curso'),
                                 ('"Closed" cirilica', chr(0x421) + 'losed', 'en_curso'),
                                 ('"Closed" fullwidth', ''.join(chr(0xFF00 + ord(c) - 0x20) for c in 'Closed'), 'en_curso'),
                                 ('"closed" (de fabrica en otro grupo)', 'closed', 'en_curso'), ('"RESOLVED" en curso', 'RESOLVED', 'en_curso')):
        rc, out = correr(tb, 'config', 'columna-agregar', '--nombre', valor, '--grupo', grupo)
        caso('A1/B3 columna %s: FRENA' % nombre, rc == 1, out[:200])
    for nombre, cols in (('"Closed " en curso a mano', [{'nombre': 'Closed ', 'grupo': 'en_curso'}]),
                         ('"Closed" en curso a mano', [{'nombre': 'Closed', 'grupo': 'en_curso'}]),
                         ('repetida normalizada a mano', [{'nombre': 'Hecho', 'grupo': 'terminal'}, {'nombre': 'HECHO', 'grupo': 'terminal'}])):
        escribir_json(tb, {'columnas': [{'nombre': 'New', 'grupo': 'inicial'}, {'nombre': 'Active', 'grupo': 'en_curso'},
                                        {'nombre': 'Hecho2', 'grupo': 'terminal'}] + cols})
        rc, c = cfg(tb)
        caso('A1 tablero.json con %s: no vale, los cinco de siempre con aviso' % nombre,
             [x['nombre'] for x in c.get('columnas', [])] == ['New', 'Active', 'Resolved', 'Closed', 'Removed'] and c.get('aviso'), c)
    os.remove(os.path.join(tb, 'tablero.json'))
    correr(tb, 'config', 'iniciar')
    correr(tb, 'config', 'columna-agregar', '--nombre', 'Cancelado', '--grupo', 'terminal')
    for valor in ('Cancelado ', 'cancelado', 'Closed ', 'Removed '):
        rc, out = correr(tb, 'estado', '1', valor)
        caso('A1 estado "%s" sin --confirmado: FRENA (se resuelve por nombre normalizado)' % valor, rc == 1 and estado_de(tb, 1) == 'New', out[:200])
    rc, out = correr(tb, 'estado', '1', 'bloqueado ')
    caso('A1 estado "bloqueado " sin --motivo: FRENA', rc == 1 and estado_de(tb, 1) == 'New', out[:200])
    rc, out = correr(tb, 'estado', '1', 'cancelado ', '--confirmado')
    caso('A1 con --confirmado escribe el nombre canonico (Cancelado)', rc == 0 and estado_de(tb, 1) == 'Cancelado', out[:200])
    # B6: equivalente explicito; Resolved de fabrica va como Resolved
    rc, c = cfg(tb)
    res = [x for x in c.get('columnas', []) if x['nombre'] == 'Resolved']
    caso('B6 la columna Resolved de fabrica tiene equivalente Resolved', res and res[0].get('equivalente') == 'Resolved', c)
    correr(tb, 'estado', '2', 'Resolved', '--confirmado')
    rc, out = correr(tb, 'listar', '--json')
    eq = dict((f['id'], f.get('equivalente')) for f in json.loads(out))
    caso('B6 una tarjeta en Resolved pasa a Azure como Resolved; Cancelado como Closed', eq.get(2) == 'Resolved' and eq.get(1) == 'Closed', eq)
    with open(os.path.join(tb, 'tablero.json'), encoding='utf-8') as h:
        bueno = json.load(h)
    malo = json.loads(json.dumps(bueno))
    malo['columnas'][-1 if malo['columnas'][-1]['grupo'] == 'terminal' else 3]['equivalente'] = 'Active'
    escribir_json(tb, malo)
    rc, c = cfg(tb)
    caso('B6 un equivalente incoherente con su grupo (terminal -> Active): no vale', bool(c.get('aviso')) and 'equivalente' in str(c.get('aviso')), c)
    # B2: pide_motivo
    malo = json.loads(json.dumps(bueno))
    malo['columnas'] = [x for x in malo['columnas'] if x['nombre'] != 'Active']
    escribir_json(tb, malo)
    rc, c = cfg(tb)
    caso('B2 sin una columna en curso que no pida motivo: no vale (tomar no tendria adonde ir)', 'motivo' in str(c.get('aviso')), c)
    malo = json.loads(json.dumps(bueno))
    malo['columnas'][0]['pide_motivo'] = True
    escribir_json(tb, malo)
    rc, c = cfg(tb)
    caso('B2 pide_motivo en el estado inicial: no vale', 'motivo' in str(c.get('aviso')), c)
    escribir_json(tb, bueno)
    correr(tb, 'estado', '3', 'Active')
    correr(tb, 'config', 'columna-agregar', '--nombre', 'Haciendo', '--grupo', 'en_curso')
    rc, out = correr(tb, 'config', 'columna-sacar', '--nombre', 'Active', '--mover-a', 'Bloqueado', '--confirmado')
    caso('B2 sacar moviendo a una columna que pide motivo sin --motivo: FRENA', rc == 1 and 'motivo' in out and estado_de(tb, 3) == 'Active', out[:300])
    rc, out = correr(tb, 'config', 'columna-sacar', '--nombre', 'Active', '--mover-a', 'Bloqueado', '--confirmado', '--motivo', 'se reorganiza')
    rc2, out2 = correr(tb, 'ver', '3')
    caso('B2 ... con --motivo: se mueve y el motivo queda comentado', rc == 0 and estado_de(tb, 3) == 'Bloqueado' and 'se reorganiza' in out2, out[:300])
    # M2: renombrar deja un alias; una tarjeta que quedo con el nombre viejo conserva su grupo (no se reabre)
    rc, out = correr(tb, 'config', 'columna-renombrar', '--nombre', 'Cancelado', '--nuevo', 'Anulado', '--confirmado')
    p1 = [os.path.join(tb, f) for f in os.listdir(tb) if f.startswith('0001-')][0]
    with open(p1, encoding='utf-8') as h:
        t1 = h.read()
    with open(p1, 'w', encoding='utf-8') as h:
        h.write(t1.replace('estado: Anulado', 'estado: Cancelado'))
    rc, out = correr(tb, 'listar', '--json')
    g1 = [f.get('grupo') for f in json.loads(out) if f['id'] == 1]
    caso('M2 una tarjeta que quedo con el nombre viejo (escritura a medias): sigue terminal por el alias, no se reabre', g1 == ['terminal'], out[:300])
    rc, out = correr(tb, 'listar', '--abiertos', '--json')
    caso('M2 ... y no aparece entre las abiertas', 1 not in [f['id'] for f in json.loads(out)], out[:300])
    # M3: escrituras de config simultaneas no se pisan
    import concurrent.futures
    with concurrent.futures.ThreadPoolExecutor(8) as ex:
        res = list(ex.map(lambda k: correr(tb, 'config', 'columna-agregar', '--nombre', 'Paralela %d' % k, '--grupo', 'en_curso'), range(8)))
    rc, c = cfg(tb)
    caso('M3 8 columna-agregar en paralelo: quedan las 8', all(r[0] == 0 for r in res) and
         sum(1 for x in c.get('columnas', []) if x['nombre'].startswith('Paralela')) == 8, [r[1][:120] for r in res if r[0]])
    caso('M3 no queda el candado', not os.path.exists(os.path.join(tb, 'tablero.json.lock')))
    # B1: un JSON que revienta el parser
    escribir_json(tb, '[' * 100000)
    rc, c = cfg(tb)
    rc2, out2 = correr(tb, 'listar', '--json')
    caso('B1 tablero.json con 100000 corchetes: los cinco de siempre con aviso; listar anda', rc == 0 and rc2 == 0 and
         [x['nombre'] for x in c.get('columnas', [])][:1] == ['New'] and c.get('aviso'), (c, out2[:200]))
    escribir_json(tb, '{"nombre": "' + 'x' * 300000 + '"}')
    rc, c = cfg(tb)
    caso('B1 tablero.json de mas de 256 KB: no se lee entero, cinco de siempre con aviso', rc == 0 and c.get('aviso'), str(c)[:200])
    os.remove(os.path.join(tb, 'tablero.json'))
    # M1: en modo equipo, una congelada (en un sprint y fuera del inicial) solo se comenta
    te = os.path.join(tmp, 'b5')
    correr(te, 'crear', '--tipo', 'Tarea', '--titulo', 'Congelada')
    correr(te, 'crear', '--tipo', 'Tarea', '--titulo', 'Libre')
    correr(te, 'config', 'iniciar')
    correr(te, 'editar', '1', '--campo', 'iteracion', '--valor', 'Sprint 1')
    correr(te, 'estado', '1', 'Active')
    with open(dec, 'w', encoding='utf-8') as h:
        h.write(DEC006_SOLO.replace('modo solo', 'modo equipo'))
    nuevo = os.path.join(tmp, 'nuevo-m1.md')
    with open(nuevo, 'w', encoding='utf-8') as h:
        h.write('otra descripcion\n')
    for nombre, args in (('estado', ('estado', '1', 'New')), ('tomar', ('tomar', '1', '--quien', 'yo')),
                         ('editar', ('editar', '1', '--campo', 'titulo', '--valor', 'otro')),
                         ('cuerpo', ('cuerpo', '1', '--desde', nuevo, '--confirmado')),
                         ('config columna-renombrar', ('config', 'columna-renombrar', '--nombre', 'Active', '--nuevo', 'Haciendo', '--confirmado')),
                         ('config columna-grupo', ('config', 'columna-grupo', '--nombre', 'Active', '--grupo', 'terminal', '--confirmado')),
                         ('config columna-sacar', ('config', 'columna-sacar', '--nombre', 'Active', '--mover-a', 'Closed', '--confirmado'))):
        rc, out = correr(te, *args)
        caso('M1 modo equipo, congelada: %s FRENA' % nombre, rc == 1 and 'congelada' in out and estado_de(te, 1) == 'Active', out[:200])
    rc, out = correr(te, 'comentar', '1', '--texto', 'pedir el cambio')
    caso('M1 modo equipo, congelada: comentar si', rc == 0, out[:200])
    rc, out = correr(te, 'estado', '2', 'Active')
    caso('M1 modo equipo: una tarjeta sin sprint se mueve', rc == 0, out[:200])
    with open(dec, 'w', encoding='utf-8') as h:
        h.write(DEC006_SOLO)


def archivo_de(tb, i):
    return [os.path.join(tb, f) for f in os.listdir(tb) if f.startswith('%04d-' % i)][0]


def poner_estado_a_mano(tb, i, valor):
    p = archivo_de(tb, i)
    with open(p, encoding='utf-8') as h:
        t = h.read()
    with open(p, 'w', encoding='utf-8') as h:
        h.write(re.sub(r'(?m)^estado: .*$', 'estado: ' + valor, t, count=1))


def probar_auditoria2(tmp, dec):
    """Segunda auditoria independiente de M-100."""
    print('== M-100 auditoria 2')
    import importlib.util
    import time
    spec = importlib.util.spec_from_file_location('tl_prueba', SCRIPT)
    tl = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tl)
    with open(dec, 'w', encoding='utf-8') as h:
        h.write(DEC006_SOLO)
    tb = os.path.join(tmp, 'b6')
    for t in ('Uno', 'Dos', 'Tres'):
        correr(tb, 'crear', '--tipo', 'Tarea', '--titulo', t)
    correr(tb, 'config', 'iniciar')
    # ALTO A1: un espacio final, y la identidad de columna resuelta (no el nombre exacto)
    rc, out = correr(tb, 'config', 'columna-agregar', '--nombre', 'Cerrado ', '--grupo', 'terminal')
    caso('A1b columna "Cerrado " (un espacio final): FRENA', rc == 1, out[:200])
    correr(tb, 'config', 'columna-agregar', '--nombre', 'Cerrado', '--grupo', 'terminal')
    poner_estado_a_mano(tb, 1, 'cerrado')
    rc, c = cfg(tb)
    ce = [x for x in c.get('columnas', []) if x['nombre'] == 'Cerrado']
    caso('A1b una tarjeta con "estado: cerrado" (a mano) cuenta en la columna Cerrado y no es huerfana',
         ce and ce[0].get('tarjetas') == 1 and 'cerrado' not in [x['nombre'] for x in c.get('columnas_con_huerfanas', [])], c)
    rc, out = correr(tb, 'config', 'columna-grupo', '--nombre', 'Cerrado', '--grupo', 'en_curso')
    caso('A1b recalificar Cerrado (con esa tarjeta) sin --confirmado: FRENA con ANTES y DESPUES', rc == 1 and 'ANTES' in out, out[:300])
    rc, out = correr(tb, 'config', 'columna-sacar', '--nombre', 'Cerrado')
    caso('A1b sacar Cerrado (con esa tarjeta) sin --mover-a: FRENA', rc == 1 and 'mover-a' in out, out[:300])
    rc, out = correr(tb, 'listar', '--abiertos', '--json')
    caso('A1b esa tarjeta no esta entre las abiertas', 1 not in [f['id'] for f in json.loads(out)], out[:300])
    # B6: NFD (macOS) se normaliza a NFC
    import unicodedata
    nfd = unicodedata.normalize('NFD', 'Revisión')
    rc, out = correr(tb, 'config', 'columna-agregar', '--nombre', nfd, '--grupo', 'en_curso')
    rc2, c = cfg(tb)
    caso('B6 un nombre en NFD ("Revisión" de macOS): se acepta y se guarda en NFC',
         rc == 0 and 'Revisión' in [x['nombre'] for x in c.get('columnas', [])], (out[:200], c.get('columnas')))
    # B3: motivo sin ningun caracter visible
    rc, out = correr(tb, 'estado', '2', 'Bloqueado', '--motivo', '​')
    caso('B3 motivo de solo un espacio de ancho cero: FRENA', rc == 1 and estado_de(tb, 2) == 'New', out[:200])
    # B2: un estado que no es texto no tira config ver ni listar
    poner_estado_a_mano(tb, 3, '[a, b]')
    rc, c = cfg(tb)
    rc2, out2 = correr(tb, 'listar', '--json')
    caso('B2 una tarjeta con estado lista: config ver y listar andan (huerfana con aviso)', rc == 0 and rc2 == 0 and c.get('aviso'), (c, out2[:200]))
    poner_estado_a_mano(tb, 3, 'New')
    # M2: cierre_desatendido solo en una columna con equivalente Resolved
    with open(os.path.join(tb, 'tablero.json'), encoding='utf-8') as h:
        bueno = json.load(h)
    for nombre, cambio in (('cierre_desatendido en Closed', lambda m: [x.update(cierre_desatendido=True) for x in m['columnas'] if x['nombre'] == 'Closed']),
                           ('cierre_desatendido en Cerrado (Closed)', lambda m: [x.update(cierre_desatendido=True) for x in m['columnas'] if x['nombre'] == 'Cerrado']),
                           ('alias a una columna que no existe', lambda m: m.update(alias={'Viejo': 'NoExiste'})),
                           ('alias cuya clave es una columna actual', lambda m: m.update(alias={'Active': 'Bloqueado'})),
                           ('alias de un nombre de fabrica a otro grupo', lambda m: m.update(alias={'Closed': 'Active'}))):
        malo = json.loads(json.dumps(bueno))
        [x.pop('cierre_desatendido', None) for x in malo['columnas'] if nombre.startswith('cierre')]
        cambio(malo)
        if nombre.startswith('cierre') or 'fabrica' in nombre:
            malo['columnas'] = [x for x in malo['columnas'] if x['nombre'] != ('Closed' if 'fabrica' in nombre else '')]
        escribir_json(tb, malo)
        rc, c = cfg(tb)
        caso('M2/B1 %s: no vale (cinco de siempre con aviso)' % nombre, 'no vale' in str(c.get('aviso')) and 'Cerrado' not in [x['nombre'] for x in c.get('columnas', [])], c.get('aviso'))
    escribir_json(tb, bueno)
    # B5: nombre_para no cae en otra columna
    sin_resolved = {'columnas': [{'nombre': 'New', 'grupo': 'inicial'}, {'nombre': 'Active', 'grupo': 'en_curso'},
                                 {'nombre': 'Closed', 'grupo': 'terminal'}]}
    caso('B5 nombre_para(Resolved) sin una columna con equivalente Resolved: None (no cae en Closed)',
         tl.nombre_para(sin_resolved, 'Resolved') is None and tl.nombre_para(sin_resolved, 'Closed') == 'Closed')
    # B4: candado de un proceso muerto se libera ya
    with open(os.path.join(tb, 'tablero.json.lock'), 'w') as h:
        h.write('999999')
    t0 = time.time()
    rc, out = correr(tb, 'config', 'nombre', '--valor', 'Con candado muerto')
    caso('B4 un candado de un proceso que ya no vive se libera enseguida', rc == 0 and time.time() - t0 < 5, out[:200])
    caso('B4 el candado guarda el PID (no queda despues)', not os.path.exists(os.path.join(tb, 'tablero.json.lock')))
    # M1: vincular una congelada en modo equipo
    te = os.path.join(tmp, 'b7')
    for t in ('Congelada', 'Otra', 'Tercera'):
        correr(te, 'crear', '--tipo', 'Tarea', '--titulo', t)
    correr(te, 'editar', '1', '--campo', 'iteracion', '--valor', 'S1')
    correr(te, 'estado', '1', 'Active')
    with open(dec, 'w', encoding='utf-8') as h:
        h.write(DEC006_SOLO.replace('modo solo', 'modo equipo'))
    rc, out = correr(te, 'vincular', '1', '2', '--relacion', 'Parent')
    rc2, out2 = correr(te, 'vincular', '2', '1', '--relacion', 'Related')
    rc3, out3 = correr(te, 'vincular', '2', '3', '--relacion', 'Related')
    rc4, out4 = correr(te, 'vincular', '2', '1', '--relacion', 'Parent')
    caso('M1b modo equipo: cambiar el padre de una congelada FRENA; relacionarla FRENA; las demas, si; el hijo se vincula desde el hijo',
         rc == 1 and 'congelada' in out and rc2 == 1 and 'congelada' in out2 and rc3 == 0 and rc4 == 0, (out, out2, out3, out4))
    with open(dec, 'w', encoding='utf-8') as h:
        h.write(DEC006_SOLO)


def probar_auditoria3(tmp, dec):
    """Tercera auditoria independiente de M-100."""
    print('== M-100 auditoria 3')
    with open(dec, 'w', encoding='utf-8') as h:
        h.write(DEC006_SOLO)
    tb = os.path.join(tmp, 'b8')
    for t in ('Uno', 'Dos', 'Tres', 'Cuatro'):
        correr(tb, 'crear', '--tipo', 'Tarea', '--titulo', t)
    correr(tb, 'config', 'iniciar')
    correr(tb, 'config', 'columna-agregar', '--nombre', 'Hecha', '--grupo', 'terminal')
    poner_estado_a_mano(tb, 3, 'Esperando')
    # M1: agregar o renombrar al nombre de una huerfana la reubica: pasa por las mismas barreras
    rc, out = correr(tb, 'config', 'columna-agregar', '--nombre', 'Esperando', '--grupo', 'eliminado')
    caso('M1c agregar una columna eliminado con el nombre de una huerfana sin --confirmado: FRENA con ANTES y DESPUES',
         rc == 1 and 'ANTES' in out and 'Esperando' not in [x['nombre'] for x in cfg(tb)[1].get('columnas', [])], out[:300])
    rc, out = correr(tb, 'config', 'columna-agregar', '--nombre', 'Esperando', '--grupo', 'en_curso', '--pide-motivo')
    caso('M1c agregar una columna que pide motivo con el nombre de una huerfana: FRENA (quedaria sin motivo)', rc == 1 and 'motivo' in out, out[:300])
    rc, out = correr(tb, 'config', 'columna-renombrar', '--nombre', 'Hecha', '--nuevo', 'Esperando')
    caso('M1c renombrar una terminal vacia al nombre de una huerfana sin --confirmado: FRENA', rc == 1 and 'ANTES' in out, out[:300])
    rc, out = correr(tb, 'config', 'columna-agregar', '--nombre', 'Esperando', '--grupo', 'eliminado', '--confirmado')
    caso('M1c ... con --confirmado si', rc == 0 and grupo_de_tarjeta(tb, 3) == 'eliminado', out[:300])
    with open(dec, 'w', encoding='utf-8') as h:
        h.write(DEC006_SOLO.replace('modo solo', 'modo equipo'))
    correr(tb, 'config', 'columna-sacar', '--nombre', 'Esperando', '--mover-a', 'Active', '--confirmado')
    with open(dec, 'w', encoding='utf-8') as h:
        h.write(DEC006_SOLO)
    correr(tb, 'editar', '4', '--campo', 'iteracion', '--valor', 'S1')
    poner_estado_a_mano(tb, 4, 'Pausa')
    with open(dec, 'w', encoding='utf-8') as h:
        h.write(DEC006_SOLO.replace('modo solo', 'modo equipo'))
    rc, out = correr(tb, 'config', 'columna-agregar', '--nombre', 'Pausa', '--grupo', 'eliminado', '--confirmado')
    caso('M1c modo equipo: una huerfana congelada no se reubica ni con --confirmado', rc == 1 and 'congelada' in out, out[:300])
    # B3: adjuntar a una congelada
    png = os.path.join(tmp, 'b3.png')
    with open(png, 'wb') as h:
        h.write(b'\x89PNG\r\n\x1a\n' + b'\x00' * 20)
    correr(tb, 'estado', '1', 'Active')   # (antes de congelarla: en el inicial no esta congelada)
    with open(dec, 'w', encoding='utf-8') as h:
        h.write(DEC006_SOLO)
    correr(tb, 'editar', '1', '--campo', 'iteracion', '--valor', 'S1')
    correr(tb, 'estado', '1', 'Active')
    with open(dec, 'w', encoding='utf-8') as h:
        h.write(DEC006_SOLO.replace('modo solo', 'modo equipo'))
    rc, out = correr(tb, 'adjuntar', '1', '--desde', png)
    caso('B3c modo equipo: adjuntar a una congelada FRENA', rc == 1 and 'congelada' in out, out[:300])
    with open(dec, 'w', encoding='utf-8') as h:
        h.write(DEC006_SOLO)
    # M2: sin tablero.json, una tarjeta en una columna propia terminal no se reabre
    correr(tb, 'estado', '2', 'Hecha', '--confirmado')
    os.rename(os.path.join(tb, 'tablero.json'), os.path.join(tb, 'tablero.json.aparte'))
    rc, out = correr(tb, 'listar', '--json')
    f2 = [f for f in json.loads(out) if f['id'] == 2] if rc == 0 else []
    caso('M2c sin tablero.json, "Hecha" (columna propia) queda en grupo desconocido, sin equivalente',
         f2 and f2[0].get('grupo') == 'desconocido' and f2[0].get('equivalente') is None, f2)
    rc, out = correr(tb, 'listar', '--abiertos', '--json')
    caso('M2c ... y no cuenta como abierta', 2 not in [f['id'] for f in json.loads(out)], out[:200])
    rc, out = correr(tb, 'estado', '2', 'Active')
    rc2, out2 = correr(tb, 'comentar', '2', '--texto', 'hay que arreglar la configuracion')
    caso('M2c escribir sobre ella FRENA hasta arreglar la configuracion; comentar si', rc == 1 and 'configuracion' in out and rc2 == 0, out[:300])
    escribir_json(tb, '{roto')
    rc, out = correr(tb, 'config', 'nombre', '--valor', 'x')
    caso('M2c config rota: recomienda volver a la version anterior con git, no borrarlo',
         rc == 1 and 'git checkout' in out and 'borralo' not in out, out[:300])
    os.remove(os.path.join(tb, 'tablero.json'))
    os.rename(os.path.join(tb, 'tablero.json.aparte'), os.path.join(tb, 'tablero.json'))
    # B1: candado con un PID fuera de rango y viejo: se libera (no revienta ni bloquea)
    lock = os.path.join(tb, 'tablero.json.lock')
    with open(lock, 'w') as h:
        h.write('99999999999')
    viejo = time_ahora() - 600
    os.utime(lock, (viejo, viejo))
    rc, out = correr(tb, 'config', 'nombre', '--valor', 'Con PID raro')
    caso('B1c candado con PID fuera de rango y viejo: se libera por antiguedad', rc == 0 and not os.path.exists(lock), out[:300])


def probar_auditoria4(tmp, dec):
    """Auditoria final de M-100."""
    print('== M-100 auditoria final')
    with open(dec, 'w', encoding='utf-8') as h:
        h.write(DEC006_SOLO)
    tb = os.path.join(tmp, 'b9')
    correr(tb, 'crear', '--tipo', 'Tarea', '--titulo', 'Uno')
    correr(tb, 'crear', '--tipo', 'Tarea', '--titulo', 'Dos')
    correr(tb, 'config', 'iniciar')
    correr(tb, 'config', 'columna-sacar', '--nombre', 'Resolved')
    poner_estado_a_mano(tb, 1, 'Resolved')
    rc, out = correr(tb, 'ver', '1', '--json')
    antes = json.loads(out).get('equivalente') if rc == 0 else None
    rc, out = correr(tb, 'config', 'columna-agregar', '--nombre', 'Resolved', '--grupo', 'terminal')
    rc2, out2 = correr(tb, 'ver', '1', '--json')
    rc3, c = cfg(tb)
    r = [x for x in c.get('columnas', []) if x['nombre'] == 'Resolved']
    caso('MEDIO final: volver a agregar Resolved hereda su equivalente y cierre_desatendido de fabrica (la tarjeta sigue Resolved)',
         antes == 'Resolved' and json.loads(out2).get('equivalente') == 'Resolved' and r and r[0].get('equivalente') == 'Resolved'
         and r[0].get('cierre_desatendido') is True, (out[:200], out2[:200], r))
    # BAJO 1: iniciar sin tablero.json con una tarjeta en Bloqueado
    tc = os.path.join(tmp, 'b10')
    correr(tc, 'crear', '--tipo', 'Tarea', '--titulo', 'Trabada')
    poner_estado_a_mano(tc, 1, 'Bloqueado')
    rc, out = correr(tc, 'config', 'iniciar')
    caso('BAJO 1 final: iniciar con una tarjeta en Bloqueado sin motivo FRENA y dice como seguir', rc == 1 and '--motivo' in out, out[:300])
    rc, out = correr(tc, 'config', 'iniciar', '--motivo', 'venia bloqueada', '--confirmado')
    rc2, out2 = correr(tc, 'ver', '1')
    caso('BAJO 1 final: iniciar --motivo --confirmado escribe la configuracion y comenta el motivo',
         rc == 0 and 'venia bloqueada' in out2 and os.path.isfile(os.path.join(tc, 'tablero.json')), out[:300])
    # BAJO 3: un candado con basura (no vacio) no espera 60 s
    import time
    lock = os.path.join(tb, 'tablero.json.lock')
    with open(lock, 'w') as h:
        h.write('basura')
    t0 = time.time()
    rc, out = correr(tb, 'config', 'nombre', '--valor', 'x')
    caso('BAJO 3 final: candado con un PID que no es numero: se libera en pocos segundos', rc == 0 and time.time() - t0 < 15, (out[:200], time.time() - t0))


def proyecto_de(tb, i):
    rc, out = correr(tb, 'ver', str(i), '--json')
    try:
        return json.loads(out)['campos'].get('proyecto', '')
    except (ValueError, KeyError):
        return None


def probar_proyectos(tmp, dec):
    """M-103: proyectos con color de una paleta fija (premortem 2026-12-04-premortem-tablero-proyectos)."""
    print('== M-103 proyectos con color')
    with open(dec, 'w', encoding='utf-8') as h:
        h.write(DEC006_SOLO)
    tb = os.path.join(tmp, 'bp')
    correr(tb, 'crear', '--tipo', 'Tarea', '--titulo', 'Uno')
    rc, out = correr(tb, 'config', 'proyecto-agregar', '--nombre', 'App Web', '--color', 'azul', '--json')
    rc2, out2 = correr(tb, 'config', 'proyecto-agregar', '--nombre', 'Portal', '--color', 'verde')
    rc3, c = cfg(tb)
    caso('proyecto-agregar: dos proyectos con color de la paleta',
         rc == 0 and rc2 == 0 and [(x.get('nombre'), x.get('color')) for x in c.get('proyectos', [])] ==
         [('App Web', 'azul'), ('Portal', 'verde')], (out, out2, c))
    # causa 2: el color sale de una paleta fija por nombre; nunca un valor CSS
    for nombre, color in (('fuera de la paleta', 'fucsia'), ('valor CSS', 'red;}body{display:none'), ('hex', '#ff0000'),
                          ('mayusculas raras', 'AZUL ')):
        rc, out = correr(tb, 'config', 'proyecto-agregar', '--nombre', 'Otro', '--color', color)
        caso('causa 2: color %s rechazado (FRENA) y no se agrega' % nombre,
             rc == 1 and 'Otro' not in [x.get('nombre') for x in cfg(tb)[1].get('proyectos', [])], out[:300])
    rc, out = correr(tb, 'config', 'proyecto-color', '--nombre', 'Portal', '--color', 'red;}body{x')
    caso('causa 2: proyecto-color con un valor CSS FRENA', rc == 1 and
         [x.get('color') for x in cfg(tb)[1].get('proyectos', []) if x.get('nombre') == 'Portal'] == ['verde'], out[:300])
    escribir_json(tb, {'columnas': [{'nombre': 'New', 'grupo': 'inicial'}, {'nombre': 'Active', 'grupo': 'en_curso'},
                                    {'nombre': 'Closed', 'grupo': 'terminal'}],
                       'proyectos': [{'nombre': 'X', 'color': 'red;}body{display:none'}]})
    rc, c = cfg(tb)
    caso('causa 2: un tablero.json con un color fuera de la paleta no vale (cinco de siempre, con aviso)',
         rc == 0 and c.get('aviso') and not c.get('proyectos') and 'tablero.json' in str(c.get('aviso')), c)
    escribir_json(tb, {'columnas': [{'nombre': 'New', 'grupo': 'inicial'}, {'nombre': 'Active', 'grupo': 'en_curso'},
                                    {'nombre': 'Closed', 'grupo': 'terminal'}],
                       'proyectos': [{'nombre': 'App Web', 'color': 'azul'}, {'nombre': 'Portal', 'color': 'verde'}]})
    # causa 5: la misma validacion y normalizacion que las columnas de M-100
    for nombre, valor in (('espacio al borde', 'Portal2 '), ('espacio al inicio', ' Portal2'), ('doble espacio', 'Por  tal'),
                          ('duplicado en mayusculas', 'portal'), ('duplicado con espacio', 'PORTAL'),
                          ('Unicode parecido (cirilica)', chr(0x420) + 'ortal'), ('ancho completo', 'Ｐortal'),
                          ('salto de linea', 'a\nb'), ('vacio', '')):
        rc, out = correr(tb, 'config', 'proyecto-agregar', '--nombre', valor, '--color', 'rojo')
        caso('causa 5: nombre de proyecto con %s rechazado' % nombre,
             rc == 1 and len(cfg(tb)[1].get('proyectos', [])) == 2, out[:300])
    # la tarjeta: crear --proyecto, editar --campo proyecto
    rc, out = correr(tb, 'crear', '--tipo', 'Tarea', '--titulo', 'Con proyecto', '--proyecto', 'app web', '--json')
    n2 = json.loads(out).get('id') if rc == 0 else 0
    caso('crear --proyecto (nombre normalizado): guarda el nombre canonico', rc == 0 and proyecto_de(tb, n2) == 'App Web', out[:300])
    rc, out = correr(tb, 'crear', '--tipo', 'Tarea', '--titulo', 'No', '--proyecto', 'Inexistente')
    caso('crear con un proyecto inexistente: FRENA y no crea', rc == 1 and 'No' not in
         [x.get('titulo') for x in json.loads(correr(tb, 'listar', '--json')[1])], out[:300])
    rc, out = correr(tb, 'editar', '1', '--campo', 'proyecto', '--valor', 'Inexistente')
    caso('editar proyecto inexistente: FRENA', rc == 1 and proyecto_de(tb, 1) == '', out[:300])
    rc, out = correr(tb, 'editar', '1', '--campo', 'proyecto', '--valor', 'Portal', '--json')
    caso('editar proyecto: Portal', rc == 0 and proyecto_de(tb, 1) == 'Portal', out[:300])
    rc, out = correr(tb, 'listar', '--json')
    filas = json.loads(out) if rc == 0 else []
    caso('listar --json devuelve proyecto y color',
         [(f.get('proyecto'), f.get('color')) for f in filas if f['id'] in (1, n2)] == [('Portal', 'verde'), ('App Web', 'azul')], filas)
    rc, out = correr(tb, 'listar', '--proyecto', 'portal', '--json')
    caso('listar --proyecto filtra (normalizado)', rc == 0 and [f['id'] for f in json.loads(out)] == [1], out[:300])
    rc, out = correr(tb, 'ver', str(n2), '--json')
    v = json.loads(out) if rc == 0 else {}
    caso('ver --json devuelve proyecto y color', v.get('proyecto') == 'App Web' and v.get('color') == 'azul', v)
    rc, out = correr(tb, 'editar', '1', '--campo', 'proyecto', '--valor', '')
    caso('causa 1: vaciar el proyecto sin --confirmado FRENA', rc == 1 and proyecto_de(tb, 1) == 'Portal', out[:300])
    rc, out = correr(tb, 'editar', '1', '--campo', 'proyecto', '--valor', '', '--confirmado')
    caso('vaciar el proyecto con --confirmado: queda sin proyecto', rc == 0 and proyecto_de(tb, 1) == '', out[:300])
    correr(tb, 'editar', '1', '--campo', 'proyecto', '--valor', 'Portal')
    # causa 3: renombrar mueve las tarjetas; sacar con tarjetas exige adonde y confirmacion
    rc, out = correr(tb, 'config', 'proyecto-renombrar', '--nombre', 'Portal', '--nuevo', 'portal ')
    caso('renombrar a un nombre con espacio al borde: FRENA', rc == 1, out[:300])
    rc, out = correr(tb, 'config', 'proyecto-renombrar', '--nombre', 'Portal', '--nuevo', 'APP WEB', '--confirmado')
    caso('renombrar a uno que ya existe (normalizado): FRENA', rc == 1 and proyecto_de(tb, 1) == 'Portal', out[:300])
    rc, out = correr(tb, 'config', 'proyecto-renombrar', '--nombre', 'Portal', '--nuevo', 'Portal Web')
    caso('renombrar con tarjetas sin --confirmado: FRENA con ANTES y DESPUES', rc == 1 and 'ANTES' in out and proyecto_de(tb, 1) == 'Portal', out[:300])
    rc, out = correr(tb, 'config', 'proyecto-renombrar', '--nombre', 'Portal', '--nuevo', 'Portal Web', '--confirmado')
    caso('causa 3: renombrar mueve las tarjetas en el mismo paso',
         rc == 0 and proyecto_de(tb, 1) == 'Portal Web' and 'Portal' not in [x['nombre'] for x in cfg(tb)[1].get('proyectos', [])], out[:300])
    rc, out = correr(tb, 'config', 'proyecto-color', '--nombre', 'portal web', '--color', 'violeta')
    caso('proyecto-color con un color de la paleta', rc == 0 and
         [x.get('color') for x in cfg(tb)[1].get('proyectos', []) if x['nombre'] == 'Portal Web'] == ['violeta'], out[:300])
    rc, out = correr(tb, 'config', 'proyecto-sacar', '--nombre', 'Portal Web')
    caso('causa 3: sacar con tarjetas sin --mover-a ni --sin-proyecto: FRENA', rc == 1 and proyecto_de(tb, 1) == 'Portal Web', out[:300])
    rc, out = correr(tb, 'config', 'proyecto-sacar', '--nombre', 'Portal Web', '--mover-a', 'App Web')
    caso('sacar con --mover-a sin --confirmado: FRENA con ANTES y DESPUES', rc == 1 and 'ANTES' in out and proyecto_de(tb, 1) == 'Portal Web', out[:300])
    rc, out = correr(tb, 'config', 'proyecto-sacar', '--nombre', 'Portal Web', '--mover-a', 'Portal Web', '--confirmado')
    caso('sacar moviendo al mismo proyecto: FRENA', rc == 1, out[:300])
    rc, out = correr(tb, 'config', 'proyecto-sacar', '--nombre', 'Portal Web', '--mover-a', 'Inexistente', '--confirmado')
    caso('sacar moviendo a un proyecto inexistente: FRENA', rc == 1 and proyecto_de(tb, 1) == 'Portal Web', out[:300])
    rc, out = correr(tb, 'config', 'proyecto-sacar', '--nombre', 'Portal Web', '--mover-a', 'App Web', '--confirmado')
    caso('sacar con --mover-a y --confirmado: mueve las tarjetas y saca el proyecto',
         rc == 0 and proyecto_de(tb, 1) == 'App Web' and [x['nombre'] for x in cfg(tb)[1].get('proyectos', [])] == ['App Web'], out[:300])
    correr(tb, 'config', 'proyecto-agregar', '--nombre', 'Temporal', '--color', 'gris')
    correr(tb, 'editar', '1', '--campo', 'proyecto', '--valor', 'Temporal')
    rc, out = correr(tb, 'config', 'proyecto-sacar', '--nombre', 'Temporal', '--sin-proyecto', '--confirmado')
    caso('sacar con --sin-proyecto y --confirmado: las tarjetas quedan sin proyecto', rc == 0 and proyecto_de(tb, 1) == '', out[:300])
    rc, out = correr(tb, 'config', 'proyecto-sacar', '--nombre', 'App Web', '--sin-proyecto', '--mover-a', 'X', '--confirmado')
    caso('sacar con --sin-proyecto y --mover-a a la vez: FRENA', rc == 1, out[:300])
    caso('ninguna escritura deja temporales ni candados', not [f for f in os.listdir(tb) if '.tmp-' in f or f.endswith('.lock')], os.listdir(tb))
    # archivo roto: como M-100 (cinco de siempre, sin proyectos) y config no lo pisa
    with open(os.path.join(tb, 'tablero.json'), encoding='utf-8') as h:
        bueno = h.read()
    escribir_json(tb, '{"proyectos": [roto')
    rc, out = correr(tb, 'config', 'proyecto-agregar', '--nombre', 'Nuevo', '--color', 'rojo')
    caso('tablero.json roto: proyecto-agregar FRENA (no lo pisa)', rc == 1 and 'roto' in out.lower(), out[:300])
    rc, out = correr(tb, 'listar', '--json')
    caso('tablero.json roto: listar sigue andando (proyecto sin color)', rc == 0 and
         [f.get('color') for f in json.loads(out) if f['id'] == n2] in ([''], [None]), out[:300])
    escribir_json(tb, bueno)
    # causa 1: congelada en modo equipo
    correr(tb, 'editar', str(n2), '--campo', 'iteracion', '--valor', 'Sprint 1')
    correr(tb, 'estado', str(n2), 'Active')
    correr(tb, 'config', 'proyecto-agregar', '--nombre', 'Otro', '--color', 'naranja')
    with open(dec, 'w', encoding='utf-8') as h:
        h.write(DEC006_SOLO.replace('modo solo', 'modo equipo'))
    rc, out = correr(tb, 'editar', str(n2), '--campo', 'proyecto', '--valor', 'Otro')
    caso('causa 1: modo equipo, editar el proyecto de una congelada FRENA',
         rc == 1 and 'congelada' in out and proyecto_de(tb, n2) == 'App Web', out[:300])
    rc, out = correr(tb, 'config', 'proyecto-renombrar', '--nombre', 'App Web', '--nuevo', 'App', '--confirmado')
    caso('causa 1: modo equipo, renombrar un proyecto con una congelada FRENA',
         rc == 1 and 'congelada' in out and proyecto_de(tb, n2) == 'App Web', out[:300])
    rc, out = correr(tb, 'config', 'proyecto-sacar', '--nombre', 'App Web', '--mover-a', 'Otro', '--confirmado')
    caso('causa 1: modo equipo, sacar un proyecto con una congelada FRENA',
         rc == 1 and 'congelada' in out and proyecto_de(tb, n2) == 'App Web', out[:300])
    rc, out = correr(tb, 'config', 'proyecto-color', '--nombre', 'App Web', '--color', 'rosa')
    caso('modo equipo: cambiar el color no toca tarjetas (se puede)', rc == 0, out[:300])
    # causa 1: DEC-006 sin asignar
    with open(dec, 'w', encoding='utf-8') as h:
        h.write('## DEC-006 — Modo de trabajo y tablero\n\n**Estado:** ⚠ **Sin confirmar** — tablero sin asignar '
                '(se asigna con `bin/asignar-tablero.py`).\n')
    rc, out = correr(tb, 'editar', '1', '--campo', 'proyecto', '--valor', 'Otro')
    rc2, out2 = correr(tb, 'config', 'proyecto-agregar', '--nombre', 'Nuevo', '--color', 'rojo')
    rc3, out3 = correr(tb, 'crear', '--tipo', 'Tarea', '--titulo', 'x', '--proyecto', 'Otro')
    caso('causa 1: DEC-006 sin asignar, editar proyecto / proyecto-agregar / crear --proyecto FRENAN',
         rc == 1 and rc2 == 1 and rc3 == 1 and 'sin asignar' in out and proyecto_de(tb, 1) == '', out + out2 + out3)
    with open(dec, 'w', encoding='utf-8') as h:
        h.write(DEC006_SOLO)


def campo_de(tb, i, k):
    rc, out = correr(tb, 'ver', str(i), '--json')
    try:
        return json.loads(out)['campos'].get(k, '')
    except (ValueError, KeyError):
        return None


def probar_ejecuta(tmp, dec):
    """M-103 A: quien lo hace (persona o un agente), de una lista configurable."""
    print('== M-103 A: ejecuta (persona o agente)')
    with open(dec, 'w', encoding='utf-8') as h:
        h.write(DEC006_SOLO)
    tb = os.path.join(tmp, 'be')
    rc, out = correr(tb, 'crear', '--tipo', 'Tarea', '--titulo', 'Escribir tests', '--ejecuta', 'agente-desarrollo', '--json')
    caso('crear --ejecuta agente-desarrollo (lista de fabrica, sin tablero.json)', rc == 0 and campo_de(tb, 1, 'ejecuta') == 'agente-desarrollo', out[:300])
    correr(tb, 'crear', '--tipo', 'Tarea', '--titulo', 'Hablar con el cliente', '--ejecuta', 'persona')
    correr(tb, 'crear', '--tipo', 'Tarea', '--titulo', 'Probar', '--ejecuta', 'agente-qa')
    correr(tb, 'crear', '--tipo', 'Tarea', '--titulo', 'Sin decidir')
    rc, c = cfg(tb)
    ids = [x.get('id') for x in c.get('ejecutores', [])]
    caso('config ver: los ejecutores de fabrica', ids == ['persona', 'agente-desarrollo', 'agente-qa', 'agente-arquitectura',
                                                          'agente-despliegue', 'agente-seguridad', 'agente-operacion',
                                                          'agente-documentacion'] and c['ejecutores'][0].get('rotulo') == 'Humano', c)
    rc, out = correr(tb, 'crear', '--tipo', 'Tarea', '--titulo', 'x', '--ejecuta', 'agente-inventado')
    caso('crear con un ejecutor inexistente: FRENA y no crea', rc == 1 and len(json.loads(correr(tb, 'listar', '--json')[1])) == 4, out[:300])
    rc, out = correr(tb, 'editar', '4', '--campo', 'ejecuta', '--valor', 'agente-inventado')
    caso('editar ejecuta inexistente: FRENA', rc == 1 and campo_de(tb, 4, 'ejecuta') == '', out[:300])
    rc, out = correr(tb, 'editar', '4', '--campo', 'ejecuta', '--valor', 'Agente-Seguridad', '--json')
    caso('editar ejecuta (sin distinguir mayusculas): guarda el id canonico', rc == 0 and campo_de(tb, 4, 'ejecuta') == 'agente-seguridad', out[:300])
    rc, out = correr(tb, 'editar', '4', '--campo', 'ejecuta', '--valor', '')
    caso('vaciar ejecuta sin --confirmado: FRENA', rc == 1 and campo_de(tb, 4, 'ejecuta') == 'agente-seguridad', out[:300])
    lista = lambda *a: [f['id'] for f in json.loads(correr(tb, 'listar', '--json', *a)[1])]
    caso('listar --ejecuta agente-desarrollo', lista('--ejecuta', 'agente-desarrollo') == [1], lista('--ejecuta', 'agente-desarrollo'))
    caso('listar --solo-agentes', lista('--solo-agentes') == [1, 3, 4], lista('--solo-agentes'))
    caso('listar --solo-personas', lista('--solo-personas') == [2], lista('--solo-personas'))
    filas = json.loads(correr(tb, 'listar', '--json')[1])
    caso('listar --json: ejecuta, su tipo y su rotulo',
         [(f.get('ejecuta'), f.get('ejecuta_tipo')) for f in filas] ==
         [('agente-desarrollo', 'agente'), ('persona', 'persona'), ('agente-qa', 'agente'), ('agente-seguridad', 'agente')] and
         filas[1].get('ejecuta_rotulo') == 'Humano', filas)
    rc, out = correr(tb, 'listar', '--solo-agentes', '--solo-personas')
    caso('--solo-agentes y --solo-personas juntos: FRENA', rc == 1, out[:200])
    # configuracion
    rc, out = correr(tb, 'config', 'ejecutor-agregar', '--id', 'agente-datos', '--rotulo', 'Agente de datos')
    caso('ejecutor-agregar agente-datos', rc == 0 and 'agente-datos' in [x['id'] for x in cfg(tb)[1].get('ejecutores', [])], out[:300])
    for nombre, valor in (('sin prefijo', 'datos'), ('mayusculas', 'Agente-X'), ('con espacio', 'agente x'), ('inyeccion', 'agente-x;}'),
                          ('duplicado', 'agente-datos'), ('salto de linea', 'agente-\nx')):
        rc, out = correr(tb, 'config', 'ejecutor-agregar', '--id', valor, '--rotulo', 'X')
        caso('ejecutor-agregar con id %s: FRENA' % nombre, rc == 1, out[:200])
    rc, out = correr(tb, 'config', 'ejecutor-agregar', '--id', 'agente-y', '--rotulo', ' borde')
    caso('ejecutor-agregar con rotulo con espacio al borde: FRENA', rc == 1, out[:200])
    rc, out = correr(tb, 'config', 'ejecutor-rotulo', '--id', 'agente-datos', '--rotulo', 'Datos')
    caso('ejecutor-rotulo', rc == 0 and [x['rotulo'] for x in cfg(tb)[1]['ejecutores'] if x['id'] == 'agente-datos'] == ['Datos'], out[:300])
    rc, out = correr(tb, 'config', 'ejecutor-sacar', '--id', 'agente-qa')
    caso('ejecutor-sacar con tarjetas sin destino: FRENA', rc == 1 and campo_de(tb, 3, 'ejecuta') == 'agente-qa', out[:300])
    rc, out = correr(tb, 'config', 'ejecutor-sacar', '--id', 'agente-qa', '--mover-a', 'agente-datos')
    caso('ejecutor-sacar con --mover-a sin --confirmado: FRENA con ANTES y DESPUES', rc == 1 and 'ANTES' in out, out[:300])
    rc, out = correr(tb, 'config', 'ejecutor-sacar', '--id', 'agente-qa', '--mover-a', 'agente-datos', '--confirmado')
    caso('ejecutor-sacar con --mover-a y --confirmado: mueve', rc == 0 and campo_de(tb, 3, 'ejecuta') == 'agente-datos', out[:300])
    rc, out = correr(tb, 'config', 'ejecutor-sacar', '--id', 'persona', '--sin-ejecutor', '--confirmado')
    caso('la persona no se saca (siempre hay quien haga lo humano)', rc == 1 and campo_de(tb, 2, 'ejecuta') == 'persona', out[:300])
    # barreras: congelada en modo equipo y DEC-006 sin asignar
    correr(tb, 'editar', '1', '--campo', 'iteracion', '--valor', 'Sprint 1')
    correr(tb, 'estado', '1', 'Active')
    with open(dec, 'w', encoding='utf-8') as h:
        h.write(DEC006_SOLO.replace('modo solo', 'modo equipo'))
    rc, out = correr(tb, 'editar', '1', '--campo', 'ejecuta', '--valor', 'persona')
    caso('modo equipo: editar ejecuta de una congelada FRENA', rc == 1 and 'congelada' in out and campo_de(tb, 1, 'ejecuta') == 'agente-desarrollo', out[:300])
    rc, out = correr(tb, 'config', 'ejecutor-sacar', '--id', 'agente-desarrollo', '--mover-a', 'persona', '--confirmado')
    caso('modo equipo: sacar un ejecutor con una congelada FRENA', rc == 1 and 'congelada' in out, out[:300])
    with open(dec, 'w', encoding='utf-8') as h:
        h.write('## DEC-006 — Modo de trabajo y tablero\n\n**Estado:** ⚠ **Sin confirmar** — tablero sin asignar '
                '(se asigna con `bin/asignar-tablero.py`).\n')
    rc, out = correr(tb, 'editar', '2', '--campo', 'ejecuta', '--valor', 'agente-qa')
    rc2, out2 = correr(tb, 'config', 'ejecutor-agregar', '--id', 'agente-z', '--rotulo', 'Z')
    caso('DEC-006 sin asignar: editar ejecuta y ejecutor-agregar FRENAN', rc == 1 and rc2 == 1 and campo_de(tb, 2, 'ejecuta') == 'persona', out + out2)
    with open(dec, 'w', encoding='utf-8') as h:
        h.write(DEC006_SOLO)


def arbol(carpeta):
    """Foto del arbol (ruta, tamano, mtime, contenido) para probar que nadie escribio."""
    out = []
    for raiz, dirs, archivos in os.walk(carpeta):
        for f in sorted(archivos):
            p = os.path.join(raiz, f)
            with open(p, 'rb') as h:
                out.append((os.path.relpath(p, carpeta), os.path.getmtime(p), h.read()))
    return sorted(out)


def probar_vinculados(tmp, dec):
    """M-103 B: un tablero paraguas vincula tarjetas de otros tableros, que SOLO LEE."""
    print('== M-103 B: tableros vinculados')
    with open(dec, 'w', encoding='utf-8') as h:
        h.write(DEC006_SOLO)
    tb = os.path.join(tmp, 'bv')   # el paraguas (comparte el decisiones.md de la prueba)
    otro_mod = os.path.join(tmp, 'tablero-a')
    os.makedirs(os.path.join(otro_mod, 'arquitectura'), exist_ok=True)
    with open(os.path.join(otro_mod, 'arquitectura', 'decisiones.md'), 'w', encoding='utf-8') as h:
        h.write(DEC006_SOLO)
    otro = os.path.join(otro_mod, 'backlog')
    for t in ('Reproducir audio', 'Lista de temas'):
        correr(otro, 'crear', '--tipo', 'Historia', '--titulo', t)
    correr(otro, 'estado', '2', 'Active')
    correr(tb, 'crear', '--tipo', 'Epica', '--titulo', 'Lanzamiento')
    foto = arbol(otro)
    # rutas invalidas
    os.makedirs(os.path.join(tmp, 'no-es-backlog'), exist_ok=True)
    for nombre, ruta in (('inexistente', os.path.join(tmp, 'nada', 'backlog')), ('carpeta que no es backlog', os.path.join(tmp, 'no-es-backlog')),
                         ('.. hacia afuera', '../../..'), ('el mismo tablero', tb), ('un archivo', dec)):
        rc, out = correr(tb, 'config', 'vinculado-agregar', '--nombre', 'malo', '--ruta', ruta)
        caso('vinculado-agregar con ruta %s: FRENA' % nombre, rc == 1 and not cfg(tb)[1].get('tableros_vinculados'), out[:300])
    rc, out = correr(tb, 'config', 'vinculado-agregar', '--nombre', 'mal nombre', '--ruta', otro)
    caso('vinculado-agregar con un nombre con espacio: FRENA', rc == 1, out[:200])
    rel = os.path.relpath(otro, tb)
    rc, out = correr(tb, 'config', 'vinculado-agregar', '--nombre', 'tablero-a', '--ruta', rel)
    caso('vinculado-agregar con ruta relativa al backlog', rc == 0 and
         [x.get('nombre') for x in cfg(tb)[1].get('tableros_vinculados', [])] == ['tablero-a'], out[:300])
    rc, out = correr(tb, 'vincular-externo', '1', 'tablero-a#2', '--json')
    caso('vincular-externo 1 tablero-a#2', rc == 0 and campo_de(tb, 1, 'vinculos_externos') == ['tablero-a#2'], out[:300])
    rc, out = correr(tb, 'vincular-externo', '1', 'tablero-a#99')
    caso('vincular a una tarjeta que no existe en el otro: SIN DATOS (2) y no escribe', rc == 2 and
         campo_de(tb, 1, 'vinculos_externos') == ['tablero-a#2'], out[:300])
    rc, out = correr(tb, 'vincular-externo', '1', 'inexistente#1')
    caso('vincular a un tablero no declarado: FRENA', rc == 1, out[:300])
    rc, out = correr(tb, 'vincular-externo', '1', 'tablero-a#2;x')
    caso('vincular con una referencia mal formada: FRENA', rc == 1, out[:300])
    rc, out = correr(tb, 'ver', '1', '--json')
    ext = json.loads(out).get('externos', []) if rc == 0 else []
    caso('ver --json: la vinculada leida en vivo (titulo, estado, grupo, tipo)', ext and ext[0].get('ref') == 'tablero-a#2' and
         ext[0].get('titulo') == 'Lista de temas' and ext[0].get('estado') == 'Active' and ext[0].get('grupo') == 'en_curso' and
         ext[0].get('tipo') == 'Historia' and not ext[0].get('sin_datos'), ext)
    caso('nunca se escribe en el otro backlog', arbol(otro) == foto)
    # el otro backlog se mueve: SIN DATOS visible, no error
    os.rename(otro, otro + '-movido')
    rc, out = correr(tb, 'ver', '1', '--json')
    ext = json.loads(out).get('externos', []) if rc == 0 else []
    caso('otro backlog inexistente: ver anda y la vinculada dice SIN DATOS', rc == 0 and ext and ext[0].get('sin_datos'), out[:300])
    os.rename(otro + '-movido', otro)
    rc, out = correr(tb, 'desvincular-externo', '1', 'tablero-a#2')
    caso('desvincular-externo sin --confirmado: FRENA', rc == 1 and campo_de(tb, 1, 'vinculos_externos') == ['tablero-a#2'], out[:300])
    rc, out = correr(tb, 'config', 'vinculado-sacar', '--nombre', 'tablero-a')
    caso('vinculado-sacar con tarjetas que lo usan: FRENA', rc == 1, out[:300])
    rc, out = correr(tb, 'desvincular-externo', '1', 'tablero-a#2', '--confirmado')
    caso('desvincular-externo con --confirmado', rc == 0 and campo_de(tb, 1, 'vinculos_externos') in ([], ''), out[:300])
    # barreras
    correr(tb, 'editar', '1', '--campo', 'iteracion', '--valor', 'Sprint 1')
    correr(tb, 'estado', '1', 'Active')
    with open(dec, 'w', encoding='utf-8') as h:
        h.write(DEC006_SOLO.replace('modo solo', 'modo equipo'))
    rc, out = correr(tb, 'vincular-externo', '1', 'tablero-a#1')
    caso('modo equipo: vincular-externo una congelada FRENA', rc == 1 and 'congelada' in out, out[:300])
    with open(dec, 'w', encoding='utf-8') as h:
        h.write('## DEC-006 — Modo de trabajo y tablero\n\n**Estado:** ⚠ **Sin confirmar** — tablero sin asignar '
                '(se asigna con `bin/asignar-tablero.py`).\n')
    rc, out = correr(tb, 'vincular-externo', '1', 'tablero-a#1')
    caso('DEC-006 sin asignar: vincular-externo FRENA', rc == 1 and 'sin asignar' in out, out[:300])
    with open(dec, 'w', encoding='utf-8') as h:
        h.write(DEC006_SOLO)
    caso('al final, el otro backlog sigue intacto', arbol(otro) == foto)
    escribir_json(tb, {'columnas': [{'nombre': 'New', 'grupo': 'inicial'}, {'nombre': 'Active', 'grupo': 'en_curso'},
                                    {'nombre': 'Closed', 'grupo': 'terminal'}],
                       'tableros_vinculados': [{'nombre': 'x', 'ruta': 'a\nb'}]})
    caso('un tablero.json con una ruta con salto de linea no vale', 'tablero.json' in str(cfg(tb)[1].get('aviso')))


def probar_auditoria_m103(tmp, dec):
    """Auditoria independiente de M-103: M1 (UNC), ejecuta como etiqueta, B4 (rotulos), B7 (tope del vinculado)."""
    print('== M-103 auditoria')
    import time
    with open(dec, 'w', encoding='utf-8') as h:
        h.write(DEC006_SOLO)
    tb = os.path.join(tmp, 'ba')
    correr(tb, 'crear', '--tipo', 'Tarea', '--titulo', 'Dev', '--ejecuta', 'agente-desarrollo')
    correr(tb, 'crear', '--tipo', 'Tarea', '--titulo', 'Sin decidir')
    correr(tb, 'crear', '--tipo', 'Tarea', '--titulo', 'Humana', '--ejecuta', 'persona')
    # M1: rutas de red (UNC) rechazadas antes de tocar el disco, al agregar y al leer
    for ruta in (r'\\host-que-no-existe\share\backlog', '//host-que-no-existe/share/backlog',
                 r'\\?\C:\x\backlog', r'\\?\UNC\host-que-no-existe\share\backlog', r'\\.\C:\x\backlog'):
        t0 = time.time()
        rc, out = correr(tb, 'config', 'vinculado-agregar', '--nombre', 'red', '--ruta', ruta)
        caso('M1 vinculado-agregar con ruta de red %s: FRENA rapido' % ruta, rc == 1 and time.time() - t0 < 5 and
             'red' in out.lower(), out[:200])
    escribir_json(tb, {'columnas': [{'nombre': 'New', 'grupo': 'inicial'}, {'nombre': 'Active', 'grupo': 'en_curso'},
                                    {'nombre': 'Closed', 'grupo': 'terminal'}],
                       'tableros_vinculados': [{'nombre': 'red', 'ruta': r'\\host-que-no-existe\share\backlog'}]})
    p1 = archivo_de(tb, 1)
    with open(p1, encoding='utf-8') as h:
        t1 = h.read()
    with open(p1, 'w', encoding='utf-8') as h:
        h.write(t1.replace('creado:', 'vinculos_externos: [red#1]\ncreado:', 1))
    t0 = time.time()
    rc, out = correr(tb, 'ver', '1', '--json')
    ext = json.loads(out).get('externos', []) if rc == 0 else []
    caso('M1 leer una vinculada con ruta de red (tablero.json a mano): SIN DATOS sin tocar la red',
         rc == 0 and ext and 'red' in str(ext[0].get('sin_datos', '')).lower() and time.time() - t0 < 5, out[:300])
    os.remove(os.path.join(tb, 'tablero.json'))
    # ejecuta es ETIQUETA (convencion de las skills, barrera real en M-104): tomar no frena por ella
    rc, out = correr(tb, 'tomar', '3', '--quien', 'ia')
    caso('ejecuta es etiqueta: tomar una de persona sin --como no frena', rc == 0 and estado_de(tb, 3) == 'Active', out[:200])
    rc, out = correr(tb, 'tomar', '1', '--quien', 'ana', '--como', 'agente-qa')
    caso('ejecuta es etiqueta: --como (compatibilidad) no tiene efecto', rc == 0 and estado_de(tb, 1) == 'Active', out[:200])
    rc, out = correr(tb, 'listar', '--ejecuta', 'agente-desarrollo', '--json')
    caso('ejecuta es etiqueta: filtra el listado', rc == 0 and [f['id'] for f in json.loads(out)] == [1], out[:200])
    # B4: rotulos unicos normalizados y coherentes con el tipo
    for nombre, i, r in (('rotulo repetido normalizado', 'agente-x', 'agente qa'), ('persona rotulada agente', 'persona-x', 'Agente X'),
                         ('agente rotulado humano', 'agente-y', 'Humano'), ('agente rotulado persona', 'agente-z', 'Persona z'),
                         ('agente rotulado yo', 'agente-w', 'Yo')):
        rc, out = correr(tb, 'config', 'ejecutor-agregar', '--id', i, '--rotulo', r)
        caso('B4 %s: FRENA' % nombre, rc == 1, out[:200])
    rc, out = correr(tb, 'config', 'ejecutor-rotulo', '--id', 'agente-qa', '--rotulo', 'Humano')
    caso('B4 ejecutor-rotulo de un agente a "Humano": FRENA', rc == 1, out[:200])
    # B7: un backlog vinculado que pasa el tope de archivos da SIN DATOS
    spec = __import__('importlib.util').util.spec_from_file_location('tl_b7', SCRIPT)
    tl = __import__('importlib.util').util.module_from_spec(spec)
    spec.loader.exec_module(tl)
    otro_mod = os.path.join(tmp, 'grande')
    os.makedirs(os.path.join(otro_mod, 'arquitectura'), exist_ok=True)
    with open(os.path.join(otro_mod, 'arquitectura', 'decisiones.md'), 'w', encoding='utf-8') as h:
        h.write(DEC006_SOLO)
    otro = os.path.join(otro_mod, 'backlog')
    for k in range(4):
        correr(otro, 'crear', '--tipo', 'Tarea', '--titulo', 'T%d' % k)
    tl.TOPE_ARCHIVOS_VINCULADO = 3
    c = {'tableros_vinculados': [{'nombre': 'grande', 'ruta': otro}]}
    r = tl.tarjeta_externa(c, tb, 'grande#1')
    caso('B7 un vinculado con mas archivos que el tope: SIN DATOS', bool(r.get('sin_datos')) and 'tope' in r['sin_datos'], r)
    tl.TOPE_ARCHIVOS_VINCULADO = 5000
    cache = {}
    tl.tarjeta_externa(c, tb, 'grande#1', cache)
    caso('B7 cache por pedido: el backlog se lee una vez', len([k for k in cache if not k.startswith('\0')]) == 1, cache.keys())


def probar_auditoria2_m103(tmp, dec):
    """Segunda auditoria de M-103: B1 (mas rutas de red), B3 (rotulos), B4 (topes del vinculado)."""
    print('== M-103 auditoria 2')
    import time
    with open(dec, 'w', encoding='utf-8') as h:
        h.write(DEC006_SOLO)
    tb = os.path.join(tmp, 'bb')
    correr(tb, 'crear', '--tipo', 'Tarea', '--titulo', 'Humana', '--ejecuta', 'persona')
    correr(tb, 'crear', '--tipo', 'Tarea', '--titulo', 'Sin decidir')
    correr(tb, 'crear', '--tipo', 'Tarea', '--titulo', 'De agente', '--ejecuta', 'agente-qa')
    # B1: \??\ (tambien con /), y despues de realpath
    for ruta in (r'\??\UNC\host-que-no-existe\share\backlog', '/??/UNC/host-que-no-existe/share/backlog', r'\??\C:\x\backlog'):
        rc, out = correr(tb, 'config', 'vinculado-agregar', '--nombre', 'red', '--ruta', ruta)
        caso('B1 vinculado-agregar con %s: FRENA' % ruta, rc == 1, out[:200])
    escribir_json(tb, {'columnas': [{'nombre': 'New', 'grupo': 'inicial'}, {'nombre': 'Active', 'grupo': 'en_curso'},
                                    {'nombre': 'Closed', 'grupo': 'terminal'}],
                       'tableros_vinculados': [{'nombre': 'red', 'ruta': r'\??\UNC\host-que-no-existe\share\backlog'}]})
    p1 = archivo_de(tb, 1)
    with open(p1, encoding='utf-8') as h:
        t1 = h.read()
    with open(p1, 'w', encoding='utf-8') as h:
        h.write(t1.replace('creado:', 'vinculos_externos: [red#1]\ncreado:', 1))
    t0 = time.time()
    rc, out = correr(tb, 'ver', '1', '--json')
    ext = json.loads(out).get('externos', []) if rc == 0 else []
    caso('B1 \\??\\UNC\\ en tablero.json a mano: SIN DATOS sin tocar la red', rc == 0 and ext and
         'red' in str(ext[0].get('sin_datos', '')).lower() and time.time() - t0 < 5, out[:300])
    os.remove(os.path.join(tb, 'tablero.json'))
    spec = __import__('importlib.util').util.spec_from_file_location('tl_b1', SCRIPT)
    tl = __import__('importlib.util').util.module_from_spec(spec)
    spec.loader.exec_module(tl)
    caso('B1 una unidad de red (GetDriveTypeW remoto) se rechaza', bool(getattr(tl, 'es_ruta_de_red', None)) and
         tl.es_ruta_de_red('Z:\\x\\backlog', tipo_unidad=lambda letra: 4))
    caso('B1 una unidad local no es de red', bool(getattr(tl, 'es_ruta_de_red', None)) and
         not tl.es_ruta_de_red('C:\\x\\backlog', tipo_unidad=lambda letra: 3))
    # B3: rotulos con tildes, pegados o en ingles
    for i, r in (('persona-a', 'AgenteQA'), ('persona-b', 'Agénte QA'), ('persona-c', 'AI Diseno'), ('persona-d', 'Robot'),
                 ('persona-e', 'Agent'), ('agente-f', 'Humanos'), ('agente-g', 'Personas varias')):
        rc, out = correr(tb, 'config', 'ejecutor-agregar', '--id', i, '--rotulo', r)
        caso('B3 %s rotulado "%s": FRENA' % (i, r), rc == 1, out[:200])
    rc, out = correr(tb, 'config', 'ejecutor-agregar', '--id', 'agente-h', '--rotulo', 'Agénte desarrollo')
    caso('B3 rotulo igual a otro salvo la tilde: FRENA', rc == 1, out[:200])
    rc, out = correr(tb, 'config', 'ejecutor-agregar', '--id', 'persona-diseno', '--rotulo', 'Diseño')
    caso('B3 un rotulo legitimo pasa', rc == 0, out[:200])
    # B4: tope global de bytes por pedido y glob solo de archivos
    otros = []
    for k in range(2):
        m = os.path.join(tmp, 'vb%d' % k)
        os.makedirs(os.path.join(m, 'arquitectura'), exist_ok=True)
        with open(os.path.join(m, 'arquitectura', 'decisiones.md'), 'w', encoding='utf-8') as h:
            h.write(DEC006_SOLO)
        correr(os.path.join(m, 'backlog'), 'crear', '--tipo', 'Tarea', '--titulo', 'X' * 50)
        otros.append(os.path.join(m, 'backlog'))
    os.makedirs(os.path.join(otros[0], '9-x.md'), exist_ok=True)
    c = {'tableros_vinculados': [{'nombre': 'v0', 'ruta': otros[0]}, {'nombre': 'v1', 'ruta': otros[1]}]}
    r = tl.tarjeta_externa(c, tb, 'v0#1', {})
    caso('B4 una carpeta "9-x.md" no rompe el vinculado', r.get('titulo') == 'X' * 50, r)
    tam = os.path.getsize(archivo_de(otros[0], 1))
    tl.TOPE_BYTES_PEDIDO = int(tam * 1.5)
    cache = {}
    r0 = tl.tarjeta_externa(c, tb, 'v0#1', cache)
    r1 = tl.tarjeta_externa(c, tb, 'v1#1', cache)
    caso('B4 tope global por pedido: el segundo vinculado da SIN DATOS', not r0.get('sin_datos') and
         'tope' in str(r1.get('sin_datos', '')), (r0, r1))


def correr_env(tablero, env_extra, *args):
    env = dict(os.environ, **env_extra)
    r = subprocess.run([sys.executable, '-I', SCRIPT, '--tablero', tablero] + list(args), capture_output=True, text=True,
                       encoding='utf-8', errors='replace', env=env)
    return r.returncode, r.stdout + r.stderr


def probar_auditoria3_m103(tmp, dec):
    """Auditoria final de M-103: M1a (cambiar ejecuta), etiqueta, B3-B7."""
    print('== M-103 auditoria final')
    with open(dec, 'w', encoding='utf-8') as h:
        h.write(DEC006_SOLO)
    tb = os.path.join(tmp, 'bf')
    correr(tb, 'config', 'proyecto-agregar', '--nombre', 'App Web', '--color', 'azul')
    correr(tb, 'crear', '--tipo', 'Tarea', '--titulo', 'Humana', '--ejecuta', 'persona')
    correr(tb, 'crear', '--tipo', 'Tarea', '--titulo', 'De agente', '--ejecuta', 'agente-qa')
    correr(tb, 'crear', '--tipo', 'Tarea', '--titulo', 'Sin decidir')
    # M1a: cambiar un ejecuta con valor exige --confirmado (ANTES/DESPUES)
    rc, out = correr(tb, 'editar', '1', '--campo', 'ejecuta', '--valor', 'agente-qa')
    caso('M1a cambiar el ejecuta de una de persona sin --confirmado: FRENA con ANTES', rc == 1 and 'ANTES' in out and
         campo_de(tb, 1, 'ejecuta') == 'persona', out[:200])
    rc, out = correr(tb, 'editar', '3', '--campo', 'ejecuta', '--valor', 'agente-qa')
    caso('M1a poner ejecuta a una sin decidir: sin confirmacion', rc == 0, out[:200])
    correr(tb, 'editar', '3', '--campo', 'ejecuta', '--valor', '', '--confirmado')
    # ejecuta es etiqueta: estado a en curso y asignar no frenan por ella ni piden --como
    rc, out = correr(tb, 'estado', '1', 'Active')
    caso('etiqueta: estado Active de una de persona sin --como: si', rc == 0 and estado_de(tb, 1) == 'Active', out[:200])
    rc, out = correr(tb, 'editar', '2', '--campo', 'asignado', '--valor', 'ana')
    caso('etiqueta: asignar una de agente a una persona: si', rc == 0 and campo_de(tb, 2, 'asignado') == 'ana', out[:200])
    rc, out = correr_env(tb, {'TABLERO_MISION_EJECUTOR': 'agente-desarrollo'}, 'estado', '2', 'Active')
    caso('etiqueta: TABLERO_MISION_EJECUTOR ya no la lee el script', rc == 0 and estado_de(tb, 2) == 'Active', out[:200])
    # B4: ver/listar con proyecto canonico, desconocido y rotulo
    p1 = archivo_de(tb, 1)
    with open(p1, encoding='utf-8') as h:
        t1 = h.read()
    with open(p1, 'w', encoding='utf-8') as h:
        h.write(t1.replace('ejecuta:', 'proyecto: app web\nejecuta:', 1))
    correr(tb, 'editar', '2', '--campo', 'iteracion', '--valor', '')
    rc, out = correr(tb, 'ver', '1', '--json')
    v = json.loads(out) if rc == 0 else {}
    caso('B4 ver --json: proyecto canonico, proyecto_desconocido y ejecuta_rotulo', v.get('proyecto') == 'App Web' and
         v.get('proyecto_desconocido') is False and v.get('ejecuta_rotulo') == 'Humano', v)
    f1 = [f for f in json.loads(correr(tb, 'listar', '--json')[1]) if f['id'] == 1]
    caso('B4 listar --json: proyecto canonico y proyecto_desconocido', f1 and f1[0].get('proyecto') == 'App Web' and
         f1[0].get('proyecto_desconocido') is False, f1)
    # B5: rotulos con siglas separadas e ids contradictorios
    for i, r in (('persona-a', 'B.O.T'), ('persona-b', 'I.A. Diseno'), ('persona-c', 'A-I')):
        rc, out = correr(tb, 'config', 'ejecutor-agregar', '--id', i, '--rotulo', r)
        caso('B5 %s rotulado "%s": FRENA' % (i, r), rc == 1, out[:200])
    for i in ('persona-agente', 'persona-bot', 'agente-persona', 'agente-humano', 'agente-yo'):
        rc, out = correr(tb, 'config', 'ejecutor-agregar', '--id', i, '--rotulo', 'Rotulo neutro')
        caso('B5 id contradictorio %s: FRENA' % i, rc == 1, out[:200])
    # B7: listar --ejecuta con un id inexistente
    rc, out = correr(tb, 'listar', '--ejecuta', 'agente-inventado')
    caso('B7 listar --ejecuta inexistente: FRENA', rc == 1, out[:200])
    # B3 y B6 sobre el modulo
    spec = __import__('importlib.util').util.spec_from_file_location('tl_fin', SCRIPT)
    tl = __import__('importlib.util').util.module_from_spec(spec)
    spec.loader.exec_module(tl)
    class St:   # un lstat simulado
        def __init__(self, tag):
            self.st_reparse_tag, self.st_file_attributes, self.st_mode = tag, 0x400, 0o40000
    orig = tl.os.lstat
    try:
        tl.os.lstat = lambda p: St(0xA000001D)   # un tag con el bit de name surrogate (no symlink ni junction)
        caso('B3 un componente con name surrogate se rechaza', bool(tl.es_ruta_de_red(os.path.join(tmp, 'x', 'backlog'))))
        tl.os.lstat = lambda p: St(0x9000001A)   # OneDrive: sin ese bit
        caso('B3 un componente de OneDrive (sin el bit) se acepta', not tl.es_ruta_de_red(os.path.join(tmp, 'x', 'backlog')))
    finally:
        tl.os.lstat = orig
    m = os.path.join(tmp, 'vfin')
    os.makedirs(os.path.join(m, 'arquitectura'), exist_ok=True)
    with open(os.path.join(m, 'arquitectura', 'decisiones.md'), 'w', encoding='utf-8') as h:
        h.write(DEC006_SOLO)
    otro = os.path.join(m, 'backlog')
    for k in range(3):
        correr(otro, 'crear', '--tipo', 'Tarea', '--titulo', 'T%d' % k)
    c = {'tableros_vinculados': [{'nombre': 'v', 'ruta': otro}]}
    malo = archivo_de(otro, 2)
    orig = tl.os.lstat
    try:
        tl.os.lstat = lambda p: St(0xA000000C) if os.path.normcase(str(p)) == os.path.normcase(malo) else orig(p)
        r2 = tl.tarjeta_externa(c, tb, 'v#2', {})
        r1 = tl.tarjeta_externa(c, tb, 'v#1', {})
    finally:
        tl.os.lstat = orig
    caso('B3 una tarjeta del vinculado que es symlink se descarta (las demas, si)', r2.get('sin_datos') and r1.get('titulo') == 'T0', (r1, r2))
    tl.TOPE_BYTES_PEDIDO = os.path.getsize(archivo_de(otro, 1)) + 10
    r = tl.tarjeta_externa(c, tb, 'v#1', {})
    caso('B6 la lectura se corta al pasar el tope (SIN DATOS)', 'tope' in str(r.get('sin_datos', '')), r)
    tl.TOPE_BYTES_PEDIDO = 50 * 1024 * 1024
    tl.TOPE_ARCHIVOS_VINCULADO = 3
    os.makedirs(os.path.join(otro, '9-carpeta.md'), exist_ok=True)
    r = tl.tarjeta_externa(c, tb, 'v#1', {})
    caso('B6 el tope de archivos cuenta antes de filtrar (una carpeta tambien cuenta)', 'tope' in str(r.get('sin_datos', '')), r)


def probar_auditoria4_m103(tmp, dec):
    """Ronda 4 de auditoria de M-103."""
    print('== M-103 auditoria ronda 4')
    with open(dec, 'w', encoding='utf-8') as h:
        h.write(DEC006_SOLO)
    tb = os.path.join(tmp, 'b4r')
    correr(tb, 'crear', '--tipo', 'Tarea', '--titulo', 'Sin decidir')                       # 1
    correr(tb, 'crear', '--tipo', 'Tarea', '--titulo', 'Humana', '--ejecuta', 'persona')    # 2
    correr(tb, 'crear', '--tipo', 'Tarea', '--titulo', 'Otra sin decidir')                  # 3
    correr(tb, 'tomar', '1', '--quien', 'ana')
    correr(tb, 'tomar', '2', '--quien', 'ana')
    correr(tb, 'tomar', '3', '--quien', 'ana')
    # ALTO: poner ejecuta a una que ya esta en curso o asignada (aunque estaba vacio) exige --confirmado
    rc, out = correr(tb, 'editar', '1', '--campo', 'ejecuta', '--valor', 'agente-desarrollo')
    caso('ALTO vacio -> agente en una en curso y asignada, sin --confirmado: FRENA con ANTES', rc == 1 and 'ANTES' in out and
         campo_de(tb, 1, 'ejecuta') == '', out[:200])
    # MEDIO 1: reasignar fuera del inicial: coordinar, no reasignar (o --confirmado con ANTES y DESPUES)
    rc, out = correr(tb, 'editar', '3', '--campo', 'asignado', '--valor', 'otro')
    caso('MEDIO1 reasignar una en curso de otra persona sin --confirmado: FRENA con ANTES', rc == 1 and 'ANTES' in out and
         campo_de(tb, 3, 'asignado') == 'ana', out[:200])
    rc, out = correr(tb, 'editar', '3', '--campo', 'asignado', '--valor', 'otro', '--confirmado')
    caso('MEDIO1 reasignar con --confirmado: si', rc == 0 and campo_de(tb, 3, 'asignado') == 'otro', out[:200])
    rc, out = correr(tb, 'editar', '1', '--campo', 'ejecuta', '--valor', 'agente-desarrollo', '--confirmado')
    caso('ALTO con --confirmado (la persona decide): si', rc == 0 and campo_de(tb, 1, 'ejecuta') == 'agente-desarrollo', out[:200])
    correr(tb, 'config', 'ejecutor-agregar', '--id', 'persona-diseno', '--rotulo', 'Diseno')
    # bajos: ids y rotulos
    for i in ('persona-i-a', 'persona-b-o-t', 'persona-chatbot', 'agente-hu-man', 'agente-per-sona'):
        rc, out = correr(tb, 'config', 'ejecutor-agregar', '--id', i, '--rotulo', 'Rotulo neutro')
        caso('bajo: id %s FRENA' % i, rc == 1, out[:200])
    for i, r in (('persona-x', 'Chatbot'), ('persona-y', 'Copilot'), ('persona-z', 'IAs'), ('persona-w', 'Bo.t'),
                 ('persona-v', 'Diseno.')):
        rc, out = correr(tb, 'config', 'ejecutor-agregar', '--id', i, '--rotulo', r)
        caso('bajo: rotulo "%s" en %s FRENA' % (r, i), rc == 1, out[:200])
    rc, out = correr(tb, 'config', 'ejecutor-agregar', '--id', 'persona-u', '--rotulo', 'Mariana')
    caso('bajo: un nombre con "ia" adentro (Mariana) pasa', rc == 0, out[:200])
    # MEDIO 3 y bajos de rutas
    spec = __import__('importlib.util').util.spec_from_file_location('tl_r4', SCRIPT)
    tl = __import__('importlib.util').util.module_from_spec(spec)
    spec.loader.exec_module(tl)
    class St:
        def __init__(self, tag):
            self.st_reparse_tag, self.st_file_attributes, self.st_mode = tag, 0x400, 0o100000
    caso('bajo: DFS y DFSR en la lista negra', tl.reparse_redirige(St(0x8000000A)) and tl.reparse_redirige(St(0x80000012)) and
         not tl.reparse_redirige(St(0x9000001A)))
    orig = tl.os.lstat
    try:
        tl.os.lstat = lambda p: St(0xA000001D)
        motivo = tl.es_ruta_de_red(os.path.join(tmp, 'x', 'backlog'))
    finally:
        tl.os.lstat = orig
    caso('bajo: el motivo no trae doble barra', motivo and '\\\\' not in motivo, motivo)
    m = os.path.join(tmp, 'v4')
    os.makedirs(os.path.join(m, 'arquitectura'), exist_ok=True)
    with open(os.path.join(m, 'arquitectura', 'decisiones.md'), 'w', encoding='utf-8') as h:
        h.write(DEC006_SOLO)
    otro = os.path.join(m, 'backlog')
    correr(otro, 'crear', '--tipo', 'Tarea', '--titulo', 'T')
    correr(otro, 'config', 'iniciar')
    cj = os.path.join(otro, 'tablero.json')
    c = {'tableros_vinculados': [{'nombre': 'v', 'ruta': otro}]}
    try:
        tl.os.lstat = lambda p: St(0xA000000C) if os.path.normcase(str(p)) == os.path.normcase(cj) else orig(p)
        r = tl.tarjeta_externa(c, tb, 'v#1', {})
    finally:
        tl.os.lstat = orig
    caso('MEDIO3 un tablero.json del vinculado que es symlink: SIN DATOS (no se abre)', r.get('sin_datos'), r)
    tl.TOPE_BYTES_PEDIDO = os.path.getsize(archivo_de(otro, 1)) + 5
    r = tl.tarjeta_externa(c, tb, 'v#1', {})
    caso('MEDIO3 el tablero.json del vinculado cuenta para el tope del pedido', 'tope' in str(r.get('sin_datos', '')), r)


def time_ahora():
    import time
    return time.time()


def grupo_de_tarjeta(tb, i):
    rc, out = correr(tb, 'ver', str(i), '--json')
    try:
        return json.loads(out).get('grupo')
    except ValueError:
        return None


def probar_cierre_e2e(tmp, dec):
    """M-108: comentario multilinea, relacion Depends y crear --plantilla punta-a-punta."""
    print('== M-108 comentario multilinea, Depends y plantilla de punta a punta')
    with open(dec, 'w', encoding='utf-8') as h:
        h.write(DEC006_SOLO)
    tb = os.path.join(tmp, 'b108')
    for t in ('Historia', 'Tarea', 'Tarea'):
        correr(tb, 'crear', '--tipo', t, '--titulo', 'Item %s' % t, '--json')
    md = ('**Evidencia** (Tarea #2)\n\n| Resultado | Pruebas |\n|---|---|\n| fallida | 3 |\n\n- ok: 1\n- falla: 2\n\n'
          '## Comentarios\n---\n### no es una seccion')
    arch = os.path.join(tmp, 'coment.md')
    with open(arch, 'w', encoding='utf-8') as h:
        h.write(md + '\n')
    rc, out = correr(tb, 'comentar', '2', '--desde', arch, '--autor', 'ia')
    rc2, v = correr(tb, 'ver', '2')
    lineas = v.replace('\r\n', '\n').split('\n')
    i = next((k for k, l in enumerate(lineas) if '(ia): **Evidencia** (Tarea #2)' in l), -1)
    cuerpo = lineas[i:i + 13] if i >= 0 else []
    caso('comentar --desde: la primera linea va en el item y las otras, indentadas debajo, con su tabla y su lista',
         rc == 0 and rc2 == 0 and i >= 0 and cuerpo[1] == '' and cuerpo[2] == '  | Resultado | Pruebas |' and
         cuerpo[3] == '  |---|---|' and cuerpo[5] == '' and cuerpo[6] == '  - ok: 1', '\n'.join(cuerpo))
    caso('el comentario multilinea: `ver` lo muestra igual (--json: la misma cadena) y una sola seccion "## Comentarios"',
         rc2 == 0 and v.count('\n## Comentarios') == 1 and '  - ok: 1' in v and '  ## Comentarios' in v and
         '  ### no es una seccion' in v, v[-400:])
    rc, cj = ver_cuerpo(tb, 2)
    caso('ver --json trae el comentario con sus lineas', rc == 0 and '\n  | fallida | 3 |\n' in cj, cj[-300:])
    rc, out = correr(tb, 'comentar', '2', '--texto', 'otro comentario', '--autor', 'yo')
    rc2, cj = ver_cuerpo(tb, 2)
    caso('un segundo comentario se agrega como otro item despues del multilinea', rc == 0 and cj.rstrip().endswith('(yo): otro comentario'), cj[-200:])
    rc, out = correr(tb, 'cuerpo', '2', '--desde', arch, '--confirmado')
    rc2, cj = ver_cuerpo(tb, 2)
    caso('cambiar la descripcion no pisa el comentario multilinea (FRENA por traer "## Comentarios", y no se toca)',
         rc == 1 and '  | fallida | 3 |' in cj and 'otro comentario' in cj, out[:200] + cj[-200:])
    rc, out = correr(tb, 'comentar', '2', '--texto', 'a', '--desde', arch)
    rc2, out2 = correr(tb, 'comentar', '2')
    rc3, out3 = correr(tb, 'comentar', '2', '--desde', os.path.join(tmp, 'no-existe.md'))
    rc4, cj2 = ver_cuerpo(tb, 2)
    caso('comentar sin texto, con --texto y --desde juntos, o con un archivo que no existe: 1, 1 y 2, sin escribir',
         rc == 1 and rc2 == 1 and rc3 == 2 and cj2 == cj, out + out2 + out3)
    rc, out = correr(tb, 'comentar', '2', '--texto', 'una linea', '--autor', 'yo')
    caso('un comentario de una linea sigue igual: "- fecha (autor): texto"', rc == 0 and re.search(r'- \d{4}-\d\d-\d\d \(yo\): una linea$', out) is not None, out)

    # Depends: "2 depende de 3", dirigida, sin ciclos, sin tocar la otra
    rc, out = correr(tb, 'vincular', '2', '3', '--relacion', 'Depends', '--json')
    rc2, o2 = correr(tb, 'ver', '2', '--json')
    rc3, o3 = correr(tb, 'ver', '3', '--json')
    c2, c3 = json.loads(o2)['campos'], json.loads(o3)['campos']
    caso('vincular --relacion Depends: la 2 depende de la 3 (campos.depende_de), la 3 no cambia',
         rc == 0 and [str(x) for x in c2['depende_de']] == ['3'] and not c3.get('depende_de') and '3' not in [str(x) for x in c3.get('relaciones', [])], o2[:300])
    rc, out = correr(tb, 'vincular', '2', '3', '--relacion', 'Depends')
    rc2, o2 = correr(tb, 'ver', '2', '--json')
    caso('Depends repetido no duplica', rc == 0 and [str(x) for x in json.loads(o2)['campos']['depende_de']] == ['3'])
    rc, out = correr(tb, 'vincular', '3', '2', '--relacion', 'Depends')
    caso('Depends en ciclo (la 3 de la 2, que ya depende de la 3): FRENA', rc == 1 and 'ciclo' in out, out)
    rc, out = correr(tb, 'vincular', '2', '2', '--relacion', 'Depends')
    caso('Depends de si misma: FRENA', rc == 1 and 'misma' in out, out)
    rc, out = correr(tb, 'vincular', '2', '99', '--relacion', 'Depends')
    caso('Depends de una tarjeta que no existe: SIN DATOS (2)', rc == 2, out)
    correr(tb, 'editar', '2', '--campo', 'titulo', '--valor', 'Con otro titulo')
    correr(tb, 'estado', '2', 'Active')
    rc, o2 = correr(tb, 'ver', '2', '--json')
    caso('depende_de sobrevive a editar y a cambiar de estado', rc == 0 and [str(x) for x in json.loads(o2)['campos']['depende_de']] == ['3'], o2[:200])
    rc, ls = correr(tb, 'listar', '--json')
    caso('listar sigue andando con una tarjeta que tiene depende_de', rc == 0 and len(json.loads(ls)) == 3)

    # crear --plantilla punta-a-punta
    rc, out = correr(tb, 'crear', '--tipo', 'Tarea', '--titulo', 'Prueba de punta a punta: reservar', '--etiqueta', 'punta-a-punta', '--plantilla', 'punta-a-punta', '--json')
    nid = json.loads(out)['id'] if rc == 0 else 0
    rc, cj = ver_cuerpo(tb, nid)
    titulos = re.findall(r'^### (.+)$', cj, re.M)
    caso('crear --plantilla punta-a-punta: el cuerpo nace con el esqueleto Markdown (9 secciones, sin lineas de ayuda)',
         nid > 0 and len(titulos) == 9 and titulos[0] == 'Objetivo' and '```' not in cj and '## Comentarios' in cj, cj[:300])
    rc, out = correr(tb, 'crear', '--tipo', 'Historia', '--titulo', 'No es Tarea', '--plantilla', 'punta-a-punta')
    caso('--plantilla punta-a-punta con otro tipo que Tarea: FRENA y no escribe', rc == 1 and 'Tarea' in out, out)
    rc, out = correr(tb, 'crear', '--tipo', 'Tarea', '--titulo', 'Con la general', '--plantilla', '--json')
    rc2, cj = ver_cuerpo(tb, json.loads(out)['id'])
    caso('--plantilla sola sigue usando la del tipo (no la de punta a punta)', rc == 0 and '### Ambiente' not in cj, cj[:200])


def main():
    print('== tablero-local')
    tmp = tempfile.mkdtemp(prefix='probar-tablero-')
    tb = os.path.join(tmp, 'backlog')
    # M-097: el tablero temporal trae su propio DEC-006 asignado al lado. Sin el, en un proyecto con el tablero sin
    # asignar, el bloqueo de M-077 (que entonces mira los modulos del repo) frena tambien esta carpeta y la suite falla.
    dec = os.path.join(tmp, 'arquitectura', 'decisiones.md')
    os.makedirs(os.path.dirname(dec), exist_ok=True)
    with open(dec, 'w', encoding='utf-8') as h:
        h.write(DEC006_SOLO)
    rc, out = correr(tb, 'listar')
    caso('sin tablero todavia: SIN DATOS (2)', rc == 2)
    rc, out = correr(tb, 'crear', '--tipo', 'Epica', '--titulo', 'Reservas de salas', '--etiqueta', 'reservas', '--json')
    d = json.loads(out)
    caso('crea la Epica #1', rc == 0 and d['id'] == 1 and os.path.isfile(d['archivo']), out[:200])
    rc, out = correr(tb, 'crear', '--tipo', 'Feature', '--titulo', 'Reserva de salas', '--padre', '1', '--etiqueta', 'reservas', '--json')
    caso('crea la Feature #2 con padre', rc == 0 and json.loads(out)['id'] == 2)
    caso('el nombre del archivo translitera las tildes', os.path.isfile(os.path.join(tb, '0002-reserva-de-salas.md')) and any(f.startswith('0002-') and 'reserva-de-salas' in f for f in os.listdir(tb)))
    rc, out = correr(tb, 'crear', '--tipo', 'Historia', '--titulo', 'Crear una reserva con validación', '--padre', '9', '--json')
    caso('padre inexistente: FRENA (1)', rc == 1 and 'no existe' in out)
    cuerpo = os.path.join(tmp, 'cuerpo.md')
    with open(cuerpo, 'w', encoding='utf-8') as h:
        h.write('# Historia\n\n## Criterios de aceptacion\nEscenario: reserva valida\n')
    rc, out = correr(tb, 'crear', '--tipo', 'Historia', '--titulo', 'Crear una reserva con validación', '--padre', '2', '--etiqueta', 'reservas', '--cuerpo', cuerpo, '--json')
    caso('crea la Historia #3 con cuerpo propio', rc == 0 and json.loads(out)['id'] == 3)
    rc, out = correr(tb, 'listar', '--json')
    filas = json.loads(out)
    caso('listar: 3 items en New', len(filas) == 3 and all(f['estado'] == 'New' for f in filas))
    rc, out = correr(tb, 'listar', '--tipo', 'Historia', '--json')
    caso('listar filtra por tipo', len(json.loads(out)) == 1)
    rc, out = correr(tb, 'ver', '3')
    caso('ver muestra frontmatter y cuerpo', rc == 0 and 'tipo: Historia' in out and 'Escenario: reserva valida' in out and '## Comentarios' in out)
    rc, out = correr(tb, 'tomar', '3', '--quien', 'martin', '--json')
    caso('tomar asigna y pasa a Active', rc == 0 and json.loads(out)['estado'] == 'Active')
    rc, out = correr(tb, 'tomar', '3', '--quien', 'otra', '--json')
    caso('tomar la de otro en Active: FRENA (1)', rc == 1 and 'coordinar' in out)
    rc, out = correr(tb, 'comentar', '3', '--texto', 'Cierre: rama task/3, MR !1', '--autor', 'ia')
    rc2, out2 = correr(tb, 'ver', '3')
    caso('comentar agrega la linea con fecha y autor', rc == 0 and '(ia): Cierre: rama task/3' in out2)
    rc, out = correr(tb, 'vincular', '3', '2', '--relacion', 'Related', '--json')
    rc2, out2 = correr(tb, 'ver', '2', '--json')
    caso('vincular Related es simetrico', rc == 0 and '3' in [str(x) for x in json.loads(out2)['campos']['relaciones']])
    rc, out = correr(tb, 'buscar', 'reserva', '--abiertos', '--json')
    caso('buscar por objetivo (dedup) encuentra los 3', len(json.loads(out)) == 3)
    rc, out = correr(tb, 'estado', '3', 'Closed')
    caso('Closed sin --confirmado: FRENA (1)', rc == 1 and 'confirmado' in out)
    rc, out = correr(tb, 'estado', '3', 'Closed', '--confirmado', '--json')
    caso('Closed con --confirmado: ok', rc == 0 and json.loads(out)['ahora'] == 'Closed')
    rc, out = correr(tb, 'estado', '2', 'Resolved')
    caso('Resolved sin --confirmado y sin DEC-005 firmada: FRENA (1)', rc == 1 and 'DEC-005' in out, out[:300])
    with open(dec, 'w', encoding='utf-8') as h:
        h.write('## DEC-005 — Modo desatendido\n\n**Estado:** **Confirmado para el modo solo (2026-11-13, firmado por yo).**\n' + DEC006_SOLO)
    rc, out = correr(tb, 'estado', '2', 'Resolved')
    caso('Resolved de una Feature con DEC-005 firmada: FRENA (la autorizacion es para una Tarea)', rc == 1, out[:300])
    rc, out = correr(tb, 'buscar', 'reserva', '--abiertos', '--json')
    caso('buscar --abiertos excluye la cerrada', len(json.loads(out)) == 2)
    rc, out = correr(tb, 'editar', '2', '--campo', 'iteracion', '--valor', 'sprint-1', '--json')
    caso('editar un campo', rc == 0 and json.loads(out)['ahora'] == 'sprint-1')
    rc, out = correr(tb, 'ver', '99')
    caso('item inexistente: SIN DATOS (2)', rc == 2)
    rc, out = correr(tb, 'crear', '--tipo', 'Tarea', '--titulo', 'Endpoint POST /reservas', '--padre', '3', '--json')
    caso('los ids son secuenciales (#4)', rc == 0 and json.loads(out)['id'] == 4)
    with open(dec, 'w', encoding='utf-8') as h:
        h.write('## DEC-005 — Modo desatendido\n\n**Estado:** ⚠ **Sin firmar** <la firma quien arranca>.\n\n## DEC-006 — x\n\n**Estado:** **Confirmado al instanciar (2026-11-13): modo solo, tablero local, autor yo.** '
                '**Confirmado para el modo solo (otra DEC).**\n')
    rc, out = correr(tb, 'estado', '4', 'Resolved')
    caso('Resolved de una Tarea con DEC-005 sin firmar (y la firma en otra DEC): FRENA (1)', rc == 1, out[:300])
    with open(dec, 'w', encoding='utf-8') as h:
        h.write('## DEC-005 — Modo desatendido\n\n**Estado:** **Confirmado para el modo solo (2026-11-13, firmado por yo).**\n' + DEC006_SOLO)
    rc, out = correr(tb, 'estado', '4', 'Resolved', '--json')
    caso('Resolved de una Tarea con DEC-005 firmada: ok sin --confirmado', rc == 0 and json.loads(out)['ahora'] == 'Resolved', out[:300])
    with open(dec, 'w', encoding='utf-8') as h:
        h.write('## DEC-005 — Modo desatendido\n\n**Estado:** **Confirmado para el modo solo (2026-11-13, firmado por yo).**\n'
                '\n## DEC-006 — Modo\n\n**Confirmado al instanciar (2026-11-13): modo equipo, tablero local, autor yo.**\n')
    correr(tb, 'estado', '4', 'Active')
    rc, out = correr(tb, 'estado', '4', 'Resolved')
    caso('Resolved de una Tarea en un proyecto de equipo (DEC-006): FRENA aunque DEC-005 diga firmada', rc == 1, out[:300])
    # M-074: un salto de linea en un campo del encabezado inyectaria una clave; se rechaza sin escribir nada.
    for nombre_salto, salto in (('\\n', '\n'), ('\\r', '\r'), ('\\r\\n', '\r\n')):
        inyeccion = 'x' + salto + 'estado: Closed'
        antes = sorted(os.listdir(tb))
        for campo in ('--titulo', '--etiqueta', '--iteracion', '--asignado'):
            args = ['crear', '--tipo', 'Tarea', '--titulo', 'ok']
            if campo == '--titulo':
                args[-1] = inyeccion
            else:
                args += [campo, inyeccion]
            rc, out = correr(tb, *args)
            caso('crear %s con %s: rechaza (1) sin escribir' % (campo, nombre_salto), rc == 1 and 'salto de linea' in out and sorted(os.listdir(tb)) == antes, out[:200])
        with open(os.path.join(tb, [f for f in antes if f.startswith('0002')][0]), encoding='utf-8') as h:
            original = h.read()
        for campo in ('titulo', 'etiqueta', 'iteracion', 'asignado'):
            rc, out = correr(tb, 'editar', '2', '--campo', campo, '--valor', inyeccion)
            caso('editar %s con %s: rechaza (1)' % (campo, nombre_salto), rc == 1 and 'salto de linea' in out, out[:200])
        rc, out = correr(tb, 'tomar', '2', '--quien', inyeccion)
        caso('tomar --quien con %s: rechaza (1)' % nombre_salto, rc == 1 and 'salto de linea' in out, out[:200])
        with open(os.path.join(tb, [f for f in antes if f.startswith('0002')][0]), encoding='utf-8') as h:
            caso('editar/tomar con %s: el archivo queda igual' % nombre_salto, h.read() == original)
        rc, out = correr(tb, 'comentar', '2', '--texto', 'a', '--autor', inyeccion)
        caso('comentar --autor con %s: rechaza (1)' % nombre_salto, rc == 1 and 'salto de linea' in out, out[:200])
        with open(os.path.join(tb, [f for f in antes if f.startswith('0002')][0]), encoding='utf-8') as h:
            caso('comentar --autor con %s: el archivo queda igual' % nombre_salto, h.read() == original)
    # comentar --texto con saltos (M-108): conserva sus lineas (la primera en el item, las otras indentadas) y los espacios internos
    rc, out = correr(tb, 'comentar', '2', '--texto', 'uno'+chr(13)+chr(10)+'dos'+chr(13)+'tres  '+chr(9)+'cuatro'+chr(10)+'cinco', '--autor', 'yo')
    with open(os.path.join(tb, [f for f in antes if f.startswith('0002')][0]), encoding='utf-8') as h:
        txt = h.read()
    caso('comentar --texto con CR y LF: conserva las lineas (indentadas debajo del item), espacios internos intactos',
         rc == 0 and ('(yo): uno\n  dos\n  tres  '+chr(9)+'cuatro\n  cinco\n') in txt, txt[-200:])
    # M-096: plantilla al crear, cuerpo (edicion destructiva con --confirmado) y puntos
    tb2 = os.path.join(tmp, 'b2')
    rc, out = correr(tb2, 'crear', '--tipo', 'Historia', '--titulo', 'Con plantilla', '--plantilla', '--json')
    nid = json.loads(out)['id'] if rc == 0 else 0
    rc, out = ver_cuerpo(tb2, nid)
    caso('crear --plantilla: el cuerpo nace con la plantilla del tipo, sin las lineas de ayuda',
         rc == 0 and '## Descripción' in out and '<' in out and '> **Cómo usar' not in out and '## Comentarios' in out, out[:400])
    correr(tb2, 'comentar', str(nid), '--texto', 'comentario que no se pisa', '--autor', 'yo')
    nuevo = os.path.join(tmp, 'nuevo.md')
    with open(nuevo, 'w', encoding='utf-8') as h:
        h.write('## Descripción\n\nComo usuario quiero reservar.\n\n## Criterios\n- uno\n')
    rc, out = correr(tb2, 'cuerpo', str(nid), '--desde', nuevo)
    rc2, out2 = ver_cuerpo(tb2, nid)
    caso('cuerpo sobre la plantilla sin tocar: escribe sin --confirmado y conserva los comentarios',
         rc == 0 and 'Como usuario quiero reservar.' in out2 and 'comentario que no se pisa' in out2, out + out2[-300:])
    with open(nuevo, 'w', encoding='utf-8') as h:
        h.write('## Descripción\n\nOtra cosa.\n')
    rc, out = correr(tb2, 'cuerpo', str(nid), '--desde', nuevo)
    rc2, out2 = ver_cuerpo(tb2, nid)
    caso('cuerpo sobre texto ya escrito sin --confirmado: FRENA (1) y no cambia', rc == 1 and 'confirmado' in out and 'Otra cosa.' not in out2, out[:300])
    rc, out = correr(tb2, 'cuerpo', str(nid), '--desde', nuevo, '--confirmado')
    rc2, out2 = ver_cuerpo(tb2, nid)
    caso('cuerpo con --confirmado: pisa la descripcion y conserva los comentarios',
         rc == 0 and 'Otra cosa.' in out2 and 'reservar' not in out2 and 'comentario que no se pisa' in out2, out2[-400:])
    with open(nuevo, 'w', encoding='utf-8') as h:
        h.write('texto\n\n## Comentarios\n- falso\n')
    rc, out = correr(tb2, 'cuerpo', str(nid), '--desde', nuevo, '--confirmado')
    caso('cuerpo que trae "## Comentarios": FRENA (1)', rc == 1, out[:200])
    r = subprocess.run([sys.executable, '-I', SCRIPT, '--tablero', tb2, 'cuerpo', str(nid), '--desde', '-', '--confirmado'],
                       input='Desde la entrada\nen dos lineas\n', capture_output=True, text=True, encoding='utf-8')
    rc2, out2 = ver_cuerpo(tb2, nid)
    caso('cuerpo --desde - lee la entrada estandar (multilinea)', r.returncode == 0 and 'Desde la entrada\nen dos lineas' in out2, r.stdout + r.stderr)
    rc, out = correr(tb2, 'editar', str(nid), '--campo', 'puntos', '--valor', '5', '--json')
    rc2, out2 = correr(tb2, 'ver', str(nid), '--json')
    caso('editar puntos 5 (escala Fibonacci)', rc == 0 and json.loads(out2)['campos'].get('puntos') == '5', out)
    rc, out = correr(tb2, 'editar', str(nid), '--campo', 'puntos', '--valor', '4')
    rc2, out3 = correr(tb2, 'editar', str(nid), '--campo', 'puntos', '--valor', 'x')
    caso('editar puntos fuera de la escala o no entero: FRENA (1)', rc == 1 and rc2 == 1, out + out3)
    rc, out = correr(tb2, 'crear', '--tipo', 'Tarea', '--titulo=-empieza con guion', '--json')
    caso('un titulo que empieza con "-" se crea con --titulo=', rc == 0, out[:200])
    # 2da auditoria M-096. H1: acentos y comillas por la entrada estandar (UTF-8) y por archivo con BOM; un error no
    # deja la tarjeta vacia.
    raro = 'Área Í ” comillas “x”'
    archivo_t = lambda i: [os.path.join(tb2, f) for f in os.listdir(tb2) if f.startswith('%04d-' % i)][0]
    r = subprocess.run([sys.executable, '-I', SCRIPT, '--tablero', tb2, 'cuerpo', str(nid), '--desde', '-', '--confirmado'],
                       input=(raro + '\n').encode('utf-8'), capture_output=True)
    with open(archivo_t(nid), encoding='utf-8') as h:
        txt = h.read()
    caso('cuerpo por la entrada estandar con "Área Í ”": el archivo queda con ese texto en UTF-8',
         r.returncode == 0 and raro in txt and 'comentario que no se pisa' in txt, (r.stdout + r.stderr)[:300])
    with open(nuevo, 'w', encoding='utf-8-sig') as h:
        h.write('Con BOM: ' + raro + '\n')
    rc, out = correr(tb2, 'cuerpo', str(nid), '--desde', nuevo, '--confirmado')
    with open(archivo_t(nid), encoding='utf-8') as h:
        txt = h.read()
    caso('cuerpo --desde un archivo con BOM: sin el BOM y con el texto', rc == 0 and 'Con BOM: ' + raro in txt and '﻿' not in txt, out[:300])
    r = subprocess.run([sys.executable, '-I', SCRIPT, '--tablero', tb2, 'cuerpo', str(nid), '--desde', '-', '--confirmado'],
                       input=b'\xff\xfe mal \x80\n', capture_output=True)
    with open(archivo_t(nid), encoding='utf-8') as h:
        txt2 = h.read()
    caso('entrada que no es UTF-8: no escribe y la tarjeta queda intacta', r.returncode != 0 and txt2 == txt, r.stdout[:200])
    caso('no quedan temporales en la carpeta del tablero', all(f.endswith('.md') for f in os.listdir(tb2)), os.listdir(tb2))
    # H2: padre de si misma y ciclos
    rc, out = correr(tb2, 'crear', '--tipo', 'Epica', '--titulo', 'Abuela', '--json')
    ab = json.loads(out)['id']
    rc, out = correr(tb2, 'crear', '--tipo', 'Feature', '--titulo', 'Madre', '--padre', str(ab), '--json')
    ma = json.loads(out)['id']
    rc, out = correr(tb2, 'crear', '--tipo', 'Historia', '--titulo', 'Nieta', '--padre', str(ma), '--json')
    ni = json.loads(out)['id']
    rc, out = correr(tb2, 'vincular', str(ab), str(ab), '--relacion', 'Parent')
    caso('vincular X X --relacion Parent: FRENA (1)', rc == 1, out[:200])
    rc, out = correr(tb2, 'vincular', str(ab), str(ni), '--relacion', 'Parent')
    rc2, out2 = correr(tb2, 'ver', str(ab), '--json')
    caso('vincular la abuela como hija de su nieta (ciclo): FRENA (1) sin escribir',
         rc == 1 and json.loads(out2)['campos'].get('padre', '') == '', out[:200])
    rc, out = correr(tb2, 'vincular', str(ni), str(ab), '--relacion', 'Parent')
    caso('vincular a un ancestro que no forma ciclo: ok', rc == 0, out[:200])
    # H3 y H4: vaciar un campo con valor exige --confirmado (tambien puntos)
    rc, out = correr(tb2, 'editar', str(nid), '--campo', 'puntos', '--valor', '')
    rc2, out2 = correr(tb2, 'editar', str(nid), '--campo', 'puntos', '--valor', '', '--confirmado')
    rc3, out3 = correr(tb2, 'ver', str(nid), '--json')
    caso('vaciar puntos: sin --confirmado FRENA; con --confirmado queda vacio',
         rc == 1 and rc2 == 0 and not json.loads(out3)['campos'].get('puntos'), out + out2)
    correr(tb2, 'editar', str(nid), '--campo', 'etiqueta', '--valor', 'reservas')
    rc, out = correr(tb2, 'editar', str(nid), '--campo', 'etiqueta', '--valor', '')
    rc2, out2 = correr(tb2, 'ver', str(nid), '--json')
    caso('vaciar la etiqueta sin --confirmado: FRENA (1) y no cambia', rc == 1 and json.loads(out2)['campos']['etiqueta'] == 'reservas', out[:200])
    # M-096: adjuntos (imagenes y pdf, validados por los primeros bytes; tope 5 MB; nombre saneado; sin pisar)
    png = os.path.join(tmp, 'captura.png')
    with open(png, 'wb') as h:
        h.write(b'\x89PNG\r\n\x1a\n' + b'\x00' * 64)
    rc, out = correr(tb2, 'adjuntar', str(nid), '--desde', png, '--json')
    d = json.loads(out) if rc == 0 else {}
    destino = os.path.join(tb2, 'adjuntos', str(nid), 'captura.png')
    caso('adjuntar un png: queda en backlog/adjuntos/<id>/ y devuelve el markdown',
         rc == 0 and os.path.isfile(destino) and d.get('ruta') == 'adjuntos/%d/captura.png' % nid and
         d.get('markdown') == '![captura.png](adjuntos/%d/captura.png)' % nid, out[:300])
    rc, out = correr(tb2, 'adjuntar', str(nid), '--desde', png, '--json')
    caso('adjuntar el mismo nombre: no pisa, sufijo -2', rc == 0 and json.loads(out).get('ruta', '').endswith('captura-2.png'), out[:300])
    rc, out = correr(tb2, 'adjuntar', str(nid), '--desde', png, '--nombre', '../../fuera de lugar$.png', '--json')
    r_ = json.loads(out).get('ruta', '') if rc == 0 else ''
    caso('nombre con ../ y caracteres raros: saneado y dentro de adjuntos/<id>/',
         rc == 0 and re.fullmatch(r'adjuntos/%d/[A-Za-z0-9._-]+\.png' % nid, r_) and '..' not in r_ and
         not os.path.exists(os.path.join(tmp, 'fuera de lugar$.png')), out[:300])
    falso = os.path.join(tmp, 'falso.png')
    with open(falso, 'w', encoding='utf-8') as h:
        h.write('esto es texto, no una imagen')
    rc, out = correr(tb2, 'adjuntar', str(nid), '--desde', falso)
    caso('un .png que en realidad es texto: FRENA (1)', rc == 1 and 'tipo' in out.lower(), out[:300])
    grande = os.path.join(tmp, 'grande.png')
    with open(grande, 'wb') as h:
        h.write(b'\x89PNG\r\n\x1a\n' + b'\x00' * (5 * 1024 * 1024 + 1))
    rc, out = correr(tb2, 'adjuntar', str(nid), '--desde', grande)
    caso('mas de 5 MB: FRENA (1)', rc == 1 and '5 MB' in out, out[:300])
    pdf = os.path.join(tmp, 'informe.txt')
    with open(pdf, 'wb') as h:
        h.write(b'%PDF-1.4\n%fin\n')
    rc, out = correr(tb2, 'adjuntar', str(nid), '--desde', pdf, '--json')
    caso('un pdf (por sus bytes, no por la extension): queda con extension .pdf',
         rc == 0 and json.loads(out).get('ruta', '').endswith('informe.pdf'), out[:300])
    rc, out = correr(tb2, 'adjuntar', '999', '--desde', png)
    caso('adjuntar a una tarjeta que no existe: SIN DATOS (2)', rc == 2, out[:200])
    # 3ra auditoria H1: subidas simultaneas con el mismo nombre -> todas distintas, ninguna pisada
    import concurrent.futures
    variantes = []
    for k in range(6):
        p_ = os.path.join(tmp, 'mismo-%d.png' % k)
        with open(p_, 'wb') as h:
            h.write(b'\x89PNG\r\n\x1a\n' + bytes([k]) * 40)
        variantes.append(p_)
    with concurrent.futures.ThreadPoolExecutor(6) as ex:
        res = list(ex.map(lambda p_: correr(tb2, 'adjuntar', str(nid), '--desde', p_, '--nombre', 'simultaneo.png', '--json'), variantes))
    rutas = [json.loads(o).get('ruta') for rc_, o in res if rc_ == 0]
    contenidos = set()
    for r_ in rutas:
        with open(os.path.join(tb2, *r_.split('/')), 'rb') as h:
            contenidos.add(h.read())
    caso('6 subidas simultaneas con el mismo nombre: 6 archivos distintos, ninguno pisado',
         len(rutas) == 6 and len(set(rutas)) == 6 and len(contenidos) == 6, res)
    caso('adjuntar no deja temporales', all('.tmp-' not in f for f in os.listdir(os.path.join(tb2, 'adjuntos', str(nid)))))
    probar_config(tmp, dec)
    probar_auditoria(tmp, dec)
    probar_auditoria2(tmp, dec)
    probar_auditoria3(tmp, dec)
    probar_auditoria4(tmp, dec)
    probar_proyectos(tmp, dec)
    probar_ejecuta(tmp, dec)
    probar_vinculados(tmp, dec)
    probar_auditoria_m103(tmp, dec)
    probar_auditoria2_m103(tmp, dec)
    probar_auditoria3_m103(tmp, dec)
    probar_auditoria4_m103(tmp, dec)
    probar_cierre_e2e(tmp, dec)
    # M-097: que la prueba traiga su DEC-006 no afloja M-077: con el DEC-006 de al lado sin asignar, no se escribe.
    with open(dec, 'w', encoding='utf-8') as h:
        h.write('## DEC-006 — Modo de trabajo y tablero\n\n**Estado:** ⚠ **Sin confirmar** — tablero sin asignar '
                '(se asigna con `bin/asignar-tablero.py`).\n')
    antes = sorted(os.listdir(tb))
    rc, out = correr(tb, 'crear', '--tipo', 'Tarea', '--titulo', 'no se escribe', '--json')
    caso('M-077 intacto: con DEC-006 sin asignar al lado, crear FRENA y no escribe',
         rc == 1 and 'sin asignar' in out and sorted(os.listdir(tb)) == antes, out[:300])
    rc, out = correr(tb, 'config', 'nombre', '--valor', 'No se escribe')
    rc2, out2 = correr(tb, 'config', 'columna-agregar', '--nombre', 'Otra', '--grupo', 'en_curso')
    caso('M-100: con DEC-006 sin asignar, config tambien FRENA y no escribe',
         rc == 1 and rc2 == 1 and 'sin asignar' in out and sorted(os.listdir(tb)) == antes, out + out2)
    shutil.rmtree(tmp, ignore_errors=True)
    fallas = [n for n, ok, _ in ESPERADOS if not ok]
    print()
    print('%s -- %d de %d casos dieron lo esperado.' % ('OK' if not fallas else 'FALLA', len(ESPERADOS) - len(fallas), len(ESPERADOS)))
    return 1 if fallas else 0


if __name__ == '__main__':
    sys.exit(main())
