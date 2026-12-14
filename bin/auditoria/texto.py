"""Utilidades de texto y HTML para las auditorias mecanicas. Solo biblioteca estandar.

El HTML de Azure es simple (h3, p, ul/ol/li, table, pre, b, i, a, br, hr), asi que se
recorre con expresiones regulares sobre las etiquetas, sin armar un arbol completo. Lo que
importa es que el recorte sea SIEMPRE el mismo para el mismo texto.
"""

import html as _html
import io
import os
import re
import unicodedata

_BLOQUE = re.compile(r'<\s*(br|/p|/li|/tr|/h[1-6]|/pre|/div|hr|/ul|/ol|/table)\b[^>]*>', re.I)
_ETIQUETA = re.compile(r'<[^>]+>')
_FIN_CELDA = re.compile(r'</t[hd]\s*>', re.I)
_NBSP = chr(0xa0)   # espacio duro de Azure; asi el .py queda ASCII
_ESPACIOS = re.compile('[ ' + chr(9) + chr(13) + chr(12) + chr(11) + _NBSP + ']+')


def leer(ruta):
    """Lee un archivo UTF-8 (con o sin BOM). Lanza OSError / UnicodeDecodeError si no puede."""
    with io.open(ruta, encoding='utf-8-sig') as f:
        return f.read()


def sin_acentos(s):
    """Minusculas y sin tildes, para comparar textos en castellano sin depender del acento."""
    s = unicodedata.normalize('NFKD', s)
    return ''.join(c for c in s if not unicodedata.combining(c)).lower()


def texto_plano(fragmento):
    """HTML -> texto legible: un renglon por bloque, sin etiquetas, entidades resueltas."""
    t = _BLOQUE.sub('\n', fragmento or '')
    t = _FIN_CELDA.sub(' ', t)   # sin esto, '#900274</td><td>1, 2' quedaba '#9002741, 2'
    t = _ETIQUETA.sub('', t)
    t = _html.unescape(t)
    renglones = [_ESPACIOS.sub(' ', r).strip() for r in t.split('\n')]
    return '\n'.join(r for r in renglones if r)


def normalizado(fragmento):
    """Texto plano en una sola linea: para comparar dos versiones del mismo contenido.

    Azure reescribe el HTML al guardarlo (agrega espacios, cambia comillas por entidades), asi
    que dos tarjetas iguales se comparan SIN etiquetas y con los espacios normalizados.
    """
    return _ESPACIOS.sub(' ', texto_plano(fragmento).replace('\n', ' ')).strip()


def iguales(a, b):
    return normalizado(a) == normalizado(b)


def primera_diferencia(a, b, contexto=60):
    """(posicion, recorte_a, recorte_b) de la primera diferencia, o None si son iguales."""
    na, nb = normalizado(a), normalizado(b)
    if na == nb:
        return None
    n = min(len(na), len(nb))
    k = next((i for i in range(n) if na[i] != nb[i]), n)
    return k, na[max(0, k - contexto):k + contexto], nb[max(0, k - contexto):k + contexto]


_H3 = re.compile(r'<h3\b[^>]*>(.*?)</h3\s*>', re.I | re.S)


def secciones(doc):
    """Lista ordenada de (titulo, cuerpo_html) partiendo por <h3>.

    Lo que hay antes del primer <h3> va con titulo ''. El titulo es texto plano.
    """
    res = []
    marcas = list(_H3.finditer(doc or ''))
    if not marcas:
        return [('', doc or '')]
    if marcas[0].start() > 0 and (doc[:marcas[0].start()]).strip():
        res.append(('', doc[:marcas[0].start()]))
    for i, m in enumerate(marcas):
        fin = marcas[i + 1].start() if i + 1 < len(marcas) else len(doc)
        res.append((texto_plano(m.group(1)), doc[m.end():fin]))
    return res


