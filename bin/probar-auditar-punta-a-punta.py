#!/usr/bin/env python3
"""Prueba del modo "Tarea de prueba de punta a punta" de bin/auditar-tarea.py. SIN RED.

    python bin/probar-auditar-punta-a-punta.py

Sale 0 si todos los casos dan lo esperado, 1 si alguno no.

Las Tareas son SINTETICAS (reglas RN-PRU-nn y un indice falso; datos de prueba XYZ-001 en una
ficha falsa): no se copia ninguna tarjeta real al repo. Los titulos de las secciones salen del
mismo esqueleto que lee el script (plantillas/tarea-punta-a-punta.md).

Cubre: el criterio unico (titulo + etiqueta punta-a-punta, o Actividad Testing en un tablero que la declara), la Tarea completa sin hallazgos, el dato
sin valores, el dato que no esta en la ficha, el resultado vago con y sin su marca declarada, la
marca sin declarar, el test sin regla, el dato a definir (con y sin su P-nnn
declarado), el href o el style que no cuentan como literal, el test sin la forma Dado/Cuando/Entonces, el Ambiente,
la Carga base y la Definicion de terminado con MR. Del post-mortem: el aviso declarado
que no perdona la regla ni un dato inexistente, el literal vacio, el Ambiente que niega el desplegado, el
MR con plurales y negaciones, el titulo parecido y la forma de punta a punta sin parametros.
ASCII puro.
"""

import importlib.util
import os
import re
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
spec = importlib.util.spec_from_file_location("at", os.path.join(AQUI, "auditar-tarea.py"))
at = importlib.util.module_from_spec(spec)
spec.loader.exec_module(at)

from auditoria import tarea, texto  # noqa: E402

W = chr(0x26a0)
AB, CE = chr(0xab), chr(0xbb)
PUNTO = chr(0xb7)
ESQ = tarea.esqueleto_punta_a_punta()
TIT = {tarea.clave_titulo(t).split(' ')[0]: t for t in ESQ}
INDICE = {'RN-PRU-01': 'x.md', 'DEC-011': 'x.md'}
FICHA = ['XYZ-001', 'XYZ-002']
TITULO = 'Prueba de punta a punta: reservar un turno'


def lit(s):
    return AB + s + CE


def test(dado, cuando, entonces, regla='<i>[RN-PRU-01]</i>', extra=''):
    return '<li>Dado %s %s Cuando %s %s Entonces %s %s%s</li>' % (dado, PUNTO, cuando, PUNTO,
                                                                    entonces, regla, extra)


BIEN = [test('<b>XYZ-001</b>', 'el operador presiona ' + lit('Reservar'),
             'se ve ' + lit('Turno reservado'))]


def armar(tests=None, datos=None, ambiente=None, carga=None, dod=None, dac=None, quitar=(),
          material=None):
    s = {
        'objetivo': '<p>Probar el flujo de la Historia #100001.</p>',
        'que': ('<ul><li><b>Historia:</b> #100001</li></ul><table><tr><th>Escenario de la '
                'Historia #100001</th><th>Que parte prueba</th><th>Tests que lo verifican</th>'
                '</tr><tr><td>Reservar un turno</td><td>La union</td><td>%s</td></tr></table>'
                % ', '.join(str(i + 1) for i in range(len(tests or BIEN)))),
        'ambiente': ambiente if ambiente is not None else
        '<p>Corre en local y en el desplegado <i>[DEC-011]</i>.</p>',
        'datos': datos if datos is not None else
        ('<p>De la ficha <a href="https://x/datos-de-prueba.md">datos-de-prueba.md</a>.</p>'
         '<ul><li><b>XYZ-001</b>: documento <code>1-2-3</code> - nombre ' + lit('PRUEBA, UNO') +
         '</li></ul>'),
        'carga': carga if carga is not None else '<p>Una reserva libre el lunes a las 10.</p>',
        'tests': '<ol>' + ''.join(tests or BIEN) + '</ol>',
        'material': material if material is not None else
        '<ul><li><b>Maqueta:</b> Alta &middot; Version: v1.2 &middot; '
        '<a href="https://git.example/entregables/disenos/alta.html">entregables/disenos/alta.html</a></li></ul>',
        'definicion': dod if dod is not None else
        '<ul><li>La evidencia adjunta y el comentario en la tarjeta <i>[DEC-011]</i>.</li></ul>',
        'datos a': dac if dac is not None else '<p>Ninguno.</p>',
    }
    claves = ['objetivo', 'que', 'ambiente', 'datos', 'carga', 'tests', 'material',
              'definicion', 'datos a']
    partes = []
    for k, t in zip(claves, ESQ):
        if k in quitar:
            continue
        partes.append('<h3>%s</h3>%s' % (t, s[k]))
    return '\n<hr>\n'.join(partes)


