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
    # comentar --texto con saltos: se aplana a una linea y conserva los espacios internos
    rc, out = correr(tb, 'comentar', '2', '--texto', 'uno'+chr(13)+chr(10)+'dos'+chr(13)+'tres  '+chr(9)+'cuatro'+chr(10)+'cinco', '--autor', 'yo')
    with open(os.path.join(tb, [f for f in antes if f.startswith('0002')][0]), encoding='utf-8') as h:
        txt = h.read()
    caso('comentar --texto con CR y LF: una sola linea, espacios internos intactos', rc == 0 and ('uno dos tres  '+chr(9)+'cuatro cinco') in txt, txt[-200:])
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
    # M-097: que la prueba traiga su DEC-006 no afloja M-077: con el DEC-006 de al lado sin asignar, no se escribe.
    with open(dec, 'w', encoding='utf-8') as h:
        h.write('## DEC-006 — Modo de trabajo y tablero\n\n**Estado:** ⚠ **Sin confirmar** — tablero sin asignar '
                '(se asigna con `bin/asignar-tablero.py`).\n')
    antes = sorted(os.listdir(tb))
    rc, out = correr(tb, 'crear', '--tipo', 'Tarea', '--titulo', 'no se escribe', '--json')
    caso('M-077 intacto: con DEC-006 sin asignar al lado, crear FRENA y no escribe',
         rc == 1 and 'sin asignar' in out and sorted(os.listdir(tb)) == antes, out[:300])
    shutil.rmtree(tmp, ignore_errors=True)
    fallas = [n for n, ok, _ in ESPERADOS if not ok]
    print()
    print('%s -- %d de %d casos dieron lo esperado.' % ('OK' if not fallas else 'FALLA', len(ESPERADOS) - len(fallas), len(ESPERADOS)))
    return 1 if fallas else 0


if __name__ == '__main__':
    sys.exit(main())
