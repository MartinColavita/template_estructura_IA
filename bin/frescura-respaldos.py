#!/usr/bin/env python3
"""Frescura de los respaldos y de su ultima prueba de restauracion, leidas de un listado. SOLO LECTURA.

    python -I bin/frescura-respaldos.py --archivo borrador/operacion/respaldos.csv
    opciones: --alias <alias>  --max-horas 26  --max-dias-restauracion 35  --modulo <slug> | --inventario <ruta>  --json

Salidas:  0 = OK (tambien con AVISOS, que se listan)   1 = HALLAZGO   2 = SIN DATOS
Con un HALLAZGO y un respaldo sin datos a la vez sale 1, y la linea de ese respaldo dice SIN DATOS.

POR QUE EXISTE. "Los respaldos andan" se contestaba mirando que el ultimo trabajo dijera "ok". Pero un respaldo
de hace tres dias no protege lo de ayer, y uno que nunca se restauro no se sabe si sirve (DEC-008: 3-2-1, chequeo
semanal y restauracion de prueba mensual). Este script lee siempre igual el listado que arma una persona (o el
que exporta la herramienta de respaldos, pasado a este formato) y mide, por alias y por objeto, lo que la
politica pide.

QUE HACE. Lee un CSV (separado por coma o por punto y coma; las lineas que empiezan con # no cuentan) o un JSON,
con estas columnas, una fila por corrida de respaldo:

    alias          el alias del inventario (operacion/inventario.md), exacto
    objeto         que se respalda ("base de datos", "archivos subidos"), en criollo y sin datos de personas
    fecha          cuando corrio: AAAA-MM-DDTHH:MM:SSZ, AAAA-MM-DD HH:MM o AAAA-MM-DD (todo en UTC)
    resultado      ok | fallo
    restauracion   fecha de la ultima prueba de restauracion que salio bien; vacia o "nunca" si no hubo

    CSV:   alias,objeto,fecha,resultado,restauracion
    JSON:  {"respaldos": [{"alias": "...", "objeto": "...", "fecha": "...", "resultado": "ok", "restauracion": ""}]}
           (o la lista sola)

Por cada alias y objeto vale el ultimo respaldo que salio bien y la restauracion mas nueva de cualquier fila.
HALLAZGO: ninguna corrida salio bien; el ultimo respaldo exitoso es de hace mas de --max-horas horas; nunca se
probo restaurar, o la ultima restauracion probada es de hace mas de --max-dias-restauracion dias. AVISO (no
cambia la salida): el ultimo intento fallo aunque el ultimo bueno siga dentro de la politica.
SIN DATOS: el alias no figura en el inventario (o su nivel es "nada"); sin --alias, un servidor del inventario
con nivel distinto de "nada" que no tiene ninguna fila; una fila no se entiende (fecha, resultado, objeto
vacio, fecha en el futuro); faltan columnas; el listado esta vacio o no se puede leer.
Las edades se miden contra AHORA: un listado viejo hace ver viejo todo (y eso es HALLAZGO, nunca un OK falso).
Una fecha sin hora (AAAA-MM-DD) vale como las 00:00 UTC de ese dia: lo hace ver mas viejo, nunca mas fresco.

QUE NO HACE. No se conecta a nada, no corre la herramienta de respaldos y nunca toca un respaldo: no lo lanza,
no lo chequea, no lo restaura, no lo poda ni lo borra (borrar o podar respaldos es N3: lo hace una persona).
No mira si el respaldo esta completo ni si se puede restaurar hoy: eso lo prueba la restauracion.
Solo biblioteca estandar. ASCII puro.
"""

import argparse
import calendar
import csv
import io
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from operacion import inventario  # noqa: E402  el unico lector del inventario

