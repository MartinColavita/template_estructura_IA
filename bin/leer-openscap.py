#!/usr/bin/env python3
"""Lector del resultado de OpenSCAP (XCCDF o ARF) de un servidor del inventario, normalizado al esquema comun
de hallazgos (bin/seguridad/normalizar.py). SOLO LECTURA.

    python -I bin/leer-openscap.py --host <alias> --resultados <resultado.xml>
    opciones: --max-dias 7 (edad del resultado; 0 = no mira; la fija DEC-009, "Antiguedad de los datos")
              --umbral-na 50 (% de notapplicable por encima del cual avisa)  --modulo <slug> | --inventario <ruta>  --raiz <repo>  --json

El resultado lo genera una persona EN el servidor, con la evaluacion (que no cambia nada):
    oscap xccdf eval --profile <perfil> --results <resultado.xml> <contenido>      (o --results-arf <arf.xml>)
nunca con --remediate.

Tres estados, nunca dos:  0 = OK   1 = HALLAZGO (o FRENA)   2 = SIN DATOS
Con un HALLAZGO y un chequeo sin datos a la vez sale 1, y la linea de ese chequeo dice SIN DATOS.

POR QUE EXISTE. El resultado de OpenSCAP es un XML de miles de lineas que el modelo de lenguaje leia a mano
(la skill decia "SIN DATOS (sin script)"). Aca se lee siempre igual: cuantas reglas pasan, fallan o no
aplican, por severidad, y cuales fallan. HALLAZGO: una regla en fail de severidad alta (o sin severidad, que se
toma ALTA hasta priorizar). Una falla media es aviso; baja, registro. SIN DATOS: no hay resultado; esta vacio,
no es XML, no es XCCDF ni ARF, no trae ningun TestResult o trae mas de uno; ninguna regla paso ni fallo (todo
notapplicable, notchecked, informational, unknown: eso no dice como esta el servidor); alguna regla dio error o
unknown; no trae su perfil; no dice cuando termino, termino mas de un dia en el futuro o es mas viejo que
--max-dias. Avisa (sin cambiar el veredicto) si una regla quedo en fixed (alguien remedio) o si notapplicable
pasa de --umbral-na (el perfil puede no ser el de ese sistema).

QUE NO HACE. Antes de nada pasa por el inventario: el alias tiene que ser un servidor autorizado hasta N0; si
no, FRENA y no lee nada. No corre OpenSCAP ni nada en el servidor y no se conecta a nada. Rechaza ANTES de
parsear un XML con DOCTYPE o ENTITY (defensa contra entidades: expansion exponencial y entidades externas), uno
en UTF-16 o con una codificacion que no se puede revisar como bytes, y uno de mas de 256 MB. No copia el
titulo ni el texto de una regla (el contenido puede venir de una linea base con licencia): solo su id. No
muestra el nombre ni la direccion del servidor que trae el resultado. No escribe nada.
Solo biblioteca estandar. ASCII puro.
"""

import argparse
import calendar
import os
import re
import sys
import time
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from operacion import inventario  # noqa: E402  el unico lector del inventario
from seguridad import normalizar  # noqa: E402  el esquema comun y sus reglas

OK, HALLAZGO, SIN_DATOS = 0, 1, 2
NOMBRE = {OK: 'OK', HALLAZGO: 'HALLAZGO', SIN_DATOS: 'SIN DATOS'}
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ORIGEN = 'leer-openscap'
DIAS = 7
TOPE_BYTES = 256 * 1024 * 1024
SEVERIDAD = {'high': 'ALTA', 'medium': 'MEDIA', 'low': 'BAJA', 'info': 'INFO'}
CUENTAN = ('pass', 'fail', 'notapplicable')
OTROS = ('error', 'unknown', 'notchecked', 'informational', 'fixed')
RAICES = ('Benchmark', 'TestResult', 'asset-report-collection')
CODIFICACIONES = ('utf-8', 'utf8', 'us-ascii', 'ascii', 'iso-8859-1', 'latin-1', 'latin1')
DECLARACION = re.compile(rb'^\s*<\?xml[^>]*?encoding\s*=\s*["\']([A-Za-z0-9._-]+)["\']')
FECHA = re.compile(r'^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2}):(\d{2})(?:\.\d+)?(Z|[+-]\d{2}:?\d{2})?$')
CONTROL = re.compile(r'[\x00-\x1f\x7f-\x9f]')
PELIGROSO = re.compile(rb'<!\s*(?:doctype|entity)', re.IGNORECASE)   # sin copiar el archivo entero a minusculas
UMBRAL_NA = 50          # % de notapplicable sobre lo evaluado o no aplicable, por encima se avisa
FUTURO_TOLERADO = 86400  # un end-time hasta un dia adelante (zonas horarias); mas, el reloj o el archivo estan mal
LARGO_ID = 120
NO_MIRA = ('que el resultado sea de este servidor y de hoy en su contenido: lo trae una persona',
           'si el perfil evaluado es el que fija la politica del modulo (DEC-009): el script solo lo muestra',
           'el texto de las reglas y de la linea base: solo el id (los controles de CIS se citan por numero)',
           'las reglas que el perfil no selecciona (notselected) y las que no tienen chequeo automatico (notchecked, en otros)',
           'como se arregla: el playbook sale del ARF (oscap xccdf generate fix) y lo aplica una persona, con su plan',
           'el acceso remoto (auditar-host.py), las imagenes (escanear-imagenes.py) y la salud (salud-host.py)')


