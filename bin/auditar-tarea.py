#!/usr/bin/env python3
"""Auditoria MECANICA de UNA Tarea: lo que se cuenta, lo cuenta este script.

    python bin/auditar-tarea.py <tarea.html|tarea.md> [--historia <criterios>] [--formato markdown|html] [--json] [--salida <archivo>]
                                [--titulo "<titulo>" --etiquetas <a,b> [--actividad <Actividad>]]

FORMATO. La Descripcion puede ser HTML (Azure) o Markdown (tablero local, GitLab Issues). Sin --formato se detecta, pero un Markdown
que lleva HTML en linea (un <a>, un <code>, un <b>) junto con los "###" es ambiguo y da SIN DATOS: las skills pasan siempre
--formato, y quien lo corre a mano con un Markdown asi tiene que pasarlo tambien.

TAREA DE PRUEBA DE PUNTA A PUNTA. Con --titulo y --etiquetas (o --actividad, en un tablero que la declara), si la Tarea
cumple el criterio unico (titulo "Prueba de punta a punta: <flujo>", con o sin el prefijo de modulo, y la etiqueta
punta-a-punta; o Actividad = Testing en un tablero con campo de actividad) se audita contra tablero/plantillas/tarea-punta-a-punta.md, con los chequeos E2E-n: Ambiente (local
siempre; el desplegado, solo si esta autorizado: DEC-011), Datos de prueba (enlaza la ficha y trae los valores), Carga base, cada test con dato
concreto, accion, resultado literal y regla (salvo su marca de pendiente declarada en "Datos a
confirmar": eso queda test.fixme), y la Definicion de terminado con la evidencia y sin MR. Lo usan
redactar-prueba-punta-a-punta, la autoauditoria de la carga y escribir-pruebas-punta-a-punta (su tabla
de completitud: HALLAZGO = FALTA).

<tarea.html> es la Descripcion de la Tarea (System.Description, guardada desde el tablero, o el
borrador del modo lote). <criterios.html> es el campo Criterios de aceptacion de la Historia
padre (o su borrador). Sin --historia, todo chequeo que necesita al padre sale NO AUDITABLE,
nunca OK (Regla del cero).

Tres estados, nunca dos:  0 = sin hallazgos   1 = hay HALLAZGO o NO AUDITABLE   2 = SIN DATOS
SIN DATOS: la Tarea no se pudo leer, vino vacia o no tiene ni un <h3>. Cualquier error que no
se esperaba tambien da 2, nunca 0 ni 1.

POR QUE EXISTE. cargar-a-azure 2b (el autochequeo al escribir) y auditar-tarea (el segundo
chequeo, de otro agente) tenian chequeos que son CONTEO: secciones, numeracion de los tests,
Escenarios del padre contra la tabla, reglas citadas, enlaces, HTML, guardarrailes, Modos de
falla, Datos a confirmar y tamano. Un modelo leyendo una tarjeta de 30.000 caracteres tarda,
gasta y cada sesion cuenta distinto. Este script cuenta igual siempre, en segundos. Al auditor
le queda solo lo que pide criterio, y el reporte lo lista al final ("Lo que este script NO
mira"). Lo que este script marca HALLAZGO, el modelo no lo da por bueno.

Cada renglon del reporte nombra su fuente: "2b-N" es la fila N del checklist de cierre de
cargar-a-azure (seccion 2b), "AT-N" es el chequeo N de auditar-tarea, "ESQ" es la forma del
Esquema y "TAM" el tamano (plantillas/tarea.md, "Tamano y forma").

FUENTE UNICA DEL ESQUELETO. La lista de <h3> esperada se lee en cada corrida del bloque html de
la Tarea en tablero/checklists/mapa-campos-azure.md. Si se cambia el
esqueleto alla, este script lo sigue solo.

SOLO LECTURA: no usa la red, no toca Azure, GitLab ni el Cerebro. Escribe, como mucho, el
archivo que se le pide con --salida. Solo biblioteca estandar; ASCII puro en este archivo.
"""

import argparse
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from auditoria import cerebro, historia, phi, texto, tarea  # noqa: E402
from auditoria import reporte as rep  # noqa: E402

HERRAMIENTA = 'auditar-tarea'
WARN = tarea.WARN
FLECHA = tarea.FLECHA
# Secciones que el pipeline agrega a proposito y no estan en el esqueleto (ya comparadas
# sin acentos): no son AVISO. "Esfuerzo IA" es la de estimar-story-points.
SECCIONES_EXTRA_CONOCIDAS = ('esfuerzo ia',)

PARA_EL_AUDITOR = [
    'AT-4b: cada regla citada DICE lo que el test le atribuye (abrir la regla en el Cerebro; '
    'una regla que no define el criterio del test es trazabilidad falsa).',
    'AT-6: cada test es verificable: entrada concreta y resultado esperado concreto.',
    '2b-10: PHI que la heuristica no ve (nombres, direcciones, diagnosticos): leer el texto.',
    'AT-8: cada test puede fallar, y cada guardarrail esta bien ganado (afirma sobre la fuente '
    'y ningun otro test de la lista lo implica).',
    'AT-10: no hay tests de implementacion (clases internas, conteo de llamadas, orden).',
    'AT-12: spec inventada: cada validacion y cada fila de Casos de error rastrea a una regla, '
    'al Gherkin del padre o al contrato de un sistema externo.',
    'AT-13: ningun test sobra (cada uno rastrea a una validacion, un caso de error, un codigo, '
    'una regla o un Escenario).',
    'AT-16: el resultado de cada test lo puede producir la capa que la Tarea declara.',
    'AT-7: confirmar o descartar los AVISO de conjunciones (un item = una sola condicion).',
    'AT-1: confirmar los AVISO de validaciones (una regla por test, no un campo por test).',
    'AT-2 / AT-3: comparar palabra por palabra el payload de cada fila, el resultado del test y '
    'el schema del contrato (campos del cuerpo de exito y nullable); el script solo mira que '
    'los codigos aparezcan.',
    'AT-5: que los tests de cada fila alcancen para cerrar ese Escenario (el script solo cuenta '
    'filas y titulos).',
    'AT-9: hay al menos una invariante de negocio protegida (el script solo busca la etiqueta).',
    'AT-11: cada familia de Modos de falla esta cubierta por un test real o descartada con un '
    'motivo valido (el script solo mira que las seis esten escritas).',
]


# ---------------------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------------------

def rangos(nums):
    """[1, 2, 3, 7] -> '1 a 3, 7'."""
    nums = sorted(set(nums))
    partes, i = [], 0
    while i < len(nums):
        j = i
        while j + 1 < len(nums) and nums[j + 1] == nums[j] + 1:
            j += 1
        partes.append(str(nums[i]) if j == i else
                      ('%d, %d' % (nums[i], nums[j]) if j == i + 1 else
                       '%d a %d' % (nums[i], nums[j])))
        i = j + 1
    return ', '.join(partes)


def corto(s, largo=110):
    s = re.sub(r'\s+', ' ', s or '').strip()
    return s if len(s) <= largo else s[:largo - 3] + '...'


def palabra_en(valor, textos):
    """'exacto' si el valor aparece tal cual (como palabra), 'suelto' si aparece sin tildes ni
    mayusculas (y con '_' como espacio: BARRIO_PRIVADO vale "barrio privado"), None si no.

    Un valor que solo aparece como pedazo de otro identificador (VIGENCIA_HASTA adentro de
    VIGENCIA_HASTA_SUPERA_TOPE) no cuenta.
    """
    rx = re.compile(r'(?<![\w])' + re.escape(valor) + r'(?![\w])')
    if any(rx.search(t) for t in textos):
        return 'exacto'
    v = tarea.n(valor)
    if not v:
        return None
    rx2 = re.compile(r'(?<![\w])' + re.escape(v).replace('_', '[_ ]') + r'(?![\w])')
    if any(rx2.search(tarea.n(t)) for t in textos):
        return 'suelto'
    return None


def cuerpo_sin_seccion(doc, clave):
    """Todo el documento menos la seccion cuyo titulo empieza con clave."""
    return '\n'.join(t + '\n' + c for t, c in texto.secciones(doc)
                     if not tarea.clave_titulo(t).startswith(clave))


def _sin_comillas_ni_codigo(html_li):
    s = re.sub(r'<code\b[^>]*>.*?</code\s*>', ' ', html_li or '', flags=re.I | re.S)
    s = tarea.plano(tarea.sin_listas(s))
    s = re.sub(r'"[^"]*"', ' ', s)
    s = re.sub('[' + chr(0x201c) + '][^' + chr(0x201d) + ']*[' + chr(0x201d) + ']', ' ', s)
    s = re.sub('[' + chr(0xab) + '][^' + chr(0xbb) + ']*[' + chr(0xbb) + ']', ' ', s)
    return s


def flechas(s):
    return s.count(FLECHA) + s.count('->')


# ---------------------------------------------------------------------------------------
# Chequeos
# ---------------------------------------------------------------------------------------