def correr(html, titulo=TITULO, actividad=None, etiquetas='punta-a-punta', formato=None, criterios=None):
    esq = tarea.esqueleto_punta_a_punta()
    return at.auditar(html, 'prueba.html', criterios, None, None, INDICE, tarea.esqueleto(), None,
                      titulo, actividad, esq, None, FICHA, None, etiquetas, formato)


def armar_md(tests=None, datos=None, quitar=(), id_historia='100001', dac=None):
    """La misma Tarea de armar(), con la Descripcion en Markdown (tablero local, GitLab Issues, otros)."""
    n_tests = len(tests) if tests is not None else 1
    lineas_tests = tests if tests is not None else [
        'Dado **XYZ-001** %s Cuando el operador presiona %s %s Entonces se ve %s *[RN-PRU-01]*'
        % (PUNTO, lit('Reservar'), PUNTO, lit('Turno reservado'))]
    s = {
        'objetivo': 'Probar el flujo de la Historia #%s.' % id_historia,
        'que': ('- **Historia:** #%s\n\n| Escenario de la Historia #%s | Que parte prueba | Tests que lo verifican |\n'
                '|---|---|---|\n| Reservar un turno | La union | %s |'
                % (id_historia, id_historia, ', '.join(str(i + 1) for i in range(n_tests)))),
        'ambiente': 'Corre en local y en el desplegado *[DEC-011]*.',
        'datos': datos if datos is not None else
        ('De la ficha [datos-de-prueba.md](https://x/datos-de-prueba.md).\n\n'
         '- **XYZ-001**: documento `1-2-3` - nombre ' + lit('PRUEBA, UNO')),
        'carga': 'Una reserva libre el lunes a las 10.',
        'tests': '\n'.join('%d. %s' % (i + 1, t) for i, t in enumerate(lineas_tests)),
        'material': '- **Maqueta:** Alta ' + PUNTO + ' Version: v1.2 ' + PUNTO +
        ' [alta.html](https://git.example/entregables/disenos/alta.html)',
        'definicion': '- La evidencia adjunta y el comentario en la tarjeta *[DEC-011]*.',
        'datos a': dac if dac is not None else 'Ninguno.',
    }
    claves = ['objetivo', 'que', 'ambiente', 'datos', 'carga', 'tests', 'material',
              'definicion', 'datos a']
    return '\n\n---\n\n'.join('### %s\n\n%s' % (t, s[k]) for k, t in zip(claves, ESQ) if k not in quitar)


def hay(r, nivel, chequeo, texto=''):
    """El reporte tiene un renglon de ese nivel y chequeo, con texto en el detalle."""
    return any(n == nivel and c == chequeo and texto in d + ' ' + e for n, c, d, e in r.renglones)


CASOS = []


def caso(nombre):
    def deco(f):
        CASOS.append((nombre, f))
        return f
    return deco


@caso('criterio: titulo + etiqueta punta-a-punta, con y sin prefijo de modulo; sin campos de ningun tablero')
def _c1():
    return (tarea.es_punta_a_punta(TITULO, None, ['punta-a-punta']) and
            tarea.es_punta_a_punta('Alta de turnos - Prueba de punta a punta: reservar', etiquetas='reservas, Punta a punta')
            and tarea.es_punta_a_punta(TITULO, etiquetas=['tema', 'PUNTA-A-PUNTA'])
            and not tarea.es_punta_a_punta(TITULO, 'Development', ['reservas'])
            and not tarea.es_punta_a_punta('Front: reservar un turno (back y front juntos)', None, ['punta-a-punta'])
            and not tarea.es_punta_a_punta(TITULO, None, None)
            and not tarea.es_punta_a_punta(TITULO, None, 'punta-a-punta-no'))


@caso('criterio: un tablero con campo de actividad lo puede declarar: Actividad Testing reemplaza a la etiqueta')
def _c1b():
    return (tarea.es_punta_a_punta(TITULO, 'Testing') and tarea.es_punta_a_punta(TITULO, 'testing', [])
            and not tarea.es_punta_a_punta('Front: reservar', 'Testing'))


@caso('Tarea completa con Actividad Testing y sin etiqueta (tablero con ese campo): se audita en modo punta a punta')
def _c1c():
    r = correr(armar(), actividad='Testing', etiquetas=None)
    return hay(r, 'OK', 'E2E-0') and not hay(r, 'NO_AUDITABLE', 'E2E-0')


@caso('Tarea completa: sin hallazgos')
def _c2():
    r = correr(armar())
    return (not any(n == 'HALLAZGO' for n, _c, _d, _e in r.renglones) and hay(r, 'OK', 'E2E-0')
            and hay(r, 'OK', 'E2E-4') and hay(r, 'OK', 'E2E-2') and hay(r, 'OK', '2b-1'))