def limpio(texto, largo=140):
    """Lo que viene de un servidor es dato: sin caracteres de control y acotado."""
    t = CONTROL.sub(' ', str(texto if texto is not None else ''))
    return t if len(t) <= largo else t[:largo - 3] + '...'


def local(tag):
    return tag.rsplit('}', 1)[-1] if isinstance(tag, str) else ''


def corto(idref):
    """El id de la regla sin el prefijo del contenido (xccdf_<org>.content_rule_)."""
    return idref.split('_rule_', 1)[1] if '_rule_' in idref else idref


def cargar(ruta):
    """(raiz XML, motivo). raiz None si no se puede o no se debe parsear."""
    if not ruta or not os.path.isfile(ruta):
        return None, 'no existe el resultado de OpenSCAP'
    try:
        if os.path.getsize(ruta) > TOPE_BYTES:
            return None, 'el resultado pesa mas de 256 MB: no se lee'
        with open(ruta, 'rb') as h:
            crudo = h.read()
    except OSError as e:
        return None, 'no se pudo leer el resultado: %s' % type(e).__name__
    if not crudo.strip():
        return None, 'el resultado esta vacio'
    if b'\x00' in crudo:
        return None, 'el resultado no esta en UTF-8 (parece UTF-16): no se puede revisar si trae DOCTYPE antes de parsear'
    m = DECLARACION.match(crudo.lstrip(b'\xef\xbb\xbf'))
    if m and m.group(1).decode('ascii').lower() not in CODIFICACIONES:
        return None, 'el resultado declara la codificacion %s: solo se lee UTF-8, ASCII o Latin-1' % limpio(m.group(1).decode('ascii'), 20)
    if PELIGROSO.search(crudo):
        return None, 'el resultado trae DOCTYPE o ENTITY: no se parsea (defensa contra entidades); OpenSCAP no los escribe'
    try:
        raiz = ET.fromstring(crudo)
    except ET.ParseError as e:
        return None, 'el resultado no es un XML legible (%s)' % limpio(e, 60)
    if local(raiz.tag) not in RAICES:
        return None, 'no es un resultado XCCDF ni ARF (la raiz es %s)' % limpio(local(raiz.tag), 40)
    return raiz, ''


def epoca(texto):
    """Segundos desde 1970 de una fecha ISO del resultado, o None."""
    m = FECHA.match((texto or '').strip())
    if not m:
        return None
    partes = tuple(int(x) for x in m.groups()[:6])
    zona = m.group(7)
    if zona is None:
        return time.mktime(partes + (0, 0, -1))
    t = calendar.timegm(partes + (0, 0, 0))
    if zona != 'Z':
        z = zona.replace(':', '')
        t -= (1 if z[0] == '+' else -1) * (int(z[1:3]) * 3600 + int(z[3:5]) * 60)
    return t