def ch_secciones(r, d, capa, esq, error_esq, fuente=tarea.MAPA):
    c = '2b-1'
    if not esq:
        r.no_auditable(c, 'no pude leer el esqueleto de la Tarea en %s' % fuente,
                       error_esq or '')
        return
    claves = tarea.claves_esqueleto(esq)
    nucleos = [tarea.clave_titulo(t) for t in esq]
    exactos = [tarea.n(t) for t in esq]
    secs = d['secciones']
    asignado = {}       # indice del esqueleto -> posicion en la tarjeta
    usados = set()
    for pos, t in enumerate(secs):
        nt = tarea.n(t)
        if nt in exactos and exactos.index(nt) not in asignado:
            asignado[exactos.index(nt)] = pos
            usados.add(pos)
    extras = []
    for pos, t in enumerate(secs):
        if pos in usados:
            continue
        ct = tarea.clave_titulo(t)
        palabras = set(ct.split())
        elegido = None
        for i, (k, nuc) in enumerate(zip(claves, nucleos)):
            if i in asignado:
                continue
            ws = nuc.split()
            if (ct == nuc or ct.startswith(k)) and len(set(ws) & palabras) * 2 >= len(ws):
                elegido = i
                break
        if elegido is None:
            extras.append(t)
        else:
            asignado[elegido] = pos
            usados.add(pos)

    # Exenciones
    exentas, motivo = set(), ''
    if capa == 'front':
        exentas = {i for i, k in enumerate(claves) if k in ('contrato', 'validaciones', 'casos')}
        motivo = 'exencion de front (redactar-tarea 3.1): no define contrato propio'
    elif capa == 'ui':
        try:
            a, b = claves.index('contrato'), claves.index('modos')
            exentas = set(range(a, b + 1))
        except ValueError:
            exentas = set()
        motivo = 'Tarea de solo UI/config sin SDD: el bloque del medio se borra entero (N/A)'

    hallazgos = 0
    exentas_ausentes = []
    for i, titulo in enumerate(esq):
        if i not in asignado:
            if i in exentas:
                exentas_ausentes.append(titulo)
            else:
                r.hallazgo(c, 'falta la seccion "%s"' % titulo,
                           'se compara contra el esqueleto de %s' % fuente)
                hallazgos += 1
        elif tarea.n(secs[asignado[i]]) != exactos[i]:
            r.hallazgo(c, 'la seccion "%s" tiene que llamarse "%s"' % (secs[asignado[i]], titulo),
                       'nombre exacto del esqueleto')
            hallazgos += 1
    maximo, max_i = -1, None
    for pos in sorted(usados):
        i = next(k for k, v in asignado.items() if v == pos)
        if i < maximo:
            r.hallazgo(c, 'orden: "%s" esta despues de "%s"' % (secs[pos], esq[max_i]),
                       'el esqueleto pone "%s" antes' % esq[i])
            hallazgos += 1
        else:
            maximo, max_i = i, i
    for t in extras:
        if texto.sin_acentos(t).strip() in SECCIONES_EXTRA_CONOCIDAS:
            r.ok(c, 'seccion extra conocida: "%s" (la agrega el pipeline)' % t)
            continue
        r.aviso(c, 'seccion que no esta en el esqueleto: "%s"' % t,
                'no es hallazgo; si sobra, se saca')
    if exentas_ausentes:
        r.ok(c, 'no tiene %s: %s' % (', '.join('"%s"' % x for x in exentas_ausentes), motivo))
    if not hallazgos:
        r.ok(c, '%d secciones del esqueleto presentes, con el nombre exacto y en orden'
             % len(asignado))


def ch_reglas(r, d, doc, indice):
    c = '2b-2/AT-4a'
    citadas = d['reglas_citadas']
    if not indice:
        r.no_auditable(c, 'no pude armar el indice de reglas del Cerebro (cerebro-digital/)',
                       '%d reglas citadas sin verificar' % len(citadas))
    else:
        faltan = [x for x in citadas if x not in indice]
        for x in faltan:
            r.no_auditable(c, 'la regla %s no existe en el Cerebro' % x,
                           'auditar-tarea chequeo 4: si la regla no esta, ese punto no se audita')
        if citadas and not faltan:
            r.ok(c, 'las %d reglas citadas existen en el Cerebro' % len(citadas),
                 ', '.join(citadas))
        if not citadas:
            r.aviso(c, 'la Tarea no cita ninguna regla [RN-...]/[DEC-...]')
    apoyo = d['material_de_apoyo']
    if apoyo is None:
        return
    en_apoyo = texto.reglas_citadas(apoyo)
    resto = texto.reglas_citadas(cuerpo_sin_seccion(doc, 'material'))
    sobran = [x for x in en_apoyo if x not in resto]
    for x in sobran:
        r.hallazgo(c, '%s se cita solo en "Material de apoyo": sobra' % x,
                   'cargar-a-azure 2b fila 2: una regla que la Tarea no usa manda al dev al lugar '
                   'equivocado')
    if en_apoyo and not sobran:
        r.ok(c, 'las reglas de "Material de apoyo" se usan en el cuerpo')


_SIN_NUMERO = [
    re.compile(r'\b(?:la|las|una|otra|otras|dos|ambas)\s+Tareas?\s+(?:de\s+)?'
               r'(?:front|frontend|back|backend|e2e)\b', re.I),
    re.compile(r'\(\s*Related\s*\)', re.I),
    re.compile(r'\bambas\s+en\s+Related\b', re.I),
]
def _ref_id():
    return re.compile(r'(?<![\w/])#' + texto.ancho_id() + r'\b|\[T-\d+\]')


def ch_ids(r, d, doc):
    c = '2b-3'
    plano = texto.texto_plano(doc)
    vistos = 0
    for rx in _SIN_NUMERO:
        for m in rx.finditer(plano):
            ini = plano.rfind('\n', 0, m.start()) + 1
            fin = plano.find('\n', m.end())
            fin = len(plano) if fin < 0 else fin
            ventana = plano[max(ini, m.start() - 25):min(fin, m.end() + 70)]
            if not _ref_id().search(ventana):
                r.hallazgo(c, 'menciona otra Tarea sin su #ID: "%s"' % m.group(0),
                           corto(plano[max(ini, m.start() - 40):min(fin, m.end() + 60)]))
                vistos += 1
    if not vistos:
        r.ok(c, 'no hay menciones a otra Tarea sin su #ID')
    ids = d['ids_citados']
    if ids:
        r.ok(c, '%d #ID mencionados; sus vinculos de Azure (Parent, Related) se miran al escribir, '
                'no aca' % len(ids), ', '.join('#' + x for x in ids))
        sueltos = texto.ids_citados(texto.sin_enlaces(re.sub(r'<pre\b.*?</pre\s*>', ' ', doc,
                                                             flags=re.I | re.S)))
        if sueltos:
            r.aviso(c, '#ID escritos sin enlace en el texto', ', '.join('#' + x for x in sueltos))
    if d['marcas']:
        r.aviso(c, 'borrador de lote: %d marcas [T-nn]/[H-nn] valen como #ID; se vuelve a mirar '
                   'despues del reemplazo' % len(d['marcas']), ', '.join(d['marcas']))


def ch_numeracion(r, d, capa):
    c = '2b-4/AT-15'
    if not d['hay_tests']:
        if capa == 'ui':
            r.ok(c, 'N/A: Tarea de solo UI/config, sin lista de tests')
        else:
            r.no_auditable(c, 'no hay seccion de tests: no hay numeracion que mirar')
        return
    tests = d['tests']
    total = len(tests)
    if not total:
        if d['tests_listas_ul']:
            r.hallazgo(c, 'los tests van con vinetas (<ul>): sin numero no hay a que apuntar desde '
                          'la tabla de Escenarios')
        else:
            r.hallazgo(c, 'la seccion de tests no tiene una lista numerada (<ol>)')
        return
    if d['tests_listas_ol'] > 1:
        r.hallazgo(c, 'la lista de tests esta partida en %d <ol>: el HTML vuelve a numerar desde 1 '
                      'en cada una' % d['tests_listas_ol'])
    existentes = set(range(1, total + 1))
    fuentes = [('la tabla de Escenarios', [x for f in d['sdd_filas'] for x in f['tests']]),
               ('"Modos de falla"', d['modos_tests']),
               ('la frase "no mapean"', d['no_mapean']),
               ('la prosa de la SDD', d['sdd_prosa_tests'])]
    malos = 0
    for nombre, nums in fuentes:
        fuera = sorted(set(x for x in nums if x not in existentes))
        if fuera:
            r.hallazgo(c, '%s nombra tests que no existen: %s' % (nombre, rangos(fuera)),
                       'la lista tiene %d tests (1 a %d)' % (total, total))
            malos += 1
    if not d['hay_tabla_sdd']:
        r.no_auditable(c, 'sin la tabla de Escenarios no se puede ver que test cierra que '
                          'Escenario')
        return
    en_tabla = set(x for f in d['sdd_filas'] for x in f['tests'])
    guard = set(t['n'] for t in tests if t['es_guardarrail'])
    declarados = set(d['no_mapean'])
    prosa = set(d['sdd_prosa_tests'])
    huerfanos = sorted(existentes - en_tabla - declarados - guard - prosa)
    solo_prosa = sorted((existentes & prosa) - en_tabla - declarados - guard)
    if huerfanos:
        r.hallazgo(c, 'tests huerfanos (ni en la tabla, ni en "no mapean", ni guardarrail): %s'
                   % rangos(huerfanos), 'un test que no cierra nada')
        malos += 1
    if solo_prosa:
        r.aviso(c, 'tests mapeados solo en la prosa de la SDD, fuera de la tabla: %s'
                % rangos(solo_prosa))
    if not malos:
        r.ok(c, 'tests numerados 1 a %d; todo numero citado existe y todo test esta mapeado, '
                'declarado o es guardarrail' % total)