@caso('dato sin sus valores en "Datos de prueba": E2E-2')
def _c3():
    r = correr(armar(datos='<p><a href="https://x/datos-de-prueba.md">ficha</a></p>'
                           '<ul><li><b>XYZ-001</b></li></ul>'))
    return hay(r, 'HALLAZGO', 'E2E-2', 'XYZ-001 sin sus valores')


@caso('dato que no esta en la ficha: E2E-4')
def _c4():
    r = correr(armar(tests=[test('<b>XYZ-009</b>', 'reserva', 'se ve ' + lit('Turno reservado'))]))
    return hay(r, 'HALLAZGO', 'E2E-4', 'XYZ-009 no esta en la ficha')


@caso('"Datos de prueba" sin enlace a la ficha: E2E-2')
def _c5():
    r = correr(armar(datos='<ul><li><b>XYZ-001</b>: <code>1-2-3</code></li></ul>'))
    return hay(r, 'HALLAZGO', 'E2E-2', 'no enlaza la ficha')


@caso('resultado vago sin marca: E2E-4')
def _c6():
    r = correr(armar(tests=[test('<b>XYZ-001</b>', 'guarda', 'la pantalla confirma el guardado')]))
    return (hay(r, 'HALLAZGO', 'E2E-4', 'resultado vago') and
            hay(r, 'HALLAZGO', 'E2E-4', 'resultado literal'))


@caso('resultado vago con su marca declarada: aviso, queda test.fixme')
def _c7():
    t = test('<b>XYZ-001</b>', 'guarda', 'la pantalla confirma el guardado', extra=' (' + W +
             ' P-099)')
    r = correr(armar(tests=[t], dac='<ul><li>' + W + ' P-099: el texto del guardado. Bloquea el '
                                    'test 1.</li></ul>'))
    return (not hay(r, 'HALLAZGO', 'E2E-4') and hay(r, 'AVISO', 'E2E-4', 'test.fixme'))


@caso('marca en el test sin declarar en "Datos a confirmar": E2E-4')
def _c8():
    t = test('<b>XYZ-001</b>', 'reserva', 'se ve ' + lit('Turno reservado'), extra=' (' + W + ')')
    r = correr(armar(tests=[t]))
    return hay(r, 'HALLAZGO', 'E2E-4', 'ningun item de "Datos a confirmar"')


@caso('test sin regla: E2E-4')
def _c9():
    r = correr(armar(tests=[test('<b>XYZ-001</b>', 'reserva', 'se ve ' + lit('Turno reservado'),
                                 regla='')]))
    return hay(r, 'HALLAZGO', 'E2E-4', 'no cita ninguna regla')


@caso('test con la forma vieja (entrada -> resultado): E2E-4, y se mira el resto igual')
def _c10():
    t = '<li>reservar con XYZ-001 ' + chr(0x2192) + ' funciona bien <i>[RN-PRU-01]</i></li>'
    r = correr(armar(tests=[t]))
    return (hay(r, 'HALLAZGO', 'E2E-4', 'no tiene la forma') and
            hay(r, 'HALLAZGO', 'E2E-4', 'resultado vago'))


@caso('Dado sin dato concreto: E2E-4')
def _c11():
    r = correr(armar(tests=[test('un cliente cualquiera', 'reserva',
                                 'se ve ' + lit('Turno reservado'))]))
    return hay(r, 'HALLAZGO', 'E2E-4', 'no trae un dato de prueba concreto')


@caso('Ambiente que sólo dice local, o que condiciona el desplegado a que esté autorizado: OK (DEC-011); sin local: E2E-1')
def _c12():
    r = correr(armar(ambiente='<p>Corre en local.</p>'))
    r2 = correr(armar(ambiente='<p>Corre en local y, si hay un ambiente desplegado autorizado, en el desplegado.</p>'))
    r3 = correr(armar(ambiente='<p>Corre en el desplegado.</p>'))
    return (hay(r, 'OK', 'E2E-1', 'desplegado: solo') or hay(r, 'OK', 'E2E-1')) and not hay(r, 'HALLAZGO', 'E2E-1') and \
        hay(r2, 'OK', 'E2E-1') and hay(r3, 'HALLAZGO', 'E2E-1', 'local')


@caso('sin la seccion Ambiente: E2E-1 y 2b-1')
def _c13():
    r = correr(armar(quitar=('ambiente',)))
    return hay(r, 'HALLAZGO', 'E2E-1') and hay(r, 'HALLAZGO', '2b-1', 'Ambiente')


@caso('Carga base vacia: E2E-3')
def _c14():
    r = correr(armar(carga='<p>...</p>'))
    return hay(r, 'HALLAZGO', 'E2E-3', 'vacia')


