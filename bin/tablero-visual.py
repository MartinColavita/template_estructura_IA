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
  - estado terminal (Resolved, Closed) solo con "confirmado": true en el pedido; borrar (Removed) no existe;
  - pisar una descripcion ya escrita o vaciar un campo con valor exige "confirmado": true (edicion destructiva);
  - tarjeta congelada (en un sprint y con estado distinto de New), solo en modo equipo (Azure): solo admite
    comentario, mover da 409 con el motivo; en el tablero local (modo solo) es solo una marca, como dice
    tablero-autorizado.md;
  - escucha solo en 127.0.0.1; todo pedido a /api exige Host local; las escrituras, ademas, Origin local y
    Content-Type application/json, con el cuerpo acotado; el token nunca sale en una respuesta.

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
import http.server
import importlib.util
import json
import os
import re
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
COLUMNAS = ['New', 'Active', 'Resolved', 'Closed']
TERMINALES = ('Resolved', 'Closed')
TOPE_CUERPO = 16 * 1024
UUID = re.compile(r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$', re.I)
API = 'api-version=7.1'
AVISO_SIN_ASIGNAR = ('Tablero sin asignar (DEC-006): solo lectura. Se asigna con  python -I bin/asignar-tablero.py '
                     '--tablero local  (vista previa; escribe con --confirmado).')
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
    def __init__(self, tablero, ficha, sin_apagado, tope_latido, tope_arranque, gracia=3.0):
        self.tablero = tablero
        self.ficha = ficha
        self.sin_apagado = sin_apagado
        self.tope_latido, self.tope_arranque, self.gracia = tope_latido, tope_arranque, gracia
        self.pestanas = {}
        self.vacio_desde = time.time()
        self.tope_vacio = tope_arranque
        self.lock = threading.Lock()

    # -- vida del servidor
    def latido(self, pestana):
        with self.lock:
            self.pestanas[pestana] = time.time()

    def adios(self, pestana):
        with self.lock:
            self.pestanas.pop(pestana, None)
            if not self.pestanas:
                self.vacio_desde, self.tope_vacio = time.time(), self.gracia

    def debe_apagarse(self):
        ahora = time.time()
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
        """La regla de la tarjeta congelada vale en modo equipo (aca solo Azure); sin asignar ya es solo lectura."""
        m, trabajo, _ = modo_dec006(self.tablero)
        return m == 'azure' and trabajo == 'equipo'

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
        for i, (_, d, _) in sorted(TL.items(self.tablero).items()):
            estado = d.get('estado', '')
            if estado == 'Removed':
                continue
            iteracion = d.get('iteracion', '') or ''
            out.append({'id': i, 'titulo': d.get('titulo', ''), 'tipo': d.get('tipo', ''), 'estado': estado,
                        'padre': int(d['padre']) if str(d.get('padre', '')).isdigit() else None,
                        'asignado': d.get('asignado', '') or '', 'etiqueta': d.get('etiqueta', '') or '',
                        'puntos': d.get('puntos', '') or '', 'iteracion': iteracion,
                        'en_sprint': bool(iteracion) and estado != 'New', 'congelada': False})
        return out

    def get_tarjeta(self, i):
        """La tarjeta completa del tablero local: campos, descripcion, comentarios, hijos y relaciones."""
        modo, _ = self.modo()
        if modo not in ('local', 'sin_asignar'):
            raise Rechazo(400, 'el panel completo es del tablero local; en el vinculado, abri la tarjeta en su tablero')
        todos = TL.items(self.tablero) if os.path.isdir(self.tablero) else {}
        if i not in todos:
            raise Rechazo(404, 'no existe la tarjeta #%d' % i)
        _, d, cuerpo = todos[i]
        desc, coms = TL.partir(cuerpo)
        comentarios = []
        for l in coms.split('\n')[1:]:
            m = re.match(r'^- (\d{4}-\d{2}-\d{2}) \(([^)]*)\): (.*)$', l)
            if m:
                comentarios.append({'fecha': m.group(1), 'autor': m.group(2), 'texto': m.group(3)})
        breve = lambda k: {'id': k, 'titulo': todos[k][1].get('titulo', ''), 'tipo': todos[k][1].get('tipo', ''),
                           'estado': todos[k][1].get('estado', '')}
        rels = [int(x) for x in (d.get('relaciones') or []) if str(x).isdigit() and int(x) in todos]
        campos = {k: d.get(k, '') for k in ('id', 'tipo', 'estado', 'titulo', 'padre', 'etiqueta', 'asignado',
                                            'iteracion', 'puntos', 'creado', 'actualizado')}
        carpeta = os.path.join(self.tablero, 'adjuntos', str(i))
        adjuntos = [{'nombre': f, 'ruta': 'adjuntos/%d/%s' % (i, f), 'tipo': f.rsplit('.', 1)[-1]}
                    for f in (sorted(os.listdir(carpeta)) if os.path.isdir(carpeta) else [])
                    if RUTA_ADJUNTO.match('/adjuntos/%d/%s' % (i, f)) and f.rsplit('.', 1)[-1] in TIPOS_ADJUNTO]
        return {'campos': campos, 'descripcion': desc.strip(), 'vacia': TL.descripcion_vacia(desc, d), 'adjuntos': adjuntos,
                'comentarios': comentarios, 'hijos': [breve(k) for k in sorted(todos) if str(todos[k][1].get('padre', '')) == str(i)],
                'relaciones': [breve(k) for k in rels], 'puntos_validos': list(TL.PUNTOS), 'escribe': modo == 'local'}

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
        req.add_header('Authorization', 'Basic ' + base64.b64encode((':' + tok).encode()).decode())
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
        modo, detalle = self.modo()
        base = {'modo': modo, 'columnas': COLUMNAS, 'vacio': VACIO, 'escribe': modo in ('local', 'azure')}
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

    def post(self, ruta, d):
        if ruta == '/api/latido':
            self.latido(_texto(d, 'pestana', 64))
            return 200, {'ok': True}
        if ruta == '/api/adios':
            self.adios(_texto(d, 'pestana', 64))
            return 200, {'ok': True}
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
            return 201, self._correr_local(*args)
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
            nuevo = _texto(d, 'estado', 20)
            if nuevo == 'Removed':
                raise Rechazo(400, 'borrar no existe en esta pantalla')
            if nuevo not in COLUMNAS:
                raise Rechazo(400, 'estado invalido')
            confirmado = d.get('confirmado') is True
            if modo == 'local':
                todos = TL.items(self.tablero) if os.path.isdir(self.tablero) else {}
                if i not in todos:
                    raise Rechazo(404, 'no existe la tarjeta #%d' % i)
                f = todos[i][1]
                titulo, congelada = f.get('titulo', ''), False   # modo solo: la regla no aplica
            else:
                f = self._item_azure(i)
                titulo, congelada = f.get('System.Title', ''), self.congela() and self._congelada_azure(f)
            if congelada:
                raise Rechazo(409, 'la tarjeta #%d esta congelada (en un sprint y fuera de New): solo admite comentario; '
                                   'lo que quieras cambiar, comentalo y lo aplica una persona' % i)
            if nuevo in TERMINALES and not confirmado:
                raise Rechazo(409, '¿cerrar #%d "%s"? Pasar a %s es terminal: exige la confirmacion' % (i, titulo, nuevo),
                              requiere_confirmacion=True)
            if modo == 'local':
                return 200, self._correr_local('estado', i, nuevo, *(['--confirmado'] if confirmado else []), '--json')
            self._azure('_apis/wit/workitems/%d' % i, 'PATCH', [{'op': 'add', 'path': '/fields/System.State', 'value': nuevo}],
                        tipo='application/json-patch+json')
            return 200, {'id': i, 'ahora': nuevo}
        if ruta == '/api/adjuntar' and modo != 'local':
            raise Rechazo(403, 'SIN DATOS: adjuntar en el tablero vinculado todavia no esta soportado. No se escribio nada.')
        if ruta in ('/api/editar', '/api/cuerpo', '/api/vincular') and modo != 'local':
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
            if campo not in ('titulo', 'etiqueta', 'iteracion', 'asignado', 'puntos'):
                raise Rechazo(400, 'campo invalido (titulo, etiqueta, iteracion, asignado, puntos)')
            valor = _texto(d, 'valor', 200)
            actual = self.get_tarjeta(i)['campos'].get(campo, '')
            if not valor.strip() and str(actual).strip() and d.get('confirmado') is not True:
                raise Rechazo(409, 'vaciar %s de #%d (hoy "%s") es edicion destructiva: exige la confirmacion' % (campo, i, actual),
                              requiere_confirmacion=True, antes=str(actual), despues='')
            return 200, self._correr_local('editar', i, '--campo', campo, '--valor=' + valor, '--json',
                                           *(['--confirmado'] if d.get('confirmado') is True else []))
        if ruta == '/api/cuerpo':
            cuerpo = d.get('cuerpo', '')
            if not isinstance(cuerpo, str) or len(cuerpo) > TOPE_CUERPO - 1024:
                raise Rechazo(400, 'cuerpo invalido')
            antes = self.get_tarjeta(i)['descripcion']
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
        raise Rechazo(404, 'no existe')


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
            return {'127.0.0.1:%d' % p, 'localhost:%d' % p}

        def _enviar(self, st, cuerpo, tipo='application/json; charset=utf-8', descarga=None):
            if isinstance(cuerpo, (dict, list)):
                cuerpo = app._limpiar(json.dumps(cuerpo, ensure_ascii=False)).encode('utf-8')
            self.send_response(st)
            self.send_header('Content-Type', tipo)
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
            if u.path in ESTATICOS:
                nombre, tipo = ESTATICOS[u.path]
                with open(os.path.join(PAGINA, nombre), 'rb') as h:
                    return self._enviar(200, h.read(), tipo)
            if u.path.startswith('/tarjeta/'):
                # la tarjeta en una pestana nueva: la misma pagina (que manda latidos); la tarjeta la pide por la API
                if not RUTA_TARJETA.match(u.path):
                    return self._enviar(404, {'error': 'no existe'})
                with open(os.path.join(PAGINA, 'index.html'), 'rb') as h:
                    return self._enviar(200, h.read(), 'text/html; charset=utf-8')
            if u.path.startswith('/adjuntos/'):
                m = RUTA_ADJUNTO.match(u.path)
                r = app.adjunto(int(m.group(1)), m.group(2)) if m else None
                if not r:
                    return self._enviar(404, {'error': 'no existe'})
                return self._enviar(200, r[0], r[1], descarga=m.group(2) if r[1] == 'application/pdf' else None)
            q = urllib.parse.parse_qs(u.query)
            try:
                if u.path == '/api/tablero':
                    return self._enviar(200, app.get_tablero((q.get('sprint') or [''])[0]))
                if u.path == '/api/tarjeta':
                    v = (q.get('id') or [''])[0]
                    if not v.isdigit():
                        return self._enviar(400, {'error': 'id invalido'})
                    return self._enviar(200, app.get_tarjeta(int(v)))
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
            if (self.headers.get('Content-Type') or '').split(';')[0].strip().lower() != 'application/json':
                return self._rechazar(415, 'solo application/json', largo)
            tope = TOPE_CUERPO_ADJUNTO if u.path == '/api/adjuntar' else TOPE_CUERPO   # el tope grande, solo ahi
            if largo < 0 or largo > tope:
                return self._rechazar(413, 'cuerpo demasiado grande o sin largo', largo)
            try:
                d = json.loads(self.rfile.read(largo).decode('utf-8') or '{}')
                if not isinstance(d, dict):
                    raise ValueError
            except ValueError:
                return self._enviar(400, {'error': 'JSON invalido'})
            try:
                st, r = app.post(u.path, d)
                return self._enviar(st, r)
            except Rechazo as r:
                return self._enviar(r.status, dict(r.extra, error=r.motivo))
            except Exception as e:
                return self._enviar(500, {'error': 'error del servidor: %s' % type(e).__name__})

        def do_PUT(self):
            self._enviar(405, {'error': 'no'})

        do_DELETE = do_PATCH = do_PUT

    return H


def crear_servidor(puerto=0, tablero='', ficha=FICHA_AUTORIZADO, sin_apagado=False, tope_latido=150.0, tope_arranque=60.0):
    dir_ = TL.tablero(tablero)
    if dir_ is None:
        raise Rechazo(2, 'no puedo ubicar el tablero: pasa --tablero <carpeta backlog> (hay cero o varios modulos)')
    app = App(dir_, ficha, sin_apagado, tope_latido, tope_arranque)
    httpd = http.server.ThreadingHTTPServer(('127.0.0.1', puerto), _manejador(app))
    httpd.daemon_threads = True
    return httpd, app


def main():
    ap = argparse.ArgumentParser(description='Tablero visual sobre el tablero de DEC-006 (solo 127.0.0.1).')
    ap.add_argument('--puerto', type=int, default=8765)
    ap.add_argument('--tablero', default='', help='carpeta del backlog; por defecto cerebro-digital/<modulo>/backlog')
    ap.add_argument('--abrir', action='store_true', help='abre el navegador')
    ap.add_argument('--sin-apagado', action='store_true', help='no se apaga solo (depuracion)')
    ap.add_argument('--tope-latido', type=float, default=150.0, help=argparse.SUPPRESS)
    ap.add_argument('--tope-arranque', type=float, default=60.0, help=argparse.SUPPRESS)
    a = ap.parse_args()
    try:
        httpd, app = crear_servidor(a.puerto, a.tablero, FICHA_AUTORIZADO, a.sin_apagado, a.tope_latido, a.tope_arranque)
    except Rechazo as r:
        print('SIN DATOS -- %s' % r.motivo)
        return 2
    except OSError as e:
        print('FRENA -- no pude abrir el puerto %d en 127.0.0.1: %s' % (a.puerto, e))
        return 1
    url = 'http://127.0.0.1:%d/' % httpd.server_address[1]
    modo, detalle = app.modo()
    print('tablero visual en %s  (tablero: %s%s)%s' % (url, modo, (', ' + detalle) if detalle else '',
                                                     '' if a.sin_apagado else '  -- se apaga solo al cerrar la pestana'))
    sys.stdout.flush()
    hilo = threading.Thread(target=httpd.serve_forever, daemon=True)
    hilo.start()
    if a.abrir:
        import webbrowser
        webbrowser.open(url)
    try:
        if a.sin_apagado:
            while hilo.is_alive():   # con join() a secas, Ctrl+C no llega en Windows
                hilo.join(0.5)
        else:
            app.vigilar(httpd)
            print('sin pestañas abiertas: me apago')
    except KeyboardInterrupt:
        httpd.shutdown()
    httpd.server_close()
    return 0


if __name__ == '__main__':
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(errors='replace')
    sys.exit(main())