def seccion(doc, *claves):
    """Cuerpo de la primera seccion cuyo titulo (sin acentos) contiene alguna clave. O None."""
    claves = [sin_acentos(c) for c in claves]
    for titulo, cuerpo in secciones(doc):
        t = sin_acentos(titulo)
        if any(c in t for c in claves):
            return cuerpo
    return None


_TAG_LISTA = re.compile(r'<(/?)(ol|ul|li)\b[^>]*>', re.I)


def listas(fragmento):
    """Listas de PRIMER nivel del fragmento: [(tag, [html_de_cada_li, ...]), ...].

    El html de cada <li> incluye sus listas anidadas (asi un Esquema trae sus filas adentro).
    Tolera un </li> que falta.
    """
    res, pila = [], []
    s = fragmento or ''
    for m in _TAG_LISTA.finditer(s):
        cierre, tag = m.group(1) == '/', m.group(2).lower()
        if tag in ('ol', 'ul'):
            if not cierre:
                pila.append({'tag': tag, 'items': [], 'li': None})
                continue
            if not pila:
                continue
            l = pila.pop()
            if l['li'] is not None:
                l['items'].append(s[l['li']:m.start()])
            if not pila:
                res.append((l['tag'], l['items']))
        else:
            if not pila:
                continue
            l = pila[-1]
            if not cierre:
                if l['li'] is not None:
                    l['items'].append(s[l['li']:m.start()])
                l['li'] = m.end()
            elif l['li'] is not None:
                l['items'].append(s[l['li']:m.start()])
                l['li'] = None
    return res


_TABLA = re.compile(r'<table\b[^>]*>(.*?)</table\s*>', re.I | re.S)
_FILA = re.compile(r'<tr\b[^>]*>(.*?)</tr\s*>', re.I | re.S)
_CELDA = re.compile(r'<t([hd])\b[^>]*>(.*?)</t[hd]\s*>', re.I | re.S)


def tablas(fragmento):
    """[[ [celda_texto, ...], ... ], ...]: cada tabla, fila por fila, en texto plano.

    La primera fila suele ser la de encabezados (<th>); se devuelve igual, quien llama decide.
    """
    res = []
    for t in _TABLA.finditer(fragmento or ''):
        filas = []
        for f in _FILA.finditer(t.group(1)):
            filas.append([texto_plano(c.group(2)) for c in _CELDA.finditer(f.group(1))])
        res.append(filas)
    return res


_A = re.compile(r'<a\b[^>]*href\s*=\s*"([^"]*)"[^>]*>(.*?)</a\s*>', re.I | re.S)


def enlaces(fragmento):
    """[(href, texto), ...] de todos los <a href> del fragmento."""
    return [(m.group(1), texto_plano(m.group(2))) for m in _A.finditer(fragmento or '')]


def sin_enlaces(fragmento):
    """El fragmento con los <a ...>...</a> sacados (para buscar lo que quedo afuera)."""
    return _A.sub(' ', fragmento or '')


_REGLA = re.compile(r'\b(RN-[A-Z]+-\d+[A-Z]?|DEC-\d+)\b')
# Ancho de un id de tarjeta. En HTML (Azure) son de 5 a 7 cifras: "punto #1" en la prosa no es una tarjeta. En Markdown
# (tablero local, GitLab Issues) son de 1 a 7 (#12). Quien audita un Markdown lo prende (usar_ids_cortos) mientras corre.
_IDS_CORTOS = [False]


def usar_ids_cortos(valor):
    """Prende o apaga el ancho corto (1 a 7 cifras) de los ids de tarjeta. Devuelve el valor anterior, para restaurarlo."""
    anterior = _IDS_CORTOS[0]
    _IDS_CORTOS[0] = bool(valor)
    return anterior


def ancho_id():
    """La parte de una expresion regular que reconoce las cifras de un id de tarjeta, segun el formato que se audita."""
    return r'\d{1,7}' if _IDS_CORTOS[0] else r'\d{5,7}'