@caso('Definicion de terminado con MR: E2E-5')
def _c15():
    r = correr(armar(dod='<ul><li>MR enlazado a la Historia #100001.</li></ul>'))
    return (hay(r, 'HALLAZGO', 'E2E-5', 'pide un MR') and
            hay(r, 'HALLAZGO', 'E2E-5', 'no pide la evidencia'))


@caso('titulo de punta a punta sin la etiqueta (y con otra Actividad): no se usa el modo, y se avisa')
def _c16():
    r = correr(armar(), actividad='Development', etiquetas=None)
    r2 = correr(armar(), actividad=None, etiquetas='reservas')
    return (hay(r, 'NO_AUDITABLE', 'E2E-0', 'etiqueta punta-a-punta') and not hay(r, 'OK', 'E2E-0')
            and hay(r2, 'NO_AUDITABLE', 'E2E-0') and not hay(r2, 'OK', 'E2E-0'))


@caso('Tarea de desarrollo (otro titulo): el modo no se usa')
def _c17():
    r = correr(armar(), titulo='Front: reservar un turno')
    return not hay(r, 'OK', 'E2E-0') and not hay(r, 'NO_AUDITABLE', 'E2E-0')


@caso('ids_dato no toma reglas ni decisiones')
def _c18():
    return tarea.ids_dato('CLI-001 [RN-RES-035] [DEC-011] P-046 CB-001') == ['CLI-001', 'CB-001']


# --- primera revision: lo que un aviso declarado no perdona ---------------------------
FICHA_LINK = '<a href="https://x/datos-de-prueba.md">ficha</a>'
PRE = '<li><b>XYZ-002</b>: ' + W + ' P-048, el back no tiene responsables de prueba</li>'


@caso('dato a definir con su P-nnn declarado: aviso, no hallazgo')
def _c19():
    t = test('<b>XYZ-002</b>', 'guarda', 'se ve ' + lit('Guardado'), extra=' (' + W + ' P-048)')
    r = correr(armar(tests=[t], datos='<p>' + FICHA_LINK + '</p><ul>' + PRE + '</ul>',
                     dac='<ul><li>' + W + ' P-048: responsables. Bloquea el test 1.</li></ul>'))
    return (not hay(r, 'HALLAZGO', 'E2E-2') and hay(r, 'AVISO', 'E2E-2', 'a definir')
            and not hay(r, 'HALLAZGO', 'E2E-4') and hay(r, 'AVISO', 'E2E-4', 'test.fixme'))


@caso('dato a definir sin su P-nnn en "Datos a confirmar": E2E-2')
def _c20():
    r = correr(armar(datos='<p>' + FICHA_LINK + '</p><ul>' + PRE + '</ul>'))
    return hay(r, 'HALLAZGO', 'E2E-2', 'no declara P-048')


@caso('un test que usa un dato a definir sin su marca: E2E-4')
def _c21():
    t = test('<b>XYZ-002</b>', 'guarda', 'se ve ' + lit('Guardado'))
    r = correr(armar(tests=[t], datos='<p>' + FICHA_LINK + '</p><ul>' + PRE + '</ul>',
                     dac='<ul><li>' + W + ' P-048: responsables. Bloquea el test 1.</li></ul>'))
    return hay(r, 'HALLAZGO', 'E2E-4', 'XYZ-002 esta a definir')


@caso('el href del enlace a la ficha no cuenta como valor: E2E-2')
def _c22():
    r = correr(armar(datos='<p>De la ficha <a href="https://x/datos-de-prueba.md">ficha</a>: se '
                           'usa XYZ-001.</p>'))
    return hay(r, 'HALLAZGO', 'E2E-2', 'XYZ-001 sin sus valores')


@caso('un style="..." no cuenta como literal del Entonces: E2E-4')
def _c23():
    t = test('<b>XYZ-001</b>', 'reserva', 'se ve <span style="color:red">el nombre del cliente</span>')
    r = correr(armar(tests=[t]))
    return hay(r, 'HALLAZGO', 'E2E-4', 'resultado literal')


@caso('un <code> vacio no cuenta como literal: E2E-4')
def _c24():
    r = correr(armar(tests=[test('<b>XYZ-001</b>', 'reserva', 'se ve <code></code>')]))
    return hay(r, 'HALLAZGO', 'E2E-4', 'resultado literal')


# --- los valores ganan, y el aviso se mira dato por dato ---------------------------------
DATO_DESPLEGADO = ('<li><b>XYZ-001</b>: nombre ' + lit('PRUEBA, UNO') + ' (en el desplegado ' + W +
            ' P-048)</li>')