def ch_escenarios(r, d, capa, criterios, error_historia, ruta_historia):
    c = '2b-5/AT-5'
    if not d['hay_sdd']:
        if capa == 'ui':
            r.ok(c, 'N/A: Tarea de solo UI/config, sin tabla de Escenarios')
        else:
            seccion = '"Que prueba"' if capa == 'e2e' else '"Especificacion cerrada (SDD)"'
            r.no_auditable(c, 'no hay seccion %s: no hay tabla de Escenarios que contar' % seccion)
        return
    if not d['hay_tabla_sdd']:
        r.hallazgo(c, 'la seccion SDD no tiene la tabla de Escenarios (encabezado con '
                      '"Escenario" y "Tests")')
    filas = d['sdd_filas']
    viejas = [f for f in filas if f['no_lo_cubre']]
    if viejas:
        r.aviso(c, 'forma vieja: %d filas "No lo cubre esta Tarea"; usar la linea "No cubre" al '
                   'pie (plantilla, Tamano y forma)' % len(viejas))
    for f in filas:
        if f['no_lo_cubre']:
            if not f['ids']:
                r.aviso(c, 'la fila "%s" no nombra la Tarea que lo cubre' % corto(f['titulo'], 60))
            continue
        if f['parcial'] and not f['ids']:
            r.hallazgo(c, 'la fila "%s" cubre una parte y no nombra la otra Tarea con su #ID'
                       % corto(f['titulo'], 60), corto(f['parte']))
        if not f['tests']:
            r.hallazgo(c, 'la fila "%s" no tiene tests en "Tests que lo verifican"'
                       % corto(f['titulo'], 60), 'columna: "%s"' % corto(f['tests_texto'], 40))
    for x in d['no_cubre']:
        if not x['ids']:
            r.aviso(c, '"No cubre": "%s" no nombra la Tarea que lo cubre' % corto(x['titulo'], 60))

    declarados = [f['titulo'] for f in filas] + [x['titulo'] for x in d['no_cubre']]
    if criterios is None:
        r.no_auditable(c, 'sin la Historia padre no se cuentan sus Escenarios contra la tabla',
                       error_historia or 'no se paso --historia')
        return
    esc = historia.escenarios(criterios)
    if not esc:
        r.no_auditable(c, 'la Historia padre no tiene ningun Escenario: el loop BDD no existe',
                       'no paso su propio DoR; derivar Tareas de ella es prematuro')
        return
    padres = [e['titulo'] for e in esc]
    num_hist = texto.numeros_de_nombre(ruta_historia)
    if num_hist and d['sdd_padre'] and num_hist[0] not in d['sdd_padre']:
        r.aviso(c, 'la tabla dice Historia #%s y el archivo de --historia es de #%s'
                % (d['sdd_padre'][0], num_hist[0]), 'revisar que sea el padre correcto')
    total = len(filas) + len(d['no_cubre'])
    if total == len(padres):
        r.ok(c, 'Escenarios del padre: %d = %d filas + %d en "No cubre"'
             % (len(padres), len(filas), len(d['no_cubre'])))
    else:
        r.hallazgo(c, 'el padre tiene %d Escenarios y la Tarea declara %d (%d filas + %d en '
                      '"No cubre")' % (len(padres), total, len(filas), len(d['no_cubre'])),
                   'cargar-a-azure 2b fila 5')
    textual = [tarea.titulo_textual(p) for p in padres]
    sueltos = [tarea.n(p) for p in textual]
    usados = [False] * len(padres)
    for t in declarados:
        tt = tarea.titulo_textual(t)
        k = next((i for i, p in enumerate(textual) if p == tt and not usados[i]), None)
        if k is not None:
            usados[k] = True
            continue
        if tt in textual:
            r.hallazgo(c, 'el Escenario "%s" esta declarado dos veces' % corto(t, 70))
            continue
        k = next((i for i, p in enumerate(sueltos) if p == tarea.n(tt) and not usados[i]), None)
        if k is not None:
            usados[k] = True
            r.hallazgo(c, '"%s" difiere solo en tildes o mayusculas del Escenario "%s"'
                       % (corto(t, 60), corto(padres[k], 60)), 'el titulo va textual')
        else:
            r.hallazgo(c, '"%s" no coincide con ningun Escenario del padre' % corto(t, 70),
                       'el titulo se copia textual del Gherkin')
    for i, p in enumerate(padres):
        if not usados[i]:
            r.hallazgo(c, 'el Escenario del padre "%s" no esta ni en la tabla ni en "No cubre"'
                       % corto(p, 70))


def ch_integracion(r, d, capa):
    c = '2b-6/AT-15'
    ri = d['requiere_integracion']
    if ri is None:
        if capa != 'ui':
            r.aviso(c, 'el Alcance no declara "Requiere test de integracion: si / no"')
        return
    tests = d['tests']
    if ri:
        a = [t['n'] for t in tests if 'integracion' in tarea.n(t['texto'])]
        if not a and 'integracion' in tarea.n(d['tests_intro']):
            r.aviso(c, 'ningun test dice "integracion", pero el encabezado de la lista lo declara '
                       'para todos', corto(d['tests_intro'], 90))
            a = [t['n'] for t in tests]

        def pide_integracion(renglon):
            # Dice "integracion", o nombra por numero SOLO tests de integracion ("Escribir los
            # tests 1 a 12" cuando los 12 lo son). "Los tests 1 a 28 pasan" no alcanza.
            if 'integracion' in tarea.n(renglon):
                return True
            refs = tarea.tests_mencionados(renglon)
            return bool(refs) and set(refs) <= set(a)
        b = [s for s in d['subtareas'] if pide_integracion(s)]
        cc = [x for x in d['dod'] if pide_integracion(x)]
        faltan = []
        if not a:
            faltan.append('un test de integracion en la lista')
        if not b:
            faltan.append('una subtarea que lo escriba')
        if not cc:
            faltan.append('un item en la Definicion de terminado')
        for x in faltan:
            r.hallazgo(c, 'dice "Requiere test de integracion: si" y falta %s' % x,
                       'las tres o ninguna')
        if not faltan:
            r.ok(c, 'requiere integracion: hay test, subtarea e item de DoD')
    else:
        malos = [t['n'] for t in tests if t['etiqueta_integracion']]
        if malos:
            r.hallazgo(c, 'dice "Requiere test de integracion: no" y hay tests etiquetados '
                          '"Integracion": %s' % rangos(malos))
        else:
            r.ok(c, 'no requiere integracion y ningun test se etiqueta como tal')


_RUTA = re.compile(r'(?<![\w@/.\-])((?:https?://)?(?:[\w.\-]+/)+[\w.\-]*\.'
                   r'(?:md|html|yaml|yml|json|py))(?![\w/])')


def ch_rutas(r, doc):
    c = '2b-7'
    s = re.sub(r'<pre\b.*?</pre\s*>', ' ', texto.sin_enlaces(doc), flags=re.I | re.S)
    rutas = []
    for m in _RUTA.finditer(texto.texto_plano(s)):
        if m.group(1) not in rutas:
            rutas.append(m.group(1))
    for x in rutas:
        r.hallazgo(c, 'ruta sin enlace: "%s"' % x, 'toda ruta o documento va como <a href>')
    if not rutas:
        r.ok(c, 'no hay rutas ni documentos fuera de un <a href>')


_TAGS_PRE = re.compile(r'</?(?:a|b|i|u|em|strong|br|span|code|font|sub|sup)\b[^>]*>', re.I)