def numeros_de_nombre(nombre):
    """Los ids de tarjeta que dice un nombre de archivo ("padre-900063-criterios.html", con ids cortos "historia-12.md"),
    sin ceros a la izquierda. Un "T09" o "H-2" es una marca de lote, no un id."""
    base = os.path.basename(nombre or '')
    res = []
    prohibido = r'(?<![A-Za-z\d])' if _IDS_CORTOS[0] else r'(?<!\d)'
    for m in re.finditer(prohibido + '(' + ancho_id() + r')(?!\d)', base):
        if _IDS_CORTOS[0] and re.search(r'(?:^|[^A-Za-z])[TH]-?$', base[:m.start()], re.I):
            continue
        x = m.group(1).lstrip('0') or '0'
        if x not in res:
            res.append(x)
    return res
_MARCA = re.compile(r'\[(T|H)-(\d+)\]')


def reglas_citadas(fragmento):
    """Codigos [RN-...] y [DEC-...] mencionados, en orden y sin repetir."""
    vistos = []
    for c in _REGLA.findall(texto_plano(fragmento)):
        if c not in vistos:
            vistos.append(c)
    return vistos


def ids_citados(fragmento):
    """Numeros #NNNNN mencionados en el texto (no en los href), sin repetir."""
    vistos = []
    for c in re.findall(r'(?<![\w/])#(' + ancho_id() + r')\b', texto_plano(fragmento)):
        if c not in vistos:
            vistos.append(c)
    return vistos


def marcas_lote(fragmento):
    """Marcadores [T-nn] / [H-nn] de un borrador del modo lote, sin repetir."""
    vistos = []
    for t, n in _MARCA.findall(fragmento or ''):
        c = '[%s-%s]' % (t, n)
        if c not in vistos:
            vistos.append(c)
    return vistos


# ---------------------------------------------------------------------------------------
# Descripcion en Markdown (tablero local, GitLab Issues y otros que muestran Markdown)
# ---------------------------------------------------------------------------------------
#
# Los chequeos de las auditorias leen el HTML de Azure. Un tablero que muestra Markdown guarda la
# misma Descripcion con "### Titulo", listas con "-" o "1.", tablas con "|" y "**negrita**":
# markdown_a_html() la lleva al mismo subconjunto de HTML (h3, p, ul/ol/li, table, pre, b, i, code, a)
# y los chequeos corren IGUAL sobre las dos formas. detectar_formato() dice cual es sin ambiguedad.

_ENTIDAD_SUELTA = re.compile(r'&(?!(?:#\d+|#x[0-9a-fA-F]+|[a-zA-Z][a-zA-Z0-9]*);)')
_ENCABEZADO_MD = re.compile(r'^ {0,3}#{1,6}[ \t]+\S', re.M)
_BLOQUE_HTML = re.compile(r'<\s*(h[1-6]|p|ul|ol|li|table|tr|td|th|pre|hr|br|div|b|i|u|em|strong|a|code|span|sub|sup|font)\b[^>]*>', re.I)
_FENCE = re.compile(r'^ {0,3}(```|~~~)')
_ITEM_MD = re.compile(r'^(\s*)([-*+]|\d{1,3}[.)])[ \t]+(.*)$')
_SEP_TABLA = re.compile(r'^\s*\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?\s*$')
_HR_MD = re.compile(r'^ {0,3}([-*_])([ \t]*\1){2,}[ \t]*$')


def detectar_formato(doc):
    """'html', 'markdown' o None si no se puede saber sin ambiguedad.

    html: tiene etiquetas de bloque (<h3>, <p>, <ul>, <table>...) y NINGUN encabezado "### ". markdown:
    tiene encabezados "### " y ninguna etiqueta de bloque fuera de un bloque de codigo. Las dos
    senales juntas, o ninguna, es ambiguo: quien llama pide el formato (--formato).
    """
    s = doc or ''
    sin_codigo = re.sub(r'<pre\b.*?</pre\s*>', ' ', s, flags=re.I | re.S)
    sin_codigo = re.sub(r'^ {0,3}(```|~~~).*?^ {0,3}\1[ \t]*$', ' ', sin_codigo, flags=re.M | re.S)
    sin_codigo = re.sub(r'`[^`\n]*`', ' ', sin_codigo)
    hay_html = bool(_BLOQUE_HTML.search(sin_codigo))
    hay_md = bool(_ENCABEZADO_MD.search(sin_codigo))
    if hay_html and not hay_md:
        return 'html'
    if hay_md and not hay_html:
        return 'markdown'
    return None