@caso('dato con valores y una nota del desplegado con aviso: esta definido, el test corre')
def _c25():
    r = correr(armar(datos='<p>' + FICHA_LINK + '</p><ul>' + DATO_DESPLEGADO + '</ul>',
                     dac='<ul><li>' + W + ' P-048: datos del desplegado. No bloquea ningun test.</li></ul>'))
    return (not hay(r, 'HALLAZGO', 'E2E-4') and not hay(r, 'AVISO', 'E2E-4', 'test.fixme')
            and not hay(r, 'HALLAZGO', 'E2E-2'))


@caso('dos datos en un renglon, uno con valores y otro a definir: cada uno por su lado')
def _c26():
    li = ('<li><b>XYZ-001</b>: nombre ' + lit('PRUEBA, UNO') + ' ' + PUNTO + ' <b>XYZ-002</b>: ' +
          W + ' P-048</li>')
    t1 = test('<b>XYZ-001</b>', 'reserva', 'se ve ' + lit('Turno reservado'))
    t2 = test('<b>XYZ-002</b>', 'guarda', 'se ve ' + lit('Guardado'))
    r = correr(armar(tests=[t1, t2], datos='<p>' + FICHA_LINK + '</p><ul>' + li + '</ul>',
                     dac='<ul><li>' + W + ' P-048: responsables.</li></ul>'))
    return (hay(r, 'AVISO', 'E2E-2', 'XYZ-002 esta a definir')
            and hay(r, 'HALLAZGO', 'E2E-4', 'test 2') and not hay(r, 'HALLAZGO', 'E2E-4', 'test 1'))


# --- Post-mortem -------------------------------------------------------------------

DAC_099 = '<ul><li>' + W + ' P-099: el texto del guardado. Bloquea el test 1.</li></ul>'


@caso('pm: el aviso declarado NO perdona un test sin regla')
def _pm1():
    t = test('<b>XYZ-001</b>', 'guarda', 'la pantalla confirma el guardado', regla='',
             extra=' (' + W + ' P-099)')
    r = correr(armar(tests=[t], dac=DAC_099))
    return hay(r, 'HALLAZGO', 'E2E-4', 'no cita ninguna regla') and hay(r, 'HALLAZGO', 'E2E-4',
                                                                          'no perdona')


@caso('pm: el aviso declarado NO perdona un dato que no esta en la ficha')
def _pm2():
    t = test('<b>XYZ-007</b>', 'guarda', 'la pantalla confirma el guardado',
             extra=' (' + W + ' P-099)')
    r = correr(armar(tests=[t], dac=DAC_099))
    return hay(r, 'HALLAZGO', 'E2E-4', 'XYZ-007 no esta en la ficha')


@caso('pm: el aviso declarado SI perdona lo pendiente (el literal)')
def _pm3():
    t = test('<b>XYZ-001</b>', 'guarda', 'la pantalla confirma el guardado',
             extra=' (' + W + ' P-099)')
    r = correr(armar(tests=[t], dac=DAC_099))
    return not hay(r, 'HALLAZGO', 'E2E-4') and hay(r, 'AVISO', 'E2E-4', 'test.fixme')


@caso('pm: un literal que no verifica nada no cuenta')
def _pm4():
    t = test('<b>XYZ-001</b>', 'reserva', 'la pantalla se ve ' + lit('correcta'))
    r = correr(armar(tests=[t]))
    return hay(r, 'HALLAZGO', 'E2E-4', 'no verifica nada')


@caso('pm: Ambiente que niega el local da hallazgo; el que niega o condiciona el desplegado, no (DEC-011)')
def _pm5():
    r1 = correr(armar(ambiente='<p>Corre solo en local; no en el desplegado.</p>'))
    r2 = correr(armar(ambiente='<p>Corre en local, sin el desplegado.</p>'))
    r3 = correr(armar(ambiente='<p>Corre en local y en el desplegado; el cierre, solo con el desplegado.</p>'))
    malos = ('Corre en el desplegado; en local no.', 'local: no. Desplegado: si.',
             'Corre en el desplegado. En local todavia no corre.', 'Sin local: solo desplegado.')
    buenos = ('Corre en local y en el desplegado. El cierre se propone solo en el desplegado en verde.',
              'Sin datos reales: local y desplegado.', 'No en produccion: local y desplegado.',
              'Corre en local y en el desplegado, no en produccion.',
              'Corre en local; en el desplegado solo si esta autorizado (DEC-011).',
              'Corre en local; en el desplegado no corre, no hay uno autorizado.')
    return (hay(r1, 'OK', 'E2E-1') and hay(r2, 'OK', 'E2E-1') and hay(r3, 'OK', 'E2E-1')
            and all(hay(correr(armar(ambiente='<p>%s</p>' % x)), 'HALLAZGO', 'E2E-1', 'local')
                    for x in malos)
            and all(hay(correr(armar(ambiente='<p>%s</p>' % x)), 'OK', 'E2E-1') for x in buenos))


