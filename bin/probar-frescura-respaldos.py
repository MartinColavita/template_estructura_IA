#!/usr/bin/env python3
"""Prueba de bin/frescura-respaldos.py sobre listados de respaldos plantados (CSV y JSON).
Se corre:  python -B bin/probar-frescura-respaldos.py   -> OK o FALLA, con el detalle de cada caso.
No usa la red ni toca un respaldo: el script solo lee el listado."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _prueba  # noqa: E402  -- M-085: el primer caso lanza `python -I`; el resto corre en este proceso

AQUI = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(AQUI, 'frescura-respaldos.py')
ESPERADOS = []
AHORA = int(time.time())
HORA, DIA = 3600, 86400
CABECERA = ('| Alias | Tipo | Ambiente | Destino | Expuesto a internet | Criticidad | Nivel maximo para la IA | '
            'Pruebas dinamicas | Ventana de cambios | Duenio (rol) |\n|---|---|---|---|---|---|---|---|---|---|\n')
FILAS = ('| `web-prueba-1` | servidor | prueba | `lectura-web-prueba-1` | no | media | N0 | no | | operaciones |\n'
         '| `sin-nivel` | servidor | prueba | `lectura-sin-nivel` | no | baja | nada | no | | operaciones |\n')
DOS = FILAS + '| `db-prueba-1` | servidor | prueba | `lectura-db-prueba-1` | no | alta | N0 | no | | operaciones |\n'
COLUMNAS = 'alias,objeto,fecha,resultado,restauracion\n'


def caso(nombre, ok, detalle=''):
    ESPERADOS.append((nombre, bool(ok), detalle))
    print('  %s %s%s' % ('ok  ' if ok else 'FALLA', nombre, ('  -- ' + str(detalle)[:400]) if (detalle and not ok) else ''))


def escribir(ruta, texto, crudo=False):
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    with open(ruta, 'wb') as h:
        h.write(texto if crudo else texto.encode('utf-8'))
    return ruta


def iso(epoch):
    return time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(epoch))


def fila(alias='web-prueba-1', objeto='base de datos', hace_h=3, resultado='ok', restauracion_hace_d=10):
    rest = '' if restauracion_hace_d is None else (restauracion_hace_d if isinstance(restauracion_hace_d, str)
                                                   else iso(AHORA - restauracion_hace_d * DIA))
    return '%s,%s,%s,%s,%s\n' % (alias, objeto, iso(AHORA - int(hace_h * HORA)), resultado, rest)


def correr(*args):
    rc, o, e = _prueba.lanzar(SCRIPT, args, env=None)
    return rc, o + e


def main():
    print('== frescura-respaldos')
    tmp = tempfile.mkdtemp(prefix='probar-respaldos-')
    repo = os.path.join(tmp, 'repo')
    escribir(os.path.join(repo, 'cerebro-digital', 'modulo-a', 'operacion', 'inventario.md'), '# Inventario\n\n' + CABECERA + FILAS)
    repo2 = os.path.join(tmp, 'repo2')
    escribir(os.path.join(repo2, 'cerebro-digital', 'modulo-a', 'operacion', 'inventario.md'), '# Inventario\n\n' + CABECERA + DOS)

    def arch(nombre, texto, crudo=False):
        return escribir(os.path.join(tmp, 'listados', nombre), texto, crudo)

    def p(*args):
        return correr('--raiz', repo, *args)

    # --- el camino feliz
    rc, out = p('--archivo', arch('sano.csv', COLUMNAS + fila()))
    caso('un respaldo de hace 3 h que salio bien y con restauracion probada hace 10 dias: OK (0), y dice lo que NO mira',
         rc == 0 and 'web-prueba-1' in out and 'base de datos' in out and ' -- OK' in out.splitlines()[0] and 'NO mira' in out, out)
    historia = COLUMNAS + fila(hace_h=51, restauracion_hace_d=None) + fila(hace_h=27, restauracion_hace_d=20) + fila(hace_h=3, restauracion_hace_d=None)
    rc, out = p('--archivo', arch('historia.csv', historia))
    caso('un historial de corridas: vale el ultimo exitoso y la ultima restauracion de cualquier fila', rc == 0, out)
    rc, out = p('--archivo', arch('sano.json', json.dumps({'respaldos': [
        {'alias': 'web-prueba-1', 'objeto': 'base de datos', 'fecha': iso(AHORA - 3 * HORA), 'resultado': 'ok',
         'restauracion': iso(AHORA - 10 * DIA)}]})))
    caso('el mismo listado en JSON: OK (0)', rc == 0, out)
    rc, out = p('--archivo', arch('lista.json', json.dumps([
        {'alias': 'web-prueba-1', 'objeto': 'base de datos', 'fecha': iso(AHORA - 3 * HORA), 'resultado': 'OK',
         'restauracion': iso(AHORA - 10 * DIA)}])))
    caso('JSON como lista suelta, y el resultado sin importar mayusculas: OK (0)', rc == 0, out)
    rc, out = p('--archivo', arch('puntoycoma.csv', COLUMNAS.replace(',', ';') + fila().replace(',', ';')))
    caso('CSV separado por punto y coma (el de una planilla en castellano): se lee igual', rc == 0, out)
    rc, out = p('--archivo', arch('bom.csv', chr(0xFEFF) + '# listado armado por <rol>\n' + COLUMNAS + fila()))
    caso('CSV con BOM y una linea de comentario: se lee igual', rc == 0, out)
    rc, out = p('--archivo', arch('fechas.csv', COLUMNAS + 'web-prueba-1,base de datos,%s,ok,%s\n' % (
        time.strftime('%Y-%m-%d %H:%M', time.gmtime(AHORA - 2 * HORA)), time.strftime('%Y-%m-%d', time.gmtime(AHORA - 5 * DIA)))))
    caso('fechas AAAA-MM-DD HH:MM y AAAA-MM-DD: se leen (en UTC)', rc == 0, out)

    # --- cada HALLAZGO
    rc, out = p('--archivo', arch('viejo.csv', COLUMNAS + fila(hace_h=30)))
    caso('el ultimo exitoso es de hace 30 h (politica 26): HALLAZGO (1), con las horas', rc == 1 and 'HALLAZGO' in out and '30 h' in out, out)
    rc, out = p('--archivo', os.path.join(tmp, 'listados', 'viejo.csv'), '--max-horas', '48')
    caso('la politica va por argumento: con --max-horas 48, 30 h es OK', rc == 0, out)
    rc, out = p('--archivo', arch('h25.csv', COLUMNAS + fila(hace_h=25)))
    caso('25 h con la politica de 26: OK', rc == 0, out)
    rc, out = p('--archivo', arch('h27.csv', COLUMNAS + fila(hace_h=27)))
    caso('27 h con la politica de 26: HALLAZGO', rc == 1, out)
    rc, out = p('--archivo', arch('nunca-ok.csv', COLUMNAS + fila(hace_h=3, resultado='fallo') + fila(hace_h=27, resultado='fallo')))
    caso('ninguna corrida salio bien: HALLAZGO (1)', rc == 1 and 'HALLAZGO' in out, out)
    rc, out = p('--archivo', arch('sin-rest.csv', COLUMNAS + fila(restauracion_hace_d=None)))
    caso('nunca se probo restaurar: HALLAZGO (1), aunque el respaldo sea de hace 3 h', rc == 1 and 'restaur' in out, out)
    rc, out = p('--archivo', arch('rest-nunca.csv', COLUMNAS + fila(restauracion_hace_d='nunca')))
    caso('"nunca" en la restauracion: HALLAZGO (1)', rc == 1, out)
    rc, out = p('--archivo', arch('fallo-y-viejo.csv', COLUMNAS + fila(hace_h=40) + fila(hace_h=2, resultado='fallo', restauracion_hace_d=None)))
    caso('el ultimo intento fallo y el ultimo bueno es de hace 40 h: HALLAZGO (1)', rc == 1, out)

    rc, out = p('--archivo', arch('rest-vieja.csv', COLUMNAS + fila(restauracion_hace_d=40)))
    caso('la ultima restauracion probada es de hace 40 dias (politica 35): HALLAZGO (1) y lo dice',
         rc == 1 and 'HALLAZGO' in out and '40 dias' in out, out)
    rc, out = p('--archivo', os.path.join(tmp, 'listados', 'rest-vieja.csv'), '--max-dias-restauracion', '60')
    caso('la politica de restauracion va por argumento', rc == 0 and 'HALLAZGO' not in out, out)

    # --- cada AVISO: no cambia la salida, se lista
    rc, out = p('--archivo', arch('fallo-reciente.csv', COLUMNAS + fila(hace_h=20) + fila(hace_h=2, resultado='fallo', restauracion_hace_d=None)))
    caso('el ultimo intento fallo pero el ultimo bueno esta dentro de la politica: AVISO (sale 0)', rc == 0 and 'AVISO' in out and 'fallo' in out, out)

    # --- cada SIN DATOS
    rc, out = p('--archivo', arch('parcial.csv', COLUMNAS + fila(resultado='parcial')))
    caso('un resultado que no es ok ni fallo: SIN DATOS (2), dice cuales valen', rc == 2 and 'ok' in out and 'fallo' in out, out)
    rc, out = p('--archivo', arch('fecha-mala.csv', COLUMNAS + 'web-prueba-1,base de datos,ayer,ok,%s\n' % iso(AHORA - DIA)))
    caso('una fecha que no se entiende: SIN DATOS (2)', rc == 2 and 'SIN DATOS' in out, out)
    rc, out = p('--archivo', arch('futuro.csv', COLUMNAS + fila(hace_h=-72)))
    caso('una fecha en el futuro: SIN DATOS (2), no es un respaldo fresco', rc == 2 and 'futuro' in out, out)
    rc, out = p('--archivo', arch('sin-objeto.csv', COLUMNAS + fila(objeto='')))
    caso('una fila sin objeto (que se respalda): SIN DATOS (2)', rc == 2, out)
    rc, out = p('--archivo', arch('otro.csv', COLUMNAS + fila(alias='web-prueba-9')))
    caso('un alias que no figura en el inventario: SIN DATOS (2), no se lo juzga', rc == 2 and 'inventario' in out, out)
    rc, out = p('--archivo', arch('nivel.csv', COLUMNAS + fila(alias='sin-nivel')))
    caso('un alias con nivel "nada": SIN DATOS (2)', rc == 2, out)
    rc, out = p('--archivo', arch('falta-col.csv', 'alias,objeto,fecha,resultado\nweb-prueba-1,base,%s,ok\n' % iso(AHORA)))
    caso('falta la columna de restauracion: SIN DATOS (2) y la nombra', rc == 2 and 'restauracion' in out, out)
    rc, out = p('--archivo', arch('solo-cabecera.csv', COLUMNAS))
    caso('un listado sin filas: SIN DATOS (2), cero respaldos no es OK', rc == 2, out)
    rc, out = p('--archivo', arch('vacio.csv', ''))
    caso('un archivo vacio: SIN DATOS (2)', rc == 2 and 'SIN DATOS' in out, out)
    rc, out = p('--archivo', arch('binario.bin', bytes(bytearray(range(256))) * 4, crudo=True))
    caso('un archivo binario: SIN DATOS (2)', rc == 2, out)
    rc, out = p('--archivo', arch('roto.json', '{"respaldos": [ {"alias": '))
    caso('un JSON roto: SIN DATOS (2)', rc == 2, out)
    rc, out = p('--archivo', arch('otra-cosa.json', json.dumps({'cosas': []})))
    caso('un JSON sin la lista "respaldos": SIN DATOS (2)', rc == 2 and 'respaldos' in out, out)
    rc, out = p('--archivo', os.path.join(tmp, 'no-existe.csv'))
    caso('un archivo que no existe: SIN DATOS (2)', rc == 2, out)
    rc, out = p()
    caso('sin --archivo: SIN DATOS (2)', rc == 2 and 'SIN DATOS' in out, out)
    rc, out = correr('--raiz', os.path.join(tmp, 'sin-repo'), '--archivo', os.path.join(tmp, 'listados', 'sano.csv'))
    caso('sin inventario: SIN DATOS (2)', rc == 2 and 'inventario' in out, out)
    afuera = escribir(os.path.join(tmp, 'borrador', 'inventario.md'), '# Inventario\n\n' + CABECERA + FILAS)
    rc, out = p('--inventario', afuera, '--archivo', os.path.join(tmp, 'listados', 'sano.csv'))
    caso('un inventario fuera de cerebro-digital/ no autoriza nada: SIN DATOS (2)', rc == 2 and 'cerebro-digital' in out, out)

    # --- varios respaldos a la vez
    varios = (COLUMNAS + fila() + fila(alias='db-prueba-1', objeto='base de datos', hace_h=30)
              + fila(alias='db-prueba-1', objeto='archivos subidos', hace_h=20)
              + fila(alias='db-prueba-1', objeto='archivos subidos', hace_h=2, resultado='fallo', restauracion_hace_d=None)
              + fila(alias='web-prueba-9'))
    varios_csv = arch('varios.csv', varios)
    rc, out = correr('--raiz', repo2, '--archivo', varios_csv)
    caso('cuatro respaldos: un HALLAZGO, un AVISO y un SIN DATOS a la vez sale 1, con una linea por alias y objeto',
         rc == 1 and 'archivos subidos' in out and 'SIN DATOS' in out and 'AVISO' in out and out.count('db-prueba-1') >= 2, out)
    rc, out = correr('--raiz', repo2, '--archivo', varios_csv, '--alias', 'web-prueba-1')
    caso('--alias mira uno solo (y no reclama los demas)', rc == 0 and 'db-prueba-1' not in out, out)
    rc, out = correr('--raiz', repo2, '--archivo', varios_csv, '--alias', 'otro-alias')
    caso('--alias sin filas en el listado: SIN DATOS (2)', rc == 2, out)
    rc, out = correr('--raiz', repo2, '--archivo', os.path.join(tmp, 'listados', 'sano.csv'))
    caso('sin --alias, cada servidor del inventario (nivel distinto de nada) sin filas es una linea SIN DATOS (2)',
         rc == 2 and 'db-prueba-1' in out and 'sin filas' in out and 'sin-nivel' not in out, out)
    rc, out = correr('--raiz', repo2, '--archivo', varios_csv, '--json')
    try:
        d = json.loads(out)
    except ValueError:
        d = {}
    regs = dict(((r.get('alias'), r.get('objeto')), r) for r in d.get('respaldos', []))
    caso('--json: estado, un registro por alias y objeto con su estado y sus edades, la politica y lo que no mira',
         rc == 1 and d.get('estado') == 'HALLAZGO' and regs.get(('db-prueba-1', 'base de datos'), {}).get('estado') == 'HALLAZGO'
         and regs.get(('db-prueba-1', 'base de datos'), {}).get('horas_ultimo_ok') == 30
         and regs.get(('db-prueba-1', 'archivos subidos'), {}).get('estado') == 'AVISO'
         and regs.get(('web-prueba-1', 'base de datos'), {}).get('dias_restauracion') == 10
         and d.get('politica', {}).get('max_horas') == 26 and d.get('no_mira') and all(ord(ch) < 128 for ch in out), out[:600])
    rc, out = p('--archivo', os.path.join(tmp, 'listados', 'fallo-reciente.csv'), '--json')
    try:
        d = json.loads(out)
    except ValueError:
        d = {}
    caso('--json con solo un AVISO: estado AVISO, sale 0', rc == 0 and d.get('estado') == 'AVISO', out[:300])

    # --- lo que viene de afuera es dato
    escape = chr(27) + '[2J' + chr(7)
    rc, out = p('--archivo', arch('escape.csv', COLUMNAS + fila(objeto='base%s' % escape, hace_h=30)))
    caso('caracteres de control en un campo: no llegan a la salida', chr(27) not in out and chr(7) not in out, repr(out[:300]))

    # --- el script: solo lee, nunca toca un respaldo
    fuente = open(SCRIPT, 'rb').read() if os.path.isfile(SCRIPT) else b'\xff'
    caso('frescura-respaldos.py es ASCII puro', all(b < 128 for b in fuente))
    texto = fuente.decode('ascii', errors='replace')
    caso('frescura-respaldos.py no se conecta, no corre comandos ni borra (sin socket, subprocess, urllib, remove, unlink, rmtree)',
         os.path.isfile(SCRIPT) and not any(x in texto for x in ('import socket', 'subprocess', 'urllib', 'os.system', 'os.remove',
                                                                  'unlink', 'rmtree', 'shutil')))
    caso('frescura-respaldos.py declara POR QUE EXISTE, QUE HACE y QUE NO HACE',
         all(x in texto for x in ('POR QUE EXISTE', 'QUE HACE', 'QUE NO HACE')))
    caso('frescura-respaldos.py dice que una fecha sin hora vale como las 00:00 UTC', 'sin hora' in texto and '00:00' in texto)

    shutil.rmtree(tmp, ignore_errors=True)
    fallas = [n for n, ok, _ in ESPERADOS if not ok]
    print()
    print('%s -- %d casos, %d fallas' % ('FALLA' if fallas else 'OK', len(ESPERADOS), len(fallas)))
    return 1 if fallas else 0


if __name__ == '__main__':
    sys.exit(main())