def _escapar(s):
    return _ENTIDAD_SUELTA.sub('&amp;', s).replace('<', '&lt;').replace('>', '&gt;')


def _en_linea(s):
    """Markdown en linea -> html: `codigo`, **negrita**, *italica*, [texto](url). Escapa el resto."""
    partes = re.split(r'(`[^`\n]+`)', s)
    res = []
    for k, p in enumerate(partes):
        if k % 2:
            res.append('<code>%s</code>' % _escapar(p[1:-1]))
            continue
        p = _escapar(p)
        p = re.sub(r'\[([^\]\n]+)\]\(([^)\s]+)\)', r'<a href="\2">\1</a>', p)
        p = re.sub(r'\*\*(?=\S)(.+?)(?<=\S)\*\*', r'<b>\1</b>', p)
        p = re.sub(r'(?<![\w*])\*(?=[^\s*])(.+?)(?<=[^\s*])\*(?![\w*])', r'<i>\1</i>', p)
        p = re.sub(r'(?<![\w_])_(?=[^\s_])(.+?)(?<=[^\s_])_(?![\w_])', r'<i>\1</i>', p)
        res.append(p)
    return ''.join(res)


def _celdas_md(linea):
    t = linea.strip()
    if t.startswith('|'):
        t = t[1:]
    if t.endswith('|') and not t.endswith('\\|'):
        t = t[:-1]
    return [c.strip().replace('\\|', '|') for c in re.split(r'(?<!\\)\|', t)]


def _sangria(s):
    """Cantidad de espacios con que empieza el renglon (un tab vale 4)."""
    return len(s) - len(s.lstrip(' \t')) + 3 * s[:len(s) - len(s.lstrip(' \t'))].count('\t')


def _lista_md(lineas, i):
    """Convierte la lista que empieza en lineas[i]. Devuelve (html, siguiente indice)."""
    pila = []        # (sangria, etiqueta)
    out = []
    n = len(lineas)
    while i < n:
        linea = lineas[i]
        m = _ITEM_MD.match(linea)
        if not m:
            if not linea.strip():
                # un renglon vacio no corta la lista si lo que sigue es otro item o una continuacion indentada
                j = i + 1
                while j < n and not lineas[j].strip():
                    j += 1
                if j < n and (_ITEM_MD.match(lineas[j]) or (_sangria(lineas[j]) > 0 and pila)) \
                        and not _FENCE.match(lineas[j]):
                    i = j
                    continue
                break
            if _sangria(linea) > 0 and pila and not _FENCE.match(linea.strip()):
                out.append(' ' + _en_linea(linea.strip()))   # continuacion del item
                i += 1
                continue
            break
        sang = _sangria(m.group(1))
        etiqueta = 'ol' if m.group(2)[0].isdigit() else 'ul'
        while pila and sang < pila[-1][0]:
            out.append('</li></%s>' % pila.pop()[1])
        if pila and sang == pila[-1][0] and pila[-1][1] == etiqueta:
            out.append('</li><li>')
        elif pila and sang == pila[-1][0]:
            out.append('</li></%s><%s><li>' % (pila.pop()[1], etiqueta))
            pila.append((sang, etiqueta))
        else:
            out.append('<%s><li>' % etiqueta)
            pila.append((sang, etiqueta))
        out.append(_en_linea(m.group(3).strip()))
        i += 1
    while pila:
        out.append('</li></%s>' % pila.pop()[1])
    return ''.join(out), i