def ch_markdown(r, doc, formato='html'):
    c = '2b-9'
    if formato == 'markdown':
        r.ok(c, 'la Descripcion es markdown (el formato del tablero): no se busca markdown crudo')
        return
    malos = 0
    if '```' in doc:
        r.hallazgo(c, 'hay fences de markdown (```): Azure los muestra literales')
        malos += 1
    sin_pre = re.sub(r'<pre\b.*?</pre\s*>', '\n', doc, flags=re.I | re.S)
    sin_code = re.sub(r'<code\b[^>]*>.*?</code\s*>', ' ', sin_pre, flags=re.I | re.S)
    plano = texto.texto_plano(sin_code)
    if '**' in plano:
        i = plano.find('**')
        r.hallazgo(c, 'hay "**" de markdown', corto(plano[max(0, i - 40):i + 40]))
        malos += 1
    renglones = [l for l in plano.split('\n')
                 if l.startswith(('- ', '* ', '| ')) or re.match(r'#{1,6} ', l)]
    if renglones:
        r.hallazgo(c, '%d renglones que empiezan como markdown ("- ", "* ", "| ", "# ")'
                   % len(renglones), ' / '.join(corto(x, 50) for x in renglones[:3]))
        malos += 1
    links = re.findall(r'\[[^\]\n]+\]\((?:https?://|/|\.|#)[^)\s]*\)', plano)
    if links:
        r.hallazgo(c, 'enlaces de markdown [texto](url)', ' / '.join(corto(x, 60) for x in links[:3]))
        malos += 1
    tildes = re.findall(r'`[^`\n]+`', plano)
    if tildes:
        r.hallazgo(c, 'codigo entre comillas invertidas de markdown; va en <code>',
                   ' / '.join(corto(x, 40) for x in tildes[:3]))
        malos += 1
    for k, p in enumerate(tarea.pres(doc)):
        q = _TAGS_PRE.sub('', p)
        if '<' in q or '>' in q:
            i = min(x for x in (q.find('<'), q.find('>')) if x >= 0)
            r.hallazgo(c, 'dentro del <pre> %d hay "<" o ">" sin escapar (&lt; &gt;)' % (k + 1),
                       corto(q[max(0, i - 30):i + 30].replace('\n', ' ')))
            malos += 1
    if not malos:
        r.ok(c, 'sin markdown crudo ni escapes rotos')


def ch_phi(r, doc):
    # lo inequivoco (un email real, un CUIT) es HALLAZGO; lo ambiguo, AVISO (bin/auditoria/phi.py)
    phi.revisar(r, '2b-10', doc)


def ch_guardarrail(r, d):
    c = '2b-11/AT-8'
    guard = [t for t in d['tests'] if t['es_guardarrail']]
    if not guard:
        r.ok(c, 'ningun test se declara guardarrail')
        return
    sin_frase = [t['n'] for t in guard if not t['tiene_frase_rojo']]
    if sin_frase:
        r.hallazgo(c, 'guardarrailes sin la frase "se pone en rojo si ...": %s' % rangos(sin_frase),
                   'sin la frase la etiqueta no vale: se le exige su rojo previo')
    dod = [x for x in d['dod'] if 'guardarrail' in tarea.n(x)]
    if not dod:
        r.hallazgo(c, 'hay %d guardarrailes y la Definicion de terminado no los exceptua del '
                      'rojo previo' % len(guard))
    else:
        nums = set()
        for x in dod:
            for fr in re.split(r'(?<=\.)\s+', x):
                if 'guardarrail' in tarea.n(fr):
                    nums.update(tarea.tests_mencionados(fr))
        reales = set(t['n'] for t in guard)
        if nums and nums != reales:
            r.aviso(c, 'el DoD nombra como guardarrailes %s y en la lista son %s'
                    % (rangos(nums), rangos(reales)))
    if not sin_frase and dod:
        r.ok(c, '%d guardarrailes, todos con "se pone en rojo si", y el DoD los exceptua'
             % len(guard), rangos(t['n'] for t in guard))


def ch_modos(r, d, capa):
    c = 'AT-11'
    if not d['hay_modos']:
        if capa == 'ui':
            r.ok(c, 'N/A: Tarea de solo UI/config')
        else:
            r.hallazgo(c, 'falta la seccion "Modos de falla evaluados"',
                       'su ausencia no se distingue de "no habia nada que declarar"')
        return
    faltan = [f for f in tarea.FAMILIAS if f not in d['modos_falla']]
    vacias = [f for f in tarea.FAMILIAS
              if f in d['modos_falla'] and len(d['modos_falla'][f].strip(' .')) < 3]
    for f in faltan:
        r.hallazgo(c, 'falta la familia "%s" en Modos de falla' % f,
                   'cada familia: cubierta por un test o descartada con su motivo')
    for f in vacias:
        r.hallazgo(c, 'la familia "%s" esta vacia' % f)
    if not faltan and not vacias:
        r.ok(c, 'las seis familias de Modos de falla estan escritas')


def ch_tests_compuestos(r, d):
    """AT-6b: un item de 'Tests a escribir PRIMERO' con dos o mas comportamientos ('a -> x; b -> y') obliga al worker a un
    test con varias condiciones o a partir el item; se avisa para que lo decida quien redacta."""
    c = 'AT-6b'
    compuestos = []
    for t in d.get('tests') or []:
        txt = t.get('texto') or t.get('cabeza') or t.get('txt') or ''
        if isinstance(txt, str) and (txt.count('->') > 1 or ';' in txt):
            compuestos.append(str(t.get('n') or t.get('numero') or '?'))
    if compuestos:
        r.aviso(c, 'items con dos o mas comportamientos (mas de un "->" o un ";"): %s' % ', '.join(compuestos),
                'un item = un comportamiento; si son dos aserciones del mismo contrato, decirlo en el item')
    else:
        r.ok(c, 'cada item de la lista enumera un solo comportamiento')


def ch_datos_a_confirmar(r, d):
    c = 'AT-14'
    if not d['hay_datos_a_confirmar']:
        r.hallazgo(c, 'falta la seccion "Datos a confirmar"',
                   'obligatoria: sin pendientes se escribe "Ninguno."')
        return
    dac = d['datos_a_confirmar']
    if not dac:
        r.hallazgo(c, '"Datos a confirmar" esta vacia', 'sin pendientes se escribe "Ninguno."')
        return
    if dac == ['Ninguno.']:
        r.ok(c, '"Datos a confirmar" declara "Ninguno."')
        return
    total = len(d['tests'])
    por_n = {t['n']: t for t in d['tests']}
    malos = 0
    for item in dac:
        refs = tarea.tests_mencionados(item)
        no_existen = [x for x in refs if x not in por_n]
        sin_marca = [x for x in refs if x in por_n and not por_n[x]['tiene_warn']]
        if no_existen:
            r.hallazgo(c, 'un pendiente nombra tests que no existen: %s' % rangos(no_existen),
                       'la lista tiene %d tests; pendiente: %s' % (total, corto(item, 80)))
            malos += 1
        if sin_marca:
            r.hallazgo(c, 'tests que dependen de un pendiente y no traen la marca %s: %s'
                       % (WARN, rangos(sin_marca)), 'pendiente: %s' % corto(item, 90))
            malos += 1
    if not malos:
        r.ok(c, '%d pendientes declarados; los tests que nombran traen la marca %s'
             % (len(dac), WARN))


def ch_contrato(r, d, capa):
    """AT-3 (codigos del contrato y valores de enum) y AT-2 (filas de Casos de error)."""
    if capa in ('front', 'ui'):
        r.ok('AT-3', 'N/A: Tarea de %s, no define contrato propio' % capa)
        r.ok('AT-2', 'N/A: Tarea de %s, sin tabla "Casos de error" propia' % capa)
        return
    textos = [t['texto'] for t in d['tests']]
    # AT-3
    c = 'AT-3'
    if not d['hay_contrato']:
        r.no_auditable(c, 'falta el Contrato tecnico: no hay codigos ni catalogos que contar')
    elif d['contrato'] is None:
        r.aviso(c, 'el Contrato tecnico no trae un <pre> (fragmento OpenAPI): no hay codigos que '
                   'contar mecanicamente')
    else:
        malos = 0
        if not d['codigos_contrato']:
            r.aviso(c, 'el contrato no declara codigos de respuesta (responses)')
        sin = [x for x in d['codigos_contrato'] if not palabra_en(x, textos)]
        if sin:
            r.hallazgo(c, 'codigos del contrato sin test: %s' % ', '.join(sin),
                       'un codigo declarado y no probado es una promesa que nadie verifica')
            malos += 1
        heredados, faltan, sueltos = [], [], []
        for e in d['enums_detalle']:
            como = palabra_en(e['valor'], textos)
            if como == 'suelto':
                sueltos.append(e['valor'])
            elif not como:
                if re.search(r'#' + texto.ancho_id() + r'|\[T-\d+\]', e['comentario']):
                    heredados.append(e['valor'])
                else:
                    faltan.append(e['valor'])
        if faltan:
            r.hallazgo(c, 'valores de enum que ningun test nombra: %s' % ', '.join(faltan),
                       'ejercitar dos de tres no prueba que el tercero este aceptado')
            malos += 1
        if heredados:
            r.aviso(c, 'valores de enum sin test que el contrato marca como de otra Tarea: %s'
                    % ', '.join(heredados))
        if sueltos:
            r.aviso(c, 'valores de enum que aparecen solo como texto, no literales: %s'
                    % ', '.join(sueltos))
        if not malos:
            r.ok(c, '%d codigos y %d valores de enum del contrato aparecen en los tests'
                 % (len(d['codigos_contrato']), len(d['enums'])))
    # AT-2
    c = 'AT-2'
    if not d['hay_casos_error']:
        r.no_auditable(c, 'falta "Casos de error": no hay filas que cruzar con los tests')
        return
    filas = d['casos_error']
    if not filas:
        r.hallazgo(c, '"Casos de error" no tiene tabla con filas')
        return
    malos = 0
    for k, f in enumerate(filas, 1):
        nombre = 'fila %d ("%s")' % (k, corto(f['condicion'], 50))
        ht = f['codigos_http']
        er = f['codigos_error']
        if tarea.n(f['codigo']).startswith('no es error'):
            continue
        if not ht and not er and not f['excepcion']:
            r.aviso(c, '%s sin codigo HTTP ni codigo de error reconocible' % nombre,
                    corto(f['codigo'] + ' | ' + f['payload'], 80))
            continue
        faltan = [x for x in ht + er if not palabra_en(x, textos)]
        if not ht and not er:
            faltan += [x for x in f['excepcion'] if not palabra_en(x, textos)]
        if faltan:
            r.hallazgo(c, '%s: ningun test tiene %s' % (nombre, ', '.join(faltan)),
                       'cada fila de Casos de error tiene su test')
            malos += 1
            continue
        if ht and er:
            juntos = any(all(palabra_en(x, [t]) for x in ht[:1] + er[:1]) for t in textos)
            if not juntos:
                r.aviso(c, '%s: el codigo %s y %s estan en tests distintos, ninguno los tiene '
                           'juntos' % (nombre, ht[0], er[0]))
    if not malos:
        r.ok(c, 'las %d filas de Casos de error tienen sus codigos en algun test' % len(filas))


