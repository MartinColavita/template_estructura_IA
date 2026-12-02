#!/usr/bin/env python3
"""Prueba de bin/cobertura-seguridad.py sobre modelos de amenazas y matrices de ASVS plantados.
Se corre:  python -B bin/probar-cobertura-seguridad.py   -> OK o FALLA, con el detalle de cada caso.
No usa la red. Los ids de ASVS de las pruebas son de forma valida, no se copia texto del estandar."""

import importlib.util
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
SCRIPT = os.path.join(AQUI, 'cobertura-seguridad.py')
ESPERADOS = []
I = chr(0xED)          # i con tilde, para probar encabezados con acentos sin salir de ASCII en este archivo

CAB_AMENAZAS = ('| ID | Elemento o flujo | Categor%sa | Qui%sn la ejecuta | Por qu%s frontera entra | Qu%s gana | Evidencia | Control |\n'
                '|---|---|---|---|---|---|---|---|\n') % (I, chr(0xE9), chr(0xE9), chr(0xE9))
CAB_RESPUESTAS = ('| Amenaza | Respuesta propuesta (mitigar - eliminar - transferir - aceptar) | Qui%sn decide (rol) | '
                  'Requisito que sale (y su ID de ASVS 5.0, si se conoce) | Test o Escenario | Ticket |\n'
                  '|---|---|---|---|---|---|\n') % chr(0xE9)
CAB_MATRIZ = ('| Requisito | Nivel | Estado | Evidencia (archivo:l%snea o ticket) | Nota |\n'
              '|---|---|---|---|---|\n') % I
DEC = ('## DEC-009 %s Seguridad\n\n| Tema | Recomendaci%sn (a decidir) | Decisi%sn |\n|---|---|---|\n'
       '| Herramientas | lo que sea | %s |\n| Nivel de ASVS | El nivel y cuantos requisitos espera la matriz | %s |\n\n'
       '## DEC-010 %s Otra\n\n| Tema | Recomendacion | Decision |\n|---|---|---|\n| Nivel de ASVS | x | v5.0.0 nivel 3: 999 requisitos |\n')


def caso(nombre, ok, detalle=''):
    ESPERADOS.append((nombre, bool(ok), detalle))
    print('  %s %s%s' % ('ok  ' if ok else 'FALLA', nombre, ('  -- ' + str(detalle)[:500]) if (detalle and not ok) else ''))


def escribir(ruta, contenido):
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    with open(ruta, 'wb') as h:
        h.write(contenido.encode('utf-8'))
    return ruta


def correr(*args):
    rc, o, e = _prueba.lanzar(SCRIPT, args, env=None)
    return rc, o + e


def como_json(out):
    try:
        return json.loads(out)
    except ValueError:
        return {}


def fila(*c):
    return '| ' + ' | '.join(c) + ' |\n'


def amenaza(a):
    return fila(a, 'login', 'S', 'externo', 'internet', 'sesion', 'funcional/login.md', 'no encontrado')


def modelo(amenazas, respuestas, molde=False, crudas_amen=(), crudas_resp=()):
    """Un modelo de amenazas con la forma de la plantilla del pilar (secciones 2 y 3)."""
    t = '---\nid: modelo-prueba\ntipo: seguridad\n---\n\n# Modelo de amenazas\n\n## 2. Que puede salir mal?\n\n' + CAB_AMENAZAS
    if molde:
        t += fila('`<A-nn>`', '`<...>`', '`<S>`', '`<...>`', '`<...>`', '`<...>`', '`<...>`', '`<...>`')
    for a in amenazas:
        t += amenaza(a)
    t += ''.join(crudas_amen)
    t += '\n## 3. Que hacemos?\n\n' + CAB_RESPUESTAS
    if molde:
        t += fila('`<A-nn>`', '`<...>`', '`<rol>`', '`<...>`', '`<...>`', '`<...>`')
    for r in respuestas:
        t += fila(*r)
    t += ''.join(crudas_resp)
    return t + '\n## 4. Alcanzo?\n\n- Supuestos: ninguno\n'


def matriz(filas, molde=False):
    t = '---\nid: matriz-asvs\n---\n\n# Matriz ASVS\n\n' + CAB_MATRIZ
    if molde:
        t += fila('`<v5.0.0-c.s.r>`', '`<1 - 2 - 3>`', '`<verificado - no aplica - pendiente>`', '`<...>`', '`<...>`')
    for f in filas:
        t += fila(*f)
    return t