def leer_resultado(raiz, activo, max_dias, umbral_na=UMBRAL_NA):
    """(chequeos, hallazgos, conteo, datos)."""
    resultados = [e for e in raiz.iter() if local(e.tag) == 'TestResult']
    if not resultados:
        return [('openscap', SIN_DATOS, 'no trae ningun TestResult: es contenido, no un resultado (oscap xccdf eval --results)')], [], {}, {}
    if len(resultados) > 1:
        return [('openscap', SIN_DATOS, 'trae %d TestResult: se pasa el resultado de una sola corrida' % len(resultados))], [], {}, {}
    tr = resultados[0]
    sev_regla = dict((e.get('id', ''), (e.get('severity') or '').lower()) for e in raiz.iter() if local(e.tag) == 'Rule')
    perfil = next((e.get('idref', '') for e in tr if local(e.tag) == 'profile'), '')
    conteo = dict((s, dict((k, 0) for k in CUENTAN + ('otros',))) for s in normalizar.SEVERIDADES[1:])
    hall, raros, arregladas = [], 0, 0
    for rr in tr:
        if local(rr.tag) != 'rule-result':
            continue
        res = next(((e.text or '').strip().lower() for e in rr if local(e.tag) == 'result'), '')
        if res == 'notselected' or not res:
            continue
        idref = rr.get('idref', '') or 'sin-id'
        crudo = (rr.get('severity') or sev_regla.get(idref) or '').lower()
        sev = SEVERIDAD.get(crudo, 'ALTA')
        conteo[sev]['fail' if res == 'fail' else res if res in CUENTAN else 'otros'] += 1
        if res in ('error', 'unknown'):
            raros += 1
        if res == 'fixed':
            arregladas += 1
        if res == 'fail':
            regla = limpio(idref, LARGO_ID)
            hall.append(normalizar.hallazgo(
                herramienta='openscap', categoria='host', regla=regla,
                titulo='falla la regla %s%s' % (limpio(corto(idref), LARGO_ID), '' if crudo in SEVERIDAD else normalizar.SIN_SEVERIDAD),
                severidad=sev, activo=activo, huella=normalizar.huella('openscap', idref, '', 0, '', 'host', activo or '-')))
    # Evaluada es solo la que paso o fallo: notapplicable, notchecked, informational, error o unknown no dicen como esta.
    evaluadas = sum(v['pass'] + v['fail'] for v in conteo.values())
    no_aplica = sum(v['notapplicable'] for v in conteo.values())
    datos = {'perfil': limpio(perfil, 160), 'fin': limpio(tr.get('end-time', ''), 40), 'evaluadas': evaluadas, 'fixed': arregladas,
             'notapplicable': no_aplica}
    if not evaluadas:
        return [('openscap', SIN_DATOS, 'ninguna regla paso ni fallo (%d notapplicable, %d en otros estados o notselected): '
                 'no dice como esta el servidor' % (no_aplica, sum(v['otros'] for v in conteo.values())))], [], conteo, datos
    avisos = []
    if arregladas:
        avisos.append('%d regla(s) en fixed: la corrida remedio (cambio el servidor); no fue una evaluacion de solo lectura' % arregladas)
    porcentaje = 100.0 * no_aplica / (evaluadas + no_aplica)
    if porcentaje > umbral_na:
        avisos.append('%d%% de las reglas dio notapplicable (umbral %d%%): el perfil puede no ser el de este sistema' % (porcentaje, umbral_na))
    datos['avisos'] = avisos
    altas = [h for h in hall if normalizar.bloqueante(h)]
    if altas:
        chequeos = [('openscap', HALLAZGO, '%d falla(s) de severidad alta; %d media(s) o baja(s)' % (len(altas), len(hall) - len(altas)))]
    else:
        chequeos = [('openscap', OK, 'ninguna falla de severidad alta; %d media(s) o baja(s)' % len(hall))]
    if raros:
        chequeos.append(('openscap: sin evaluar', SIN_DATOS, '%d regla(s) con resultado error o unknown: no se evaluaron' % raros))
    if not perfil.strip():
        chequeos.append(('openscap: perfil', SIN_DATOS, 'el resultado no trae su perfil (<profile>): no se sabe contra que linea base se evaluo'))
    fin = epoca(tr.get('end-time', ''))
    if fin is None:
        chequeos.append(('openscap: fecha', SIN_DATOS, 'el resultado no trae su end-time: no se sabe de cuando es'))
    elif fin - time.time() > FUTURO_TOLERADO:
        chequeos.append(('openscap: fecha', SIN_DATOS, 'el end-time esta en el futuro (%d dias adelante): el reloj o el archivo estan mal'
                         % ((fin - time.time()) / 86400.0)))
    elif max_dias > 0:
        dias = (time.time() - fin) / 86400.0
        if dias > max_dias:
            chequeos.append(('openscap: fecha', SIN_DATOS, 'el resultado es de hace %d dias (tope %d dias): no dice como esta hoy' % (dias, max_dias)))
    return chequeos, hall, conteo, datos


def informe(chequeos, hall, conteo=None, datos=None):
    """(informe, codigo). El estado de la categoria host y el veredicto los decide el paquete."""
    inf = normalizar.nuevo_informe(ORIGEN)
    inf['no_mira'] = list(NO_MIRA)
    inf['hallazgos'] = hall
    normalizar.poner_categoria(inf, 'host', sorted(set(c.split(':')[0] for c, e, _ in chequeos if e != SIN_DATOS)),
                               ['%s: %s' % (c, m) for c, e, m in chequeos if e == SIN_DATOS])
    inf['chequeos'] = [{'chequeo': c, 'estado': NOMBRE[e], 'motivo': m} for c, e, m in chequeos]
    if conteo:
        inf['conteo'] = conteo
    if datos:
        inf.update(perfil=datos.get('perfil', ''), fin=datos.get('fin', ''))
        if datos.get('avisos'):
            inf['avisos'] = list(datos['avisos'])
    return inf, normalizar.cerrar(inf)


