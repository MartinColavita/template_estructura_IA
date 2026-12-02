#!/usr/bin/env python3
"""Prueba de bin/leer-openscap.py sobre resultados XCCDF y ARF plantados y un inventario de mentira.
Se corre:  python -B bin/probar-leer-openscap.py   -> OK o FALLA, con el detalle de cada caso.
No usa la red ni OpenSCAP: los resultados se arman aca, con ids de regla inventados."""

import datetime
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _prueba  # noqa: E402  -- M-085: el primer caso lanza `python -I`; el resto corre en este proceso

AQUI = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(AQUI, 'leer-openscap.py')
ESPERADOS = []
CLAVES = {'veredicto', 'origen', 'generado', 'categorias', 'hallazgos', 'sin_datos', 'no_mira'}
CLAVES_H = {'herramienta', 'categoria', 'regla', 'titulo', 'cwe', 'cve', 'severidad', 'archivo', 'linea', 'paquete',
            'version', 'arreglo', 'activo', 'huella', 'estado', 'motivo_supresion', 'vence'}
CABECERA = ('| Alias | Tipo | Ambiente | Destino | Expuesto a internet | Criticidad | Nivel maximo para la IA | '
            'Pruebas dinamicas | Ventana de cambios | Duenio (rol) |\n|---|---|---|---|---|---|---|---|---|---|\n')
FILAS = ('| `web-prueba-1` | servidor | prueba | `lectura-web-prueba-1` | no | media | N0 | no | | operaciones |\n'
         '| `sin-nivel` | servidor | prueba | `lectura-sin-nivel` | no | baja | nada | no | | operaciones |\n'
         '| `app-prueba` | url | prueba | https://prueba.example.com | si | media | N0 | pasivo | | producto |\n')
X12 = 'http://checklists.nist.gov/xccdf/1.2'
X11 = 'http://checklists.nist.gov/xccdf/1.1'
PRE = 'xccdf_org.ejemplo.content_rule_'
TITULO_SECRETO = 'Titulo de la regla que no se copia'


def caso(nombre, ok, detalle=''):
    ESPERADOS.append((nombre, bool(ok), detalle))
    print('  %s %s%s' % ('ok  ' if ok else 'FALLA', nombre, ('  -- ' + str(detalle)[:500]) if (detalle and not ok) else ''))


def escribir(ruta, contenido):
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    with open(ruta, 'wb') as h:
        h.write(contenido if isinstance(contenido, bytes) else contenido.encode('utf-8'))
    return ruta


def correr(*args):
    rc, o, e = _prueba.lanzar(SCRIPT, args, env=None)
    return rc, o + e


def como_json(out):
    try:
        return json.loads(out)
    except ValueError:
        return {}


def fecha(dias=1):
    return (datetime.datetime.now() - datetime.timedelta(days=dias)).strftime('%Y-%m-%dT%H:%M:%S')


def test_result(reglas, ns=X12, dias=1, con_fin=True, perfil='xccdf_org.ejemplo.content_profile_base', con_ns=True):
    """Un TestResult con (id corto, severidad o None, resultado). perfil None: sin <profile>."""
    fin = (' end-time="%s"' % fecha(dias)) if con_fin else ''
    t = '<TestResult%s id="xccdf_org.open-scap_testresult_base" start-time="%s"%s version="0.1">\n' % (
        (' xmlns="%s"' % ns) if con_ns else '', fecha(dias), fin)
    t += '  <title>OSCAP Scan Result</title>\n' + ('  <profile idref="%s"/>\n' % perfil if perfil else '')
    t += '  <target>srv-real-que-no-se-muestra</target>\n  <target-address>10.9.8.7</target-address>\n'
    for corto, sev, res in reglas:
        t += '  <rule-result idref="%s%s"%s role="full" weight="1.000000">\n    <result>%s</result>\n' % (
            PRE, corto, (' severity="%s"' % sev) if sev else '', res)
        t += '    <ident system="https://ncp.nist.gov/cce">CCE-0000-0</ident>\n  </rule-result>\n'
    t += '  <score system="urn:xccdf:scoring:default" maximum="100.000000">80.0</score>\n</TestResult>\n'
    return t