OK, HALLAZGO, SIN_DATOS = 0, 1, 2
CODIGO = {'OK': OK, 'AVISO': OK, 'HALLAZGO': HALLAZGO, 'SIN DATOS': SIN_DATOS}
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HORA, DIA = 3600, 86400
MAX_HORAS = 26                    # un respaldo diario mas dos horas de margen
MAX_DIAS_RESTAURACION = 35        # una restauracion de prueba mensual mas unos dias de margen
FUTURO_TOLERADO = HORA
COLUMNAS = ('alias', 'objeto', 'fecha', 'resultado', 'restauracion')
RESULTADOS = ('ok', 'fallo')
NO_MIRA = ('si el respaldo esta completo, cifrado o fuera del sitio (la regla 3-2-1): solo mira fechas y resultados',
           'si la restauracion de prueba restauro lo que importa: eso lo dice quien la hizo',
           'los respaldos que no figuran en el listado: cero filas de un objeto no es OK, es que falta',
           'si el listado esta al dia con la herramienta de respaldos: lo arma una persona o un exportador')


def limpio(texto, largo=80):
    """Lo que viene de afuera es dato: a la pantalla va sin caracteres de control y acotado."""
    return ''.join(c if 32 <= ord(c) < 127 else '?' for c in str(texto))[:largo]


def fecha_de(texto):
    """Epoch UTC, o None si no se entiende."""
    t = (texto or '').strip()
    for formato in ('%Y-%m-%dT%H:%M:%SZ', '%Y-%m-%dT%H:%MZ', '%Y-%m-%dT%H:%M:%S', '%Y-%m-%d %H:%M:%S', '%Y-%m-%d %H:%M', '%Y-%m-%d'):
        try:
            return calendar.timegm(time.strptime(t, formato))
        except ValueError:
            continue
    return None


class Ilegible(Exception):
    pass


def leer_listado(ruta):
    """Lista de filas {columna: texto, 'n': numero}. Lanza Ilegible con el motivo."""
    try:
        with open(ruta, 'rb') as h:
            crudo = h.read()
    except OSError as e:
        raise Ilegible('no se pudo leer %s: %s' % (limpio(os.path.basename(ruta)), e.strerror or type(e).__name__))
    texto = crudo.decode('utf-8', errors='replace').lstrip(chr(0xFEFF))
    if not texto.strip():
        raise Ilegible('el listado esta vacio')
    if ruta.lower().endswith('.json') or texto.lstrip()[:1] in ('{', '['):
        try:
            datos = json.loads(texto)
        except ValueError:
            raise Ilegible('el JSON no se puede leer')
        lista = datos.get('respaldos') if isinstance(datos, dict) else datos
        if not isinstance(lista, list):
            raise Ilegible('el JSON no trae la lista "respaldos"')
        filas = []
        for n, d in enumerate(lista, 1):
            if not isinstance(d, dict):
                raise Ilegible('el elemento %d de "respaldos" no es un objeto' % n)
            faltan = [c for c in COLUMNAS if c not in d]
            if faltan:
                raise Ilegible('al elemento %d le falta %s' % (n, ', '.join(faltan)))
            filas.append(dict([(c, '' if d[c] is None else str(d[c]).strip()) for c in COLUMNAS] + [('n', n)]))
        return filas
    lineas = [l for l in texto.replace('\r\n', '\n').replace('\r', '\n').split('\n') if l.strip() and not l.lstrip().startswith('#')]
    if not lineas:
        raise Ilegible('el listado no tiene ni el encabezado')
    sep = ';' if ';' in lineas[0] and ',' not in lineas[0] else ','
    try:
        tabla = list(csv.reader(io.StringIO('\n'.join(lineas)), delimiter=sep))
    except csv.Error as e:
        raise Ilegible('el CSV no se puede leer: %s' % e)
    encabezado = [c.strip().lower() for c in tabla[0]]
    faltan = [c for c in COLUMNAS if c not in encabezado]
    if faltan:
        raise Ilegible('al encabezado del CSV le falta la columna %s (van %s)' % (', '.join(faltan), ','.join(COLUMNAS)))
    filas = []
    for n, valores in enumerate(tabla[1:], 2):
        fila = dict((c, valores[encabezado.index(c)].strip() if encabezado.index(c) < len(valores) else '') for c in COLUMNAS)
        fila['n'] = n
        filas.append(fila)
    return filas