BIEN = [('`v5.0.0-1.2.5`', '1', 'verificado', '`back/src/consultas.py:42`', ''),
        ('`v5.0.0-6.2.1`', '1', 'verificado', 'AB#1234', ''),
        ('`v5.0.0-6.3.1`', 'L1', 'no aplica', '', 'el flujo no tiene autenticacion propia: la delega en el proveedor'),
        ('`v5.0.0-11.1.1`', '2', 'pendiente', 'AB#2001', ''),
        ('`v5.0.0-13.2.1`', '3', 'pendiente', '', '')]
AMENAZAS_BIEN = ['A-01', 'A-02', 'A-03']
RESPUESTAS_BIEN = [('A-01', 'mitigar', 'responsable de seguridad', 'parametrizar la consulta (`v5.0.0-1.2.5`)', 'test_consulta', ''),
                   ('A-02', 'aceptar', 'responsable del producto', 'ninguno', '', ''),
                   ('A-03', 'Mitigar: cifrar y registrar', 'responsable de seguridad', '`v5.0.0-1.2.5`, `v5.0.0-6.2.1`', '', 'AB#3456')]


def cargar_modulo():
    spec = importlib.util.spec_from_file_location('cobertura_en_prueba', SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main():
    print('== cobertura-seguridad')
    tmp = tempfile.mkdtemp(prefix='probar-cobseg-')
    raiz = os.path.join(tmp, 'repo')
    seg = os.path.join(raiz, 'cerebro-digital', 'modulo-a', 'seguridad')
    decisiones = os.path.join(raiz, 'cerebro-digital', 'modulo-a', 'arquitectura', 'decisiones.md')
    escribir(os.path.join(seg, 'amenazas', 'plantilla-modelo-de-amenazas.md'), modelo([], [], molde=True))
    escribir(os.path.join(seg, 'amenazas', 'login.md'), modelo(AMENAZAS_BIEN, RESPUESTAS_BIEN))
    escribir(os.path.join(seg, 'matriz-asvs.md'), matriz(BIEN))
    escribir(os.path.join(raiz, 'back', 'src', 'consultas.py'), '\n'.join('linea %d' % i for i in range(1, 61)) + '\n')
    escribir(os.path.join(tmp, 'repo2', 'x.py'), 'hermana\n')
    m = os.path.join(seg, 'matriz-asvs.md')

    def arch(nombre, contenido):
        return escribir(os.path.join(tmp, nombre), contenido)

    def cob(*args):
        return correr('--raiz', raiz, '--modulo', 'modulo-a', *args)

    def con(amen=None, mat=None, *args):
        """Corre con un modelo y una matriz propios (por archivo)."""
        extra = []
        if amen is not None:
            extra += ['--amenazas', arch('amen-%d.md' % len(ESPERADOS), amen)]
        if mat is not None:
            extra += ['--matriz', arch('mat-%d.md' % len(ESPERADOS), mat)]
        return correr('--raiz', raiz, *(extra + list(args)))

    def dec(valor):
        escribir(decisiones, DEC % (chr(0x2014), chr(0xF3), chr(0xF3), '-', valor, chr(0x2014)))

    # --- el caso bueno, por ubicacion del modulo
    rc, out = cob('--nivel', '1', '--esperados', '3')
    primera = out.splitlines()[0] if out else ''
    caso('modelo y matriz al dia en nivel 1, con los 3 esperados: OK (0)', rc == 0, out)
    caso('la linea de veredicto dice "OK de lo declarado (3 filas)"', primera.endswith('OK de lo declarado (3 filas)'), primera)
    caso('el reporte termina con lo que NO mira', 'Lo que este script NO mira' in out.strip().splitlines()[-1], out[-300:])
    caso('la plantilla del pilar no cuenta como modelo', 'plantilla' not in out.split('NO mira')[0], out)
    caso('cobertura por capitulo: capitulo 1, 6 (nivel 1); el 11 y el 13 quedan fuera del nivel',
         'capitulo 1 ' in out and 'capitulo 6 ' in out and 'capitulo 11 ' not in out and 'capitulo 13 ' not in out, out)
    caso('la amenaza aceptada dice quien decidio', 'responsable del producto' in out, out)
    caso('"Mitigar:" con dos puntos se lee como mitigar, y con todos sus requisitos verificados queda cubierta',
         'A-03 -- mitigar' in out, out)
    caso('sin --repo, avisa que la evidencia archivo:linea no se comprobo', 'evidencia sin comprobar' in out, out)
    rc, out = cob('--nivel', '2', '--esperados', '4')
    caso('con --nivel 2, un requisito de nivel 2 pendiente: HALLAZGO (1) y lo nombra', rc == 1 and 'v5.0.0-11.1.1' in out, out)
    rc, out = cob('--nivel', '3', '--esperados', '5')
    caso('con --nivel 3, el pendiente de nivel 3 sin ticket tambien', rc == 1 and 'v5.0.0-13.2.1' in out, out)

    # --- cuantos requisitos se esperan: lo fija DEC-009 (auditoria: una sola fila daba OK)
    aceptada = arch('aceptada.md', modelo(['A-01'], [('A-01', 'aceptar', 'responsable del producto', '', '', '')]))
    rc, out = con(None, matriz([BIEN[0]]), '--amenazas', aceptada, '--nivel', '2')
    caso('una matriz de una fila sin la cantidad esperada: SIN DATOS (2), nunca "nivel 2 OK"', rc == 2 and 'esperad' in out, out)
    rc, out = con(None, matriz([BIEN[0]]), '--amenazas', aceptada, '--nivel', '2', '--esperados', '40')
    caso('una matriz con menos filas que las esperadas: SIN DATOS (2) y dice cuantas', rc == 2 and '40' in out, out)
    rc, out = cob('--nivel', '1', '--esperados', '0')
    caso('--esperados 0 no vale: no sale OK', rc != 0, out)
    dec('v5.0.0 nivel 1: 3 requisitos')
    rc, out = cob()
    caso('sin --nivel ni --esperados, los lee de la fila "Nivel de ASVS" de DEC-009: OK (0)', rc == 0, out)
    rc, out = cob('--nivel', '2')
    caso('--nivel distinto del de DEC-009: SIN DATOS (2)', rc == 2 and 'DEC-009' in out, out)
    dec('v4.0.3 nivel 1: 3 requisitos')
    rc, out = cob()
    caso('DEC-009 de otra version que la matriz: SIN DATOS (2)', rc == 2 and 'v4.0.3' in out, out)
    dec(chr(0x26A0) + ' a decidir')
    rc, out = cob('--nivel', '1')
    caso('DEC-009 sin decidir: SIN DATOS (2), no se inventa la cantidad', rc == 2 and 'esperad' in out, out)
    os.remove(decisiones)

    # --- sin datos, nunca OK
    rc, out = cob('--esperados', '3')
    caso('sin --nivel ni DEC-009: la parte ASVS es SIN DATOS (2)', rc == 2 and 'nivel' in out, out)
    rc, out = cob('--nivel', '4')
    caso('--nivel 4 no existe: no sale OK', rc != 0, out)
    rc, out = con(None, matriz([], molde=True), '--amenazas', os.path.join(seg, 'amenazas'), '--nivel', '1', '--esperados', '1')
    caso('matriz con solo el molde: SIN DATOS (2)', rc == 2 and 'SIN DATOS' in out, out)
    rc, out = con(None, matriz([('`v5.0.0-13.2.1`', '3', 'verificado', '`back/src/consultas.py:1`', '')]),
                  '--amenazas', arch('solo-aceptada.md', modelo(['A-01'], [('A-01', 'aceptar', 'responsable del producto', '', '', '')])),
                  '--nivel', '1', '--esperados', '1')
    caso('ningun requisito de la matriz cae en el nivel elegido: SIN DATOS (2)', rc == 2, out)
    rc, out = con(None, None, '--matriz', os.path.join(tmp, 'no-existe.md'), '--amenazas', os.path.join(seg, 'amenazas'), '--nivel', '1')
    caso('matriz que no existe: SIN DATOS (2)', rc == 2 and 'SIN DATOS' in out, out)
    otro = os.path.join(tmp, 'solo-plantilla')
    escribir(os.path.join(otro, 'plantilla-modelo-de-amenazas.md'), modelo([], [], molde=True))
    rc, out = correr('--raiz', raiz, '--amenazas', otro, '--matriz', m, '--nivel', '1', '--esperados', '3')
    caso('carpeta de amenazas con solo la plantilla: SIN DATOS (2)', rc == 2 and 'SIN DATOS' in out, out)
    rc, out = con(modelo([], []), None, '--matriz', m, '--nivel', '1', '--esperados', '3')
    caso('un modelo sin ninguna amenaza: SIN DATOS (2)', rc == 2, out)
    escribir(os.path.join(raiz, 'cerebro-digital', 'modulo-b', 'seguridad', 'matriz-asvs.md'), matriz(BIEN))
    rc, out = correr('--raiz', raiz, '--nivel', '1', '--esperados', '3')
    caso('dos modulos con seguridad y sin --modulo: SIN DATOS (2), hay que decir cual', rc == 2 and 'modulo' in out, out)
    shutil.rmtree(os.path.join(raiz, 'cerebro-digital', 'modulo-b'))

    # --- amenazas
    def amen(amenazas, respuestas, *args, **kw):
        return con(modelo(amenazas, respuestas, **kw), None, '--matriz', m, '--nivel', '1', '--esperados', '3', *args)

    rc, out = amen(['A-01', 'A-09'], RESPUESTAS_BIEN[:1])
    caso('una amenaza sin fila en la seccion 3: HALLAZGO (1) y la nombra', rc == 1 and 'A-09' in out, out)
    rc, out = amen(['A-01'], [('A-01', 'pendiente de persona', '', '', '', '')])
    caso('"pendiente de persona": SIN DATOS (2), pendiente declarado', rc == 2 and 'pendiente declarado' in out, out)
    rc, out = amen(['A-01'], [('A-01', 'pendiente de persona', '', '', '', 'AB#12')])
    caso('"pendiente de persona" con ticket: sigue SIN DATOS (2), un ticket solo no la cubre', rc == 2, out)
    rc, out = amen(['A-01'], [('A-01', 'mitigar', 'responsable de seguridad', 'validar la entrada', '', 'AB#77')])
    caso('mitigar sin requisito y con ticket: SIN DATOS (2), pendiente declarado, no OK', rc == 2 and 'AB#77' in out, out)
    rc, out = amen(['A-01'], [('A-01', 'mitigar', 'responsable de seguridad', 'validar la entrada', '', '')])
    caso('mitigar sin requisito de ASVS ni ticket: HALLAZGO (1)', rc == 1 and 'A-01' in out, out)
    for quien in ('la IA', 'inteligencia artificial', 'GPT-4', 'Copilot', 'un bot', 'I.A.', 'el asistente'):
        rc, out = amen(['A-01'], [('A-01', 'aceptar', quien, '', '', '')])
        caso('aceptar decidido por "%s": HALLAZGO (1), aceptar lo decide una persona' % quien, rc == 1 and 'persona' in out, out)
    rc, out = amen(['A-01'], [('A-01', 'aceptar', 'responsable de botones', '', '', '')])
    caso('un rol que contiene "bot" dentro de otra palabra no es la IA: OK (0)', rc == 0, out)
    rc, out = amen(['A-01'], [('A-01', 'aceptar', '', '', '', '')])
    caso('aceptar sin quien decide: HALLAZGO (1)', rc == 1, out)
    rc, out = amen(['A-01'], [('A-01', 'mitigar', 'responsable de seguridad', 'validar la entrada (`v5.0.0-11.1.1`)', '', '')])
    caso('mitigar con un requisito que la matriz tiene pendiente: HALLAZGO (1)', rc == 1 and 'v5.0.0-11.1.1' in out, out)
    rc, out = amen(['A-01'], [('A-01', 'mitigar', 'responsable de seguridad', '`v5.0.0-1.2.5` y `v5.0.0-11.1.1`', '', '')])
    caso('mitigar con dos requisitos, uno verificado y otro pendiente: HALLAZGO (1), se cubre solo con todos', rc == 1 and 'v5.0.0-11.1.1' in out, out)
    rc, out = amen(['A-01'], [('A-01', 'mitigar', 'responsable de seguridad', '`v5.0.0-2.1.1`', '', '')])
    caso('mitigar con un requisito que no esta en la matriz: HALLAZGO (1) y lo dice', rc == 1 and 'v5.0.0-2.1.1' in out and 'matriz' in out, out)
    rc, out = amen(['A-01'], [('A-01', 'mitigar', 'responsable de seguridad', '`V1.2.5`', '', '')])
    caso('un id de ASVS sin version (V1.2.5): HALLAZGO (1), el id lleva la version', rc == 1 and 'version' in out, out)
    for sep in ('Mitigar -', 'mitigar.', 'MITIGAR, con', 'mitigar;'):
        rc, out = amen(['A-01'], [('A-01', sep + ' parametrizar', 'responsable de seguridad', '`v5.0.0-1.2.5`', '', '')])
        caso('"%s" se lee como mitigar: OK (0)' % sep, rc == 0, out)
    rc, out = amen(['A-01', 'A-01'], RESPUESTAS_BIEN[:1])
    caso('una amenaza con el mismo ID dos veces: HALLAZGO (1)', rc == 1 and 'dos veces' in out, out)
    rc, out = amen(['A-01'], RESPUESTAS_BIEN[:1] + [('A-01', 'aceptar', 'responsable del producto', '', '', '')])
    caso('dos respuestas para la misma amenaza: HALLAZGO (1)', rc == 1 and 'respuesta' in out and 'A-01' in out, out)
    rc, out = amen(['A-01'], RESPUESTAS_BIEN[:1] + [('A-07', 'aceptar', 'responsable del producto', '', '', '')])
    caso('una respuesta para una amenaza que no esta en la seccion 2 (huerfana): HALLAZGO (1)', rc == 1 and 'A-07' in out, out)
    rc, out = amen(['A-01'], RESPUESTAS_BIEN[:1], crudas_amen=[amenaza('amenaza uno')])
    caso('una fila de amenaza con el ID mal formado: HALLAZGO (1), fila mal formada', rc == 1 and 'mal formada' in out, out)
    rc, out = amen(['A-01'], RESPUESTAS_BIEN[:1], crudas_amen=[fila('A-02', 'login', '`<S>`', 'externo', 'internet', 'x', 'y', 'z')])
    caso('una fila de amenaza con un marcador <...> en una celda: HALLAZGO (1), fila mal formada', rc == 1 and 'A-02' in out and 'mal formada' in out, out)
    rc, out = amen(['A-01'], RESPUESTAS_BIEN[:1], crudas_resp=[fila('A-01x', 'aceptar', 'rol', '', '', '')])
    caso('una fila de respuesta con el ID mal formado: HALLAZGO (1)', rc == 1 and 'mal formada' in out, out)
    rc, out = amen(['A-01'], RESPUESTAS_BIEN[:1], molde=True)
    caso('las filas de molde (todas las celdas son marcadores) se saltean: OK (0)', rc == 0, out)
    rc, out = con(modelo(['A-01'], RESPUESTAS_BIEN[:1]), None, '--nivel', '1', '--matriz', os.path.join(tmp, 'no-hay.md'))
    caso('mitigar con requisito de ASVS y sin matriz: SIN DATOS (2), nunca OK', rc == 2, out)
    rc, out = con(modelo(['A-01', 'A-02'], [RESPUESTAS_BIEN[0]]), None, '--nivel', '1', '--matriz', os.path.join(tmp, 'no-hay.md'))
    caso('un HALLAZGO y algo sin datos a la vez: sale 1', rc == 1 and 'SIN DATOS' in out, out)

    # --- la matriz mal llenada
    def mat(filas, *args):
        return con(None, matriz(filas), '--amenazas', os.path.join(seg, 'amenazas'), '--nivel', '1', '--esperados', '1', *args)

    base = BIEN[:3]
    rc, out = mat(base + [('`v5.0.0-1.3.1`', '1', 'verificado', '', '')])
    caso('verificado sin evidencia: HALLAZGO (1) y lo nombra', rc == 1 and 'v5.0.0-1.3.1' in out and 'evidencia' in out, out)
    rc, out = mat(base + [('`v5.0.0-1.3.1`', '1', 'verificado', 'ver el codigo', '')])
    caso('verificado con una evidencia que no es archivo:linea ni ticket: HALLAZGO (1)', rc == 1 and 'v5.0.0-1.3.1' in out, out)
    rc, out = mat(base + [('`v5.0.0-1.3.1`', '1', 'pendiente', 'AB#99', '')])
    caso('pendiente del nivel, aunque tenga ticket: HALLAZGO (1)', rc == 1 and 'v5.0.0-1.3.1' in out, out)
    rc, out = mat(base + [('`v5.0.0-1.3.1`', '1', 'no aplica', '', '')])
    caso('no aplica sin motivo: HALLAZGO (1)', rc == 1 and 'motivo' in out, out)
    rc, out = mat(base + [('`1.3`', '1', 'verificado', 'AB#1', '')])
    caso('un id con otra forma (1.3): HALLAZGO (1), la matriz esta mal formada', rc == 1 and '1.3' in out, out)
    rc, out = mat(base + [('`v5.0.0-1.3.1`', '1', 'hecho', 'AB#1', '')])
    caso('un estado que no es verificado, no aplica ni pendiente: HALLAZGO (1)', rc == 1 and 'hecho' in out, out)
    rc, out = mat(base + [('`v5.0.0-1.3.1`', '4', 'verificado', 'AB#1', '')])
    caso('un nivel que no es 1, 2 ni 3: HALLAZGO (1)', rc == 1, out)
    rc, out = mat(base + [('`v5.0.0-1.2.5`', '1', 'pendiente', '', '')])
    caso('un requisito dos veces en la matriz: HALLAZGO (1)', rc == 1 and 'v5.0.0-1.2.5' in out and 'veces' in out, out)
    rc, out = mat(base + [('`v4.0.3-1.3.1`', '1', 'verificado', 'AB#1', '')])
    caso('la matriz mezcla dos versiones de ASVS: HALLAZGO (1)', rc == 1 and 'v4.0.3' in out, out)
    rc, out = mat(base + [('`v5.0.0-V1.3.1`', '1', 'verificado', 'AB#1', '')])
    caso('el id con la V del capitulo (v5.0.0-V1.3.1) se acepta', rc == 0, out)
    rc, out = mat(base + [('`v5.0.0-1.3.1`', '3', 'hecho', '', '')])
    caso('un error de forma fuera del nivel elegido tambien es HALLAZGO (la matriz esta mal)', rc == 1, out)

    # --- tickets: solo AB#n y la clave del tablero (DEC-006)
    for ev in ('CWE-79', 'CVE-2026-1234', 'UTF-8', 'SHA-256', 'ISO-27001', 'RFC-9110', '#12', 'PROY-12'):
        rc, out = mat(base + [('`v5.0.0-1.3.1`', '1', 'verificado', ev, '')])
        caso('"%s" sin --clave-tablero no es un ticket: verificado sin evidencia, HALLAZGO (1)' % ev, rc == 1 and 'v5.0.0-1.3.1' in out, out)
    rc, out = mat(base + [('`v5.0.0-1.3.1`', '1', 'verificado', 'PROY-12', '')], '--clave-tablero', 'PROY')
    caso('con --clave-tablero PROY, PROY-12 es un ticket: OK (0)', rc == 0, out)
    rc, out = mat(base + [('`v5.0.0-1.3.1`', '1', 'verificado', '#12', '')], '--clave-tablero', '#')
    caso('con --clave-tablero "#" (tablero local), #12 es un ticket: OK (0)', rc == 0, out)
    rc, out = mat(base + [('`v5.0.0-1.3.1`', '1', 'verificado', 'CWE-79', '')], '--clave-tablero', 'PROY')
    caso('con --clave-tablero PROY, CWE-79 sigue sin ser un ticket: HALLAZGO (1)', rc == 1, out)
    rc, out = mat(base, '--clave-tablero', 'CVE')
    caso('--clave-tablero CVE (o CWE, UTF, SHA, ISO, RFC) se rechaza: no sale OK', rc == 2, out)
    rc, out = mat(base + [('`v5.0.0-1.3.1`', '1', 'verificado', 'https://ejemplo.org/consultas.py:8080', '')])
    caso('una URL con puerto no es archivo:linea: verificado sin evidencia, HALLAZGO (1)', rc == 1 and 'v5.0.0-1.3.1' in out, out)

    # --- --repo: la evidencia apunta a algo que existe, adentro del repositorio
    rc, out = cob('--nivel', '1', '--esperados', '3', '--repo', raiz)
    caso('--repo con la evidencia en su lugar: OK (0) y sin el aviso de evidencia sin comprobar',
         rc == 0 and 'evidencia sin comprobar' not in out, out)
    resto = base[1:]
    for ev, que in (('`back/src/consultas.py:900`', 'una linea que el archivo no tiene'), ('`back/src/no-esta.py:3`', 'un archivo que no existe'),
                    ('`../../fuera.py:1`', 'una ruta con .. que sale'), ('`../repo2/x.py:1`', 'la carpeta hermana con el mismo prefijo'),
                    ('`back/../../repo2/x.py:1`', 'un .. en el medio'), ('`\\\\servidor\\recurso\\x.py:1`', 'una ruta UNC \\\\'),
                    ('`//servidor/recurso/x.py:1`', 'una ruta //'), ('`C:/Windows/x.py:1`', 'una letra de unidad'),
                    ('`/etc/x.py:1`', 'una ruta absoluta')):
        rc, out = mat(resto + [('`v5.0.0-1.2.5`', '1', 'verificado', ev, '')], '--repo', raiz)
        caso('--repo: %s: HALLAZGO (1)' % que, rc == 1 and 'v5.0.0-1.2.5' in out, out)
    rc, out = mat(resto + [('`v5.0.0-1.2.5`', '1', 'verificado', '`//servidor/recurso/x.py:1`', '')])
    caso('sin --repo, una ruta // tambien es HALLAZGO (la forma se mira sin tocar el disco)', rc == 1, out)
    try:
        mod = cargar_modulo()
    except Exception as e:
        mod = None
        caso('el script se puede cargar como modulo', False, '%s: %s' % (type(e).__name__, e))
    if mod is not None:
        llamadas = []
        real = os.path.realpath
        os.path.realpath = lambda p, *a, **k: (llamadas.append(p), real(p, *a, **k))[1]
        try:
            problemas = [mod.revisar_evidencia(raiz, r, 1) for r in ('\\\\servidor\\recurso\\x.py', '//servidor/recurso/x.py',
                                                                    'C:/x.py', '/etc/x.py', '../repo2/x.py')]
        finally:
            os.path.realpath = real
        caso('lo absoluto, UNC, //, unidad y .. se rechazan ANTES de realpath (no se abre SMB)',
             all(problemas) and all('red' in problemas[i] for i in (0, 1)) and not any('servidor' in str(p) or 'repo2' in str(p) or 'etc' in str(p) for p in llamadas), (problemas, llamadas))

    # --- lo que viene de un archivo es dato
    sucio = base + [('`v5.0.0-1.3.1`', '1', 'hecho' + chr(27) + '[2J', 'AB#1', '')]
    rc, out = mat(sucio)
    caso('caracteres de control en la matriz: no llegan a la salida', chr(27) not in out, repr(out[:300]))

    # --- --json
    rc, out = cob('--nivel', '2', '--esperados', '4', '--json')
    d = como_json(out)
    caso('--json: veredicto, partes, capitulos, amenazas, requisitos, hallazgos y no_mira',
         {'veredicto', 'origen', 'generado', 'partes', 'capitulos', 'amenazas', 'requisitos', 'hallazgos', 'sin_datos', 'no_mira'} <= set(d)
         and d.get('origen') == 'cobertura-seguridad' and d.get('veredicto') == 'HALLAZGO', out[:400])
    c1 = (d.get('capitulos') or {}).get('1') or {}
    caso('--json: el capitulo 1 en nivel 2 tiene 1 verificado de 1', c1.get('total') == 1 and c1.get('verificado') == 1, d.get('capitulos'))
    caso('--json es ASCII', all(ord(c) < 128 for c in out))
    caso('--json: las partes con estado', set((d.get('partes') or {}).keys()) == {'amenazas', 'asvs'}, d.get('partes'))
    caso('--json: la cantidad esperada y la declarada', d.get('esperados') == 4 and d.get('declarados') == 4, (d.get('esperados'), d.get('declarados')))

    with open(SCRIPT, 'rb') if os.path.isfile(SCRIPT) else io.BytesIO(b'\xff') as h:
        caso('cobertura-seguridad.py es ASCII puro', all(b < 128 for b in h.read()))

    shutil.rmtree(tmp, ignore_errors=True)
    fallas = [n for n, ok, _ in ESPERADOS if not ok]
    print()
    print('%s -- %d casos, %d fallas' % ('FALLA' if fallas else 'OK', len(ESPERADOS), len(fallas)))
    return 1 if fallas else 0


if __name__ == '__main__':
    sys.exit(main())