def markdown_a_html(doc):
    """La Descripcion en Markdown como el HTML simple que leen las auditorias (ver arriba)."""
    lineas = (doc or '').replace('\r\n', '\n').replace('\r', '\n').split('\n')
    out = []
    i, n = 0, len(lineas)
    while i < n:
        linea = lineas[i]
        if not linea.strip():
            i += 1
            continue
        mf = _FENCE.match(linea)
        if mf:
            cuerpo = []
            i += 1
            while i < n and not re.match(r'^ {0,3}' + re.escape(mf.group(1)) + r'[ \t]*$', lineas[i]):
                cuerpo.append(lineas[i])
                i += 1
            i += 1
            out.append('<pre>%s</pre>' % _escapar('\n'.join(cuerpo)))
            continue
        mh = re.match(r'^ {0,3}(#{1,6})[ \t]+(.*?)[ \t#]*$', linea)
        if mh:
            k = len(mh.group(1))
            out.append('<h%d>%s</h%d>' % (k, _en_linea(mh.group(2)), k))
            i += 1
            continue
        if _HR_MD.match(linea) and not _ITEM_MD.match(linea):
            out.append('<hr>')
            i += 1
            continue
        if linea.lstrip().startswith('|'):
            filas = []
            while i < n and lineas[i].lstrip().startswith('|'):
                filas.append(lineas[i])
                i += 1
            html = ['<table>']
            primera = True
            for f in filas:
                if _SEP_TABLA.match(f):
                    continue
                tag = 'th' if primera and len(filas) > 1 and _SEP_TABLA.match(filas[1]) else 'td'
                primera = False
                html.append('<tr>' + ''.join('<%s>%s</%s>' % (tag, _en_linea(c), tag)
                                             for c in _celdas_md(f)) + '</tr>')
            html.append('</table>')
            out.append(''.join(html))
            continue
        if _ITEM_MD.match(linea):
            html, i = _lista_md(lineas, i)
            out.append(html)
            continue
        parrafo = [linea.strip()]
        i += 1
        while i < n and lineas[i].strip() and not (
                _FENCE.match(lineas[i]) or re.match(r'^ {0,3}#{1,6}[ \t]+', lineas[i]) or
                _ITEM_MD.match(lineas[i]) or lineas[i].lstrip().startswith('|') or
                (_HR_MD.match(lineas[i]))):
            parrafo.append(lineas[i].strip())
            i += 1
        out.append('<p>%s</p>' % _en_linea(' '.join(parrafo)))
    return '\n'.join(out)


def markdown_a_texto(doc):
    """Gherkin o prosa en Markdown (o texto plano) como renglones de texto plano, para leerlo como los
    Criterios de aceptacion de una Historia: sin vallas de codigo, sin "#", "-", "**" ni comillas
    invertidas al costado, y con "<" y ">" a salvo (no son etiquetas)."""
    res = []
    for linea in (doc or '').replace('\r\n', '\n').replace('\r', '\n').split('\n'):
        if _FENCE.match(linea):
            continue
        t = re.sub(r'^\s*(?:#{1,6}[ \t]+|[-*+][ \t]+)', '', linea)
        t = t.replace('**', '').replace('__', '').replace('`', '')
        res.append(_escapar(t.rstrip()))
    return '\n'.join(res)


def descripcion_markdown_a_html(doc):
    """La Descripcion de una tarjeta en Markdown como HTML. El cuerpo de una tarjeta del tablero local trae su encabezado
    ("# #4 Titulo", el id propio) y sus comentarios al final ("## Comentarios"): ni uno ni otros son la Descripcion."""
    sin_comentarios = re.split(r'(?m)^## Comentarios[ \t]*$', (doc or '').replace('\r\n', '\n'))[0]
    return markdown_a_html(re.sub(r'\A\s*# #\d+[^\n]*\n', '', sin_comentarios))