def evaluar(alias, objeto, filas, ahora, max_horas, max_dias):
    r = {'alias': limpio(alias, 60), 'objeto': limpio(objeto, 60), 'estado': 'SIN DATOS', 'detalle': '',
         'horas_ultimo_ok': None, 'dias_restauracion': None}
    corridas, restauraciones = [], []
    for f in filas:
        fecha = fecha_de(f['fecha'])
        if fecha is None:
            r['detalle'] = 'fila %d: la fecha "%s" no se entiende' % (f['n'], limpio(f['fecha'], 30))
            return r
        resultado = f['resultado'].strip().lower()
        if resultado not in RESULTADOS:
            r['detalle'] = 'fila %d: el resultado "%s" no vale (van %s)' % (f['n'], limpio(f['resultado'], 30), ' o '.join(RESULTADOS))
            return r
        rest = f['restauracion'].strip()
        if rest and rest.lower() != 'nunca':
            fr = fecha_de(rest)
            if fr is None:
                r['detalle'] = 'fila %d: la fecha de restauracion "%s" no se entiende' % (f['n'], limpio(rest, 30))
                return r
            restauraciones.append(fr)
        for x in [fecha] + restauraciones[-1:]:
            if x - ahora > FUTURO_TOLERADO:
                r['detalle'] = 'fila %d: una fecha en el futuro (%s): no se puede saber de cuando es' % (
                    f['n'], time.strftime('%Y-%m-%d', time.gmtime(x)))
                return r
        corridas.append((fecha, resultado))
    corridas.sort()
    buenos = [c for c in corridas if c[1] == 'ok']
    hallazgos, avisos = [], []
    if not buenos:
        hallazgos.append('ninguna de las %d corrida(s) salio bien' % len(corridas))
    else:
        horas = (ahora - buenos[-1][0]) // HORA
        r['horas_ultimo_ok'] = int(horas)
        if ahora - buenos[-1][0] > max_horas * HORA:
            hallazgos.append('el ultimo respaldo que salio bien es de hace %d h (politica %d h)' % (horas, max_horas))
        if corridas[-1][1] == 'fallo' and corridas[-1][0] > buenos[-1][0] and not hallazgos:
            avisos.append('el ultimo intento fallo (%s); el ultimo bueno es de hace %d h' % (
                time.strftime('%Y-%m-%d %H:%M', time.gmtime(corridas[-1][0])), horas))
    if not restauraciones:
        hallazgos.append('nunca se probo restaurar: no se sabe si el respaldo sirve')
    else:
        dias = (ahora - max(restauraciones)) // DIA
        r['dias_restauracion'] = int(dias)
        if ahora - max(restauraciones) > max_dias * DIA:
            hallazgos.append('la ultima restauracion probada es de hace %d dias (politica %d dias)' % (dias, max_dias))
    if hallazgos:
        r.update(estado='HALLAZGO', detalle='; '.join(hallazgos + avisos))
    elif avisos:
        r.update(estado='AVISO', detalle='; '.join(avisos))
    else:
        r.update(estado='OK', detalle='ultimo bueno de hace %d h, restauracion probada hace %d dia(s)' % (
            r['horas_ultimo_ok'], r['dias_restauracion']))
    return r


