#!/usr/bin/env python3
"""Tablero VISUAL: una pantalla con columnas y arrastrar sobre el tablero de DEC-006, servida desde esta maquina.

    python -I bin/tablero-visual.py [--puerto N] [--tablero <carpeta backlog>] [--abrir] [--sin-apagado]

QUE MUESTRA, segun DEC-006 (arquitectura/decisiones.md del modulo del tablero):
  - tablero local: el backlog del modulo; lee importando bin/tablero-local.py y TODA escritura (crear con la
    plantilla del tipo, mover, comentar, editar campos y puntos, la descripcion, vincular) la hace bin/tablero-local.py
    como proceso, con su propia validacion. Columnas = sus estados. Abrir una tarjeta: /api/tarjeta?id=N; en una
    pestana nueva: /tarjeta/N (la misma pagina, que tambien manda latidos). Adjuntos (png, jpg, gif, webp, pdf, hasta
    5 MB, validados por sus bytes): POST /api/adjuntar los guarda con `tablero-local.py adjuntar` en
    backlog/adjuntos/N/, y GET /adjuntos/N/<archivo> los sirve SOLO desde esa carpeta (pdf como descarga).
  - azure: el destino (organizacion, proyecto, equipo) sale SOLO de tablero/conocimiento/tablero-autorizado.md y el
    token de la variable de entorno AZDO_PAT; lista los sprints, arma el tablero del sprint y mueve. Con un
    placeholder sin reemplazar o sin token: SIN DATOS en pantalla y ningun pedido.
  - gitlab, jira u otro: SIN DATOS (todavia no soportado).
  - sin asignar (o sin DEC-006 que se pueda leer): solo lectura del backlog local, con el aviso; ninguna escritura.

BARRERAS (las aplica el servidor; la pantalla solo ayuda):
  - columnas del tablero local segun backlog/tablero.json (M-100), y TODA barrera mira el GRUPO de la columna: terminal
    solo con "confirmado": true; eliminado (borrar) no existe; una que pide motivo (Bloqueado), con "motivo";
    /api/config cambia nombre, logo y columnas por tablero-local.py config (columnas: solo local; compartir: 403);
  - pisar una descripcion ya escrita o vaciar un campo con valor exige "confirmado": true (edicion destructiva);
  - M-103: proyectos (color por NOMBRE de la paleta -> clase CSS, nunca un valor del archivo), quien lo hace (ejecuta)
    y vinculadas en otros tableros (leidas en vivo y solo leyendo; /api/vincular-externo y /api/desvincular-externo
    escriben solo en la tarjeta de este tablero, por tablero-local.py). Todo eso, solo en el local; compartir: 403 y
    no se lee ningun otro tablero; la foto tampoco los lee;
  - tarjeta congelada (en un sprint y fuera del grupo inicial), solo en modo equipo (Azure o el tablero local): solo
    admite comentario; mover, editar, la descripcion y vincularla dan 409 (en el local lo frena tablero-local.py, que
    ademas no deja renombrar, recalificar ni sacar una columna con congeladas); en modo solo es solo una marca;
  - escucha solo en 127.0.0.1; todo pedido a /api exige Host local; las escrituras, ademas, Origin local y
    Content-Type application/json, con el cuerpo acotado; el token nunca sale en una respuesta.

COMPARTIR (M-099), dos formas, ninguna escribe:
  - la foto: GET /api/exportar devuelve UN html autocontenido de solo lectura (tarjetas, descripcion renderizada y
    escapada, comentarios), sin adjuntos ni imagenes (quedan como "[imagen no incluida: nombre]") y sin nada que hable
    con un servidor; la pagina avisa de los datos de personas antes de bajarla.
  - --compartir [--compartir-ip IP]: SOLO con esa opcion escucha en la red (todas las interfaces, o la IP dada), con
    una clave aleatoria por arranque que va en el link impreso (?k=...; despues, cookie HttpOnly SameSite=Strict o el
    header X-Tablero-Clave; comparacion con hmac.compare_digest). Sin la clave, 403 en todo. Con la clave, solo
    lectura: toda escritura da 403 (salvo el latido, que no toca el tablero), y los adjuntos no se sirven. Solo los
    latidos de esta maquina lo mantienen prendido (las visitas no), con tope de 50 pestanas, y vence solo a los
    --compartir-minutos (60). Host aceptado: el local y la IP del link. Va por HTTP sin cifrar: solo en redes de
    confianza.

APAGADO SOLO. La pagina manda POST /api/latido cada ~5 s (POST y con las barreras de una escritura porque cambia el
estado del servidor: su vida; con un GET, cualquier pagina de otro sitio lo mantendria prendido). Sin latidos por
--tope-latido segundos (150: el navegador frena los temporizadores de una pestana oculta) se apaga y sale 0; si
nunca se abre la pagina, a los --tope-arranque (60). Al cerrar la ultima pestana, la pagina avisa (/api/adios) y se
apaga a los pocos segundos. --sin-apagado lo desactiva.

QUIEN LO USA. La persona. La IA no llama a /api del tablero visual: escribe en el tablero por las skills de
tickets, con sus GATEs.

Tres estados: 0 = termino bien (incluido el apagado solo)  1 = FRENA (no pudo arrancar)  2 = SIN DATOS
Solo biblioteca estandar; la pagina (bin/tablero-visual/) no tiene dependencias ni CDN.
"""

import argparse
import base64
import hmac
import html
import http.server
import importlib.util
import json
import os
import re
import secrets
import socket
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
LOCAL = os.path.join(AQUI, 'tablero-local.py')
PAGINA = os.path.join(AQUI, 'tablero-visual')
FICHA_AUTORIZADO = os.path.join(RAIZ, 'tablero', 'conocimiento', 'tablero-autorizado.md')
ESTATICOS = {'/': ('index.html', 'text/html; charset=utf-8'), '/index.html': ('index.html', 'text/html; charset=utf-8'),
             '/app.js': ('app.js', 'text/javascript; charset=utf-8'), '/md.js': ('md.js', 'text/javascript; charset=utf-8'),
             '/styles.css': ('styles.css', 'text/css; charset=utf-8')}