@caso('pm: la DoD con MRs, PR o pull request pide un MR; "no requiere MR" no')
def _pm6():
    def dod(txt):
        return correr(armar(dod='<ul><li>%s</li><li>La evidencia adjunta y el comentario en la '
                                'tarjeta <i>[DEC-011]</i>.</li></ul>' % txt))
    pide = all(hay(dod(x), 'HALLAZGO', 'E2E-5', 'pide un MR') for x in
               ('Los MRs mergeados.', 'PR enlazado a la Historia.', 'Un pull request aprobado.'))
    no_pide = all(not hay(dod(x), 'HALLAZGO', 'E2E-5', 'pide un MR') for x in
                  ('No requiere MR: la evidencia lo reemplaza.', 'Sin MR (DEC-011).',
                   'La evidencia en lugar del MR.', 'No se requiere un MR.', 'MR: no aplica.',
                   'No hace falta abrir un MR.', 'Ningun MR.', 'El MR no aplica.',
                   'La evidencia reemplaza al merge request.'))
    return pide and no_pide


@caso('pm: titulo que menciona punta a punta sin el criterio: hallazgo E2E-0')
def _pm7():
    r = correr(armar(), titulo='Pruebas de punta a punta: reservar un turno')
    r2 = correr(armar(), titulo='Prueba de punta a punta - reservar un turno')
    r3 = correr(armar(), titulo='Front: data-testid para las pruebas de punta a punta',
                actividad='Development')
    return (hay(r, 'HALLAZGO', 'E2E-0', 'menciona') and hay(r2, 'HALLAZGO', 'E2E-0', 'menciona')
            and not hay(r3, 'HALLAZGO', 'E2E-0'))


@caso('pm: forma de punta a punta sin --titulo ni --etiquetas: se avisa (no auditable)')
def _pm8():
    r = correr(armar(), titulo=None, actividad=None, etiquetas=None)
    return hay(r, 'NO_AUDITABLE', 'E2E-0', 'forma de una de punta a punta')


# --- negaciones ---------------------------------------------------------------
@caso('neg: un "sin" de un renglon de la DoD no niega el MR del renglon siguiente')
def _r1():
    r = correr(armar(dod='<ul><li>Los tests pasan en el desplegado sin dobles</li><li>MR aprobado por un '
                         'dev</li><li>La evidencia adjunta <i>[DEC-011]</i></li></ul>'))
    return hay(r, 'HALLAZGO', 'E2E-5', 'pide un MR')


@caso('neg: "en local y en el desplegado sin mocks" afirma local y desplegado')
def _r2a():
    r = correr(armar(ambiente='<p>Corre en local y en el desplegado sin mocks <i>[DEC-011]</i>.</p>'))
    return hay(r, 'OK', 'E2E-1') and not hay(r, 'HALLAZGO', 'E2E-1')


@caso('neg: "se abre un MR sin conflictos" pide un MR')
def _r2b():
    r = correr(armar(dod='<ul><li>Se abre un MR sin conflictos.</li><li>La evidencia adjunta '
                         '<i>[DEC-011]</i>.</li></ul>'))
    return hay(r, 'HALLAZGO', 'E2E-5', 'pide un MR')


@caso('neg: las negaciones de siempre siguen negando ("sin MR", "MR: no aplica", "no corre en '
      'desplegado")')
def _r2c():
    r1 = correr(armar(dod='<ul><li>Sin MR: la evidencia adjunta lo reemplaza <i>[DEC-011]</i>.'
                          '</li></ul>'))
    r2 = correr(armar(dod='<ul><li>MR: no aplica.</li><li>La evidencia adjunta <i>[DEC-011]</i>.'
                          '</li></ul>'))
    r3 = correr(armar(ambiente='<p>Corre en local; no corre en el desplegado.</p>'))
    return (not hay(r1, 'HALLAZGO', 'E2E-5', 'pide un MR') and
            not hay(r2, 'HALLAZGO', 'E2E-5', 'pide un MR') and not hay(r3, 'HALLAZGO', 'E2E-1'))


# --- Descripcion en Markdown (tablero local, GitLab Issues y otros) -----------------------
def limpia(r):
    """Sin SIN DATOS y sin HALLAZGO (el NO_AUDITABLE de "sin --historia" es el de siempre)."""
    return r.codigo() != 2 and not any(n == 'HALLAZGO' for n, _c, _d, _e in r.renglones)


def _niveles(r):
    return sorted((n, c) for n, c, _d, _e in r.renglones)


@caso('md: la Tarea completa en Markdown (--formato markdown): sin hallazgos y sin SIN DATOS por el formato')
def _m1():
    r = correr(armar_md(), formato='markdown')
    return (limpia(r) and hay(r, 'OK', 'E2E-0') and hay(r, 'OK', 'E2E-4') and hay(r, 'OK', 'E2E-2')
            and r.datos.get('formato') == 'markdown')


