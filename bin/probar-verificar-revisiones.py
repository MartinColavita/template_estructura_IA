#!/usr/bin/env python3
"""Prueba de bin/verificar-revisiones.py sobre un registro de mejoras y una carpeta de revisiones de mentira.
Se corre:  python -B bin/probar-verificar-revisiones.py   -> OK o FALLA, con el detalle de cada caso.

Se escribio ANTES que el script (se vio en rojo: el script no existia), y cada correccion de la auditoria entro
primero como caso aca. Cada caso fija una regla del control: la auditoria con veredicto en el Estado de cada mejora
aplicada desde la fecha de corte, que esa mejora este en un lote, y el postmortem de cada lote cerrado. Lo anterior
a la fecha de corte no se exige. Los datos son de mentira: ni personas ni secretos."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _prueba  # noqa: E402  -- M-085: el primer caso lanza `python -I`; el resto corre en este proceso

AQUI = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(AQUI, 'verificar-revisiones.py')
ESPERADOS = []

# Tildes y el punto medio por codigo: el archivo queda en ASCII y los fixtures se parecen al registro real.
A_, E_, I_, O_, NN, PM = chr(0xe1), chr(0xe9), chr(0xed), chr(0xf3), chr(0xf1), ' ' + chr(0xb7) + ' '

CABECERA = ('| # | Fecha | Se' + NN + 'al (fuente) | Qu' + E_ + ' cambiar (archivo) | Por qu' + E_ + ' | Impacto | Estado |\n'
            '|---|---|---|---|---|---|---|\n')
HISTORICA = ('| M-002 | 2026-10-30 | Revision | Una skill | Porque | Conteos | aceptada' + PM + 'aplicada 2026-11-02 (fusion) |\n'
             '| M-008 | 2026-10-30 | Auditor' + I_ + 'a: algo | Borrar | Porque | Conteos | aplicada 2026-11-04: borrados |\n'
             '| M-010 | 2026-11-02 | Pedido | Medir | Porque | Ninguno | aceptada 2026-11-04: corre a los 60 dias |\n')
ABIERTA = '| M-090 | 2026-12-01 | Senal | Archivo | Porque | Impacto | propuesta |\n'
AUD_OK = 'aplicada 2026-12-03' + PM + 'auditada (OK)'


def caso(nombre, ok, detalle=''):
    ESPERADOS.append((nombre, ok, detalle))
    print('  %s %s%s' % ('ok  ' if ok else 'FALLA', nombre, ('  -- ' + detalle) if (detalle and not ok) else ''))


def correr(*args):
    if not os.path.isfile(SCRIPT):
        return 99, 'no existe ' + SCRIPT
    rc, o, e = _prueba.lanzar(SCRIPT, args, env=None)
    return rc, o + e


def fila(mid, fecha, estado, senal='Senal'):
    return '| %s | %s | %s | Archivo | Porque | Impacto | %s |\n' % (mid, fecha, senal, estado)


def premortem(ids):
    return ('---\nid: premortem-lote\ntipo: revision\nmejoras: [%s]\n---\n\n# Premortem\n\nImaginemos que fracaso.\n'
            % ', '.join(ids))


def postmortem(ids, auditorias=True):
    cuerpo = '---\nid: postmortem-lote\ntipo: revision\nmejoras: [%s]\n---\n\n# Postmortem\n\n' % ', '.join(ids)
    cuerpo += 'Se aplicaron %s.\n\n## Auditor' % ', '.join(ids) + I_ + 'as hechas\n\n'
    if auditorias:
        cuerpo += ('| Qu' + E_ + ' se audit' + O_ + ' | Qui' + E_ + 'n | Veredicto |\n|---|---|---|\n'
                   '| %s | otro agente, contexto limpio | HALLAZGO, corregido y re-auditado OK |\n' % ids[0])
    else:
        cuerpo += 'Todavia no se hizo ninguna.\n'
    return cuerpo


class Escenario(object):
    """Un directorio temporal con mejoras.md y revisiones/. Con lote=True, un premortem abierto 'base' (con M-090,
    que esta propuesta) agrupa todas las filas nuevas: asi los casos de auditoria no chocan con la regla del lote."""

    def __init__(self, filas='', con_revisiones=True, cabecera=CABECERA, lote=True):
        self.tmp = tempfile.mkdtemp(prefix='probar-rev-')
        self.mejoras = os.path.join(self.tmp, 'mejoras.md')
        self.rev = os.path.join(self.tmp, 'revisiones')
        with open(self.mejoras, 'w', encoding='utf-8') as h:
            h.write('---\nid: mejoras\n---\n\n# Registro\n\n' + cabecera + HISTORICA + filas + ABIERTA)
        if con_revisiones:
            os.mkdir(self.rev)
            self.escribir('index.md', '---\nid: revisiones\n---\n# Revisiones\nEjemplo: M-nnn\n')
            self.escribir('molde-premortem.md', '---\nmejoras: [M-nnn]\n---\n# Premortem <tema>\n')
            self.escribir('molde-postmortem.md', '---\nmejoras: [M-nnn]\n---\n# Postmortem\n## Auditorias hechas\n'
                                                 '| Que | Quien | Veredicto |\n|---|---|---|\n| <que> | <agente> | <OK> |\n')
            if lote:
                ids = [l.split('|')[1].strip() for l in filas.splitlines() if l.startswith('| M-')]
                self.escribir('2026-12-01-premortem-base.md', premortem(ids + ['M-090']))

    def escribir(self, nombre, texto, bom=False):
        with open(os.path.join(self.rev, nombre), 'w', encoding='utf-8-sig' if bom else 'utf-8') as h:
            h.write(texto)

    def correr(self, *extra):
        return correr('--mejoras', self.mejoras, '--revisiones', self.rev, *extra)

    def borrar(self):
        shutil.rmtree(self.tmp, ignore_errors=True)


def una(nombre, filas, esperado, contiene='M-014', extra=(), **kw):
    """Un escenario de una sola corrida."""
    e = Escenario(filas, **kw)
    rc, out = e.correr(*extra)
    caso(nombre, rc == esperado and (contiene is None or contiene in out), out[:500])
    e.borrar()


def main():
    print('== verificar-revisiones')
    rc, out = correr('--mejoras', os.path.join(tempfile.gettempdir(), 'no-existe-mejoras-xyz.md'))
    caso('sin mejoras.md: SIN DATOS (2)', rc == 2 and 'SIN DATOS' in out, out[:300])

    una('solo historia anterior al corte: OK (0), no se reescribe la historia', '', 0, contiene='OK')

    print('-- la auditoria en el Estado')
    una('aplicada desde el corte sin auditoria: HALLAZGO (1)', fila('M-014', '2026-12-02', 'aceptada' + PM + 'aplicada 2026-12-03 (commit abc)'), 1)
    una('aplicada justo el dia del corte: ya se exige (1)', fila('M-014', '2026-11-30', 'aplicada 2026-12-01'), 1)
    una('aplicada y "auditada (OK)": OK (0)', fila('M-014', '2026-12-02', AUD_OK), 0, contiene=None)
    una('"revision independiente (OK)" tambien cuenta: OK (0)',
        fila('M-014', '2026-12-02', 'aplicada 2026-12-03' + PM + 'revisi' + O_ + 'n independiente (OK)'), 0, contiene=None)
    una('"auditada" sin veredicto entre parentesis: HALLAZGO (1)',
        fila('M-014', '2026-12-02', 'aplicada 2026-12-03, auditada por otro agente'), 1)
    una('"auditada (HALLAZGO ...) sin corregir": no es aprobada (1)',
        fila('M-014', '2026-12-02', 'aplicada 2026-12-03' + PM + 'auditada (HALLAZGO: 2 altos) sin corregir'), 1)
    una('"auditada (HALLAZGO ..., 1 corregido) sin corregir el otro": HALLAZGO (1)',
        fila('M-014', '2026-12-02', 'aplicada 2026-12-03' + PM + 'auditada (HALLAZGO: 2 altos, 1 corregido) sin corregir el otro'), 1)
    una('"auditada (HALLAZGO ..., corregidos)": OK (0)',
        fila('M-014', '2026-12-02', 'aplicada 2026-12-03' + PM + 'auditada (HALLAZGO: 2 altos, corregidos; re-auditada OK)'), 0, contiene=None)
    una('"auditada (SIN DATOS ...)": SIN DATOS (2), nunca OK',
        fila('M-014', '2026-12-02', 'aplicada 2026-12-03' + PM + 'auditada (SIN DATOS: no hubo otro agente)'), 2)
    una('"sin auditoria independiente" (modo de reserva): SIN DATOS (2)',
        fila('M-014', '2026-12-02', 'aplicada 2026-12-03' + PM + 'sin auditor' + I_ + 'a independiente'), 2)
    for neg in ('no auditada', 'sin auditar', 'no fue auditada (OK)', 'falta la revision independiente (OK)',
                'pendiente de revision independiente (OK)'):
        una('negada ("%s"): HALLAZGO (1)' % neg, fila('M-014', '2026-12-02', 'aplicada 2026-12-03, ' + neg), 1)
    una('la auditoria en otra columna no cuenta: HALLAZGO (1)', fila('M-014', '2026-12-02', 'aplicada 2026-12-03', senal='auditada (OK)'), 1)
    una('propuesta vieja aplicada despues del corte: se exige (1)', fila('M-014', '2026-11-20', 'aceptada 2026-11-21' + PM + 'aplicada 2026-12-02'), 1)
    una('nueva pero no aplicada: no se exige (0)', fila('M-014', '2026-12-05', 'propuesta'), 0, contiene=None)
    una('aplicada sin fecha en ningun lado: HALLAZGO (1)', fila('M-014', 'pronto', 'aplicada'), 1)
    una('--desde mueve el corte: OK (0)', fila('M-014', '2026-12-02', 'aplicada 2026-12-03'), 0, contiene=None, extra=('--desde', '2027-01-01'))

    print('-- el estado es el primer verbo de cada tramo')
    una('"rechazada: ya esta aplicada" es rechazada, no aplicada: OK (0)',
        fila('M-014', '2026-12-02', 'rechazada 2026-12-03: ya esta aplicada en otro lado'), 0, contiene=None)
    una('estado no reconocido ("terminada"): AVISO, sin exigir (0)', fila('M-014', '2026-12-02', 'terminada 2026-12-03'), 0, contiene='no reconocido')

    print('-- filas y tablas que no se pueden leer')
    una('fila mal formada: HALLAZGO (1)', '| M-014 | 2026-12-02 | aplicada 2026-12-03 |\n', 1, contiene='celdas', lote=False)
    una('primera celda "**M-014**": HALLAZGO (1), no se saltea', fila('**M-014**', '2026-12-02', 'propuesta'), 1, contiene='exactamente', lote=False)
    una('primera celda "M-014 (bis)": HALLAZGO (1)', fila('M-014 (bis)', '2026-12-02', 'propuesta'), 1, contiene='exactamente', lote=False)
    una('tabla sin columnas Fecha y Estado: SIN DATOS (2)', '', 2, contiene='SIN DATOS', cabecera='| Numero | Cuando | Texto |\n|---|---|---|\n')
    e = Escenario()
    with open(e.mejoras, 'w', encoding='utf-8') as h:
        h.write('---\nid: mejoras\n---\n\n# Registro\n\nTodavia sin tabla.\n')
    rc, out = e.correr()
    caso('registro sin ninguna tabla: SIN DATOS (2)', rc == 2 and 'SIN DATOS' in out, out[:400])
    with open(e.mejoras, 'w', encoding='utf-8') as h:
        h.write('# Registro\n\n' + CABECERA)
    rc, out = e.correr()
    caso('tabla con cabecera y 0 filas: SIN DATOS (2), no OK', rc == 2 and 'SIN DATOS' in out, out[:400])
    with open(e.mejoras, 'w', encoding='utf-8-sig') as h:
        h.write('---\nid: mejoras\n---\n\n' + CABECERA + fila('M-014', '2026-12-02', 'aplicada 2026-12-03'))
    rc, out = e.correr()
    caso('registro con BOM (utf-8-sig): se lee igual, HALLAZGO (1)', rc == 1 and 'M-014' in out, out[:400])
    e.borrar()
    una('sin carpeta revisiones/: SIN DATOS (2)', fila('M-014', '2026-12-02', AUD_OK), 2, contiene='revisiones', con_revisiones=False)
    una('sin revisiones/ pero con fila sin auditar: HALLAZGO gana (1)', fila('M-014', '2026-12-02', 'aplicada 2026-12-03'), 1, con_revisiones=False)

    print('-- lotes')
    una('aplicada y auditada fuera de todo lote: HALLAZGO (1)', fila('M-014', '2026-12-02', AUD_OK), 1, lote=False)
    e = Escenario(fila('M-014', '2026-12-02', AUD_OK), lote=False)
    e.escribir('2026-12-04-postmortem-suelto.md', postmortem(['M-014']))
    rc, out = e.correr()
    caso('postmortem sin premortem: AVISO, y su mejora cuenta como en un lote (0)', rc == 0 and 'AVISO' in out and 'suelto' in out, out[:400])
    e.borrar()

    cerradas = fila('M-014', '2026-12-02', AUD_OK) + fila('M-015', '2026-12-02', 'rechazada 2026-12-03: no hace falta')
    e = Escenario(cerradas, lote=False)
    e.escribir('2026-12-02-premortem-puerta.md', premortem(['M-014', 'M-015']))
    rc, out = e.correr()
    caso('lote cerrado sin postmortem: HALLAZGO (1)', rc == 1 and 'puerta' in out and 'postmortem' in out.lower(), out[:400])
    e.escribir('2026-12-04-postmortem-puerta.md', postmortem(['M-014', 'M-015']))
    rc, out = e.correr()
    caso('lote cerrado con su postmortem: OK (0)', rc == 0, out[:400])
    e.escribir('2026-12-04-postmortem-puerta.md', postmortem(['M-014']))
    rc, out = e.correr()
    caso('postmortem que no nombra una mejora del lote: HALLAZGO (1)', rc == 1 and 'M-015' in out, out[:400])
    e.escribir('2026-12-04-postmortem-puerta.md', postmortem(['M-014', 'M-015'], auditorias=False))
    rc, out = e.correr()
    caso('postmortem sin linea de auditoria con veredicto: HALLAZGO (1)', rc == 1 and 'auditor' in out.lower(), out[:400])
    e.escribir('2026-12-04-postmortem-puerta.md', postmortem(['M-014', 'M-015'], auditorias=False) + '- Ninguna todavia: OK\n')
    rc, out = e.correr()
    caso('"Ninguna todavia" no cuenta como auditoria: HALLAZGO (1)', rc == 1 and 'auditor' in out.lower(), out[:400])
    fuera = postmortem(['M-014', 'M-015'], auditorias=False).replace('## Auditor', '## Resultados (OK)\n\n- M-014: OK\n\n## Auditor')
    e.escribir('2026-12-04-postmortem-puerta.md', fuera)
    rc, out = e.correr()
    caso('veredicto fuera de la seccion de auditorias: no cuenta (1)', rc == 1 and 'auditor' in out.lower(), out[:400])
    e.escribir('2026-12-04-postmortem-puerta.md', postmortem(['M-014', 'M-015']) + '\n## Que se aprendio\n\n- <lo que cambia como se trabaja>\n')
    rc, out = e.correr()
    caso('postmortem copiado del molde sin llenar (<...>): HALLAZGO (1)', rc == 1 and 'llenar' in out, out[:400])
    e.escribir('2026-12-04-postmortem-puerta.md', postmortem(['M-014', 'M-015']) + '\nSe uso `<tema>` en el nombre.\n')
    rc, out = e.correr()
    caso('un <...> dentro de `codigo` no es un hueco del molde: OK (0)', rc == 0, out[:400])
    e.escribir('2026-12-04-postmortem-puerta.md', postmortem(['M-014', 'M-015']))
    os.rename(os.path.join(e.rev, '2026-12-04-postmortem-puerta.md'), os.path.join(e.rev, '2026-12-01-postmortem-puerta.md'))
    rc, out = e.correr()
    caso('postmortem con fecha anterior al premortem: HALLAZGO (1)', rc == 1 and 'puerta' in out, out[:400])
    e.borrar()

    e = Escenario(fila('M-014', '2026-12-02', AUD_OK) + fila('M-015', '2026-12-02', 'absorbida 2026-12-03 por M-014'), lote=False)
    e.escribir('2026-12-02-premortem-puerta.md', premortem(['M-014', 'M-015']))
    rc, out = e.correr()
    caso('"absorbida" es final: el lote cierra y pide postmortem (1)', rc == 1 and 'puerta' in out, out[:400])
    e.borrar()

    e = Escenario(fila('M-014', '2026-12-02', AUD_OK) + fila('M-015', '2026-12-02', 'aceptada'), lote=False)
    e.escribir('2026-12-02-premortem-puerta.md', premortem(['M-014', 'M-015']))
    rc, out = e.correr()
    caso('lote abierto (una mejora sin cerrar): no exige postmortem (0)', rc == 0, out[:400])
    e.borrar()

    e = Escenario(fila('M-014', '2026-12-02', AUD_OK) +
                  fila('M-015', '2026-12-02', 'aceptada 2026-12-02' + PM + 'en curso: 1/10 aplicado el 2026-12-03 con revision independiente'), lote=False)
    e.escribir('2026-12-02-premortem-puerta.md', premortem(['M-014', 'M-015']))
    rc, out = e.correr()
    caso('una mejora "en curso" deja el lote abierto (0)', rc == 0, out[:400])
    e.borrar()

    e = Escenario(fila('M-014', '2026-12-02', 'propuesta'), lote=False)
    e.escribir('2026-12-02-premortem-puerta.md', premortem(['M-014', 'M-099']))
    rc, out = e.correr()
    caso('premortem que nombra una mejora que no esta en el registro: HALLAZGO (1)', rc == 1 and 'M-099' in out, out[:400])
    e.escribir('2026-12-02-premortem-puerta.md', '---\nid: premortem\nmejoras:\n  - M-014\n  - M-099\n---\n# Premortem\n')
    rc, out = e.correr()
    caso('lista YAML en bloque: se lee (HALLAZGO por M-099)', rc == 1 and 'M-099' in out, out[:400])
    e.escribir('2026-12-02-premortem-puerta.md', premortem(['M-014', 'M-099']), bom=True)
    rc, out = e.correr()
    caso('premortem con BOM (utf-8-sig): se lee el frontmatter (HALLAZGO por M-099)', rc == 1 and 'M-099' in out, out[:400])
    e.escribir('2026-12-02-premortem-puerta.md', '---\nid: premortem\n---\n# Premortem sin lote\n')
    rc, out = e.correr()
    caso('premortem sin la lista de mejoras: HALLAZGO (1)', rc == 1 and 'puerta' in out, out[:400])
    e.borrar()

    print('-- el archivo de lo cerrado (M-089: historial/mejoras-archivo.md e historial/revisiones/)')
    def archivar(e, filas_archivo, revisiones_archivo=()):
        hist = os.path.join(e.tmp, 'historial')
        os.makedirs(os.path.join(hist, 'revisiones'), exist_ok=True)
        with open(os.path.join(hist, 'mejoras-archivo.md'), 'w', encoding='utf-8') as h:
            h.write('---\nid: mejoras-archivo\n---\n\n# Archivo\n\n' + CABECERA + filas_archivo)
        for nombre, texto in revisiones_archivo:
            with open(os.path.join(hist, 'revisiones', nombre), 'w', encoding='utf-8') as h:
                h.write(texto)

    e = Escenario()
    archivar(e, fila('M-014', '2026-12-02', 'aplicada 2026-12-03 (commit abc)'),
             [('2026-12-02-premortem-viejo.md', premortem(['M-014']))])
    rc, out = e.correr()
    caso('aplicada sin auditoria en el ARCHIVO: HALLAZGO (1)', rc == 1 and 'M-014' in out, out[:400])
    e.borrar()

    e = Escenario()
    archivar(e, fila('M-014', '2026-12-02', AUD_OK) + fila('M-015', '2026-12-02', 'rechazada 2026-12-03: no'),
             [('2026-12-02-premortem-viejo.md', premortem(['M-014', 'M-015']))])
    rc, out = e.correr()
    caso('lote ARCHIVADO cerrado sin su postmortem: HALLAZGO (1)', rc == 1 and 'viejo' in out and 'postmortem' in out.lower(), out[:400])
    archivar(e, fila('M-014', '2026-12-02', AUD_OK) + fila('M-015', '2026-12-02', 'rechazada 2026-12-03: no'),
             [('2026-12-04-postmortem-viejo.md', postmortem(['M-014', 'M-015']))])
    rc, out = e.correr()
    caso('lote ARCHIVADO con su postmortem archivado: OK (0)', rc == 0, out[:400])
    e.borrar()

    e = Escenario(fila('M-014', '2026-12-02', AUD_OK))
    archivar(e, fila('M-014', '2026-12-02', AUD_OK))
    rc, out = e.correr()
    caso('la misma M-nnn en el registro y en el archivo: HALLAZGO (1)', rc == 1 and 'M-014' in out and 'archivo' in out, out[:400])
    e.borrar()

    e = Escenario()
    archivar(e, '', [('2026-12-02-premortem-base.md', premortem(['M-090']))])
    rc, out = e.correr()
    caso('el mismo tema en revisiones/ y en el archivo: HALLAZGO (1)', rc == 1 and 'base' in out, out[:400])
    e.borrar()

    e = Escenario(fila('M-014', '2026-12-02', AUD_OK) + fila('M-014', '2026-12-02', 'propuesta'))
    rc, out = e.correr()
    caso('la misma M-nnn dos veces en un mismo registro: HALLAZGO (1)', rc == 1 and 'M-014' in out and 'dos veces' in out, out[:400])
    e.borrar()

    e = Escenario()
    with open(e.mejoras, 'a', encoding='utf-8') as h:
        h.write('\nLo cerrado, en [[mejoras-archivo]].\n')
    rc, out = e.correr()
    caso('mejoras.md enlaza al archivo y el archivo no esta: SIN DATOS (2)', rc == 2 and 'mejoras-archivo' in out, out[:400])
    e.borrar()

    print('-- otros')
    e = Escenario()
    e.escribir('notas-sueltas.md', '# algo\n')
    rc, out = e.correr()
    caso('archivo con nombre fuera de la convencion: AVISO, sigue OK (0)', rc == 0 and 'AVISO' in out and 'notas-sueltas' in out, out[:400])
    e.borrar()

    e = Escenario(fila('M-014', '2026-12-02', 'aplicada 2026-12-03'))
    rc, out = e.correr('--json')
    try:
        d = json.loads(out)
        ok = d.get('veredicto') == 'HALLAZGO' and any('M-014' in h for h in d.get('hallazgos', []))
    except ValueError:
        ok = False
    caso('--json: veredicto y hallazgos', ok, out[:400])
    e.borrar()

    e = Escenario(fila('M-014', '2026-12-02', 'propuesta'))
    os.mkdir(os.path.join(e.rev, '2026-12-02-premortem-roto.md'))
    rc, out = e.correr()
    caso('error inesperado al leer una revision: SIN DATOS (2), nunca OK', rc == 2 and 'SIN DATOS' in out, out[:400])
    e.borrar()

    tmp = tempfile.mkdtemp(prefix='probar-rev-')
    rc, out = correr('--mejoras', tmp, '--revisiones', tmp)
    caso('mejoras.md que no se puede leer: SIN DATOS (2), nunca OK', rc == 2, out[:300])
    shutil.rmtree(tmp, ignore_errors=True)

    rc, out = correr()
    caso('sobre el repo real: corre y da un veredicto (0/1/2)', rc in (0, 1, 2) and out.split(' ')[0] in ('OK', 'HALLAZGO', 'SIN'), out[:300])

    fallas = [n for n, ok, _ in ESPERADOS if not ok]
    print()
    print('%s -- %d de %d casos dieron lo esperado.' % ('OK' if not fallas else 'FALLA', len(ESPERADOS) - len(fallas), len(ESPERADOS)))
    return 1 if fallas else 0


if __name__ == '__main__':
    sys.exit(main())