RUTA_TARJETA = re.compile(r'^/tarjeta/(\d{1,9})$')
RUTA_ADJUNTO = re.compile(r'^/adjuntos/(\d{1,9})/([A-Za-z0-9][A-Za-z0-9._-]{0,120})$')
TIPOS_ADJUNTO = {'png': 'image/png', 'jpg': 'image/jpeg', 'gif': 'image/gif', 'webp': 'image/webp', 'pdf': 'application/pdf'}
TOPE_CUERPO_ADJUNTO = 7 * 1024 * 1024 + 512 * 1024   # 5 MB en base64 (x4/3) con margen; solo /api/adjuntar
COLUMNAS = ['New', 'Active', 'Resolved', 'Closed']   # las del tablero vinculado (Azure): son de la plataforma
GRUPOS_AZURE = {'New': 'inicial', 'Active': 'en_curso', 'Resolved': 'terminal', 'Closed': 'terminal', 'Removed': 'eliminado'}
TOPE_CUERPO = 16 * 1024
TOPE_CUERPO_CONFIG = 1024 * 1024 * 4 // 3 + 64 * 1024   # el logo (1 MB) en base64, con margen; solo /api/config
TIPOS_LOGO = {'png': 'image/png', 'jpg': 'image/jpeg', 'webp': 'image/webp'}
SIN_COLUMNA = 'Sin columna'   # M2c: tarjetas en una columna propia que la configuracion (rota o ausente) no tiene
ACCIONES_COLUMNAS = ('iniciar', 'columna-agregar', 'columna-renombrar', 'columna-mover', 'columna-grupo', 'columna-sacar')
ACCIONES_PROYECTOS = ('proyecto-agregar', 'proyecto-renombrar', 'proyecto-color', 'proyecto-sacar')   # M-103: solo local
ACCIONES_EJECUTORES = ('ejecutor-agregar', 'ejecutor-rotulo', 'ejecutor-sacar')   # M-103 A: solo local
CAMPOS_EDITABLES = ('titulo', 'etiqueta', 'iteracion', 'asignado', 'puntos', 'proyecto', 'ejecuta')
UUID = re.compile(r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$', re.I)
API = 'api-version=7.1'
AVISO_SIN_ASIGNAR = ('Tablero sin asignar (DEC-006): solo lectura. Se asigna con  python -I bin/asignar-tablero.py '
                     '--tablero local  (vista previa; escribe con --confirmado).')
TOPE_PESTANAS = 50
MODO_COMPARTIR ='modo compartir (--compartir): solo lectura; no se escribio nada'
COOKIE = 'tablero_k'
VACIO = ('Todavia no hay tarjetas. Crea la primera con «Nueva tarjeta» (arriba) o con  python -I bin/tablero-local.py '
         'crear --tipo Historia --titulo "..."')


def _cargar_local():
    spec = importlib.util.spec_from_file_location('tablero_local_para_visual', LOCAL)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


TL = _cargar_local()


class Rechazo(Exception):
    def __init__(self, status, motivo, **extra):
        super().__init__(motivo)
        self.status, self.motivo, self.extra = status, motivo, extra


def direccion_bind(compartir, ip=''):
    """Donde escucha el socket: 127.0.0.1 siempre, salvo con --compartir (la IP pedida o todas las interfaces)."""
    if not compartir:
        return '127.0.0.1'
    return ip or '0.0.0.0'


def ip_lan():
    """La IP de esta maquina en la red local (la de la ruta por defecto). No manda ningun paquete: un socket UDP
    'conectado' solo elige la interfaz. Sin red: 127.0.0.1."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(('10.255.255.255', 1))
        return s.getsockname()[0]
    except OSError:
        return '127.0.0.1'
    finally:
        s.close()


# ---------------------------------------------------------------- markdown del lado del servidor (extracto y foto)

_INLINE = re.compile(r'(`[^`\n]{1,500}`)|(!\[[^\]\n]{0,200}\]\([^)\s]{1,500}\))|(\[[^\]\n]{1,200}\]\([^)\s]{1,500}\))|'
                     r'(\*\*[^*\n]{1,500}\*\*)|(\*[^*\s][^*\n]{0,500}\*)|(_[^_\s][^_\n]{0,500}_)')


def sin_encabezado_titulo(md, titulo):
    """Saca los encabezados del principio que repiten lo que ya se ve: el titulo (`# #5 Titulo` o `# Titulo`) y el
    '## Descripción' de la plantilla. Igual que sinEncabezadoTitulo de md.js."""
    lineas = str(md or '').replace('\r\n', '\n').split('\n')
    repetidos = (str(titulo or '').strip().lower(), 'descripción', 'descripcion')
    k = 0
    while True:
        while k < len(lineas) and not lineas[k].strip():
            k += 1
        m = re.match(r'^#{1,6}\s+(?:#\d+\s+)?(.*?)\s*$', lineas[k]) if k < len(lineas) else None
        if not m or m.group(1).strip().lower() not in repetidos:
            break
        k += 1
    return '\n'.join(lineas[k:])


def _inline_plano(t):
    t = re.sub(r'!\[([^\]\n]{0,200})\]\([^)\s]{1,500}\)', '', t)
    t = re.sub(r'\[([^\]\n]{1,200})\]\([^)\s]{1,500}\)', r'\1', t)
    t = re.sub(r'(\*\*|__)(.+?)\1', r'\2', t)
    t = re.sub(r'(?<![\w*])[*_]([^*_\s][^*_\n]*?)[*_](?![\w*])', r'\1', t)
    return t.replace('`', '')


def texto_plano(md, tope=240):
    """El texto de la descripcion sin sintaxis markdown: sin encabezados, codigo, tablas de separacion ni imagenes."""
    partes, en_codigo = [], False
    for l in str(md or '').replace('\r\n', '\n').split('\n'):
        if l.startswith('```'):
            en_codigo = not en_codigo
            continue
        s = l.strip()
        if en_codigo or not s or re.match(r'^#{1,6}\s', s) or re.match(r'^\|?\s*:?-{2,}', s) or re.match(r'^(---+|\*\*\*+)$', s):
            continue
        s = re.sub(r'^(>\s?|[-*]\s+|\d+\.\s+)', '', s)
        s = ' '.join(c.strip() for c in s.strip('|').split('|')) if s.startswith('|') else s
        s = _inline_plano(s).strip()
        if s:
            partes.append(s)
    t = re.sub(r'\s+', ' ', ' '.join(partes)).strip()
    return t if len(t) <= tope else t[:tope - 1].rstrip() + '…'


def _inline_html(t):
    out, resto = [], t
    while resto:
        m = _INLINE.search(resto)
        if not m:
            out.append(html.escape(resto))
            break
        out.append(html.escape(resto[:m.start()]))
        s = m.group(0)
        if m.group(1):
            out.append('<code>%s</code>' % html.escape(s[1:-1]))
        elif m.group(2):
            alt = re.match(r'^!\[([^\]]{0,200})\]', s).group(1)
            out.append('<span class="sin-imagen">[imagen no incluida: %s]</span>' % html.escape(alt or 'sin nombre'))
        elif m.group(3):
            mm = re.match(r'^\[([^\]]{1,200})\]\(([^)\s]{1,500})\)$', s)
            href = mm.group(2)
            if re.match(r'^https?://[^\s\\]+$', href, re.I):
                out.append('<a href="%s" rel="noopener noreferrer" target="_blank">%s</a>' % (html.escape(href, True), _inline_html(mm.group(1))))
            else:
                out.append(_inline_html(mm.group(1)))   # una ruta del servidor no sirve en la foto: queda el texto
        elif m.group(4):
            out.append('<strong>%s</strong>' % _inline_html(s[2:-2]))
        else:
            out.append('<em>%s</em>' % _inline_html(s[1:-1]))
        resto = resto[m.end():]
    return ''.join(out)


def md_a_html(md):
    """Markdown minimo -> HTML ESCAPADO (las mismas etiquetas que md.js). Todo texto pasa por html.escape."""
    lineas = str(md or '').replace('\r\n', '\n').split('\n')
    out, parrafo, i = [], [], 0

    def cerrar():
        if parrafo:
            out.append('<p>%s</p>' % _inline_html(' '.join(parrafo)))
            parrafo.clear()
    celdas = lambda l: [c.strip() for c in l.strip().strip('|').split('|')]
    while i < len(lineas):
        l = lineas[i]
        if l.startswith('```'):
            cerrar()
            cod = []
            i += 1
            while i < len(lineas) and not lineas[i].startswith('```'):
                cod.append(lineas[i])
                i += 1
            i += 1
            out.append('<pre><code>%s</code></pre>' % html.escape('\n'.join(cod)))
            continue
        m = re.match(r'^(#{1,6})\s+(.*)$', l)
        if m:
            cerrar()
            out.append('<h%d>%s</h%d>' % (len(m.group(1)), _inline_html(m.group(2)), len(m.group(1))))
            i += 1
            continue
        if re.match(r'^\s*(---+|\*\*\*+)\s*$', l):
            cerrar()
            out.append('<hr>')
            i += 1
            continue
        if re.match(r'^\s*\|.*\|\s*$', l) and i + 1 < len(lineas) and re.match(r'^\s*\|?\s*:?-{2,}', lineas[i + 1]):
            cerrar()
            filas = ['<tr>%s</tr>' % ''.join('<th>%s</th>' % _inline_html(c) for c in celdas(l))]
            i += 2
            while i < len(lineas) and re.match(r'^\s*\|.*\|\s*$', lineas[i]):
                filas.append('<tr>%s</tr>' % ''.join('<td>%s</td>' % _inline_html(c) for c in celdas(lineas[i])))
                i += 1
            out.append('<table><thead>%s</thead><tbody>%s</tbody></table>' % (filas[0], ''.join(filas[1:])))
            continue
        m = re.match(r'^\s*([-*]|\d+\.)\s+(.*)$', l)
        if m:
            cerrar()
            ordenada = m.group(1)[0].isdigit()
            items_ = []
            while i < len(lineas):
                m = re.match(r'^\s*([-*]|\d+\.)\s+(.*)$', lineas[i])
                if not m or m.group(1)[0].isdigit() != ordenada:
                    break
                items_.append('<li>%s</li>' % _inline_html(m.group(2)))
                i += 1
            tag = 'ol' if ordenada else 'ul'
            out.append('<%s>%s</%s>' % (tag, ''.join(items_), tag))
            continue
        if re.match(r'^>\s?', l):
            cerrar()
            cita = []
            while i < len(lineas) and re.match(r'^>\s?', lineas[i]):
                cita.append(re.sub(r'^>\s?', '', lineas[i]))
                i += 1
            out.append('<blockquote>%s</blockquote>' % _inline_html(' '.join(cita)))
            continue
        if not l.strip():
            cerrar()
        else:
            parrafo.append(l.strip())
        i += 1
    cerrar()
    return '\n'.join(out)


# ---------------------------------------------------------------- DEC-006 y destino

def modo_dec006(dir_tablero):
    """('local'|'azure'|'no_soportado'|'sin_asignar', 'solo'|'equipo'|'', detalle). Falla cerrado: lo que no se
    reconoce es sin asignar (que, para la tarjeta congelada, cuenta como DEC-006 en ⚠: solo lectura)."""
    if TL.tablero_sin_asignar(dir_tablero):
        return 'sin_asignar', '', 'DEC-006 dice tablero sin asignar'
    p = os.path.join(os.path.dirname(dir_tablero), 'arquitectura', 'decisiones.md')
    try:
        with open(p, encoding='utf-8-sig') as h:
            t = h.read()
    except OSError:
        return 'sin_asignar', '', 'no encuentro %s' % p
    sec = re.split(r'\r?\n## ', t.split('## DEC-006', 1)[1], maxsplit=1)[0] if '## DEC-006' in t else ''
    m = re.search(r'\*\*Confirmado al instanciar \([^)]*\): modo (solo|equipo), tablero (\w+)', sec)
    if not m:
        return 'sin_asignar', '', 'DEC-006 no fija el tablero'
    trabajo, t = m.group(1), m.group(2)
    if t in ('local', 'azure'):
        return t, trabajo, ''
    return 'no_soportado', trabajo, 'tablero %s: todavia no soportado en la pantalla' % t


def destino_azure(ficha):
    """(org, proyecto, equipo) de la ficha, o Rechazo SIN DATOS si falta o queda un placeholder."""
    try:
        with open(ficha, encoding='utf-8-sig') as h:
            t = h.read()
    except OSError:
        raise Rechazo(200, 'no encuentro la ficha del tablero autorizado', sin_datos=True)
    vals = []
    for etiqueta in ('Organización', 'Proyecto / board', 'Team'):
        m = re.search(r'^- \*\*' + re.escape(etiqueta) + r':\*\* `([^`\r\n]*)`', t, re.M)
        v = m.group(1).strip() if m else ''
        if not v or '{{' in v or '}}' in v or '%7b' in v.lower() or v.startswith('('):
            raise Rechazo(200, 'el destino de Azure en tablero-autorizado.md no esta completo (%s): se asigna con '
                               'bin/asignar-tablero.py' % etiqueta, sin_datos=True)
        vals.append(v)
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]*', vals[0]):
        raise Rechazo(200, 'la organizacion de tablero-autorizado.md no es valida', sin_datos=True)
    return tuple(vals)


class _SinRedireccion(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None   # con un token invalido Azure redirige a su login: el token no viaja a otro host


_OPENER = urllib.request.build_opener(_SinRedireccion)


def _abrir_url(req, timeout=30):
    """Abre el pedido y devuelve el JSON. La prueba la reemplaza (sin red)."""
    with _OPENER.open(req, timeout=timeout) as r:
        if r.status >= 300:
            raise RuntimeError('Azure respondio con una redireccion: el token no es valido o vencio')
        t = r.read().decode('utf-8', 'replace')
    try:
        return json.loads(t) if t else {}
    except ValueError:
        raise RuntimeError('Azure no devolvio datos: el token no es valido o vencio')


# ---------------------------------------------------------------- la aplicacion

class App:
    def __init__(self, tablero, ficha, sin_apagado, tope_latido, tope_arranque, gracia=3.0, compartir=False, compartir_ip='',
                 compartir_minutos=60.0):
        self.compartir = bool(compartir)
        # tope de vida del modo compartir: vence solo, haya o no latidos (no queda escuchando en la red sin limite)
        self.compartir_minutos = compartir_minutos
        self.vence = time.time() + compartir_minutos * 60 if self.compartir else None
        # modo red local (M-099): un secreto por arranque; sin --compartir no hay secreto ni otra IP que la local
        self.clave = secrets.token_urlsafe(24) if self.compartir else ''
        self.ip_compartir = (compartir_ip or ip_lan()) if self.compartir else ''
        self.tablero = tablero
        self.ficha = ficha
        self.sin_apagado = sin_apagado
        self.tope_latido, self.tope_arranque, self.gracia = tope_latido, tope_arranque, gracia
        self.pestanas = {}
        self.vacio_desde = time.time()
        self.tope_vacio = tope_arranque
        self.lock = threading.Lock()

    # -- vida del servidor
    def latido(self, pestana, local=True):
        """En modo compartir solo cuenta el latido de quien comparte (un pedido desde esta maquina): las visitas no
        mantienen el servidor escuchando en la red. Tope de TOPE_PESTANAS: las mas viejas salen."""
        if self.compartir and not local:
            return
        with self.lock:
            self.pestanas.pop(pestana, None)
            self.pestanas[pestana] = time.time()
            while len(self.pestanas) > TOPE_PESTANAS:
                del self.pestanas[min(self.pestanas, key=self.pestanas.get)]

    def vencido(self):
        return self.vence is not None and time.time() >= self.vence

    def adios(self, pestana):
        with self.lock:
            self.pestanas.pop(pestana, None)
            if not self.pestanas:
                self.vacio_desde, self.tope_vacio = time.time(), self.gracia

    def debe_apagarse(self):
        ahora = time.time()
        if self.vencido():
            return True
        with self.lock:
            vencidas = [p for p, t in self.pestanas.items() if ahora - t > self.tope_latido]
            for p in vencidas:
                del self.pestanas[p]
            if vencidas and not self.pestanas:
                self.vacio_desde, self.tope_vacio = ahora, 0
            return not self.pestanas and ahora - self.vacio_desde >= self.tope_vacio

    def vigilar(self, httpd):
        while not self.debe_apagarse():
            time.sleep(0.2)
        httpd.shutdown()

    # -- comun
    def modo(self):
        m, trabajo, detalle = modo_dec006(self.tablero)
        return m, detalle

    def congela(self):
        """La regla de la tarjeta congelada vale en modo equipo (Azure o el tablero local); sin asignar ya es solo
        lectura."""
        m, trabajo, _ = modo_dec006(self.tablero)
        return m in ('azure', 'local') and trabajo == 'equipo'

    # -- configuracion del tablero local (M-100): las columnas y su grupo, el nombre y el logo
    def _config(self):
        conf, aviso = TL.cargar_config(self.tablero)
        todos = TL.items(self.tablero) if os.path.isdir(self.tablero) else {}
        return conf, TL.vista_config(conf, aviso, todos)

    def _logo(self):
        """(bytes, tipo) del logo de la configuracion, validado por sus bytes; o None."""
        conf, _ = TL.cargar_config(self.tablero)
        nombre = conf.get('logo') or ''
        if not re.fullmatch(r'tablero-logo\.(png|jpg|webp)', nombre):
            return None
        p = os.path.join(self.tablero, nombre)
        if not os.path.isfile(p):
            return None
        with open(p, 'rb') as h:
            datos = h.read(TL.TOPE_LOGO + 1)
        ext = TL.tipo_logo(datos)
        if not ext or len(datos) > TL.TOPE_LOGO:
            return None
        return datos, TIPOS_LOGO[ext]

    def get_config(self):
        modo, _ = self.modo()
        conf, v = self._config()
        escribe = modo in ('local', 'azure') and not self.compartir
        if modo == 'azure':
            v = dict(v, columnas=[{'nombre': c, 'grupo': GRUPOS_AZURE[c], 'equivalente': c} for c in COLUMNAS],
                     columnas_con_huerfanas=[], aviso='Tablero vinculado: las columnas son las de la plataforma (solo lectura).')
        if self.compartir:   # auditoria M-103 M2: la ruta (con el usuario de la maquina) no sale a la red
            v = dict(v, tableros_vinculados=[{'nombre': x['nombre'], 'tarjetas': x.get('tarjetas', 0)}
                                             for x in v.get('tableros_vinculados', [])])
        return dict(v, logo=bool(self._logo()), modo=modo, escribe_columnas=escribe and modo == 'local',
                    escribe_proyectos=escribe and modo == 'local', escribe_ejecutores=escribe and modo == 'local',
                    escribe_identidad=escribe, compartido=self.compartir)

    def _token(self):
        t = os.environ.get('AZDO_PAT', '')
        if not t:
            raise Rechazo(200, 'falta la variable de entorno AZDO_PAT (el token de Azure DevOps)', sin_datos=True)
        return t

    def _limpiar(self, texto):
        t = str(texto)
        tok = os.environ.get('AZDO_PAT', '')
        if tok:
            t = t.replace(tok, '<token>')
        return t

    # -- local
    def _tarjetas_locales(self):
        if not os.path.isdir(self.tablero):
            return []
        out = []
        todos = TL.items(self.tablero)
        conf, _ = TL.cargar_config(self.tablero)
        grupo = lambda e: TL.grupo_de(conf, e)   # M-100: todo por grupo, nunca por nombre
        congela = self.congela()
        hijos = {}
        for k, (_, d, _) in todos.items():
            if str(d.get('padre', '')).isdigit() and grupo(d.get('estado', '')) != 'eliminado':
                hijos.setdefault(int(d['padre']), []).append(d.get('estado', ''))
        for i, (_, d, cuerpo) in sorted(todos.items()):
            estado = d.get('estado', '')
            if grupo(estado) == 'eliminado':
                continue
            iteracion = d.get('iteracion', '') or ''
            desc, coms = TL.partir(cuerpo)
            extracto = '' if TL.descripcion_vacia(desc, d) else texto_plano(sin_encabezado_titulo(desc, d.get('titulo', '')))
            h = hijos.get(i, [])
            out.append({'id': i, 'titulo': d.get('titulo', ''), 'tipo': d.get('tipo', ''), 'estado': estado,
                        'padre': int(d['padre']) if str(d.get('padre', '')).isdigit() else None,
                        'asignado': d.get('asignado', '') or '', 'etiqueta': d.get('etiqueta', '') or '',
                        'puntos': d.get('puntos', '') or '', 'iteracion': iteracion,
                        # M-103: el color es un nombre de la paleta (o ''), nunca un valor del archivo
                        # B5: nombres canonicos (el filtro de la pantalla compara exacto)
                        'proyecto': TL.proyecto_canonico(conf, d.get('proyecto', '')), 'color': TL.color_de(conf, d.get('proyecto', '')),
                        # M-103 A: quien lo hace (B6: 'desconocido' si no es de la lista); B: cuantas vinculadas
                        'ejecuta': TL.quien_de(conf, d.get('ejecuta', ''))[0], 'ejecuta_tipo': TL.quien_de(conf, d.get('ejecuta', ''))[1],
                        'ejecuta_rotulo': TL.quien_de(conf, d.get('ejecuta', ''))[2],
                        'externos': len(d.get('vinculos_externos') or []),
                        'en_sprint': TL.congelada(conf, d), 'congelada': congela and TL.congelada(conf, d),
                        'grupo': grupo(estado),   # A1b: la columna resuelta; M2c: una desconocida, a "Sin columna"
                        'columna': SIN_COLUMNA if grupo(estado) == 'desconocido' else TL.columna_de_tarjeta(conf, d),
                        'extracto': extracto, 'hijos_total': len(h), 'hijos_hechos': sum(1 for e in h if grupo(e) == 'terminal'),
                        'adjuntos': 0 if self.compartir else len(self._adjuntos(i)),
                        'comentarios': len(_comentarios(coms))})
        return out

    def _adjuntos(self, i):
        carpeta = os.path.join(self.tablero, 'adjuntos', str(i))
        return [{'nombre': f, 'ruta': 'adjuntos/%d/%s' % (i, f), 'tipo': f.rsplit('.', 1)[-1]}
                for f in (sorted(os.listdir(carpeta)) if os.path.isdir(carpeta) else [])
                if RUTA_ADJUNTO.match('/adjuntos/%d/%s' % (i, f)) and f.rsplit('.', 1)[-1] in TIPOS_ADJUNTO]

    def get_tarjeta(self, i, con_externos=True):
        """La tarjeta completa del tablero local: campos, descripcion, comentarios, hijos y relaciones."""
        modo, _ = self.modo()
        if modo not in ('local', 'sin_asignar'):
            raise Rechazo(400, 'el panel completo es del tablero local; en el vinculado, abri la tarjeta en su tablero')
        todos = TL.items(self.tablero) if os.path.isdir(self.tablero) else {}
        if i not in todos:
            raise Rechazo(404, 'no existe la tarjeta #%d' % i)
        _, d, cuerpo = todos[i]
        desc, coms = TL.partir(cuerpo)
        comentarios = _comentarios(coms)
        breve = lambda k: {'id': k, 'titulo': todos[k][1].get('titulo', ''), 'tipo': todos[k][1].get('tipo', ''),
                           'estado': todos[k][1].get('estado', '')}
        rels = [int(x) for x in (d.get('relaciones') or []) if str(x).isdigit() and int(x) in todos]
        depende = [int(x) for x in (d.get('depende_de') or []) if str(x).isdigit() and int(x) in todos]
        campos = {k: d.get(k, '') for k in ('id', 'tipo', 'estado', 'titulo', 'padre', 'etiqueta', 'proyecto', 'ejecuta', 'asignado',
                                            'iteracion', 'puntos', 'creado', 'actualizado')}
        conf, _ = TL.cargar_config(self.tablero)
        # 2da auditoria B2: el detalle muestra los valores canonicos (como el tablero); uno fuera de la lista, marcado
        quien = TL.quien_de(conf, d.get('ejecuta', ''))
        campos['ejecuta'] = quien[0]
        campos['proyecto'] = TL.proyecto_canonico(conf, d.get('proyecto', ''))
        proyecto_desconocido = bool(d.get('proyecto')) and not TL.proyecto(conf, d.get('proyecto', ''))
        adjuntos = [] if self.compartir else self._adjuntos(i)   # modo compartir: los adjuntos no salen (PHI)
        return {'campos': campos, 'descripcion': desc.strip(), 'vacia': TL.descripcion_vacia(desc, d), 'adjuntos': adjuntos,
                'comentarios': comentarios, 'hijos': [breve(k) for k in sorted(todos) if str(todos[k][1].get('padre', '')) == str(i)],
                'relaciones': [breve(k) for k in rels], 'depende_de': [breve(k) for k in depende], 'puntos_validos': list(TL.PUNTOS),
                'proyectos': [{'nombre': x['nombre'], 'color': x['color']} for x in conf.get('proyectos', [])],
                'color': TL.color_de(conf, d.get('proyecto', '')),
                'ejecuta_tipo': quien[1], 'proyecto_desconocido': proyecto_desconocido,
                'ejecutores': [dict(x, tipo=TL.tipo_ejecutor(x['id'])) for x in conf.get('ejecutores', [])],
                # M-103 B: en vivo y solo leyendo; en modo compartir no se lee ningun otro tablero
                'externos': [] if (self.compartir or not con_externos) else (lambda cache: [
                    TL.tarjeta_externa(conf, self.tablero, str(r), cache) for r in d.get('vinculos_externos') or []])({}),
                'tableros_vinculados': [] if self.compartir else [x['nombre'] for x in conf.get('tableros_vinculados', [])],
                'escribe': modo == 'local' and not self.compartir, 'compartido': self.compartir}

    def _correr_local(self, *args, entrada=None):
        """Corre tablero-local.py. La entrada va SIEMPRE en bytes UTF-8 (o crudos, para un adjunto), y la salida se lee
        como UTF-8: con -I en Windows el hijo no usaria UTF-8 si se le pasara texto."""
        datos = entrada.encode('utf-8') if isinstance(entrada, str) else entrada
        r = subprocess.run([sys.executable, '-I', LOCAL, '--tablero', self.tablero] + [str(a) for a in args],
                           capture_output=True, timeout=60, input=datos)
        r.stdout = r.stdout.decode('utf-8', 'replace')
        salida = (r.stdout + r.stderr.decode('utf-8', 'replace')).strip()
        if r.returncode == 1:
            raise Rechazo(409, salida)
        if r.returncode != 0:
            raise Rechazo(404, salida)
        try:
            return json.loads(r.stdout)
        except ValueError:
            return {'salida': salida}

    # -- azure
    def _azure(self, ruta, metodo='GET', cuerpo=None, tipo='application/json', con_equipo=False):
        org, proy, team = destino_azure(self.ficha)
        tok = self._token()
        base = 'https://dev.azure.com/%s/%s/' % (org, urllib.parse.quote(proy, safe=''))
        if con_equipo:
            base += urllib.parse.quote(team, safe='') + '/'
        sep = '&' if '?' in ruta else '?'
        req = urllib.request.Request(base + ruta + sep + API, method=metodo,
                                     data=json.dumps(cuerpo).encode() if cuerpo is not None else None)
        # no redirigible: aunque algun dia se siguiera una redireccion, el token no viaja a otro host (M-114)
        req.add_unredirected_header('Authorization', 'Basic ' + base64.b64encode((':' + tok).encode()).decode())
        req.add_header('Accept', 'application/json')
        if cuerpo is not None:
            req.add_header('Content-Type', tipo)
        try:
            return _abrir_url(req, timeout=30)
        except urllib.error.HTTPError as e:
            motivo = {401: 'el token vencio o fue revocado', 403: 'al token le falta permiso'}.get(e.code, 'error')
            raise Rechazo(502, 'Azure respondio HTTP %d: %s' % (e.code, motivo))
        except Rechazo:
            raise
        except Exception as e:
            raise Rechazo(502, 'no se pudo hablar con Azure DevOps: %s' % self._limpiar(e))

    def _sprints(self):
        d = self._azure('_apis/work/teamsettings/iterations', con_equipo=True)
        return [{'id': i.get('id'), 'nombre': i.get('name'), 'ruta': i.get('path'),
                 'inicio': (i.get('attributes') or {}).get('startDate'), 'fin': (i.get('attributes') or {}).get('finishDate'),
                 'momento': (i.get('attributes') or {}).get('timeFrame')} for i in d.get('value', [])]

    def adjunto(self, i, nombre):
        """(bytes, tipo) de backlog/adjuntos/<i>/<nombre>, o None. Solo desde esa carpeta (realpath adentro)."""
        base = os.path.realpath(os.path.join(self.tablero, 'adjuntos'))
        p = os.path.realpath(os.path.join(base, str(i), nombre))
        if not p.startswith(base + os.sep) or not os.path.isfile(p):
            return None
        with open(p, 'rb') as h:
            datos = h.read(TL.TOPE_ADJUNTO + 1)
        ext = TL.tipo_adjunto(datos)
        if not ext or len(datos) > TL.TOPE_ADJUNTO:
            return None
        return datos, TIPOS_ADJUNTO[ext]

    def _item_azure(self, i):
        org, proy, _ = destino_azure(self.ficha)
        d = self._azure('_apis/wit/workitems/%d' % i)
        f = d.get('fields', {})
        if f.get('System.TeamProject') != proy:
            raise Rechazo(403, 'la tarjeta #%d no es del proyecto autorizado: no se escribe' % i)
        return f

    @staticmethod
    def _congelada_azure(f):
        ruta, proy = f.get('System.IterationPath', ''), f.get('System.TeamProject', '')
        return bool(ruta) and ruta != proy and f.get('System.State') != 'New'

    def _tablero_azure(self, sprint):
        if not UUID.match(sprint or ''):
            raise Rechazo(400, 'sprint invalido')
        sp = [s for s in self._sprints() if s['id'] == sprint]
        if not sp:
            raise Rechazo(400, 'ese sprint no es del equipo autorizado')
        _, proy, _ = destino_azure(self.ficha)
        q = lambda s: "'%s'" % str(s).replace("'", "''")
        wiql = ('SELECT [System.Id] FROM WorkItems WHERE [System.TeamProject] = %s AND [System.IterationPath] = %s '
                "AND [System.State] <> 'Removed'" % (q(proy), q(sp[0]['ruta'])))
        ids = [w['id'] for w in self._azure('_apis/wit/wiql', 'POST', {'query': wiql}).get('workItems', [])]
        campos = ['System.Title', 'System.WorkItemType', 'System.State', 'System.AssignedTo', 'System.Parent',
                  'System.IterationPath', 'System.TeamProject']
        out = []
        for k in range(0, len(ids), 200):
            d = self._azure('_apis/wit/workitemsbatch', 'POST', {'ids': ids[k:k + 200], 'fields': campos, 'errorPolicy': 'omit'})
            for w in d.get('value', []):
                if not w:
                    continue
                f = w.get('fields', {})
                asig = f.get('System.AssignedTo') or {}
                out.append({'id': w['id'], 'titulo': f.get('System.Title', ''), 'tipo': f.get('System.WorkItemType', ''),
                            'estado': f.get('System.State', ''), 'padre': f.get('System.Parent'),
                            'asignado': asig.get('displayName', '') if isinstance(asig, dict) else str(asig),
                            'etiqueta': '', 'iteracion': f.get('System.IterationPath', ''),
                            'en_sprint': self._congelada_azure(f),
                            'congelada': self.congela() and self._congelada_azure(f)})
        return out

    # -- API
    def get_tablero(self, sprint):
        d = self._get_tablero(sprint)
        if self.compartir:
            d.update(escribe=False, compartido=True,
                     aviso='Vista compartida: solo lectura. Lo que ves es el tablero de quien lo comparte.')
        return d

    def _get_tablero(self, sprint):
        modo, detalle = self.modo()
        conf, v = self._config()
        if modo == 'azure':
            cols, grupos, motivo = list(COLUMNAS), dict(GRUPOS_AZURE), []
        else:
            visibles = [c for c in v['columnas_con_huerfanas'] if c['grupo'] not in ('eliminado', 'desconocido')]
            cols = [c['nombre'] for c in visibles]
            grupos = dict((c['nombre'], c['grupo']) for c in v['columnas_con_huerfanas'] if c['grupo'] != 'desconocido')
            motivo = [c['nombre'] for c in visibles if c.get('pide_motivo')]
            if any(c['grupo'] == 'desconocido' for c in v['columnas_con_huerfanas']):
                cols.append(SIN_COLUMNA)   # M2c: de solo lectura (no es una columna: no se mueve ni desde ni hacia)
                grupos[SIN_COLUMNA] = 'desconocido'
        base = {'modo': modo, 'columnas': cols, 'grupos': grupos, 'piden_motivo': motivo, 'vacio': VACIO,
                'escribe': modo in ('local', 'azure'), 'nombre': conf.get('nombre', ''), 'logo': bool(self._logo()),
                'proyectos': [{'nombre': x['nombre'], 'color': x['color']} for x in conf.get('proyectos', [])] if modo != 'azure' else [],
                'ejecutores': [dict(x, tipo=TL.tipo_ejecutor(x['id'])) for x in conf.get('ejecutores', [])] if modo != 'azure' else [],
                'sin_config': not os.path.isfile(os.path.join(self.tablero, TL.CONFIG)),
                # el aviso de un archivo roto o de tarjetas huerfanas va en el tablero; el de "sin archivo", en la
                # configuracion (no es un problema: son los cinco de siempre)
                'aviso_config': v['aviso'] if modo != 'azure' and (
                    os.path.isfile(os.path.join(self.tablero, TL.CONFIG)) or len(v['columnas_con_huerfanas']) != len(v['columnas'])) else ''}
        if modo == 'sin_asignar':
            return dict(base, aviso=AVISO_SIN_ASIGNAR, escribe=False, tarjetas=self._tarjetas_locales())
        if modo == 'no_soportado':
            return dict(base, sin_datos=True, escribe=False, motivo=detalle, tarjetas=[])
        if modo == 'local':
            return dict(base, tarjetas=self._tarjetas_locales())
        if not sprint:
            return dict(base, tarjetas=[], vacio='Elegi un sprint.')
        try:
            return dict(base, tarjetas=self._tablero_azure(sprint), vacio='El sprint no tiene tarjetas.')
        except Rechazo as r:
            if r.extra.get('sin_datos'):
                return dict(base, sin_datos=True, escribe=False, motivo=r.motivo, tarjetas=[])
            raise

    def get_sprints(self):
        modo, detalle = self.modo()
        if modo != 'azure':
            return {'modo': modo, 'sprints': []}
        try:
            return {'modo': modo, 'sprints': self._sprints()}
        except Rechazo as r:
            if r.extra.get('sin_datos') or r.status == 502:
                return {'modo': modo, 'sprints': [], 'sin_datos': True, 'motivo': r.motivo}
            raise

    def _puede_escribir(self):
        modo, detalle = self.modo()
        if modo == 'sin_asignar':
            raise Rechazo(403, AVISO_SIN_ASIGNAR + ' No se escribio nada.')
        if modo == 'no_soportado':
            raise Rechazo(403, 'SIN DATOS: %s. No se escribio nada.' % detalle)
        if modo == 'azure':
            try:
                destino_azure(self.ficha)
                self._token()
            except Rechazo as r:
                raise Rechazo(403, 'SIN DATOS: %s. No se escribio nada.' % r.motivo)
        return modo

    def post(self, ruta, d, local=True):
        if ruta == '/api/latido':
            self.latido(_texto(d, 'pestana', 64), local=local)
            return 200, {'ok': True}
        if ruta == '/api/adios':
            self.adios(_texto(d, 'pestana', 64))
            return 200, {'ok': True}
        if self.compartir:   # el manejador ya lo frena; esto es la segunda barrera
            raise Rechazo(403, MODO_COMPARTIR)
        modo = self._puede_escribir()
        if ruta == '/api/crear':
            if modo != 'local':
                raise Rechazo(403, 'crear en el tablero vinculado va por la skill tickets (dedup y confirmacion)')
            titulo = _texto(d, 'titulo', 200)
            tipo = _texto(d, 'tipo', 20)
            if tipo not in TL.TIPOS:
                raise Rechazo(400, 'tipo invalido: %s' % ', '.join(TL.TIPOS))
            if not titulo.strip():
                raise Rechazo(400, 'falta el titulo')
            args = ['crear', '--tipo', tipo, '--titulo=' + titulo, '--plantilla', '--json']
            padre = d.get('padre')
            if padre not in (None, '', 0):
                args += ['--padre', _entero(padre)]
            if d.get('proyecto'):   # M-103: lo valida tablero-local.py (un proyecto que no existe: 409)
                args.append('--proyecto=' + _texto(d, 'proyecto', 60))
            return 201, self._correr_local(*args)
        if ruta == '/api/config':
            return 200, self._post_config(modo, d)
        i = _entero(d.get('id'))
        if ruta == '/api/comentar':
            texto = _texto(d, 'texto', 2000)
            if not texto.strip():
                raise Rechazo(400, 'falta el texto')
            if modo == 'local':
                return 200, self._correr_local('comentar', i, '--texto=' + texto, '--autor', 'tablero-visual', '--json')
            self._item_azure(i)
            self._azure('_apis/wit/workitems/%d' % i, 'PATCH', [{'op': 'add', 'path': '/fields/System.History', 'value': texto}],
                        tipo='application/json-patch+json')
            return 200, {'id': i, 'comentado': True}
        if ruta == '/api/mover':
            nuevo = _texto(d, 'estado', 60)
            confirmado = d.get('confirmado') is True
            motivo = re.sub(r'\s+', ' ', _texto(d, 'motivo', 2000) if 'motivo' in d else '').strip()
            col, conf = None, None
            if modo == 'local':   # M-100: el grupo de la columna decide la barrera, no su nombre
                conf, _ = TL.cargar_config(self.tablero)
                col = TL.columna(conf, nuevo)
                grupo = col['grupo'] if col else None
            else:
                grupo = GRUPOS_AZURE.get(nuevo) if nuevo in COLUMNAS or nuevo == 'Removed' else None
            if grupo == 'eliminado':
                raise Rechazo(400, 'borrar no existe en esta pantalla')
            if not grupo:
                raise Rechazo(400, 'estado invalido')
            if modo == 'local':
                todos = TL.items(self.tablero) if os.path.isdir(self.tablero) else {}
                if i not in todos:
                    raise Rechazo(404, 'no existe la tarjeta #%d' % i)
                f = todos[i][1]
                titulo, congelada = f.get('titulo', ''), self.congela() and TL.congelada(conf, f)   # modo equipo
            else:
                f = self._item_azure(i)
                titulo, congelada = f.get('System.Title', ''), self.congela() and self._congelada_azure(f)
            if congelada:
                raise Rechazo(409, 'la tarjeta #%d esta congelada (en un sprint y fuera de New): solo admite comentario; '
                                   'lo que quieras cambiar, comentalo y lo aplica una persona' % i)
            if grupo == 'terminal' and not confirmado:
                raise Rechazo(409, '¿cerrar #%d "%s"? Pasar a %s es terminal: exige la confirmacion' % (i, titulo, nuevo),
                              requiere_confirmacion=True)
            if col and col.get('pide_motivo') and not TL.motivo_valido(motivo):   # B3: al menos una letra o numero
                raise Rechazo(409, 'pasar #%d "%s" a %s pide el motivo (queda como comentario)' % (i, titulo, nuevo),
                              requiere_motivo=True)
            if modo == 'local':
                return 200, self._correr_local('estado', i, nuevo,
                                               *(['--confirmado'] if confirmado else []),
                                               *(['--motivo=' + motivo, '--autor', 'tablero-visual'] if motivo else []), '--json')
            self._azure('_apis/wit/workitems/%d' % i, 'PATCH', [{'op': 'add', 'path': '/fields/System.State', 'value': nuevo}],
                        tipo='application/json-patch+json')
            return 200, {'id': i, 'ahora': nuevo}
        if ruta == '/api/adjuntar' and modo != 'local':
            raise Rechazo(403, 'SIN DATOS: adjuntar en el tablero vinculado todavia no esta soportado. No se escribio nada.')
        if ruta in ('/api/editar', '/api/cuerpo', '/api/vincular', '/api/vincular-externo', '/api/desvincular-externo') and modo != 'local':
            raise Rechazo(403, 'editar desde la pantalla es del tablero local; en el vinculado, por la skill tickets')
        if ruta == '/api/adjuntar':
            nombre = _texto(d, 'nombre', 200)
            crudo = d.get('datos', '')
            if not isinstance(crudo, str):
                raise Rechazo(400, 'datos invalidos (base64)')
            try:
                datos = base64.b64decode(crudo, validate=True)
            except ValueError:
                raise Rechazo(400, 'datos invalidos (base64)')
            if len(datos) > TL.TOPE_ADJUNTO:
                raise Rechazo(413, 'el adjunto pasa de 5 MB')
            return 200, self._correr_local('adjuntar', i, '--desde', '-', '--nombre=' + nombre, '--json', entrada=datos)
        if ruta == '/api/editar':
            campo = _texto(d, 'campo', 20)
            if campo not in CAMPOS_EDITABLES:
                raise Rechazo(400, 'campo invalido (%s)' % ', '.join(CAMPOS_EDITABLES))
            valor = _texto(d, 'valor', 200)
            actual = self.get_tarjeta(i, con_externos=False)['campos'].get(campo, '')   # M1: sin leer otros tableros
            if not valor.strip() and str(actual).strip() and d.get('confirmado') is not True:
                raise Rechazo(409, 'vaciar %s de #%d (hoy "%s") es edicion destructiva: exige la confirmacion' % (campo, i, actual),
                              requiere_confirmacion=True, antes=str(actual), despues='')
            # cambiar quien lo hace pide confirmacion con ANTES y DESPUES (ejecuta es etiqueta: no frena por ella; M-104)
            try:
                return 200, self._correr_local('editar', i, '--campo', campo, '--valor=' + valor, '--json',
                                               *(['--confirmado'] if d.get('confirmado') is True else []))
            except Rechazo as r:
                m = re.search(r'ANTES:\s*([^\r\n]*)\r?\nDESPUES:\s*([^\r\n]*)', r.motivo)
                if r.status == 409 and m:
                    raise Rechazo(409, r.motivo.split('\n', 1)[0].rstrip('\r'), requiere_confirmacion=True,
                                  antes=m.group(1), despues=m.group(2))
                raise
        if ruta == '/api/cuerpo':
            cuerpo = d.get('cuerpo', '')
            if not isinstance(cuerpo, str) or len(cuerpo) > TOPE_CUERPO - 1024:
                raise Rechazo(400, 'cuerpo invalido')
            antes = self.get_tarjeta(i, con_externos=False)['descripcion']
            args = ['cuerpo', i, '--desde', '-', '--json'] + (['--confirmado'] if d.get('confirmado') is True else [])
            try:
                return 200, self._correr_local(*args, entrada=cuerpo)
            except Rechazo as r:
                if r.status == 409 and 'exige --confirmado' in r.motivo:
                    raise Rechazo(409, '#%d ya tiene descripcion: pisarla es edicion destructiva y exige la confirmacion' % i,
                                  requiere_confirmacion=True, antes=antes, despues=cuerpo)
                raise
        if ruta == '/api/vincular':
            otro = _entero(d.get('otro'))
            relacion = _texto(d, 'relacion', 10)
            if relacion not in ('Related', 'Parent'):
                raise Rechazo(400, 'relacion invalida (Related o Parent)')
            return 200, self._correr_local('vincular', i, otro, '--relacion', relacion, '--json')
        if ruta in ('/api/vincular-externo', '/api/desvincular-externo'):
            # M-103 B: escribe SOLO en la tarjeta de este tablero (por tablero-local.py); la del otro solo se lee
            ref = _texto(d, 'ref', 60)
            accion = ruta.rsplit('/', 1)[1]
            args = [accion, i, ref, '--json'] + (['--confirmado'] if d.get('confirmado') is True and accion.startswith('des') else [])
            try:
                return 200, self._correr_local(*args)
            except Rechazo as r:
                m = re.search(r'ANTES:\s*([^\r\n]*)\r?\nDESPUES:\s*([^\r\n]*)', r.motivo)
                if r.status == 409 and m:
                    raise Rechazo(409, r.motivo.split('\n', 1)[0].rstrip('\r'), requiere_confirmacion=True, antes=m.group(1), despues=m.group(2))
                raise
        raise Rechazo(404, 'no existe')


    def _post_config(self, modo, d):
        """M-100: la configuracion, siempre por tablero-local.py config (con su validacion). Las columnas, solo en el
        tablero local; con el vinculado son las de la plataforma (403). Nombre y logo, en los dos."""
        accion = _texto(d, 'accion', 30)
        if accion not in ACCIONES_COLUMNAS + ACCIONES_PROYECTOS + ACCIONES_EJECUTORES + ('nombre', 'logo', 'logo-quitar'):
            raise Rechazo(400, 'accion invalida')
        if accion in ACCIONES_EJECUTORES and modo != 'local':
            raise Rechazo(403, 'los ejecutores son del tablero local. No se escribio nada.')
        if accion in ACCIONES_COLUMNAS and modo != 'local':
            raise Rechazo(403, 'con el tablero vinculado las columnas son las de la plataforma: no se cambian desde aca. '
                               'No se escribio nada.')
        if accion in ACCIONES_PROYECTOS and modo != 'local':
            raise Rechazo(403, 'los proyectos son del tablero local: con el vinculado no se cambian desde aca. '
                               'No se escribio nada.')
        confirmado = ['--confirmado'] if d.get('confirmado') is True else []
        nombre = lambda: '--nombre=' + _texto(d, 'nombre', 60)
        color = lambda: '--color=' + _texto(d, 'color', 20)   # el nombre de la paleta; lo valida tablero-local.py
        id_ = lambda: '--id=' + _texto(d, 'id', 64)
        if accion in ('ejecutor-agregar', 'ejecutor-rotulo'):
            args = ['config', accion, id_(), '--rotulo=' + _texto(d, 'rotulo', 60)]
        elif accion == 'ejecutor-sacar':
            args = ['config', accion, id_()] + confirmado
            if d.get('mover_a'):
                args.append('--mover-a=' + _texto(d, 'mover_a', 64))
            if d.get('sin_ejecutor') is True:
                args.append('--sin-ejecutor')
        elif accion == 'proyecto-agregar':
            args = ['config', accion, nombre(), color()]
        elif accion == 'proyecto-color':
            args = ['config', accion, nombre(), color()]
        elif accion == 'proyecto-renombrar':
            args = ['config', accion, nombre(), '--nuevo=' + _texto(d, 'nuevo', 60)] + confirmado
        elif accion == 'proyecto-sacar':
            args = ['config', accion, nombre()] + confirmado
            if d.get('mover_a'):
                args.append('--mover-a=' + _texto(d, 'mover_a', 60))
            if d.get('sin_proyecto') is True:
                args.append('--sin-proyecto')
        elif accion == 'iniciar':
            args = ['config', 'iniciar']
        elif accion in ('columna-agregar', 'columna-grupo'):
            grupo = _texto(d, 'grupo', 20)
            if grupo not in TL.GRUPOS:
                raise Rechazo(400, 'grupo invalido (%s)' % ', '.join(TL.GRUPOS))
            args = ['config', accion, nombre(), '--grupo', grupo]
            if accion == 'columna-grupo':
                args += confirmado
            else:
                args += (['--pide-motivo'] if d.get('pide_motivo') is True else []) + confirmado   # M1c
                if d.get('posicion') not in (None, '', 0):
                    args += ['--posicion', _entero(d.get('posicion'))]
        elif accion == 'columna-renombrar':
            args = ['config', accion, nombre(), '--nuevo=' + _texto(d, 'nuevo', 60)] + confirmado
        elif accion == 'columna-mover':
            args = ['config', accion, nombre(), '--posicion', _entero(d.get('posicion'))]
        elif accion == 'columna-sacar':
            args = ['config', accion, nombre()] + confirmado
            if d.get('mover_a'):
                args.append('--mover-a=' + _texto(d, 'mover_a', 60))
            if d.get('motivo'):   # B4c: si el destino pide motivo
                args.append('--motivo=' + re.sub(r'\s+', ' ', _texto(d, 'motivo', 2000)).strip())
        elif accion == 'nombre':
            args = ['config', 'nombre', '--valor=' + _texto(d, 'valor', 60)]
        elif accion == 'logo-quitar':
            args = ['config', 'logo', '--quitar']
        else:
            crudo = d.get('datos', '')
            if not isinstance(crudo, str):
                raise Rechazo(400, 'datos invalidos (base64)')
            try:
                datos = base64.b64decode(crudo, validate=True)
            except ValueError:
                raise Rechazo(400, 'datos invalidos (base64)')
            if len(datos) > TL.TOPE_LOGO:
                raise Rechazo(413, 'el logo pasa de 1 MB')
            try:
                return self._correr_local('config', 'logo', '--desde', '-', '--json', entrada=datos)
            except Rechazo as r:
                raise Rechazo(400 if r.status == 409 else r.status, r.motivo)
        try:
            return self._correr_local(*(args + ['--json']))
        except Rechazo as r:
            m = re.search(r'ANTES:\s*([^\r\n]*)\r?\nDESPUES:\s*([^\r\n]*)', r.motivo)
            if r.status == 409 and m:
                raise Rechazo(409, r.motivo.split('\n', 1)[0].rstrip('\r'), requiere_confirmacion=True, antes=m.group(1), despues=m.group(2))
            raise

    # -- la foto (M-099): un HTML de solo lectura, autocontenido, sin adjuntos ni nada que hable con un servidor
    def exportar(self, sprint):
        tab = self.get_tablero(sprint)
        modo = tab.get('modo')
        detalles = {}
        if modo in ('local', 'sin_asignar') and os.path.isdir(self.tablero):
            for i, (_, d, cuerpo) in TL.items(self.tablero).items():
                desc, coms = TL.partir(cuerpo)
                detalles[i] = ('' if TL.descripcion_vacia(desc, d) else sin_encabezado_titulo(desc, d.get('titulo', '')),
                               _comentarios(coms), d)
        return armar_foto(tab, detalles, titulo=tab.get('nombre') or '')


def _comentarios(coms):
    """Los comentarios de una tarjeta. Uno puede tener varias lineas (M-108: `comentar` las conserva): la primera va en el
    item y las siguientes, indentadas 2 espacios, debajo; se juntan con saltos de linea, sin la indentacion."""
    out, actual = [], None
    for l in (coms or '').split('\n')[1:]:
        m = re.match(r'^- (\d{4}-\d{2}-\d{2}) \(([^)]*)\): (.*)$', l)
        if m:
            actual = {'fecha': m.group(1), 'autor': m.group(2), 'texto': m.group(3)}
            out.append(actual)
        elif actual is not None and (l.startswith('  ') or not l.strip()):
            actual['texto'] += '\n' + (l[2:] if l.startswith('  ') else '')
        else:
            actual = None
    for c in out:
        c['texto'] = c['texto'].rstrip('\n')
    return out


_FORMAS_FOTO = {'Tarea': '#4BADE8', 'Task': '#4BADE8', 'Bug': '#E5493A', 'Historia': '#63BA3C', 'User Story': '#63BA3C',
                'Feature': '#FF991F', 'Epica': '#904EE2', 'Epic': '#904EE2'}
_JS_FOTO = ('document.addEventListener("click",function(e){var a=e.target.closest("[data-abre]");'
            'if(a){document.getElementById(a.getAttribute("data-abre")).showModal();return;}'
            'var c=e.target.closest("[data-cierra]");if(c){c.closest("dialog").close();}});'
            'document.addEventListener("keydown",function(e){var a=e.target.closest&&e.target.closest("[data-abre]");'
            'if(a&&e.key==="Enter"){document.getElementById(a.getAttribute("data-abre")).showModal();}});')
_CSS_FOTO = ('body.foto{height:auto;min-height:100%}.foto .tablero{flex:1}.tipo-foto{display:inline-block;width:16px;height:16px;'
             'border-radius:3px}.foto .panel-cuerpo{display:block}.foto .sin-imagen{color:var(--suave);font-style:italic}'
             '.foto .cerrar{margin-left:auto}.foto .texto-com{white-space:pre-wrap}')


def armar_foto(tab, detalles, sprint_nombre='', titulo=''):
    """La foto usa el nombre del tablero (escapado) pero NO embebe el logo (M-100): la imagen subida podria ser la de
    una persona y la foto sale de la maquina; en su lugar va la inicial del nombre."""
    e = html.escape
    try:
        with open(os.path.join(PAGINA, 'styles.css'), encoding='utf-8') as h:
            css = h.read()
    except OSError:
        css = ''
    css = css.replace('</', '<\\/')   # no puede cerrar el <style>
    tarjetas = tab.get('tarjetas', [])
    por_id = {t['id']: t for t in tarjetas}
    cols, dialogos = [], []
    for col in tab.get('columnas', []):
        lista = [t for t in tarjetas if t.get('columna', t.get('estado')) == col]   # A1b: por la columna resuelta
        items = []
        for t in lista:
            i = t['id']
            color = _FORMAS_FOTO.get(t.get('tipo'), '#8590A2')
            chip = '<span class="tipo-foto" style="background:%s" title="%s"></span>' % (color, e(t.get('tipo', '')))
            padre = por_id.get(t.get('padre'))
            partes = ['<p class="titulo">%s</p>' % e(t.get('titulo', ''))]
            # M-103: el color va como CLASE de la paleta (validada contra TL.PALETA), nunca como valor; el nombre, escapado
            pc = t.get('color') if t.get('color') in TL.PALETA else 'gris'
            proy = ('<span class="chip-proyecto proyecto-c-%s">%s</span>' % (pc, e(t['proyecto']))) if t.get('proyecto') else ''
            if proy:
                partes.append(proy)
            if t.get('extracto'):
                partes.append('<p class="extracto">%s</p>' % e(t['extracto']))
            et = [x.strip() for x in re.split(r'[,;]', t.get('etiqueta') or '') if x.strip()]
            if et:
                partes.append('<div class="etiquetas">%s</div>' % ''.join('<span>%s</span>' % e(x) for x in et))
            if t.get('padre'):
                partes.append('<span class="padre">#%s %s</span>' % (e(str(t['padre'])), e(padre['titulo'] if padre else '')))
            pie = [chip, '<span class="id">#%d</span>' % i]
            if t.get('puntos'):
                pie.append('<span class="estimacion">%s</span>' % e(str(t['puntos'])))
            if t.get('hijos_total'):
                pie.append('<span class="contador">%d/%d</span>' % (t.get('hijos_hechos', 0), t['hijos_total']))
            if t.get('comentarios'):
                pie.append('<span class="contador">%d coment.</span>' % t['comentarios'])
            if t.get('ejecuta'):   # M-103 A: quien lo hace (persona o agente), escapado
                tq = t.get('ejecuta_tipo') if t.get('ejecuta_tipo') in ('agente', 'persona') else 'desconocido'   # B6
                pie.append('<span class="ejecuta ejecuta-%s" title="%s">%s</span>' % (
                    tq, 'no es de la lista de ejecutores' if tq == 'desconocido' else e(tq),
                    e(t.get('ejecuta_rotulo') or t['ejecuta']) + (' ?' if tq == 'desconocido' else '')))
            pie.append('<span class="avatar-texto">%s</span>' % e(t.get('asignado') or 'Sin asignar'))
            partes.append('<footer>%s</footer>' % ''.join(pie))
            items.append('<article class="tarjeta%s" tabindex="0" data-abre="d-%d">%s</article>'
                         % (' con-proyecto proyecto-c-%s' % pc if proy else '', i, ''.join(partes)))
            desc, coms, d = detalles.get(i, ('', [], {}))
            com_html = ''.join('<li><div class="meta"><strong>%s</strong> <span>%s</span></div><div class="texto-com">%s</div></li>'
                               % (e(c['autor']), e(c['fecha']), e(c['texto'])) for c in coms) or '<li class="vacio">Sin comentarios.</li>'
            filas = [('Estado', t.get('estado', '')), ('Tipo', t.get('tipo', '')), ('Proyecto', t.get('proyecto') or '—'),
                     ('Lo hace', t.get('ejecuta_rotulo') or t.get('ejecuta') or '—'),
                     ('Asignado', t.get('asignado') or 'Sin asignar'),
                     ('Etiquetas', t.get('etiqueta') or '—'), ('Sprint', t.get('iteracion') or '—'), ('Puntos', t.get('puntos') or '—'),
                     ('Padre', ('#%s %s' % (t['padre'], padre['titulo'] if padre else '')) if t.get('padre') else '—'),
                     ('Depende de', ', '.join('#%s' % x for x in d.get('depende_de') or []) or '—'),
                     ('Creada', d.get('creado', '') or '—'), ('Actualizada', d.get('actualizado', '') or '—')]
            dialogos.append(
                '<dialog id="d-%d" class="panel"><div class="panel-cab"><span class="p-cab">%s %s #%d</span>'
                '<button type="button" class="boton cerrar" data-cierra>Cerrar</button></div><div class="panel-cuerpo">'
                '<h2 class="p-titulo-foto">%s</h2><div class="detalles"><dl>%s</dl></div><h3>Descripción</h3><div class="md">%s</div>'
                '<h3>Actividad</h3><ul class="comentarios">%s</ul></div></dialog>'
                % (i, chip, e(t.get('tipo', '')), i, e(t.get('titulo', '')),
                   ''.join('<dt>%s</dt><dd>%s</dd>' % (e(k), e(str(v))) for k, v in filas),
                   md_a_html(desc) if desc else '<p class="vacio">Sin descripción.</p>', com_html))
        cols.append('<section class="columna"><header><h2>%s</h2><span class="cuenta">%d</span></header><div class="lista">%s</div></section>'
                    % (e(col), len(lista), ''.join(items)))
    cuando = time.strftime('%Y-%m-%d %H:%M')
    return ('<!doctype html>\n<html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
            '<title>%s (foto %s)</title><style>%s\n%s</style></head><body class="foto">'
            '<header class="barra"><div class="marca"><span class="logo">%s</span><div><h1>%s</h1>'
            '<p class="subtitulo">Foto de solo lectura · %s%s · %d tarjetas</p></div></div></header>'
            '<main class="tablero">%s</main>%s<script>%s</script></body></html>'
            % (e(titulo or 'Tablero'), e(cuando), css, _CSS_FOTO, e((titulo or 'T')[:1].upper()), e(titulo or 'Tablero'), e(cuando), (' · ' + e(sprint_nombre)) if sprint_nombre else '', len(tarjetas),
               ''.join(cols), ''.join(dialogos), _JS_FOTO))


def _texto(d, k, tope):
    v = d.get(k, '')
    if not isinstance(v, str) or len(v) > tope:
        raise Rechazo(400, '%s invalido (texto de hasta %d caracteres)' % (k, tope))
    if k != 'texto' and ('\n' in v or '\r' in v):
        raise Rechazo(400, '%s trae un salto de linea: no se escribio nada' % k)
    return v


def _entero(v):
    if isinstance(v, bool) or not isinstance(v, int) or v <= 0:
        raise Rechazo(400, 'id invalido')
    return v


# ---------------------------------------------------------------- HTTP

def _manejador(app):
    class H(http.server.BaseHTTPRequestHandler):
        server_version = 'tablero-visual'
        sys_version = ''

        def log_message(self, *a):
            pass

        def _locales(self):
            p = self.server.server_address[1]
            hosts = {'127.0.0.1:%d' % p, 'localhost:%d' % p}
            if app.compartir:   # solo con --compartir: tambien la IP del link que se imprimio
                hosts.add('%s:%d' % (app.ip_compartir, p))
            return hosts

        def _clave(self, q):
            """(ok, por_query). Sin --compartir no hay secreto. Con --compartir: el header X-Tablero-Clave, la cookie
            o, solo en un GET, ?k= (que deja la cookie). Siempre con comparacion de tiempo constante."""
            if not app.compartir:
                return True, False
            buena = app.clave.encode()
            iguales = lambda v: bool(v) and hmac.compare_digest(v.encode('utf-8', 'replace'), buena)
            galletas = [c.strip().split('=', 1) for c in (self.headers.get('Cookie') or '').split(';') if '=' in c]
            if iguales(self.headers.get('X-Tablero-Clave') or '') or any(k == COOKIE and iguales(v) for k, v in galletas):
                return True, False
            if q is not None and iguales((q.get('k') or [''])[0]):
                return True, True
            return False, False

        def _enviar(self, st, cuerpo, tipo='application/json; charset=utf-8', descarga=None, galleta=False):
            if isinstance(cuerpo, (dict, list)):
                cuerpo = app._limpiar(json.dumps(cuerpo, ensure_ascii=False)).encode('utf-8')
            self.send_response(st)
            self.send_header('Content-Type', tipo)
            if galleta:
                self.send_header('Set-Cookie', '%s=%s; HttpOnly; SameSite=Strict; Path=/' % (COOKIE, app.clave))
            if descarga:
                self.send_header('Content-Disposition', 'attachment; filename="%s"' % descarga)
            self.send_header('Content-Length', str(len(cuerpo)))
            self.send_header('Cache-Control', 'no-store')
            self.send_header('X-Content-Type-Options', 'nosniff')
            self.send_header('Content-Security-Policy', "default-src 'self'; base-uri 'none'; frame-ancestors 'none'")
            self.end_headers()
            self.wfile.write(cuerpo)

        def _host_ok(self):
            return (self.headers.get('Host') or '') in self._locales()

        def do_GET(self):
            u = urllib.parse.urlparse(self.path)
            if not self._host_ok():
                return self._enviar(403, {'error': 'Host ajeno: este servidor solo atiende a esta maquina'})
            q = urllib.parse.parse_qs(u.query)
            ok, por_query = self._clave(q)
            if not ok:
                return self._enviar(403, {'error': 'falta el link completo (con su clave) de quien comparte el tablero'})
            if u.path in ESTATICOS:
                nombre, tipo = ESTATICOS[u.path]
                with open(os.path.join(PAGINA, nombre), 'rb') as h:
                    return self._enviar(200, h.read(), tipo, galleta=por_query)
            if u.path.startswith('/tarjeta/'):
                # la tarjeta en una pestana nueva: la misma pagina (que manda latidos); la tarjeta la pide por la API
                if not RUTA_TARJETA.match(u.path):
                    return self._enviar(404, {'error': 'no existe'})
                with open(os.path.join(PAGINA, 'index.html'), 'rb') as h:
                    return self._enviar(200, h.read(), 'text/html; charset=utf-8', galleta=por_query)
            if u.path == '/logo':
                if app.compartir:   # como los adjuntos: una imagen subida no sale a la red
                    return self._enviar(403, {'error': 'modo compartir: el logo no se sirve'})
                r = app._logo()
                if not r:
                    return self._enviar(404, {'error': 'no hay logo'})
                return self._enviar(200, r[0], r[1])
            if u.path.startswith('/adjuntos/'):
                if app.compartir:
                    return self._enviar(403, {'error': 'modo compartir: los adjuntos no se muestran (pueden traer datos de personas)'})
                m = RUTA_ADJUNTO.match(u.path)
                r = app.adjunto(int(m.group(1)), m.group(2)) if m else None
                if not r:
                    return self._enviar(404, {'error': 'no existe'})
                return self._enviar(200, r[0], r[1], descarga=m.group(2) if r[1] == 'application/pdf' else None)
            try:
                if u.path == '/api/exportar':
                    foto = app.exportar((q.get('sprint') or [''])[0]).encode('utf-8')
                    return self._enviar(200, foto, 'text/html; charset=utf-8',
                                        descarga='tablero-foto-%s.html' % time.strftime('%Y%m%d-%H%M'))
                if u.path == '/api/tablero':
                    return self._enviar(200, app.get_tablero((q.get('sprint') or [''])[0]))
                if u.path == '/api/tarjeta':
                    v = (q.get('id') or [''])[0]
                    if not v.isdigit():
                        return self._enviar(400, {'error': 'id invalido'})
                    return self._enviar(200, app.get_tarjeta(int(v)))
                if u.path == '/api/config':
                    return self._enviar(200, app.get_config())
                if u.path == '/api/sprints':
                    return self._enviar(200, app.get_sprints())
                return self._enviar(404, {'error': 'no existe'})
            except Rechazo as r:
                return self._enviar(r.status, dict(r.extra, error=r.motivo))
            except Exception as e:
                return self._enviar(500, {'error': 'error del servidor: %s' % type(e).__name__})

        def _rechazar(self, st, motivo, largo):
            # Se descarta el cuerpo (hasta 1 MB) antes de responder: si no, Windows corta la conexion con un reset
            # y el que pidio no ve el motivo. Lo descartado no se usa.
            self.close_connection = True
            if 0 < largo <= TOPE_CUERPO_ADJUNTO + 1024 * 1024:
                try:
                    self.rfile.read(largo)
                except OSError:
                    pass
            return self._enviar(st, {'error': motivo})

        def do_POST(self):
            u = urllib.parse.urlparse(self.path)
            try:
                largo = int(self.headers.get('Content-Length') or '0')
            except ValueError:
                largo = -1
            if not self._host_ok():
                return self._rechazar(403, 'Host ajeno: no se escribio nada', largo)
            origen = self.headers.get('Origin') or ''
            if origen not in {'http://' + x for x in self._locales()}:
                return self._rechazar(403, 'Origin ajeno o ausente: no se escribio nada', largo)
            if app.compartir:
                if not self._clave(None)[0]:
                    return self._rechazar(403, 'falta la clave del link: no se escribio nada', largo)
                if u.path not in ('/api/latido', '/api/adios'):   # los latidos de las visitas cuentan; nada mas entra
                    return self._rechazar(403, MODO_COMPARTIR, largo)
            if (self.headers.get('Content-Type') or '').split(';')[0].strip().lower() != 'application/json':
                return self._rechazar(415, 'solo application/json', largo)
            tope = {'/api/adjuntar': TOPE_CUERPO_ADJUNTO, '/api/config': TOPE_CUERPO_CONFIG}.get(u.path, TOPE_CUERPO)
            if largo < 0 or largo > tope:
                return self._rechazar(413, 'cuerpo demasiado grande o sin largo', largo)
            try:
                d = json.loads(self.rfile.read(largo).decode('utf-8') or '{}')
                if not isinstance(d, dict):
                    raise ValueError
            except ValueError:
                return self._enviar(400, {'error': 'JSON invalido'})
            try:
                st, r = app.post(u.path, d, local=self.client_address[0] in ('127.0.0.1', '::1', '::ffff:127.0.0.1'))
                return self._enviar(st, r)
            except Rechazo as r:
                return self._enviar(r.status, dict(r.extra, error=r.motivo))
            except Exception as e:
                return self._enviar(500, {'error': 'error del servidor: %s' % type(e).__name__})

        def do_PUT(self):
            try:
                largo = int(self.headers.get('Content-Length') or '0')
            except ValueError:
                largo = -1
            if app.compartir:
                return self._rechazar(403, MODO_COMPARTIR, largo)
            return self._rechazar(405, 'no', largo)

        do_DELETE = do_PATCH = do_PUT

    return H


def crear_servidor(puerto=0, tablero='', ficha=FICHA_AUTORIZADO, sin_apagado=False, tope_latido=150.0, tope_arranque=60.0,
                   compartir=False, compartir_ip='', compartir_minutos=60.0):
    dir_ = TL.tablero(tablero)
    if dir_ is None:
        raise Rechazo(2, 'no puedo ubicar el tablero: pasa --tablero <carpeta backlog> (hay cero o varios modulos)')
    app = App(dir_, ficha, sin_apagado, tope_latido, tope_arranque, compartir=compartir, compartir_ip=compartir_ip,
              compartir_minutos=compartir_minutos)
    httpd = http.server.ThreadingHTTPServer((direccion_bind(compartir, compartir_ip), puerto), _manejador(app))
    httpd.daemon_threads = True
    return httpd, app


def main():
    ap = argparse.ArgumentParser(description='Tablero visual sobre el tablero de DEC-006. Escucha en 127.0.0.1; solo con '
                                             '--compartir, en la red local (solo lectura, HTTP sin cifrar).')
    ap.add_argument('--puerto', type=int, default=8765)
    ap.add_argument('--tablero', default='', help='carpeta del backlog; por defecto cerebro-digital/<modulo>/backlog')
    ap.add_argument('--abrir', action='store_true', help='abre el navegador')
    ap.add_argument('--sin-apagado', action='store_true', help='no se apaga solo (depuracion)')
    ap.add_argument('--tope-latido', type=float, default=150.0, help=argparse.SUPPRESS)
    ap.add_argument('--tope-arranque', type=float, default=60.0, help=argparse.SUPPRESS)
    ap.add_argument('--compartir', action='store_true',
                    help='modo red local de SOLO LECTURA: escucha en la red y lo ve quien tenga el link con la clave')
    ap.add_argument('--compartir-ip', default='', help='con --compartir: la IP de esta maquina en la que escucha')
    ap.add_argument('--compartir-minutos', type=float, default=60.0,
                    help='con --compartir: a los N minutos se apaga solo (por defecto 60)')
    a = ap.parse_args()
    if (a.compartir_ip or a.compartir_minutos != 60.0) and not a.compartir:
        print('FRENA -- --compartir-ip y --compartir-minutos van con --compartir')
        return 1
    if a.compartir_minutos <= 0:
        print('FRENA -- --compartir-minutos tiene que ser mayor que 0')
        return 1
    try:
        httpd, app = crear_servidor(a.puerto, a.tablero, FICHA_AUTORIZADO, a.sin_apagado, a.tope_latido, a.tope_arranque,
                                    compartir=a.compartir, compartir_ip=a.compartir_ip, compartir_minutos=a.compartir_minutos)
    except Rechazo as r:
        print('SIN DATOS -- %s' % r.motivo)
        return 2
    except OSError as e:
        print('FRENA -- no pude abrir el puerto %d en %s: %s' % (a.puerto, direccion_bind(a.compartir, a.compartir_ip), e))
        return 1
    url = 'http://127.0.0.1:%d/' % httpd.server_address[1]
    modo, detalle = app.modo()
    if not a.compartir:
        print('tablero visual en %s  (tablero: %s%s)%s' % (url, modo, (', ' + detalle) if detalle else '',
                                                         '' if a.sin_apagado else '  -- se apaga solo al cerrar la pestana'))
    else:
        x = '%s:%d/?k=%s' % (app.ip_compartir, httpd.server_address[1], app.clave)
        url = 'http://' + x
        print('COMPARTIDO EN LA RED LOCAL (solo lectura, tablero: %s): %s' % (modo, url))
        print('  Cualquiera en la red que tenga este link ve el tablero (sin adjuntos y sin poder escribir).')
        print('  Va por HTTP sin cifrar: usalo solo en una red de confianza (no en un wifi publico).')
        print('  La clave cambia en cada arranque. Se apaga solo a los %g minutos; para cortarlo antes: Ctrl+C.'
              % a.compartir_minutos)
        print('  Solo tus pestanas (en esta maquina) lo mantienen prendido; las visitas no.')
    sys.stdout.flush()
    hilo = threading.Thread(target=httpd.serve_forever, daemon=True)
    hilo.start()
    if a.abrir:
        import webbrowser
        webbrowser.open(url)
    try:
        if a.sin_apagado:
            while hilo.is_alive() and not app.vencido():   # con join() a secas, Ctrl+C no llega en Windows
                hilo.join(0.5)
            if app.vencido():
                httpd.shutdown()
        else:
            app.vigilar(httpd)
        if app.vencido():
            print('vencio el tope de %g minutos de --compartir: me apago' % a.compartir_minutos)
        elif not a.sin_apagado:
            print('sin pestañas abiertas: me apago')
    except KeyboardInterrupt:
        httpd.shutdown()
    httpd.server_close()
    return 0


if __name__ == '__main__':
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(errors='replace')
    sys.exit(main())