@caso('md: sin --formato se detecta el Markdown ("###") y el html ("<h3>") sin ambiguedad')
def _m2():
    rm, rh = correr(armar_md()), correr(armar())
    return (limpia(rm) and rm.datos.get('formato') == 'markdown' and
            limpia(rh) and rh.datos.get('formato') == 'html')


@caso('md: los mismos chequeos dan lo mismo sobre las dos formas (menos 2b-9, que en Markdown no aplica)')
def _m3():
    rm, rh = correr(armar_md(), formato='markdown'), correr(armar(), formato='html')
    quitar = lambda r: [x for x in _niveles(r) if x[1] != '2b-9']  # noqa: E731
    return quitar(rm) == quitar(rh)


@caso('md: ch_markdown no marca "**", "- " ni "|" cuando el formato es Markdown, y los marca en html')
def _m4():
    r = correr(armar_md(), formato='markdown')
    malo = correr(armar().replace('<p>Probar', '<p>**Probar** '), formato='html')
    return hay(r, 'OK', '2b-9') and not hay(r, 'HALLAZGO', '2b-9') and hay(malo, 'HALLAZGO', '2b-9')


@caso('md: el formato ambiguo (las dos formas) o sin secciones da SIN DATOS y pide --formato')
def _m5():
    mezcla = armar_md() + '\n<h3>Otra</h3><p>x</p>'
    r1, r2 = correr(mezcla), correr('Una Tarea sin secciones, solo prosa.')
    r3 = correr(mezcla, formato='markdown')
    return (r1.codigo() == 2 and '--formato' in (r1.sin_datos or '') and r2.codigo() == 2 and
            '--formato' in (r2.sin_datos or '') and r3.codigo() != 2)


@caso('md: un test sin regla, un dato fuera de la ficha y un resultado vago dan sus HALLAZGO en Markdown')
def _m6():
    sin_regla = correr(armar_md(tests=['Dado **XYZ-001** ' + PUNTO + ' Cuando reserva ' + PUNTO + ' Entonces se ve ' +
                                       lit('Turno reservado')]), formato='markdown')
    fuera = correr(armar_md(tests=['Dado **XYZ-009** ' + PUNTO + ' Cuando reserva ' + PUNTO + ' Entonces se ve ' +
                                   lit('Turno reservado') + ' *[RN-PRU-01]*']), formato='markdown')
    vago = correr(armar_md(tests=['Dado **XYZ-001** ' + PUNTO + ' Cuando guarda ' + PUNTO +
                                  ' Entonces la pantalla confirma el guardado *[RN-PRU-01]*']), formato='markdown')
    return (hay(sin_regla, 'HALLAZGO', 'E2E-4', 'no cita ninguna regla') and
            hay(fuera, 'HALLAZGO', 'E2E-4', 'XYZ-009 no esta en la ficha') and
            hay(vago, 'HALLAZGO', 'E2E-4', 'resultado vago'))


@caso('md: el dato sin valores y la falta de una seccion dan HALLAZGO en Markdown')
def _m7():
    r1 = correr(armar_md(datos='De la ficha [f](https://x/datos-de-prueba.md).\n\n- **XYZ-001**'), formato='markdown')
    r2 = correr(armar_md(quitar=('carga',)), formato='markdown')
    return hay(r1, 'HALLAZGO', 'E2E-2', 'XYZ-001 sin sus valores') and any(
        n == 'HALLAZGO' and c.startswith('2b-1') for n, c, _d, _e in r2.renglones)


@caso('md: ids de tarjeta cortos (#12, el del tablero local o GitLab) se reconocen en la tabla y en las Historias')
def _m8():
    r = correr(armar_md(id_historia='12'), formato='markdown',
               criterios='Escenario: Reservar un turno\nDado un cliente\nCuando reserva\nEntonces se ve algo\n')
    return (hay(r, 'OK', 'E2E-0') and r.datos.get('filas_sdd') == 1 and r.datos.get('escenarios_padre') == 1 and
            not hay(r, 'HALLAZGO', '2b-5'))


@caso('md: los Criterios de la Historia en Markdown (vallas, negritas, viñetas) se leen como Escenarios')
def _m9():
    crit = ('### Criterios\n\n```gherkin\n**Escenario:** Reservar un turno\n- Dado un cliente\n- Cuando reserva\n'
            '- Entonces se ve algo\n```\n')
    r = correr(armar_md(id_historia='12'), formato='markdown', criterios=crit)
    return r.datos.get('escenarios_padre') == 1