def ch_validaciones(r, d):
    c = 'AT-1'
    if not d['validaciones']:
        return
    textos = [t['texto'] for t in d['tests']]
    sin = []
    for campo in d['validaciones_campos']:
        if campo and not palabra_en(campo, textos) and campo not in sin:
            sin.append(campo)
    for campo in sin:
        r.aviso(c, 'la validacion de "%s" no aparece nombrada en ningun test' % corto(campo, 50),
                'heuristica: confirmar a mano (una regla por test)')
    if not sin:
        r.ok(c, 'cada campo de Validaciones aparece en algun test (heuristica)')


# " y cuando" / " y si" en la entrada: una segunda condicion. " y sin" / " y con" no entran: en
# las Tareas reales casi siempre son datos de la MISMA condicion ("sin nombre, sin localidad y
# sin provincia").
_Y_CONDICION = re.compile(r'\sy\s+(?:cuando|si)\b', re.I)
# Dos "entrada -> resultado" separados por ';' o por un punto: dos casos en un item. Una cadena
# "A -> B -> C" (un camino) no cuenta.
_DOS_CASOS = re.compile('(?:' + FLECHA + '|->)[^;' + FLECHA + r']*(?:;|\.\s)[^' + FLECHA +
                        ']*(?:' + FLECHA + '|->)')


def ch_conjunciones(r, d):
    c = 'AT-7'
    vistos = []
    for t in d['tests']:
        if t['es_esquema'] and t['filas']:
            continue
        s = _sin_comillas_ni_codigo(t['html'])
        # La frase del guardarrail describe la regresion, no las condiciones del test.
        s = re.split(r'se\s+pone\s+en\s+rojo\s+si', s, flags=re.I)[0]
        motivo = None
        if re.search(r'\so\s', ' ' + s + ' '):
            motivo = '" o "'
        elif not t['es_esquema'] and _DOS_CASOS.search(s):
            motivo = 'dos pares entrada -> resultado'
        else:
            entrada = re.split(FLECHA + '|->', s)[0]
            if _Y_CONDICION.search(entrada):
                motivo = '" y " entre dos condiciones'
        if motivo:
            vistos.append(t['n'])
            r.aviso(c, 'test %d: %s; puede ser dos casos en un item' % (t['n'], motivo),
                    corto(t['cabeza'], 100))
    if not vistos and d['tests']:
        r.ok(c, 'ningun test une dos condiciones con " o " / " y " (heuristica)')


def ch_esquemas(r, d):
    c = 'ESQ'
    esq = [t for t in d['tests'] if t['es_esquema']]
    if not esq:
        return
    malos, viejos = 0, []
    for t in esq:
        if t['filas_ol']:
            r.hallazgo(c, 'test %d: las filas del Esquema van en <ol>; van en <ul> (con <ol> se '
                          'rompe la numeracion)' % t['n'])
            malos += 1
            continue
        if t['filas']:
            if len(t['filas']) < 2:
                r.hallazgo(c, 'test %d: el Esquema tiene %d fila; necesita 2 o mas'
                           % (t['n'], len(t['filas'])))
                malos += 1
            sin = [k for k, f in enumerate(t['filas'], 1) if not flechas(f)]
            if sin:
                r.hallazgo(c, 'test %d: filas del Esquema sin flecha entrada -> resultado: %s'
                           % (t['n'], rangos(sin)), 'una fila sin resultado no es verificable')
                malos += 1
        else:
            viejos.append(t['n'])
            if not flechas(t['cabeza']):
                r.hallazgo(c, 'test %d: Esquema sin filas y sin ninguna flecha entrada -> '
                              'resultado' % t['n'], corto(t['cabeza'], 90))
                malos += 1
    if viejos:
        r.aviso(c, 'formato viejo: Esquemas con las filas en el renglon (%s); van en un <ul> '
                   'anidado, una fila por caso' % rangos(viejos))
    if not malos:
        r.ok(c, '%d Esquemas con sus filas y su flecha' % len(esq), rangos(t['n'] for t in esq))


def ch_invariante(r, d, capa):
    if capa != 'back' or not d['tests']:
        return
    if not any(t['es_invariante'] for t in d['tests']):
        r.aviso('AT-9', 'ningun test se etiqueta "Invariante": confirmar que haya una invariante '
                        'de negocio protegida')
    else:
        r.ok('AT-9', 'hay al menos un test etiquetado "Invariante"')


def ch_tamano(r, d):
    total = len(d['tests'])
    if total > 30:
        r.aviso('TAM', '%d tests: conviene partir la Tarea (plantilla: Tamano y forma)' % total,
                'no cambia el veredicto; se parte, no se recorta la lista')
    else:
        r.ok('TAM', '%d tests (30 o menos)' % total)
    r.para_el_auditor.append('2b-8: Esfuerzo original, Actividad, el tag y el Parent son campos '
                             'de Azure, no de la Descripcion: se miran en la tarjeta')


# ---------------------------------------------------------------------------------------
# Tarea de prueba de punta a punta (plantillas/tarea-punta-a-punta.md)
# ---------------------------------------------------------------------------------------

PARA_EL_AUDITOR_E2E = [
    'E2E-4: cada texto literal del Entonces sale de la fuente que decide (el Cerebro, la maqueta que '
    'declara la Historia, la Historia), y su fuente esta citada; nunca de lo que muestra la app.',
    'E2E-4: si el test verifica la base, nombra tabla, columna y valor; si pide back y front, '
    'nombra el endpoint del contrato (sin dobles: la prueba espera la respuesta del back).',
    'E2E-2: los valores de cada dato de prueba son los de la ficha (el script solo mira que el '
    'dato este en la ficha y que la Tarea traiga algun valor).',
    'E2E-3: la carga base alcanza para completar lo que la prueba no verifica (datos de otras '
    'pantallas, tramos, fechas).',
    'AT-5: contradicciones entre Historias (una dice que se muestra algo y otra que no): se '
    'preguntan, nunca se elige una.',
]

# Resultados que no se pueden verificar: nunca van en el Entonces (sin acentos, minusculas).
_VAGOS = ('correctamente', 'confirma el guardado', 'se ven sus datos', 'funciona bien',
          'como corresponde', 'lo esperado', 'sin errores', 'se ve bien', 'adecuadamente',
          'de forma adecuada', 'se guarda bien', 'segun corresponda')
_PARTES = re.compile(r'^\W*(?:[^:]{0,40}:\s*)?dado\b(.*?)\bcuando\b(.*?)\bentonces\b(.*)$',
                     re.I | re.S)
# El literal se busca en el TEXTO (sin etiquetas): sobre el HTML crudo, un href="..." o un
# style="..." contaba como valor. El <code> se mira aparte, sobre el HTML.
_LIT_TEXTO = re.compile('[' + chr(0xab) + '][^' + chr(0xbb) + ']+[' + chr(0xbb) + ']|"[^"]+"|' +
                        chr(0x201c) + '[^' + chr(0x201d) + ']+' + chr(0x201d))
_CODE = re.compile(r'<code\b[^>]*>' + r'(?!' + r'\s*</code)', re.I)
_P_NNN = re.compile(r'\bP-\d{3}\b')
# Un literal que no dice nada verificable ("correcta", "bien"): no cuenta como resultado literal.
# No estan "ok", "completa" ni "valida": pueden ser el texto real de un boton o de un estado.
_LIT_VACIOS = ('correcta', 'correcto', 'bien', 'exitoso', 'exitosa', 'adecuado', 'adecuada',
               'esperado', 'esperada', 'satisfactorio', 'satisfactoria', 'como corresponde')