def main(argv=None):
    ap = argparse.ArgumentParser(description='Lector del resultado de OpenSCAP (solo lectura).', allow_abbrev=False)
    ap.add_argument('--host', default='', help='alias del servidor en el inventario')
    ap.add_argument('--resultados', default='', help='el XML de oscap xccdf eval --results o --results-arf')
    ap.add_argument('--max-dias', type=int, default=DIAS)
    ap.add_argument('--umbral-na', type=int, default=UMBRAL_NA, help='%% de notapplicable por encima del cual se avisa')
    ap.add_argument('--modulo', default='')
    ap.add_argument('--inventario', default='')
    ap.add_argument('--raiz', default=RAIZ)
    ap.add_argument('--json', action='store_true')
    a = ap.parse_args(argv)
    alias = a.host

    def frena(motivo):
        if a.json:
            inf = normalizar.nuevo_informe(ORIGEN)
            inf.update(veredicto=normalizar.FRENA, motivo=motivo, no_mira=list(NO_MIRA))
            print(normalizar.a_json(inf))
        else:
            print('LECTURA DE OPENSCAP %s -- FRENA: %s' % (limpio(alias, 60) or '?', motivo))
        return HALLAZGO

    def sin_datos(motivo):
        if a.json:
            print(normalizar.a_json(informe([('entrada', SIN_DATOS, motivo)], [])[0]))
        else:
            print('LECTURA DE OPENSCAP %s -- SIN DATOS: %s' % (limpio(alias, 60) or '?', motivo))
        return SIN_DATOS

    if a.max_dias < 0:
        return sin_datos('--max-dias no puede ser negativo (0 = no mira la edad)')
    if not 0 <= a.umbral_na <= 100:
        return sin_datos('--umbral-na va de 0 a 100')
    if not alias:
        return sin_datos('falta --host <alias>: lo que se lee sale del inventario')
    ruta, motivo = (a.inventario, '') if a.inventario else inventario.ubicar(os.path.abspath(a.raiz), a.modulo)
    estado, fila, motivo = inventario.autorizar(ruta, alias, 'N0') if ruta else (inventario.SIN_DATOS, None, motivo)
    if estado == inventario.OK and fila['tipo'] != 'servidor':
        estado, motivo = inventario.FRENA, '%s es de tipo %s: este script lee el resultado de un activo de tipo servidor' % (alias, fila['tipo'] or '?')
    if estado == inventario.FRENA:
        return frena(motivo)
    if estado != inventario.OK:
        return sin_datos(motivo)
    if not a.resultados:
        return sin_datos('falta --resultados <archivo>: el XML que deja oscap xccdf eval --results (lo corre una persona)')

    raiz, motivo = cargar(a.resultados)
    if raiz is None:
        chequeos, hall, conteo, datos = [('openscap', SIN_DATOS, motivo)], [], {}, {}
    else:
        chequeos, hall, conteo, datos = leer_resultado(raiz, alias, a.max_dias, a.umbral_na)
    inf, codigo = informe(chequeos, hall, conteo, datos)
    if a.json:
        print(normalizar.a_json(inf))
        return codigo
    print('LECTURA DE OPENSCAP %s -- %s' % (alias, inf['veredicto']))
    if datos:
        print('  Perfil: %s; termino: %s; %d regla(s) evaluada(s)' % (datos['perfil'] or '?', datos['fin'] or '?', datos['evaluadas']))
    for c, e, m in chequeos:
        print('  %-22s %s -- %s' % (c, NOMBRE[e], m))
    if conteo and datos.get('evaluadas'):
        print('  %-8s %6s %6s %14s %6s' % ('', 'pass', 'fail', 'notapplicable', 'otros'))
        for s in normalizar.SEVERIDADES[1:]:
            x = conteo[s]
            print('  %-8s %6d %6d %14d %6d' % (s, x['pass'], x['fail'], x['notapplicable'], x['otros']))
    orden = sorted(hall, key=lambda h: (normalizar.SEVERIDADES.index(h['severidad']), h['regla']))
    for h in [x for x in orden if x['severidad'] in ('CRITICA', 'ALTA', 'MEDIA')][:40]:
        print('    - %-7s %s%s' % (h['severidad'], 'BLOQUEANTE ' if normalizar.bloqueante(h) else '', h['titulo']))
    for aviso in inf.get('avisos', []):
        print('  Aviso: %s' % aviso)
    print('  Lo que este script NO mira: ' + '; '.join(NO_MIRA) + '.')
    return codigo


if __name__ == '__main__':
    try:
        if hasattr(sys.stdout, 'reconfigure'):
            sys.stdout.reconfigure(errors='replace')
        sys.exit(main())
    except Exception as e:
        print('SIN DATOS -- error del script: %s: %s' % (type(e).__name__, e))
        sys.exit(SIN_DATOS)