def xccdf(reglas, ns=X12, definiciones=(), **kw):
    """Un Benchmark con sus Rule (titulo y severidad) y el TestResult adentro, como lo deja --results."""
    t = '<?xml version="1.0" encoding="UTF-8"?>\n<Benchmark xmlns="%s" id="xccdf_org.ejemplo.content_benchmark_X" resolved="1">\n' % ns
    t += '  <status>draft</status>\n  <version>0.1</version>\n'
    for corto, sev in definiciones:
        t += '  <Rule id="%s%s" severity="%s" selected="true"><title>%s</title></Rule>\n' % (PRE, corto, sev, TITULO_SECRETO)
    t += test_result(reglas, ns, con_ns=False, **kw) + '</Benchmark>\n'
    return t


def arf(reglas, **kw):
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<arf:asset-report-collection xmlns:arf="http://scap.nist.gov/schema/asset-reporting-format/1.1" '
            'xmlns:core="http://scap.nist.gov/schema/reporting-core/1.1">\n'
            ' <arf:reports><arf:report id="xccdf1"><arf:content>\n' + test_result(reglas, **kw) +
            ' </arf:content></arf:report></arf:reports>\n</arf:asset-report-collection>\n')


SANO = [('sshd_root', 'high', 'pass'), ('auditd_activo', 'medium', 'fail'), ('banner', 'low', 'fail'),
        ('modulo_x', 'medium', 'notapplicable'), ('manual_y', 'low', 'notchecked'), ('fuera_perfil', 'high', 'notselected')]
FALLA_ALTA = SANO + [('particion_tmp', 'high', 'fail')]