# Negaciones: se miran en la MISMA frase, hasta 5 palabras antes o despues de lo negado.
_NEGADORES = ('no', 'ni', 'sin', 'nunca', 'ningun', 'ninguno', 'ninguna', 'tampoco')
_VENTANA = 5
# Una negacion no cruza una conjuncion ("en local y en el desplegado sin mocks"), y despues de
# la palabra solo niegan los adverbios ("desplegado: no", "MR nunca"): "MR sin conflictos" no niega el MR.
_CONJUNCIONES = ('y', 'e', 'o', 'u', 'sino', 'pero', 'aunque')
_NIEGAN_DESPUES = ('no', 'nunca', 'tampoco')
_MR = re.compile(r'^(?:mr|mrs|pr|prs)$')


def _prep(plano):
    """Normaliza un texto (ya sin tildes y en minusculas) para leer negaciones: "en lugar del",
    "en vez de" y "reemplaza al" niegan como "sin"; "merge request"/"pull request" son "mr"; y
    "X: no" queda pegado a su X."""
    plano = re.sub(r'\ben (?:lugar|vez) de(?:l| un| una| el| la)?\b', ' sin ', plano)
    plano = re.sub(r'\breemplazan? (?:al|el|a la|a)\b', ' sin ', plano)
    plano = re.sub(r'\b(?:merge|pull) requests?\b', ' mr ', plano)
    return re.sub(r'\b(\w+)\s*:\s*(no|nunca)\b', r'\1 \2', plano)


def _menciones(plano, es_palabra):
    """(palabras de la frase, posicion) de cada mencion; las frases se cortan en . ; : , ( )."""
    for frase in re.split(r'[.;:,()\[\]!?]|\s[-' + chr(0x2013) + chr(0x2014) + r']\s', _prep(plano)):
        ws = re.findall(r'\w+', frase)
        for i, w in enumerate(ws):
            if es_palabra(w):
                yield ws, i


def _negada(ws, i):
    """True si la palabra ws[i] esta negada en su clausula: un negador hasta _VENTANA palabras
    antes, o un adverbio de negacion hasta _VENTANA despues, sin cruzar una conjuncion."""
    ini = i
    while ini > 0 and i - ini < _VENTANA and ws[ini - 1] not in _CONJUNCIONES:
        ini -= 1
    fin = i + 1
    while fin < len(ws) and fin - i <= _VENTANA and ws[fin] not in _CONJUNCIONES:
        fin += 1
    return (any(w in _NEGADORES for w in ws[ini:i]) or
            any(w in _NIEGAN_DESPUES for w in ws[i + 1:fin]))


def _literal(html):
    """True si el fragmento trae un valor literal: texto entre comillas o un <code> no vacio."""
    return bool(_CODE.search(html or '')) or bool(_LIT_TEXTO.search(texto.texto_plano(html or '')))


def _literales_vacios(html):
    """True si TODOS los literales entre comillas del fragmento son palabras que no verifican nada
    ("correcta", "bien") y no hay <code>: un literal asi no es un resultado literal."""
    if _CODE.search(html or ''):
        return False
    lits = [m.group(0)[1:-1] for m in _LIT_TEXTO.finditer(texto.texto_plano(html or ''))]
    signos = ' .!?' + chr(0xa1) + chr(0xbf)
    return bool(lits) and all(tarea.n(x).lower().strip(signos) in _LIT_VACIOS for x in lits)


def _afirma(texto_n, palabra):
    """True si la palabra aparece al menos una vez sin una negacion cerca en su frase ("no en el desplegado",
    "sin desplegado", "en el desplegado todavia no", "desplegado: no")."""
    return any(not _negada(ws, i) for ws, i in _menciones(texto_n, lambda w: w == palabra))


def _pide_mr(dod):
    """True si la Definicion de terminado pide un MR/PR en alguna frase sin negarlo ("sin MR", "no se
    requiere un MR", "MR: no aplica", "la evidencia reemplaza al merge request" no cuentan)."""
    return any(not _negada(ws, i) for ws, i in _menciones(tarea.n(dod).lower(), _MR.match))


def _tramos_por_dato(html):
    """[(id, tramo html)] de un renglon de "Datos de prueba": cada dato con lo que va desde su id
    hasta el id siguiente; lo que hay antes del primero va con el primero."""
    ms = [m for m in tarea.ID_DATO.finditer(html or '') if m.group(1) in tarea.ids_dato(m.group(1))]
    tramos = {}                  # un id que se repite junta sus tramos
    for k, m in enumerate(ms):
        ini = 0 if k == 0 else m.start()
        fin = ms[k + 1].start() if k + 1 < len(ms) else len(html)
        tramos[m.group(1)] = tramos.get(m.group(1), '') + html[ini:fin]
    return list(tramos.items())


def _partes(t):
    """(dado, cuando, entonces) del html de un test, o None si no tiene la forma."""
    s = re.sub(r'<ul\b.*?</ul\s*>', ' ', t['html'], flags=re.I | re.S)
    m = _PARTES.match(re.sub(r'\s+', ' ', s))
    return m.groups() if m else None


def _declarados(d):
    """Numeros de test que nombra algun item de "Datos a confirmar"."""
    res = set()
    for item in d['datos_a_confirmar']:
        if item != 'Ninguno.':
            res.update(tarea.tests_mencionados(item))
    return res


def ch_e2e_tests(r, d, ids_definidos, ficha, ids_pendientes=()):
    """E2E-4: Dado (dato concreto) . Cuando (accion) . Entonces (literal), con regla."""
    c = 'E2E-4'
    if not d['tests']:
        r.hallazgo(c, 'no hay tests numerados en "Tests a escribir PRIMERO"')
        return
    declarados = _declarados(d)
    malos, fixme, reportados = 0, [], []
    for t in d['tests']:
        # Un pendiente declarado perdona solo lo que puede estar pendiente (el literal, un dato a
        # definir). La regla, un dato que no existe en la ficha y la forma del test son DURAS: no
        # las perdona ningun aviso.
        faltas, duras = [], []
        p = _partes(t)
        if not p:
            duras.append('no tiene la forma "Dado ... Cuando ... Entonces ..."')
            # Igual se mira el resto: la entrada (antes de la flecha) y el resultado (despues).
            partes = re.split(FLECHA + '|->|&rarr;', t['html'], maxsplit=1)
            p = (partes[0], '', partes[-1])
        if p:
            dado, _cuando, entonces = p
            ids = tarea.ids_dato(texto.texto_plano(dado))
            if not ids and not _literal(dado):
                faltas.append('el Dado no trae un dato de prueba concreto (un dato de la ficha o '
                              'un valor literal)')
            for x in ids:
                if ficha is not None and x not in ficha:
                    duras.append('%s no esta en la ficha de datos de prueba' % x)
                elif x in ids_pendientes:
                    faltas.append('%s esta a definir en "Datos de prueba"' % x)
                elif x not in ids_definidos:
                    faltas.append('%s no esta con sus valores en "Datos de prueba"' % x)
            if not _literal(entonces):
                faltas.append('el Entonces no trae el resultado literal (entre comillas o en '
                              '<code>)')
            elif _literales_vacios(entonces):
                faltas.append('el literal del Entonces no verifica nada (%s)'
                              % ', '.join(m.group(0) for m in _LIT_TEXTO.finditer(
                                  texto.texto_plano(entonces))))
            vago = [v for v in _VAGOS if v in tarea.n(_sin_comillas_ni_codigo(entonces)).lower()]
            if vago:
                faltas.append('resultado vago: "%s"' % vago[0])
        if not t['reglas']:
            duras.append('no cita ninguna regla [RN-...] / [DEC-...]')
        if not faltas and not duras:
            continue
        if not duras and t['tiene_warn'] and t['n'] in declarados:
            fixme.append(t['n'])
            r.aviso(c, 'test %d: %s; tiene su %s declarado en "Datos a confirmar": queda '
                       'test.fixme' % (t['n'], '; '.join(faltas), WARN), corto(t['cabeza'], 100))
            continue
        malos += 1
        reportados.append(t['n'])
        if duras and t['tiene_warn'] and t['n'] in declarados:
            motivo = 'el %s declarado no perdona esto' % WARN
        elif t['tiene_warn']:
            motivo = 'tiene %s pero ningun item de "Datos a confirmar" lo nombra' % WARN
        else:
            motivo = 'sin %s declarado' % WARN
        r.hallazgo(c, 'test %d: %s (%s)' % (t['n'], '; '.join(duras + faltas), motivo),
                   corto(t['cabeza'], 100))
    sin_declarar = [t['n'] for t in d['tests'] if t['tiene_warn'] and t['n'] not in declarados
                    and t['n'] not in reportados]
    if sin_declarar:
        r.hallazgo(c, 'tests con %s que ningun item de "Datos a confirmar" nombra: %s'
                   % (WARN, rangos(sin_declarar)), 'el pendiente se declara con el test que bloquea')
        malos += 1
    bloqueados = sorted(set(fixme) | set(t['n'] for t in d['tests']
                                         if t['tiene_warn'] and t['n'] in declarados
                                         and t['n'] not in reportados))
    if bloqueados:
        r.aviso(c, 'tests %s: tienen su %s declarado; escribir-pruebas-punta-a-punta los deja '
                   'test.fixme hasta que se cierre' % (rangos(bloqueados), WARN))
    if not malos:
        r.ok(c, '%d tests con dato concreto, accion, resultado literal y regla, o con su %s '
                'declarado' % (len(d['tests']), WARN))