@caso('md: la plantilla trae el esqueleto en Markdown con las mismas secciones, en el mismo orden, que el de html')
def _m10():
    ruta = os.path.join(os.path.dirname(AQUI), 'tablero', 'plantillas', 'tarea-punta-a-punta.md')
    txt = open(ruta, encoding='utf-8').read().replace('\r\n', '\n')
    i = txt.find('```markdown')
    if i < 0:
        return False
    cuerpo = txt[i + 11:txt.find('```', i + 11)]
    titulos = [t.strip() for t in re.findall(r'^### (.+)$', cuerpo, re.M)]
    return [tarea.clave_titulo(t) for t in titulos] == [tarea.clave_titulo(t) for t in ESQ]


@caso('md: la CLI acepta --formato y rechaza un valor que no existe')
def _m11():
    import contextlib
    import io
    import shutil
    import tempfile
    d = tempfile.mkdtemp(prefix='aud-md-')
    try:
        ruta = os.path.join(d, 'tarea.md')
        with open(ruta, 'w', encoding='utf-8') as f:
            f.write(armar_md())
        mudo = io.StringIO()
        with contextlib.redirect_stdout(mudo), contextlib.redirect_stderr(mudo):
            ok = at.main([ruta, '--titulo', TITULO, '--etiquetas', 'punta-a-punta', '--formato', 'markdown', '--json'])
            try:
                malo = at.main([ruta, '--formato', 'rtf'])
            except SystemExit as e:
                malo = e.code
        return ok in (0, 1) and '"formato": "markdown"' in mudo.getvalue() and malo == 2
    finally:
        shutil.rmtree(d, ignore_errors=True)   # no deja un aud-md-* en %TEMP% en cada corrida


@caso('md: sin etiqueta ni titulo de punta a punta, una Tarea Markdown de otra forma se audita con la plantilla general')
def _m12():
    r = correr(armar_md(), titulo='Front: otra cosa', etiquetas=None, formato='markdown')
    return not hay(r, 'OK', 'E2E-0') and r.datos.get('formato') == 'markdown'


@caso('md: el cuerpo de una tarjeta del tablero local (con su "## Comentarios" al final) se audita como la Descripcion sola')
def _m13():
    solo = correr(armar_md(), formato='markdown')
    con = correr(armar_md() + '\n\n## Comentarios\n- 2026-12-14 (ia): **Evidencia** con **negrita**\n  | a | b |\n  - un item', formato='markdown')
    return _niveles(solo) == _niveles(con) and limpia(con)


@caso('html: los Criterios de la Historia con solo etiquetas en linea (<b>Escenario: ...</b>) se leen como HTML: 1 Escenario')
def _m14():
    crit = '<b>Escenario: Reservar un turno</b>\n<b>Dado</b> x\n<b>Cuando</b> y\n<b>Entonces</b> z'
    return (texto.detectar_formato(crit) == 'html' and correr(armar(), criterios=crit).datos.get('escenarios_padre') == 1)


@caso('html: "punto #1" en la prosa no es un id de tarjeta (los ids de HTML son de 5 a 7 cifras); #100001 si')
def _m15():
    r = correr(armar().replace('<p>Probar el flujo', '<p>En el punto #1 y el #2 de la lista. Probar el flujo'), formato='html')
    ids = [e for n, c, d, e in r.renglones if c == '2b-3' and '#ID' in d]
    return bool(ids) and all('#1' not in x.replace('#100001', '') and '#2' not in x for x in ids)


@caso('md: el encabezado propio "# #2 titulo" de una tarjeta local no cuenta como id citado, y #12 de la tabla si')
def _m16():
    r = correr('# #2 Prueba de punta a punta: reservar un turno\n\n' + armar_md(id_historia='12'), formato='markdown')
    ids = [e for n, c, d, e in r.renglones if c == '2b-3' and 'mencionados' in d]
    return bool(ids) and '#12' in ids[0] and '#2' not in ids[0].replace('#12', '')


@caso('md: un Markdown con HTML en linea (<a>, <code>) junto con los "###" es ambiguo sin --formato (SIN DATOS, documentado) y se audita con --formato markdown')
def _m17():
    md = armar_md().replace('Una reserva libre', 'Una <code>reserva</code> libre, ver <a href="https://x/y">la ficha</a>')
    return correr(md).codigo() == 2 and '--formato' in (correr(md).sin_datos or '') and limpia(correr(md, formato='markdown'))


def main():
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass
    malos = 0
    for nombre, f in CASOS:
        try:
            ok = bool(f())
        except Exception as e:  # un caso que explota es un caso que falla
            ok = False
            nombre += ' (%s: %s)' % (type(e).__name__, e)
        malos += not ok
        print(('  OK     ' if ok else '  FALLA  ') + nombre)
    print()
    print(('OK -- ' if not malos else 'FALLA -- ') + '%d de %d casos dieron lo esperado.'
          % (len(CASOS) - malos, len(CASOS)))
    return 1 if malos else 0


if __name__ == '__main__':
    sys.exit(main())