def main(argv=None):
    ap = argparse.ArgumentParser(description='Frescura de los respaldos y de su prueba de restauracion, leidas de un listado (solo lectura).')
    ap.add_argument('--archivo', default='', help='el listado de respaldos, CSV o JSON')
    ap.add_argument('--alias', default='', help='mirar solo este alias')
    ap.add_argument('--max-horas', type=int, default=MAX_HORAS,
                    help='horas desde las que el ultimo respaldo exitoso es viejo (por defecto %d)' % MAX_HORAS)
    ap.add_argument('--max-dias-restauracion', type=int, default=MAX_DIAS_RESTAURACION,
                    help='dias desde los que la ultima restauracion probada es vieja (por defecto %d)' % MAX_DIAS_RESTAURACION)
    ap.add_argument('--modulo', default='')
    ap.add_argument('--inventario', default='')
    ap.add_argument('--raiz', default=RAIZ)
    ap.add_argument('--json', action='store_true')
    a = ap.parse_args(argv)
    raiz = os.path.abspath(a.raiz)
    politica = {'max_horas': a.max_horas, 'max_dias_restauracion': a.max_dias_restauracion}

    def salir(motivo):
        if a.json:
            print(json.dumps({'estado': 'SIN DATOS', 'motivo': motivo, 'respaldos': [], 'politica': politica,
                              'no_mira': list(NO_MIRA)}, ensure_ascii=True, indent=1))
        else:
            print('SIN DATOS -- %s' % motivo)
        return SIN_DATOS

    ruta, motivo = (a.inventario, '') if a.inventario else inventario.ubicar(raiz, a.modulo)
    if not ruta:
        return salir('%s. Sin inventario nada esta autorizado' % motivo)
    if not inventario.en_el_cerebro(ruta, raiz):
        return salir('el inventario %s no esta dentro de cerebro-digital/: un inventario armado en otro lado no autoriza nada' % ruta)
    activos, motivo = inventario.cargar(ruta)
    if activos is None:
        return salir(motivo)
    if not a.archivo:
        return salir('va --archivo <listado de respaldos>: sin listado no hay respaldos que medir')
    try:
        filas = leer_listado(a.archivo)
    except Ilegible as e:
        return salir(str(e))
    if not filas:
        return salir('el listado no tiene ninguna fila: cero respaldos no es OK')

    grupos, resultados = {}, []
    for f in filas:
        if not f['alias'] or not f['objeto']:
            resultados.append({'alias': limpio(f['alias'], 60), 'objeto': limpio(f['objeto'], 60), 'estado': 'SIN DATOS',
                               'detalle': 'fila %d: le falta el %s' % (f['n'], 'alias' if not f['alias'] else 'objeto (que se respalda)')})
            continue
        grupos.setdefault((f['alias'], f['objeto']), []).append(f)
    if a.alias:
        grupos = dict((k, v) for k, v in grupos.items() if k[0] == a.alias)
        resultados = [r for r in resultados if r['alias'] == a.alias]
        if not grupos and not resultados:
            return salir('el listado no tiene ninguna fila de %s' % limpio(a.alias, 60))

    ahora = int(time.time())
    for (alias, objeto) in sorted(grupos):
        estado, _, motivo = inventario.autorizar(ruta, alias, 'N0')
        if estado != inventario.OK:
            resultados.append({'alias': limpio(alias, 60), 'objeto': limpio(objeto, 60), 'estado': 'SIN DATOS',
                               'detalle': '%s: no se lo juzga' % motivo})
            continue
        resultados.append(evaluar(alias, objeto, grupos[(alias, objeto)], ahora, a.max_horas, a.max_dias_restauracion))
    if not a.alias:
        nombrados = set(f['alias'] for f in filas)
        for act in activos:
            if act['tipo'] == 'servidor' and act['nivel_ia'] != 'nada' and act['alias'] not in nombrados:
                resultados.append({'alias': act['alias'], 'objeto': '', 'estado': 'SIN DATOS',
                                   'detalle': 'sin filas en el listado: no se sabe si tiene respaldo (cero filas no es OK)'})

    estados = [r['estado'] for r in resultados]
    total = ('HALLAZGO' if 'HALLAZGO' in estados else 'SIN DATOS' if ('SIN DATOS' in estados or not estados)
             else 'AVISO' if 'AVISO' in estados else 'OK')
    if a.json:
        print(json.dumps({'estado': total, 'inventario': ruta, 'respaldos': resultados, 'politica': politica,
                          'no_mira': list(NO_MIRA)}, ensure_ascii=True, indent=1))
        return CODIGO[total]
    print('FRESCURA de respaldos -- %s   (%d respaldo(s) mirado(s), por alias y objeto)' % (total, len(resultados)))
    for r in resultados:
        print('  %-18s %-22s %-10s %s' % (r['alias'] or '?', r['objeto'] or '?', r['estado'], r['detalle']))
    print('  Politica: ultimo respaldo bueno de hasta %d h, restauracion probada de hasta %d dias (por defecto 26 y 35; '
          'los fija DEC-008).' % (a.max_horas, a.max_dias_restauracion))
    print('  Lo que este script NO mira: ' + '; '.join(NO_MIRA) + '.')
    return CODIGO[total]


if __name__ == '__main__':
    try:
        if hasattr(sys.stdout, 'reconfigure'):
            sys.stdout.reconfigure(errors='replace')
        sys.exit(main())
    except Exception as e:
        print('SIN DATOS -- error del script: %s: %s' % (type(e).__name__, e))
        sys.exit(SIN_DATOS)