def ch_e2e_bloques(r, secs, d):
    """E2E-1 Ambiente, E2E-2 Datos de prueba, E2E-3 Carga base, E2E-5 Definicion de terminado.
    Devuelve (definidos, pendientes): los ids que "Datos de prueba" trae con algun valor, y los
    que trae a definir, con su marca declarada en "Datos a confirmar"."""
    _, amb = tarea.buscar(secs, 'ambiente')
    if amb is None:
        r.hallazgo('E2E-1', 'falta la seccion "Ambiente"')
    else:
        a = tarea.n(texto.texto_plano(amb)).lower()
        # DEC-011: local siempre; el desplegado solo si hay uno autorizado (inventario) y lo decide el dev. Sin desplegado, la
        # evidencia local queda en la tarjeta y el cierre no se propone: una Tarea que no lo nombra, o que lo condiciona, es valida.
        if not _afirma(a, 'local'):
            r.hallazgo('E2E-1', '"Ambiente" no afirma que corre en local',
                       'fijo: corre en local; en el ambiente desplegado, solo si esta autorizado (DEC-011); el cierre, solo con la '
                       'corrida en el desplegado en verde')
        elif _afirma(a, 'desplegado'):
            r.ok('E2E-1', '"Ambiente" dice local y, si esta autorizado, el desplegado')
        else:
            r.ok('E2E-1', '"Ambiente" dice local (el desplegado, solo si esta autorizado)')
    definidos, pendientes = [], []
    dac = ' '.join(x for x in d['datos_a_confirmar'] if x != 'Ninguno.')
    _, dat = tarea.buscar(secs, 'datos de prueba')
    if dat is None:
        r.hallazgo('E2E-2', 'falta la seccion "Datos de prueba"')
    else:
        malos = 0
        if not re.search(r'href="[^"]*datos-de-prueba\.md', dat, re.I):
            r.hallazgo('E2E-2', '"Datos de prueba" no enlaza la ficha de datos de prueba',
                       tarea.FICHA_DATOS_DE_PRUEBA)
            malos += 1
        renglones = tarea.items(dat) or [dat]
        for li in renglones:
            # Dato por dato: el tramo de cada dato va desde su id hasta el id siguiente (lo que
            # hay antes del primero es del primero). Los valores ganan: un dato con valores y una
            # nota "(en el desplegado, aviso P-nnn)" esta definido; uno sin valores y con el aviso esta
            # a definir.
            for x, tramo in _tramos_por_dato(li):
                plano_t = texto.texto_plano(tramo)
                if _literal(tramo):
                    definidos.append(x)
                elif WARN in plano_t:
                    # A definir: vale si el pendiente esta declarado (su P-nnn, o el dato mismo,
                    # en "Datos a confirmar"). Las pruebas que lo usan llevan su marca (E2E-4).
                    ps = _P_NNN.findall(plano_t)
                    faltan = [q for q in ps if q not in dac] if ps else ([] if x in dac else [x])
                    if faltan:
                        r.hallazgo('E2E-2', '%s esta a definir y "Datos a confirmar" no declara %s'
                                   % (x, ', '.join(faltan)), corto(plano_t, 100))
                        malos += 1
                    else:
                        pendientes.append(x)
                        r.aviso('E2E-2', '%s esta a definir (%s), declarado en "Datos a confirmar": '
                                         'las pruebas que lo usan quedan test.fixme'
                                % (x, ', '.join(ps) or WARN), corto(plano_t, 100))
                else:
                    r.hallazgo('E2E-2', '%s sin sus valores: va con los que usa la prueba '
                                        '(documento, nombre, estado...), de la ficha' % x,
                               corto(plano_t, 100))
                    malos += 1
        if not malos:
            r.ok('E2E-2', '"Datos de prueba" enlaza la ficha y trae los valores de %s'
                 % (', '.join(definidos) or 'ningun dato'))
    _, cb = tarea.buscar(secs, 'carga base')
    if cb is None:
        r.hallazgo('E2E-3', 'falta la seccion "Carga base"')
    elif len(texto.texto_plano(cb).split()) < 3:
        r.hallazgo('E2E-3', '"Carga base" esta vacia', 'con que datos se completa lo que la '
                                                         'prueba no verifica, o cual comun se usa')
    else:
        r.ok('E2E-3', '"Carga base" escrita')
    if not d['hay_dod']:
        r.hallazgo('E2E-5', 'falta la "Definicion de terminado"')
    else:
        dod = '. '.join(d['dod'])
        malos = 0
        if _pide_mr(dod):
            r.hallazgo('E2E-5', 'la Definicion de terminado pide un MR',
                       'en una Tarea de punta a punta la evidencia lo reemplaza')
            malos += 1
        if 'evidencia' not in tarea.n(dod).lower():
            r.hallazgo('E2E-5', 'la Definicion de terminado no pide la evidencia adjunta y el '
                                'comentario en la tarjeta')
            malos += 1
        if not malos:
            r.ok('E2E-5', 'la Definicion de terminado pide la evidencia, no un MR')
    return definidos, pendientes


def auditar_punta_a_punta(r, doc, ruta, criterios, error_historia, ruta_historia, indice,
                          esqueleto, error_esqueleto, ficha, error_ficha, formato='html'):
    d = tarea.parsear(doc, ruta, clave_sdd='que prueba')
    secs = [(t, x) for t, x in texto.secciones(doc) if t]
    r.ok('E2E-0', 'Tarea de prueba de punta a punta: etiqueta punta-a-punta (o Actividad Testing) y '
                  'titulo "Prueba de punta a punta: ..."', 'se usa el esqueleto de ' + tarea.PLANTILLA_PUNTA_A_PUNTA)
    ch_secciones(r, d, 'e2e', esqueleto, error_esqueleto, tarea.PLANTILLA_PUNTA_A_PUNTA)
    ch_reglas(r, d, doc, indice)
    ch_ids(r, d, doc)
    ch_numeracion(r, d, 'e2e')
    ch_escenarios(r, d, 'e2e', criterios, error_historia, ruta_historia)
    ch_rutas(r, doc)
    ch_markdown(r, doc, formato)
    ch_phi(r, doc)
    definidos, pendientes = ch_e2e_bloques(r, secs, d)
    if ficha is None:
        r.no_auditable('E2E-2', 'no pude leer la ficha %s: no se mira que cada dato este en ella'
                       % tarea.FICHA_DATOS_DE_PRUEBA, error_ficha or '')
    ch_e2e_tests(r, d, definidos, ficha, pendientes)
    ch_datos_a_confirmar(r, d)
    ch_esquemas(r, d)
    ch_tamano(r, d)
    esc = historia.escenarios(criterios) if criterios else None
    r.datos.update({
        'tipo': 'punta-a-punta',
        'tests': len(d['tests']),
        'escenarios_padre': len(esc) if esc is not None else None,
        'filas_sdd': len(d['sdd_filas']),
        'no_cubre': len(d['no_cubre']),
        'largo_caracteres': len(doc),
    })
    r.para_el_auditor = list(PARA_EL_AUDITOR_E2E) + [
        x for x in PARA_EL_AUDITOR if x.startswith(('AT-13', '2b-10'))] + r.para_el_auditor
    return r


# ---------------------------------------------------------------------------------------
# Armado
# ---------------------------------------------------------------------------------------