def main():
    print('== leer-openscap')
    tmp = tempfile.mkdtemp(prefix='probar-oscap-')
    repo = os.path.join(tmp, 'repo')
    escribir(os.path.join(repo, 'cerebro-digital', 'modulo-a', 'operacion', 'inventario.md'), '# Inventario\n\n' + CABECERA + FILAS)

    def arch(nombre, contenido):
        return escribir(os.path.join(tmp, nombre), contenido)

    def leer(ruta, *args):
        return correr('--host', 'web-prueba-1', '--raiz', repo, '--resultados', ruta, *args)

    sano = arch('sano.xml', xccdf(SANO))
    alta = arch('alta.xml', xccdf(FALLA_ALTA, definiciones=[('particion_tmp', 'high')]))

    # --- el GATE de SERVIDOR va antes de todo
    rc, out = correr('--host', 'web-prueba-2', '--raiz', repo, '--resultados', alta)
    caso('un alias que no esta en el inventario: FRENA (1) y no lee el resultado', rc == 1 and 'FRENA' in out and 'particion_tmp' not in out, out)
    rc, out = correr('--host', 'sin-nivel', '--raiz', repo, '--resultados', sano)
    caso('un alias sin nivel para la IA: FRENA (1)', rc == 1 and 'FRENA' in out, out)
    rc, out = correr('--host', 'app-prueba', '--raiz', repo, '--resultados', sano)
    caso('un alias que no es un servidor: FRENA (1)', rc == 1 and 'FRENA' in out, out)
    rc, out = correr('--host', 'web-prueba-1', '--raiz', os.path.join(tmp, 'sin-repo'), '--resultados', sano)
    caso('sin inventario: SIN DATOS (2)', rc == 2 and 'SIN DATOS' in out, out)
    rc, out = correr('--raiz', repo, '--resultados', sano)
    caso('sin --host: SIN DATOS (2)', rc == 2 and 'SIN DATOS' in out, out)
    rc, out = correr('--host', 'web-prueba-1', '--raiz', repo)
    caso('sin --resultados: SIN DATOS (2)', rc == 2 and 'SIN DATOS' in out, out)

    # --- lectura y veredicto
    rc, out = leer(sano)
    caso('fallas solo de severidad media y baja: OK (0), son avisos', rc == 0 and out.splitlines()[0].endswith('OK'), out)
    caso('el reporte termina con lo que NO mira', 'Lo que este script NO mira' in out.strip().splitlines()[-1], out[-200:])
    caso('dice el perfil evaluado', 'content_profile_base' in out, out)
    caso('no muestra el nombre ni la direccion real del servidor', 'srv-real-que-no-se-muestra' not in out and '10.9.8.7' not in out, out)
    rc, out = leer(alta)
    caso('una falla de severidad alta: HALLAZGO (1) y nombra la regla', rc == 1 and 'particion_tmp' in out, out)
    caso('no copia el titulo de la regla del contenido (solo su id)', TITULO_SECRETO not in out, out)
    rc, out = leer(arch('sinsev.xml', xccdf(SANO + [('sin_sev', None, 'fail')])))
    caso('una falla sin severidad en el resultado ni en la regla: ALTA hasta priorizar, HALLAZGO (1)', rc == 1 and 'sin_sev' in out, out)
    rc, out = leer(arch('sevregla.xml', xccdf(SANO + [('de_regla', None, 'fail')], definiciones=[('de_regla', 'low')])))
    caso('sin severidad en el resultado, se toma la de la regla del benchmark (baja: OK)', rc == 0, out)
    rc, out = leer(arch('arf.xml', arf(FALLA_ALTA)))
    caso('el mismo resultado dentro de un ARF (--results-arf): HALLAZGO (1)', rc == 1 and 'particion_tmp' in out, out)
    rc, out = leer(arch('x11.xml', xccdf(FALLA_ALTA, ns=X11)))
    caso('XCCDF 1.1: se lee igual', rc == 1 and 'particion_tmp' in out, out)

    # --- conteo por severidad (--json)
    rc, out = leer(alta, '--json')
    d = como_json(out)
    c = d.get('conteo') or {}
    caso('--json: conteo por severidad de pass, fail y notapplicable',
         (c.get('ALTA') or {}).get('pass') == 1 and (c.get('ALTA') or {}).get('fail') == 1 and (c.get('MEDIA') or {}).get('fail') == 1
         and (c.get('MEDIA') or {}).get('notapplicable') == 1 and (c.get('BAJA') or {}).get('fail') == 1, c)
    caso('--json: notchecked va en otros y notselected no se cuenta',
         (c.get('BAJA') or {}).get('otros') == 1 and sum((v or {}).get('pass', 0) + (v or {}).get('fail', 0) for v in c.values()) == 4, c)
    caso('--json: las claves del esquema comun, origen leer-openscap y categoria host',
         CLAVES <= set(d) and d.get('origen') == 'leer-openscap' and 'host' in d.get('categorias', {}) and d.get('veredicto') == 'HALLAZGO', out[:400])
    caso('--json: un hallazgo por falla, con exactamente las claves del esquema, el alias en activo y la huella del paquete',
         len(d.get('hallazgos') or []) == 3 and all(set(h) == CLAVES_H and h['activo'] == 'web-prueba-1' and h['categoria'] == 'host'
                                                     and h['herramienta'] == 'openscap' and len(h['huella']) == 16 for h in d['hallazgos']),
         (d.get('hallazgos') or [{}])[0])
    caso('--json es ASCII', all(ord(ch) < 128 for ch in out))
    caso('--json: el veredicto es el de la categoria host', d.get('veredicto') == (d.get('categorias', {}).get('host') or {}).get('estado'), d.get('categorias'))
    rc, out = correr('--host', 'web-prueba-2', '--raiz', repo, '--resultados', sano, '--json')
    d = como_json(out)
    caso('--json con FRENA: veredicto FRENA y el motivo', rc == 1 and d.get('veredicto') == 'FRENA' and d.get('motivo'), out[:300])

    # --- XML hostil: entidades y DOCTYPE se rechazan antes de parsear
    bomba = ('<?xml version="1.0"?>\n<!DOCTYPE lolz [<!ENTITY lol "lol"><!ENTITY lol2 "&lol;&lol;&lol;&lol;">]>\n'
             '<Benchmark xmlns="%s"><TestResult><rule-result idref="x" severity="high"><result>fail</result></rule-result>'
             '<title>&lol2;</title></TestResult></Benchmark>\n' % X12)
    rc, out = leer(arch('bomba.xml', bomba))
    caso('un XML con DOCTYPE y ENTITY: SIN DATOS (2), no se parsea', rc == 2 and 'DOCTYPE' in out and 'lollol' not in out, out)
    rc, out = leer(arch('externa.xml', xccdf(SANO).replace('<Benchmark', '<!DOCTYPE b SYSTEM "file:///etc/passwd">\n<Benchmark', 1)))
    caso('un DOCTYPE con una entidad externa: SIN DATOS (2)', rc == 2, out)
    rc, out = leer(arch('minus.xml', xccdf(SANO).replace('<Benchmark', '<!doctype b>\n<Benchmark', 1)))
    caso('un doctype en minusculas tambien se rechaza', rc == 2, out)
    rc, out = leer(arch('utf16.xml', xccdf(FALLA_ALTA).replace('UTF-8', 'UTF-16').encode('utf-16')))
    caso('un XML en UTF-16 (donde no se puede buscar el DOCTYPE como bytes): SIN DATOS (2)', rc == 2, out)

    # --- sin datos, nunca OK
    for nombre, contenido, que in (('no.xml', None, 'ausente'), ('vacio.xml', '', 'vacio'), ('roto.xml', '<Benchmark><TestResult>', 'ilegible'),
                                   ('ajeno.xml', '<?xml version="1.0"?><html><body>hola</body></html>', 'de otra cosa')):
        ruta = os.path.join(tmp, nombre) if contenido is None else arch(nombre, contenido)
        rc, out = leer(ruta)
        caso('resultado %s: SIN DATOS (2)' % que, rc == 2 and 'SIN DATOS' in out, out)
    sin_tr = ('<?xml version="1.0"?>\n<Benchmark xmlns="%s" id="b"><Rule id="%sx" severity="high"><title>t</title></Rule></Benchmark>\n' % (X12, PRE))
    rc, out = leer(arch('sin-tr.xml', sin_tr))
    caso('un benchmark sin TestResult (el contenido, no un resultado): SIN DATOS (2)', rc == 2 and 'TestResult' in out, out)
    dos = xccdf(SANO).replace('</Benchmark>', test_result(SANO, con_ns=False) + '</Benchmark>')
    rc, out = leer(arch('dos.xml', dos))
    caso('dos TestResult en el mismo archivo: SIN DATOS (2), uno por corrida', rc == 2, out)
    rc, out = leer(arch('nada.xml', xccdf([('a', 'high', 'notselected'), ('b', 'low', 'notselected')])))
    caso('ninguna regla evaluada (todas notselected): SIN DATOS (2)', rc == 2, out)
    rc, out = leer(arch('error.xml', xccdf(SANO + [('fallo_eval', 'medium', 'error'), ('raro', 'low', 'unknown')])))
    caso('reglas con error o unknown: SIN DATOS (2) y dice cuantas', rc == 2 and '2' in out and 'error' in out, out)
    rc, out = leer(arch('error-alta.xml', xccdf(FALLA_ALTA + [('fallo_eval', 'medium', 'error')])))
    caso('una falla alta y reglas con error a la vez: sale 1 y dice SIN DATOS', rc == 1 and 'SIN DATOS' in out, out)
    rc, out = leer(arch('viejo.xml', xccdf(SANO, dias=30)))
    caso('un resultado de hace 30 dias (tope 7): SIN DATOS (2)', rc == 2 and 'dias' in out, out)
    rc, out = leer(os.path.join(tmp, 'viejo.xml'), '--max-dias', '0')
    caso('con --max-dias 0 se lee un resultado viejo a proposito', rc == 0, out)
    rc, out = leer(arch('sinfin.xml', xccdf(SANO, con_fin=False)))
    caso('un resultado sin end-time: SIN DATOS (2), no se sabe de cuando es', rc == 2 and 'end-time' in out, out)
    rc, out = leer(arch('fixed.xml', xccdf(SANO + [('arreglada', 'medium', 'fixed')])))
    caso('una regla en fixed (la corrida remedio): lo avisa', 'fixed' in out and 'remedi' in out, out)

    # --- evaluadas = solo pass + fail (auditoria de 5430c2e)
    for nombre, reglas, que in (
            ('todo-na.xml', [('a', 'high', 'notapplicable'), ('b', 'low', 'notapplicable')], 'notapplicable'),
            ('todo-nc.xml', [('a', 'high', 'notchecked'), ('b', 'low', 'informational')], 'notchecked e informational'),
            ('todo-unk.xml', [('a', 'high', 'unknown'), ('b', 'low', 'unknown')], 'unknown')):
        rc, out = leer(arch(nombre, xccdf(reglas)))
        caso('todas las reglas en %s (ninguna pass ni fail): SIN DATOS (2), nunca OK' % que, rc == 2 and 'SIN DATOS' in out, out)
    rc, out = leer(arch('un-unknown.xml', xccdf(SANO + [('raro', 'low', 'unknown')])))
    caso('pass y fail con una sola regla en unknown (sin error): SIN DATOS (2)', rc == 2 and 'unknown' in out, out)
    muchas_na =[('p1', 'high', 'pass')] + [('na%d' % i, 'low', 'notapplicable') for i in range(9)]
    rc, out = leer(arch('muchas-na.xml', xccdf(muchas_na)))
    caso('notapplicable por encima del umbral (90%% > 50%%): lo avisa', rc == 0 and 'notapplicable' in out and 'Aviso' in out, out)
    rc, out = leer(os.path.join(tmp, 'muchas-na.xml'), '--umbral-na', '95')
    caso('con --umbral-na 95 el mismo resultado no avisa', rc == 0 and 'Aviso' not in out, out)
    rc, out = leer(sano)
    caso('un resultado normal no avisa por notapplicable', 'Aviso' not in out, out)

    # --- bajas de la auditoria
    rc, out = leer(arch('futuro.xml', xccdf(SANO, dias=-3)))
    caso('un end-time de dentro de 3 dias: SIN DATOS (2), el reloj o el archivo estan mal', rc == 2 and 'futuro' in out, out)
    rc, out = leer(arch('futuro-chico.xml', xccdf(SANO, dias=-0.2)))
    caso('un end-time unas horas adelante (zona horaria): se acepta', rc == 0, out)
    rc, out = leer(sano, '--max-dias', '-1')
    caso('--max-dias negativo: se rechaza, no sale OK', rc == 2 and ' -- OK' not in out, out)
    rc, out = leer(arch('sin-perfil.xml', xccdf(SANO, perfil=None)))
    caso('un resultado sin <profile>: SIN DATOS (2), no se sabe contra que linea base', rc == 2 and 'perfil' in out, out)
    largo = 'r' * 300
    rc, out = leer(arch('largo.xml', xccdf(SANO + [(largo, 'high', 'fail')])), '--json')
    d = como_json(out)
    caso('el id de una regla se corta a 120 caracteres', rc == 1 and d.get('hallazgos') and all(len(h['regla']) <= 120 for h in d['hallazgos']), out[:300])

    # --- lo que viene del servidor es dato
    sucio = xccdf(SANO + [('malo&#155;[2J&#10;inyectado -- OK', 'high', 'fail')])
    rc, out = leer(arch('sucio.xml', sucio))
    caso('caracteres de control en el resultado (CSI, salto de linea): no llegan a la salida',
         rc == 1 and chr(155) not in out and not any(l.startswith('inyectado') for l in out.splitlines()), repr(out[:300]))

    with open(SCRIPT, 'rb') if os.path.isfile(SCRIPT) else io.BytesIO(b'\xff') as h:
        caso('leer-openscap.py es ASCII puro', all(b < 128 for b in h.read()))

    shutil.rmtree(tmp, ignore_errors=True)
    fallas = [n for n, ok, _ in ESPERADOS if not ok]
    print()
    print('%s -- %d casos, %d fallas' % ('FALLA' if fallas else 'OK', len(ESPERADOS), len(fallas)))
    return 1 if fallas else 0


if __name__ == '__main__':
    sys.exit(main())