def _auditar(doc, ruta='', criterios=None, error_historia=None, ruta_historia=None,
            indice=None, esqueleto=None, error_esqueleto=None, titulo=None, actividad=None,
            esqueleto_e2e=None, error_esqueleto_e2e=None, ficha=None, error_ficha=None, etiquetas=None,
            formato=None):
    """Corre todos los chequeos sobre la Descripcion de la Tarea (html o markdown). Devuelve el Reporte.

    formato: 'html' (el de Azure), 'markdown' (el de un tablero que lo muestra: local, GitLab Issues, otros)
    o None, que lo detecta sin ambiguedad (texto.detectar_formato) y, si no puede, pide --formato (SIN DATOS).
    La Descripcion en markdown se lleva al mismo html simple (texto.markdown_a_html) y corre los mismos
    chequeos; el chequeo de markdown crudo (2b-9) no aplica.

    Con titulo y etiquetas (o actividad) de una Tarea de prueba de punta a punta (tarea.es_punta_a_punta),
    se audita contra su plantilla y con los chequeos E2E-n."""
    r = rep.Reporte(HERRAMIENTA, ruta or '<tarea>')
    if doc is None or not doc.strip():
        r.falta_insumo('la Tarea vino vacia')
        return r
    if formato not in (None, 'html', 'markdown'):
        r.falta_insumo('--formato tiene que ser markdown o html (vino %r)' % (formato,))
        return r
    if formato is None:
        formato = texto.detectar_formato(doc)
        if formato is None:
            r.falta_insumo('no puedo saber si la Descripcion es html o markdown sin ambiguedad (las dos formas '
                           'juntas, o ninguna seccion): pasa --formato markdown o --formato html')
            return r
    if formato == 'markdown':
        doc = texto.descripcion_markdown_a_html(doc)   # sin el encabezado propio ni los "## Comentarios" de una tarjeta local
    if not re.search(r'<h3\b', doc, re.I):
        r.falta_insumo('la Tarea no tiene ninguna seccion %s: no parece la Descripcion de una '
                       'Tarea' % ('### (h3)' if formato == 'markdown' else '<h3>'))
        return r
    r.datos['formato'] = formato
    if criterios and texto.detectar_formato(criterios) != 'html':
        criterios = texto.markdown_a_texto(criterios)   # los Criterios de la Historia, en Markdown o texto plano
    largo = len(doc)
    doc = tarea.celdas_separadas(doc)
    if tarea.es_punta_a_punta(titulo, actividad, etiquetas):
        return auditar_punta_a_punta(r, doc, ruta, criterios, error_historia, ruta_historia,
                                     indice, esqueleto_e2e, error_esqueleto_e2e, ficha,
                                     error_ficha, formato)
    if tarea.titulo_punta_a_punta(titulo):
        r.no_auditable('E2E-0', 'el titulo es de prueba de punta a punta y falta la etiqueta punta-a-punta '
                                '(o la Actividad Testing, en un tablero que la declara; o no se paso '
                                '--etiquetas)',
                       'el criterio es las dos cosas: se audita con la plantilla general')
    elif tarea.menciona_punta_a_punta(titulo):
        r.hallazgo('E2E-0', 'el titulo menciona "punta a punta" pero no tiene la forma del criterio '
                            'unico ("Prueba de punta a punta: <flujo>")',
                   'si es una Tarea de punta a punta, va con ese titulo y la etiqueta punta-a-punta; si no, '
                   'que el titulo no lo diga: se audita con la plantilla general')
    elif titulo is None and tarea.parece_punta_a_punta(doc):
        r.no_auditable('E2E-0', 'la Tarea tiene la forma de una de punta a punta ("Ambiente" y '
                                '"Datos de prueba") y no se paso --titulo%s'
                       % ('' if (actividad or etiquetas) else ' ni --etiquetas'),
                       'se audita con la plantilla general: pasa --titulo y --etiquetas')
    d = tarea.parsear(doc, ruta)
    capa = d['capa']
    ch_secciones(r, d, capa, esqueleto, error_esqueleto)
    ch_reglas(r, d, doc, indice)
    ch_ids(r, d, doc)
    ch_numeracion(r, d, capa)
    ch_escenarios(r, d, capa, criterios, error_historia, ruta_historia)
    ch_integracion(r, d, capa)
    ch_rutas(r, doc)
    ch_markdown(r, doc, formato)
    ch_phi(r, doc)
    ch_guardarrail(r, d)
    ch_modos(r, d, capa)
    ch_tests_compuestos(r, d)
    ch_datos_a_confirmar(r, d)
    ch_contrato(r, d, capa)
    ch_validaciones(r, d)
    ch_conjunciones(r, d)
    ch_esquemas(r, d)
    ch_invariante(r, d, capa)
    ch_tamano(r, d)
    if d['capa'] == 'desconocida':
        r.aviso('capa', 'no pude deducir la capa del "Alcance tecnico" (api/application/domain/'
                        'infra o front/componente): no se aplica la exencion de front; declarala con el '
                        'prefijo "Front:" o "Back:" en el titulo, o nombrando el repo en "Componente / repo"')
    esc = historia.escenarios(criterios) if criterios else None
    r.datos.update({
        'capa': capa,
        'tests': len(d['tests']),
        'escenarios_padre': len(esc) if esc is not None else None,
        'filas_sdd': len(d['sdd_filas']),
        'no_cubre': len(d['no_cubre']),
        'guardarrailes': sum(1 for t in d['tests'] if t['es_guardarrail']),
        'esquemas': sum(1 for t in d['tests'] if t['es_esquema']),
        'largo_caracteres': largo,
    })
    r.para_el_auditor = list(PARA_EL_AUDITOR) + r.para_el_auditor
    return r


def auditar(doc, ruta='', criterios=None, error_historia=None, ruta_historia=None,
            indice=None, esqueleto=None, error_esqueleto=None, titulo=None, actividad=None,
            esqueleto_e2e=None, error_esqueleto_e2e=None, ficha=None, error_ficha=None, etiquetas=None,
            formato=None):
    """Corre todos los chequeos sobre la Descripcion de la Tarea (ver _auditar). En Markdown los ids de tarjeta son de
    1 a 7 cifras (#12 del tablero local o de GitLab); en HTML, de 5 a 7 (un "punto #1" de la prosa no es una tarjeta)."""
    fmt = formato if formato in ('html', 'markdown') else texto.detectar_formato(doc or '')
    anterior = texto.usar_ids_cortos(fmt == 'markdown')
    try:
        return _auditar(doc, ruta, criterios, error_historia, ruta_historia, indice, esqueleto, error_esqueleto,
                        titulo, actividad, esqueleto_e2e, error_esqueleto_e2e, ficha, error_ficha, etiquetas, formato)
    finally:
        texto.usar_ids_cortos(anterior)


def main(argv=None):
    p = argparse.ArgumentParser(
        prog='auditar-tarea.py',
        description='Auditoria mecanica de una Tarea. 0 = sin hallazgos, 1 = hallazgos o no '
                    'auditables, 2 = SIN DATOS.')
    p.add_argument('tarea', help='html de la Descripcion de la Tarea')
    p.add_argument('--historia', help='html de los Criterios de aceptacion de la Historia padre')
    p.add_argument('--titulo', help='titulo de la Tarea (con --etiquetas reconoce una Tarea de '
                                    'prueba de punta a punta)')
    p.add_argument('--etiquetas', help='etiquetas de la Tarea, separadas por comas (la de punta a punta es '
                                       'punta-a-punta)')
    p.add_argument('--actividad', help='Actividad de la Tarea (Development, Testing...), SOLO en un tablero '
                                       'que tiene ese campo y lo declara en tablero-autorizado')
    p.add_argument('--formato', choices=('markdown', 'html'),
                   help='formato de la Descripcion: html (Azure) o markdown (tablero local, GitLab Issues, '
                        'otros); sin esto se detecta, y si es ambiguo da SIN DATOS (un Markdown con HTML en linea, '
                        'como un <a> o un <code>, junto con "###", lo es: pasa --formato)')
    p.add_argument('--json', action='store_true', help='salida en JSON')
    p.add_argument('--salida', help='ademas, guarda el reporte en este archivo')
    a = p.parse_args(argv)
    try:
        r = rep.Reporte(HERRAMIENTA, a.tarea)
        try:
            doc = texto.leer(a.tarea)
        except (OSError, UnicodeDecodeError) as e:
            r.falta_insumo('no se pudo leer la Tarea (%s: %s)' % (type(e).__name__, e))
            return rep.emitir(r, a.json, a.salida)
        criterios, error_historia = None, None
        if a.historia:
            try:
                criterios = texto.leer(a.historia)
                if not criterios.strip():
                    criterios, error_historia = None, 'el archivo de --historia vino vacio'
            except (OSError, UnicodeDecodeError) as e:
                error_historia = 'no se pudo leer --historia (%s: %s)' % (type(e).__name__, e)
        esq, error_esq = None, None
        try:
            esq = tarea.esqueleto()
        except (OSError, UnicodeDecodeError, ValueError) as e:
            error_esq = '%s: %s' % (type(e).__name__, e)
        try:
            indice = cerebro.indice_reglas()
        except OSError:
            indice = {}
        esq_e2e, error_e2e, ficha, error_ficha = None, None, None, None
        if tarea.es_punta_a_punta(a.titulo, a.actividad, a.etiquetas):
            try:
                esq_e2e = tarea.esqueleto_punta_a_punta()
            except (OSError, UnicodeDecodeError, ValueError) as e:
                error_e2e = '%s: %s' % (type(e).__name__, e)
            try:
                ficha = tarea.ids_ficha()
            except (OSError, UnicodeDecodeError) as e:
                error_ficha = '%s: %s' % (type(e).__name__, e)
        r = auditar(doc, a.tarea, criterios, error_historia, a.historia, indice, esq, error_esq,
                    a.titulo, a.actividad, esq_e2e, error_e2e, ficha, error_ficha, a.etiquetas, a.formato)
        return rep.emitir(r, a.json, a.salida)
    except Exception as e:  # nunca 0 ni 1 por un error que no se esperaba
        sys.stderr.write('SIN DATOS -- error inesperado en auditar-tarea (%s: %s)\n'
                         % (type(e).__name__, e))
        return rep.SIN_DATOS


if __name__ == '__main__':
    sys.exit(main())
