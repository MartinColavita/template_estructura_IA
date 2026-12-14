#!/usr/bin/env python3
"""Prueba de bin/tablero-visual.py (M-096) sobre backlogs temporales, sin red: Azure se simula reemplazando la
funcion que abre las URL. Se corre:  python -I -B bin/probar-tablero-visual.py   -> OK o FALLA, con cada caso."""

import base64
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import _prueba  # noqa: E402

SCRIPT = os.path.join(AQUI, 'tablero-visual.py')
LOCAL = os.path.join(AQUI, 'tablero-local.py')
PAGINA = os.path.join(AQUI, 'tablero-visual')
RAIZ = os.path.dirname(AQUI)
TOKEN = 'token-de-prueba-que-no-debe-salir-9f3a'
CASOS = []
RESPUESTAS = []   # todo cuerpo que devolvio el servidor: el token no puede estar en ninguno

DEC_LOCAL = '**Confirmado al instanciar (2026-12-03): modo solo, tablero local, autor yo.**'
DEC_AZURE = '**Confirmado al instanciar (2026-12-03): modo equipo, tablero azure, autor yo.**'
DEC_GITLAB = '**Confirmado al instanciar (2026-12-03): modo equipo, tablero gitlab (GitLab Issues; destino autorizado: arquitectura/gitlab.md), autor yo.**'
DEC_SIN = ('**Confirmado al instanciar (2026-12-03): modo solo, autor yo.** ' + chr(0x26a0) +
           ' tablero sin asignar (se asigna con `bin/asignar-tablero.py`).')


def caso(nombre, ok, detalle=''):
    CASOS.append(ok)
    print('  %s %s%s' % ('ok  ' if ok else 'FALLA', nombre, ('  -- ' + str(detalle)[:300]) if (detalle and not ok) else ''))


def modulo_tmp(tmp, nombre, linea_dec):
    m = os.path.join(tmp, nombre)
    os.makedirs(os.path.join(m, 'arquitectura'), exist_ok=True)
    with open(os.path.join(m, 'arquitectura', 'decisiones.md'), 'w', encoding='utf-8') as h:
        h.write('# Decisiones\n\n## DEC-006 — Modo de trabajo y tablero\n\n**Estado:** %s\n\n## DEC-007 — x\n' % linea_dec)
    return os.path.join(m, 'backlog')


def ficha(tmp, org, proy, team):
    p = os.path.join(tmp, 'tablero-autorizado-%s.md' % abs(hash((org, proy, team))))
    with open(p, 'w', encoding='utf-8') as h:
        h.write('## Azure DevOps\n\n- **Organización:** `%s` — `https://dev.azure.com/%s`\n- **Proyecto / board:** `%s`\n'
                '- **Team:** `%s`\n' % (org, org, proy, team))
    return p


def local(tb, *args):
    r = subprocess.run([sys.executable, '-I', LOCAL, '--tablero', tb] + list(args), capture_output=True, text=True,
                       encoding='utf-8', errors='replace')
    return r.returncode, r.stdout + r.stderr


def cargar():
    spec = importlib.util.spec_from_file_location('tablero_visual_prueba', SCRIPT)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


class Srv:
    def __init__(self, mod, **opc):
        self.mod = mod
        opc.setdefault('sin_apagado', True)
        self.httpd, self.app = mod.crear_servidor(puerto=0, **opc)
        self.puerto = self.httpd.server_address[1]
        self.base = 'http://127.0.0.1:%d' % self.puerto
        self.hilo = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self.hilo.start()

    def pedir(self, metodo, ruta, cuerpo=None, host=None, origen='propio', tipo='application/json', crudo=None,
              cabeceras=None, con_cabeceras=False):
        datos = crudo if crudo is not None else (json.dumps(cuerpo).encode() if cuerpo is not None else None)
        req = urllib.request.Request(self.base + ruta, data=datos, method=metodo)
        for k, v in (cabeceras or {}).items():
            req.add_header(k, v)
        if host:
            req.add_header('Host', host)
        if origen == 'propio':
            req.add_header('Origin', self.base)
        elif origen:
            req.add_header('Origin', origen)
        if datos is not None and tipo:
            req.add_header('Content-Type', tipo)
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                st, b, hd = r.status, r.read(), dict(r.headers)
        except urllib.error.HTTPError as e:
            st, b, hd = e.code, e.read(), dict(e.headers)
        t = b.decode('utf-8', 'replace')
        RESPUESTAS.append(t)
        try:
            v = json.loads(t)
        except ValueError:
            v = t
        return (st, v, hd) if con_cabeceras else (st, v)

    def bajar(self):
        self.httpd.shutdown()
        self.httpd.server_close()


def main():
    print('== tablero-visual')
    if not os.path.isfile(SCRIPT):
        caso('existe bin/tablero-visual.py', False, 'no existe')
        print('FALLA')
        return 1
    for f in ('index.html', 'app.js', 'styles.css'):
        caso('existe la pagina bin/tablero-visual/%s' % f, os.path.isfile(os.path.join(PAGINA, f)))
    tmp = tempfile.mkdtemp(prefix='probar-tablero-visual-')
    try:
        return correr_casos(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


HOSTIL = r'''# Titulo **negrita** y *cursiva*
<script>alert(1)</script>
<img src=x onerror="alert(2)">
![externa](https://malo.example/x.png)
![otra tarjeta](adjuntos/8/a.png)
![propia](adjuntos/7/captura.png)
![trampa](adjuntos/7/../../0007-x.md)
[b1](/\evil.com) [b2](/\\evil.com) [b3](/\/evil.com) [b4](a\b) [js](javascript:alert(3)) [datos](data:text/html,hola) [web](https://ejemplo.org/a) [local](/tarjeta/3) [dobles](//malo.example/x)
- uno con `<b>codigo</b>`
1. primero

| a | b |
|---|---|
| <i>x</i> | [l](javascript:x) |

```
<script>dentro del bloque</script>
```
'''

ARNES_NODE = r'''
const {renderMarkdown} = require(process.argv[2]);
class N { constructor(t){this.tag=t;this.children=[];this.attrs={};}
  appendChild(c){this.children.push(c);return c;} append(...cs){for(const c of cs) this.children.push(typeof c==='string'?{tag:'#text',text:c}:c);}
  setAttribute(k,v){this.attrs[k]=String(v);} set textContent(t){this.children=[{tag:'#text',text:String(t)}];} }
const doc = {createElement:(t)=>new N(t), createTextNode:(t)=>({tag:'#text',text:String(t)})};
const fs = require('fs');
process.stdout.write(JSON.stringify(renderMarkdown(fs.readFileSync(process.argv[3],'utf8'), doc, 7)));
'''


def probar_render(tmp):
    import shutil as _sh
    nodo = _sh.which('node')
    md = os.path.join(PAGINA, 'md.js')
    if not nodo:
        print('  SIN DATOS render del markdown: no hay node en esta maquina (no cuenta como OK)')
        return
    if not os.path.isfile(md):
        caso('existe bin/tablero-visual/md.js (el renderer)', False, 'no existe')
        return
    arnes, entrada = os.path.join(tmp, 'arnes.js'), os.path.join(tmp, 'hostil.md')
    with open(arnes, 'w', encoding='utf-8') as h:
        h.write(ARNES_NODE)
    with open(entrada, 'w', encoding='utf-8') as h:
        h.write(HOSTIL)
    r = subprocess.run([nodo, arnes, md, entrada], capture_output=True, text=True, encoding='utf-8', timeout=60)
    try:
        arbol = json.loads(r.stdout)
    except ValueError:
        caso('el renderer corre', False, r.stderr[:300])
        return
    nodos = []

    def recorrer(n):
        nodos.append(n)
        for c in n.get('children', []):
            recorrer(c)
    recorrer(arbol)
    tags = {n['tag'] for n in nodos}
    caso('render: solo etiquetas de la lista (sin script, img sin permiso, iframe...)',
         tags <= {'div', '#text', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'p', 'strong', 'em', 'code', 'pre', 'ul', 'ol', 'li',
                  'table', 'thead', 'tbody', 'tr', 'th', 'td', 'a', 'img', 'blockquote', 'hr', 'span'}, tags)
    caso('render: ningun atributo on*', not any(k.lower().startswith('on') for n in nodos for k in n.get('attrs', {})))
    imgs = [n['attrs'].get('src', '') for n in nodos if n['tag'] == 'img']
    caso('render: solo la imagen adjunta de ESTA tarjeta; ni externa, ni de otra, ni con ..',
         imgs == ['/adjuntos/7/captura.png'], imgs)
    hrefs = [n['attrs'].get('href', '') for n in nodos if n['tag'] == 'a']
    caso('render: enlaces solo http(s) o del propio servidor, con rel noopener noreferrer',
         sorted(hrefs) == ['/tarjeta/3', 'https://ejemplo.org/a'] and
         all('noopener' in n['attrs'].get('rel', '') and 'noreferrer' in n['attrs'].get('rel', '') for n in nodos if n['tag'] == 'a'), hrefs)
    textos = ''.join(n.get('text', '') for n in nodos if n['tag'] == '#text')
    caso('render: el HTML del texto queda como texto', '<script>alert(1)</script>' in textos and 'onerror' in textos, textos[:200])
    caso('render: encabezado, negrita, cursiva, lista, tabla y codigo',
         {'h1', 'strong', 'em', 'ul', 'ol', 'table', 'pre', 'code'} <= tags, tags)


PNG_OK = b'\x89PNG\r\n\x1a\n' + b'\x02' * 48
SVG_MALO = b'<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>'


def probar_config(mod, tmp, falso):
    """M-100: columnas propias con su grupo, Bloqueado con motivo, nombre y logo (premortem M-100)."""
    print('== M-100 configuracion en el tablero visual')
    b64 = lambda b: base64.b64encode(b).decode()
    tb = modulo_tmp(tmp, 'mcfg', DEC_LOCAL)
    local(tb, 'crear', '--tipo', 'Tarea', '--titulo', 'Una')
    local(tb, 'crear', '--tipo', 'Tarea', '--titulo', 'Dos')
    s = Srv(mod, tablero=tb)
    try:
        st, d = s.pedir('GET', '/api/tablero')
        caso('sin tablero.json: las columnas de siempre, marcado sin configuracion (el aviso va en la configuracion)',
             d.get('columnas') == ['New', 'Active', 'Resolved', 'Closed'] and d.get('sin_config') is True and not d.get('aviso_config'), d)
        with open(os.path.join(tb, 'tablero.json'), 'w', encoding='utf-8') as h:
            h.write('{roto')
        st, d = s.pedir('GET', '/api/tablero')
        caso('tablero.json roto: las columnas de siempre y el aviso en el tablero (no se cae la pagina)',
             st == 200 and d.get('columnas') == ['New', 'Active', 'Resolved', 'Closed'] and 'roto' in d.get('aviso_config', ''), d)
        os.remove(os.path.join(tb, 'tablero.json'))
        st, d = s.pedir('GET', '/api/config')
        caso('GET /api/config: columnas con su grupo; local escribe columnas, nombre y logo',
             st == 200 and [x.get('grupo') for x in d.get('columnas', [])][:2] == ['inicial', 'en_curso'] and
             d.get('escribe_columnas') is True and d.get('escribe_identidad') is True, d)
        st, d = s.pedir('POST', '/api/config', {'accion': 'iniciar'})
        st2, t = s.pedir('GET', '/api/tablero')
        caso('iniciar: aparece Bloqueado (en curso, pide motivo)',
             st == 200 and t.get('columnas') == ['New', 'Active', 'Bloqueado', 'Resolved', 'Closed'] and
             t.get('grupos', {}).get('Bloqueado') == 'en_curso' and 'Bloqueado' in t.get('piden_motivo', []), (d, t))
        st, d = s.pedir('POST', '/api/config', {'accion': 'columna-agregar', 'nombre': 'Cancelado', 'grupo': 'terminal'})
        st2, d2 = s.pedir('POST', '/api/config', {'accion': 'columna-agregar', 'nombre': 'Descartado', 'grupo': 'eliminado'})
        caso('agregar Cancelado (terminal) y Descartado (eliminado)', st == 200 and st2 == 200, (d, d2))
        st, t = s.pedir('GET', '/api/tablero')
        caso('una columna del grupo eliminado no se muestra', 'Descartado' not in t.get('columnas', []) and 'Cancelado' in t.get('columnas', []), t)
        st, d = s.pedir('POST', '/api/mover', {'id': 1, 'estado': 'Cancelado'})
        caso('mover a Cancelado (terminal nuevo) sin confirmado: 409 y no se mueve',
             st == 409 and d.get('requiere_confirmacion') and json.loads(local(tb, 'ver', '1', '--json')[1])['campos']['estado'] == 'New', d)
        st, d = s.pedir('POST', '/api/mover', {'id': 1, 'estado': 'cancelado '})
        st2, d2 = s.pedir('POST', '/api/mover', {'id': 1, 'estado': 'Bloqueado '})
        st3, d3 = s.pedir('POST', '/api/config', {'accion': 'columna-agregar', 'nombre': 'Closed ', 'grupo': 'en_curso'})
        caso('A1 pantalla: "cancelado " pide confirmacion, "Bloqueado " pide motivo y "Closed " no se agrega',
             st == 409 and d.get('requiere_confirmacion') and st2 == 409 and d2.get('requiere_motivo') and st3 in (400, 409) and
             json.loads(local(tb, 'ver', '1', '--json')[1])['campos']['estado'] == 'New', (d, d2, d3))
        st, d = s.pedir('POST', '/api/mover', {'id': 1, 'estado': 'Descartado', 'confirmado': True})
        caso('mover a Descartado (eliminado nuevo): 400, borrar no existe en la pantalla', st == 400, d)
        st, d = s.pedir('POST', '/api/mover', {'id': 1, 'estado': 'Bloqueado'})
        caso('mover a Bloqueado sin motivo: 409 pide el motivo y no se mueve',
             st == 409 and d.get('requiere_motivo') and json.loads(local(tb, 'ver', '1', '--json')[1])['campos']['estado'] == 'New', d)
        st, d = s.pedir('POST', '/api/mover', {'id': 1, 'estado': 'Bloqueado', 'motivo': 'falta el contrato'})
        rc, out = local(tb, 'ver', '1')
        caso('mover a Bloqueado con motivo: se mueve y queda el comentario', st == 200 and 'estado: Bloqueado' in out and 'falta el contrato' in out, d)
        st, d = s.pedir('POST', '/api/mover', {'id': 2, 'estado': 'Cancelado', 'confirmado': True})
        st2, t = s.pedir('GET', '/api/tablero')
        caso('mover a Cancelado con confirmado: ok', st == 200 and [x['estado'] for x in t['tarjetas'] if x['id'] == 2] == ['Cancelado'], d)
        # A1b: una tarjeta con "estado: cancelado" (a mano) se ubica en su columna resuelta, no como huerfana
        p2 = [os.path.join(tb, f) for f in os.listdir(tb) if f.startswith('0002-')][0]
        with open(p2, encoding='utf-8') as h:
            t2 = h.read()
        with open(p2, 'w', encoding='utf-8') as h:
            h.write(t2.replace('estado: Cancelado', 'estado: cancelado'))
        st, t = s.pedir('GET', '/api/tablero')
        caso('A1b pantalla: "estado: cancelado" va en la columna Cancelado (el servidor manda la columna resuelta)',
             [x.get('columna') for x in t['tarjetas'] if x['id'] == 2] == ['Cancelado'] and 'cancelado' not in t.get('columnas', []), t)
        st, foto = s.pedir('GET', '/api/exportar')
        caso('A1b la foto la pone en Cancelado', re.search(r'<h2>Cancelado</h2><span class="cuenta">1</span>', str(foto)) is not None, str(foto)[:200])
        st, d = s.pedir('POST', '/api/mover', {'id': 1, 'estado': 'Bloqueado', 'motivo': '​  '})
        caso('B3 pantalla: un motivo invisible no vale (409 pide motivo)', st == 409 and d.get('requiere_motivo'), d)
        local(tb, 'crear', '--tipo', 'Tarea', '--titulo', 'Para B4')
        nb4 = max(int(x['id']) for x in json.loads(local(tb, 'listar', '--json')[1]))
        s.pedir('POST', '/api/config', {'accion': 'columna-agregar', 'nombre': 'Temporal', 'grupo': 'en_curso'})
        local(tb, 'estado', str(nb4), 'Temporal')
        st, d = s.pedir('POST', '/api/config', {'accion': 'columna-sacar', 'nombre': 'Temporal', 'mover_a': 'Bloqueado',
                                                'confirmado': True, 'motivo': 'se reorganiza el tablero'})
        caso('B4c sacar mandando las tarjetas a una columna que pide motivo: con el motivo, se puede desde la pantalla',
             st == 200 and json.loads(local(tb, 'ver', str(nb4), '--json')[1])['campos']['estado'] == 'Bloqueado', d)
        local(tb, 'estado', str(nb4), 'Active')
        st, d = s.pedir('POST', '/api/config', {'accion': 'columna-sacar', 'nombre': 'Bloqueado'})
        caso('sacar Bloqueado (con una tarjeta) sin decir adonde: 409', st == 409 and 'mover' in d.get('error', ''), d)
        st, d = s.pedir('POST', '/api/config', {'accion': 'columna-sacar', 'nombre': 'Bloqueado', 'mover_a': 'Active'})
        caso('sacar con mover_a sin confirmado: 409 con ANTES y DESPUES', st == 409 and d.get('requiere_confirmacion') and d.get('antes') and d.get('despues'), d)
        st, d = s.pedir('POST', '/api/config', {'accion': 'columna-sacar', 'nombre': 'Bloqueado', 'mover_a': 'Active', 'confirmado': True})
        caso('sacar con mover_a y confirmado: la tarjeta pasa a Active',
             st == 200 and json.loads(local(tb, 'ver', '1', '--json')[1])['campos']['estado'] == 'Active', d)
        st, d = s.pedir('POST', '/api/config', {'accion': 'columna-renombrar', 'nombre': 'Active', 'nuevo': 'En curso', 'confirmado': True})
        caso('renombrar Active a "En curso": la tarjeta va con la columna',
             st == 200 and json.loads(local(tb, 'ver', '1', '--json')[1])['campos']['estado'] == 'En curso', d)
        st, d = s.pedir('POST', '/api/config', {'accion': 'columna-agregar', 'nombre': 'x\ny', 'grupo': 'en_curso'})
        caso('un nombre de columna con salto de linea: 400', st == 400, d)
        st, d = s.pedir('POST', '/api/config', {'accion': 'columna-mover', 'nombre': 'Cancelado', 'posicion': 1})
        st2, t = s.pedir('GET', '/api/tablero')
        caso('reordenar columnas', st == 200 and t.get('columnas', [''])[0] == 'Cancelado', (d, t))
        st, d = s.pedir('POST', '/api/config', {'accion': 'nombre', 'valor': 'Reservas <b>de</b> salas'})
        st2, t = s.pedir('GET', '/api/tablero')
        caso('nombre del tablero', st == 200 and t.get('nombre') == 'Reservas <b>de</b> salas', (d, t))
        st, d = s.pedir('POST', '/api/config', {'accion': 'logo', 'datos': b64(SVG_MALO)})
        st2, d2 = s.pedir('POST', '/api/config', {'accion': 'logo', 'datos': b64(b'esto no es una imagen')})
        st3, d3 = s.pedir('POST', '/api/config', {'accion': 'logo', 'datos': b64(b'\x89PNG\r\n\x1a\n' + b'\x00' * (1024 * 1024))})
        caso('logo SVG, falso PNG o > 1 MB: rechazados', st in (400, 409, 413) and st2 in (400, 409) and st3 in (400, 409, 413), (st, st2, st3))
        st, d = s.pedir('POST', '/api/config', {'accion': 'logo', 'datos': b64(PNG_OK)})
        r = urllib.request.urlopen(urllib.request.Request(s.base + '/logo'))
        caso('logo PNG: se guarda y /logo lo sirve con su tipo y nosniff',
             st == 200 and r.read() == PNG_OK and r.headers.get('Content-Type') == 'image/png' and
             r.headers.get('X-Content-Type-Options') == 'nosniff', d)
        st, t = s.pedir('GET', '/api/tablero')
        caso('el tablero dice que hay logo', t.get('logo') is True, t)
        st, foto = s.pedir('GET', '/api/exportar')
        foto = str(foto)
        caso('la foto usa el nombre (escapado) y NO embebe el logo',
             'Reservas &lt;b&gt;de&lt;/b&gt; salas' in foto and 'data:image' not in foto and '/logo' not in foto and '<img' not in foto.lower(), foto[:400])
        caso('la foto arma las columnas de la configuracion', 'Cancelado' in foto and 'En curso' in foto)
        # M2c: sin tablero.json, las tarjetas de columnas propias van a "Sin columna", de solo lectura
        os.rename(os.path.join(tb, 'tablero.json'), os.path.join(tb, 'tablero.json.aparte'))
        st, t = s.pedir('GET', '/api/tablero')
        sc = [x for x in t.get('tarjetas', []) if x.get('columna') == 'Sin columna']
        caso('M2c pantalla: sin la configuracion, la Cancelada va a "Sin columna" (grupo desconocido), con aviso',
             'Sin columna' in t.get('columnas', []) and t.get('grupos', {}).get('Sin columna') == 'desconocido' and
             2 in [x['id'] for x in sc] and t.get('aviso_config'), t)
        st, d = s.pedir('POST', '/api/mover', {'id': 2, 'estado': 'Active'})
        st2, d2 = s.pedir('POST', '/api/mover', {'id': 1, 'estado': 'Sin columna'})
        caso('M2c pantalla: no se mueve desde ni hacia "Sin columna"', st == 409 and st2 == 400, (d, d2))
        os.rename(os.path.join(tb, 'tablero.json.aparte'), os.path.join(tb, 'tablero.json'))
    finally:
        s.bajar()
    # compartir: config 403, logo no se sirve
    s = Srv(mod, tablero=tb, compartir=True, compartir_ip='127.0.0.1')
    try:
        cab = {'X-Tablero-Clave': s.app.clave}
        st, d = s.pedir('POST', '/api/config', {'accion': 'nombre', 'valor': 'otro'}, cabeceras=cab)
        st2, d2 = s.pedir('GET', '/logo', cabeceras=cab)
        st3, d3 = s.pedir('GET', '/api/config', cabeceras=cab)
        caso('compartir: escribir la configuracion 403; el logo no se sirve; la configuracion se ve en solo lectura',
             st == 403 and st2 == 403 and st3 == 200 and d3.get('escribe_columnas') is False and d3.get('escribe_identidad') is False,
             (st, st2, d3))
    finally:
        s.bajar()
    # modo equipo en el tablero local: congelada por grupo (en un sprint y fuera del inicial), tambien en una columna nueva
    tbe = modulo_tmp(tmp, 'mcfge', DEC_LOCAL.replace('modo solo', 'modo equipo'))
    local(tbe, 'crear', '--tipo', 'Tarea', '--titulo', 'En revision')
    local(tbe, 'crear', '--tipo', 'Tarea', '--titulo', 'En el inicial')
    local(tbe, 'config', 'iniciar')
    local(tbe, 'config', 'columna-agregar', '--nombre', 'En revisión', '--grupo', 'en_curso')
    for i in ('1', '2'):
        local(tbe, 'editar', i, '--campo', 'iteracion', '--valor', 'Sprint 1')
    local(tbe, 'estado', '1', 'En revisión')
    s = Srv(mod, tablero=tbe)
    try:
        st, t = s.pedir('GET', '/api/tablero')
        cong = dict((x['id'], x.get('congelada')) for x in t.get('tarjetas', []))
        caso('modo equipo local: congelada en una columna en curso de nombre nuevo; no en el inicial', cong == {1: True, 2: False}, t)
        st, d = s.pedir('POST', '/api/mover', {'id': 1, 'estado': 'New'})
        caso('modo equipo local: la congelada no se mueve (409)', st == 409 and 'congelada' in d.get('error', ''), d)
        st, d = s.pedir('POST', '/api/editar', {'id': 1, 'campo': 'titulo', 'valor': 'otro'})
        st2, d2 = s.pedir('POST', '/api/cuerpo', {'id': 1, 'cuerpo': 'otra', 'confirmado': True})
        st4, d4 = s.pedir('POST', '/api/vincular', {'id': 1, 'otro': 2, 'relacion': 'Parent'})
        caso('M1b pantalla: cambiar el padre de una congelada da 409', st4 == 409 and 'congelada' in d4.get('error', ''), d4)
        st3, d3 = s.pedir('POST', '/api/comentar', {'id': 1, 'texto': 'pedir el cambio'})
        caso('M1 modo equipo local: la congelada no se edita ni se pisa su descripcion (409); se comenta',
             st == 409 and 'congelada' in d.get('error', '') and st2 == 409 and 'congelada' in d2.get('error', '') and st3 == 200, (d, d2, d3))
    finally:
        s.bajar()
    # vinculado (Azure): las columnas son las de la plataforma, de solo lectura
    mod._abrir_url = falso
    tba = modulo_tmp(tmp, 'mcfga', DEC_AZURE)
    os.environ['AZDO_PAT'] = TOKEN
    try:
        s = Srv(mod, tablero=tba, ficha=ficha(tmp, 'org-prueba', 'proyecto-prueba', 'equipo-prueba'))
        try:
            st, d = s.pedir('POST', '/api/config', {'accion': 'columna-agregar', 'nombre': 'Bloqueado', 'grupo': 'en_curso'})
            st2, d2 = s.pedir('POST', '/api/config', {'accion': 'columna-sacar', 'nombre': 'Active'})
            st3, d3 = s.pedir('GET', '/api/config')
            caso('vinculado: cambiar columnas 403; la configuracion dice columnas de solo lectura',
                 st == 403 and st2 == 403 and d3.get('escribe_columnas') is False and
                 [x['nombre'] for x in d3.get('columnas', [])] == ['New', 'Active', 'Resolved', 'Closed'], (d, d2, d3))
            caso('vinculado: no se creo ningun tablero.json', not os.path.exists(os.path.join(tba, 'tablero.json')))
        finally:
            s.bajar()
    finally:
        os.environ.pop('AZDO_PAT', None)
    js = open(os.path.join(PAGINA, 'app.js'), encoding='utf-8').read()
    caso('la pagina no usa innerHTML ni outerHTML ni insertAdjacentHTML',
         not re.search(r'innerHTML|outerHTML|insertAdjacentHTML|document\.write', js))
    caso('la pagina tiene el boton de Configuracion y el dialogo del motivo',
         'id="configuracion"' in open(os.path.join(PAGINA, 'index.html'), encoding='utf-8').read() and
         'id="motivo-dialogo"' in open(os.path.join(PAGINA, 'index.html'), encoding='utf-8').read())


def probar_proyectos(mod, tmp):
    """M-103: proyectos con color en la pantalla y en la foto (premortem 2026-12-04-premortem-tablero-proyectos)."""
    print('== M-103 proyectos en el tablero visual')
    tb = modulo_tmp(tmp, 'mproy', DEC_LOCAL)
    local(tb, 'crear', '--tipo', 'Tarea', '--titulo', 'Una')
    local(tb, 'crear', '--tipo', 'Tarea', '--titulo', 'Dos')
    s = Srv(mod, tablero=tb)
    try:
        st, d = s.pedir('POST', '/api/config', {'accion': 'proyecto-agregar', 'nombre': 'App Web', 'color': 'azul'})
        st2, d2 = s.pedir('POST', '/api/config', {'accion': 'proyecto-agregar', 'nombre': 'Portal <script>alert(1)</script>', 'color': 'verde'})
        caso('proyecto-agregar desde la pantalla; un nombre con <script> no es un nombre valido (400/409)',
             st == 200 and st2 in (400, 409), (d, d2))
        st, d = s.pedir('POST', '/api/config', {'accion': 'proyecto-agregar', 'nombre': 'Otro', 'color': 'red;}body{display:none'})
        caso('causa 2 pantalla: un color CSS se rechaza', st in (400, 409), d)
        st, d = s.pedir('GET', '/api/config')
        caso('GET /api/config trae los proyectos, la paleta y escribe_proyectos',
             [(x.get('nombre'), x.get('color')) for x in d.get('proyectos', [])] == [('App Web', 'azul')] and
             'azul' in d.get('paleta', []) and d.get('escribe_proyectos') is True, d)
        st, d = s.pedir('POST', '/api/editar', {'id': 1, 'campo': 'proyecto', 'valor': 'App Web'})
        st2, d2 = s.pedir('POST', '/api/editar', {'id': 2, 'campo': 'proyecto', 'valor': 'Inexistente'})
        caso('editar proyecto desde la pantalla; uno inexistente 409', st == 200 and st2 == 409, (d, d2))
        st, t = s.pedir('GET', '/api/tablero')
        c1 = [x for x in t.get('tarjetas', []) if x['id'] == 1]
        caso('el tablero manda proyecto y color de cada tarjeta, y la lista de proyectos para el filtro',
             c1 and c1[0].get('proyecto') == 'App Web' and c1[0].get('color') == 'azul' and
             [x.get('nombre') for x in t.get('proyectos', [])] == ['App Web'], t)
        st, d = s.pedir('GET', '/api/tarjeta?id=1')
        caso('la tarjeta abierta trae su proyecto y las opciones', d.get('campos', {}).get('proyecto') == 'App Web' and
             'App Web' in [x.get('nombre') for x in d.get('proyectos', [])], d)
        st, d = s.pedir('POST', '/api/editar', {'id': 1, 'campo': 'proyecto', 'valor': ''})
        caso('vaciar el proyecto desde la pantalla pide confirmacion (409 con ANTES)',
             st == 409 and d.get('requiere_confirmacion') and d.get('antes') == 'App Web', d)
        st, d = s.pedir('POST', '/api/config', {'accion': 'proyecto-renombrar', 'nombre': 'App Web', 'nuevo': 'App Movil'})
        st2, d2 = s.pedir('POST', '/api/config', {'accion': 'proyecto-renombrar', 'nombre': 'App Web', 'nuevo': 'App Movil', 'confirmado': True})
        caso('renombrar con tarjetas: 409 con ANTES/DESPUES y, confirmado, las mueve',
             st == 409 and d.get('requiere_confirmacion') and st2 == 200 and
             json.loads(local(tb, 'ver', '1', '--json')[1])['campos'].get('proyecto') == 'App Movil', (d, d2))
        st, d = s.pedir('POST', '/api/config', {'accion': 'proyecto-color', 'nombre': 'App Movil', 'color': 'naranja'})
        caso('proyecto-color desde la pantalla', st == 200, d)
        s.pedir('POST', '/api/config', {'accion': 'proyecto-agregar', 'nombre': 'Destino', 'color': 'rojo'})
        st, d = s.pedir('POST', '/api/config', {'accion': 'proyecto-sacar', 'nombre': 'App Movil'})
        st2, d2 = s.pedir('POST', '/api/config', {'accion': 'proyecto-sacar', 'nombre': 'App Movil', 'mover_a': 'Destino', 'confirmado': True})
        caso('sacar con tarjetas sin destino 409; con mover_a y confirmado, las mueve',
             st == 409 and st2 == 200 and json.loads(local(tb, 'ver', '1', '--json')[1])['campos'].get('proyecto') == 'Destino', (d, d2))
        # la foto: chip con clase de la paleta, nombre escapado; un color hostil puesto a mano no llega
        with open(os.path.join(tb, 'tablero.json'), encoding='utf-8') as h:
            conf = json.load(h)
        conf['proyectos'] = [{'nombre': 'Destino', 'color': 'rojo'}]
        with open(os.path.join(tb, 'tablero.json'), 'w', encoding='utf-8') as h:
            json.dump(conf, h)
        p1 = [os.path.join(tb, f) for f in os.listdir(tb) if f.startswith('0002-')][0]
        with open(p1, encoding='utf-8') as h:
            t2 = h.read()
        with open(p1, 'w', encoding='utf-8') as h:   # a mano: un proyecto que no existe, con HTML
            h.write(t2.replace('etiqueta:', 'proyecto: <script>alert(1)</script>\netiqueta:', 1))
        st, foto = s.pedir('GET', '/api/exportar')
        foto = str(foto)
        caso('la foto muestra el chip con la clase de la paleta', 'proyecto-c-rojo' in foto and '>Destino<' in foto, foto[:300])
        caso('la foto escapa un nombre de proyecto con <script>',
             '&lt;script&gt;alert(1)&lt;/script&gt;' in foto and '<script>alert(1)' not in foto, foto[:300])
        st, t = s.pedir('GET', '/api/tablero')
        c2 = [x for x in t.get('tarjetas', []) if x['id'] == 2]
        caso('un proyecto que la configuracion no tiene: color vacio (sin valor del archivo)', c2 and c2[0].get('color') == '', c2)
        caso('ningun color del archivo llega como estilo a la foto', 'style="background:rojo' not in foto and
             not re.search(r'style="[^"]*(rojo|azul|verde)', foto))
    finally:
        s.bajar()
    # compartir: los endpoints nuevos 403
    s = Srv(mod, tablero=tb, compartir=True, compartir_ip='127.0.0.1')
    try:
        cab = {'X-Tablero-Clave': s.app.clave}
        rs = [s.pedir('POST', '/api/config', c, cabeceras=cab)[0] for c in (
            {'accion': 'proyecto-agregar', 'nombre': 'X', 'color': 'azul'},
            {'accion': 'proyecto-renombrar', 'nombre': 'Destino', 'nuevo': 'Y', 'confirmado': True},
            {'accion': 'proyecto-color', 'nombre': 'Destino', 'color': 'azul'},
            {'accion': 'proyecto-sacar', 'nombre': 'Destino', 'sin_proyecto': True, 'confirmado': True})]
        rs.append(s.pedir('POST', '/api/editar', {'id': 1, 'campo': 'proyecto', 'valor': '', 'confirmado': True}, cabeceras=cab)[0])
        st, d = s.pedir('GET', '/api/config', cabeceras=cab)
        caso('compartir: proyecto-* y editar proyecto 403; la configuracion se ve sin escribir proyectos',
             rs == [403] * 5 and d.get('escribe_proyectos') is False and
             json.loads(local(tb, 'ver', '1', '--json')[1])['campos'].get('proyecto') == 'Destino', (rs, d))
    finally:
        s.bajar()
    # vinculado (azure): los proyectos son del tablero local, 403
    tba = modulo_tmp(tmp, 'mproya', DEC_AZURE)
    s = Srv(mod, tablero=tba, ficha=ficha(tmp, 'org', 'proy', 'team'))
    try:
        os.environ['AZDO_PAT'] = TOKEN
        st, d = s.pedir('POST', '/api/config', {'accion': 'proyecto-agregar', 'nombre': 'X', 'color': 'azul'})
        caso('vinculado: proyecto-agregar 403', st == 403, d)
    finally:
        os.environ.pop('AZDO_PAT', None)
        s.bajar()
    # la pantalla: color por clase mapeada desde la paleta, nunca un valor del archivo, nada de innerHTML
    js = open(os.path.join(PAGINA, 'app.js'), encoding='utf-8').read()
    css = open(os.path.join(PAGINA, 'styles.css'), encoding='utf-8').read()
    caso('app.js: sin innerHTML y el color del proyecto por clase de la paleta',
         'innerHTML' not in js and 'proyecto-c-' in js and 'PALETA' in js and 'filtro-proyecto' in js, '')
    faltan = [c for c in getattr(mod.TL, 'PALETA', ('azul',)) if '.proyecto-c-%s' % c not in css]
    caso('styles.css: una clase por color de la paleta, con valor en los dos temas',
         not faltan and css.count('--p-azul:') >= 3, faltan)


def foto_arbol(carpeta):
    out = []
    for raiz, _, archivos in os.walk(carpeta):
        for f in archivos:
            p = os.path.join(raiz, f)
            with open(p, 'rb') as h:
                out.append((os.path.relpath(p, carpeta), os.path.getmtime(p), h.read()))
    return sorted(out)


def probar_comentario_y_depende(mod, tmp):
    """M-108 cierre: un comentario de varias lineas (comentar --desde) se ve entero, y la ficha muestra depende_de."""
    print('== M-108 comentario multilinea y depende_de en el tablero visual')
    tb = modulo_tmp(tmp, 'mcom', DEC_LOCAL)
    local(tb, 'crear', '--tipo', 'Tarea', '--titulo', 'Una')
    local(tb, 'crear', '--tipo', 'Tarea', '--titulo', 'Dos')
    arch = os.path.join(tmp, 'coment-multilinea.md')
    with open(arch, 'w', encoding='utf-8', newline='\n') as h:
        h.write('**Evidencia** de la corrida\n\n| Prueba | Resultado |\n|---|---|\n| 1 | Aprobada |\n\n- un item\n- otro item <b>x</b>\n')
    local(tb, 'comentar', '1', '--desde', arch, '--autor', 'ia')
    local(tb, 'comentar', '1', '--texto', 'otro comentario de una linea', '--autor', 'yo')
    local(tb, 'vincular', '1', '2', '--relacion', 'Depends')
    coms = mod._comentarios(mod.TL.partir(mod.TL.items(tb)[1][2])[1])
    caso('_comentarios: junta las lineas indentadas (8 lineas, con las en blanco) y no las confunde con otro comentario',
         len(coms) == 2 and coms[0]['texto'].count('\n') == 7 and coms[0]['texto'].startswith('**Evidencia** de la corrida\n\n| Prueba |')
         and '| 1 | Aprobada |' in coms[0]['texto'] and coms[0]['texto'].endswith('- otro item <b>x</b>')
         and coms[1]['texto'] == 'otro comentario de una linea' and coms[1]['autor'] == 'yo', coms)
    s = Srv(mod, tablero=tb)
    try:
        st, d = s.pedir('GET', '/api/tarjeta?id=1')
        caso('la tarjeta abierta trae el comentario entero (con sus saltos) y depende_de',
             st == 200 and len(d.get('comentarios', [])) == 2 and '\n| 1 | Aprobada |\n' in d['comentarios'][0]['texto']
             and [x['id'] for x in d.get('depende_de', [])] == [2], d)
        st, d2 = s.pedir('GET', '/api/tarjeta?id=2')
        caso('la que no depende de nadie trae depende_de vacio', st == 200 and d2.get('depende_de') == [], d2)
        st, foto = s.pedir('GET', '/api/exportar')
        foto = str(foto)
        caso('la foto muestra el comentario multilinea (escapado, con sus saltos) y "Depende de #2"',
             '| 1 | Aprobada |' in foto and '&lt;b&gt;x&lt;/b&gt;' in foto and '<b>x</b>' not in foto and 'texto-com' in foto
             and '<dt>Depende de</dt><dd>#2</dd>' in foto, foto[:200])
    finally:
        s.bajar()
    app = open(os.path.join(PAGINA, 'app.js'), encoding='utf-8').read()
    html_ = open(os.path.join(PAGINA, 'index.html'), encoding='utf-8').read()
    css = open(os.path.join(PAGINA, 'styles.css'), encoding='utf-8').read()
    caso('la pagina pinta depende_de (index.html y app.js) y conserva los saltos del comentario (pre-wrap)',
         'id="p-depende"' in html_ and 'd.depende_de' in app and re.search(r'\.comentario-cuerpo \.texto \{[^}]*pre-wrap', css) is not None)


def probar_ejecuta_y_vinculos(mod, tmp):
    """M-103 A (quien lo hace) y B (tableros vinculados) en la pantalla."""
    print('== M-103 A y B en el tablero visual')
    tb = modulo_tmp(tmp, 'mej', DEC_LOCAL)
    otro = modulo_tmp(tmp, 'mrep', DEC_LOCAL)
    local(otro, 'crear', '--tipo', 'Historia', '--titulo', 'Reproducir <b>audio</b>')
    local(tb, 'crear', '--tipo', 'Tarea', '--titulo', 'Una', '--ejecuta', 'agente-qa')
    local(tb, 'crear', '--tipo', 'Tarea', '--titulo', 'Dos')
    local(tb, 'config', 'vinculado-agregar', '--nombre', 'tablero-a', '--ruta', os.path.relpath(otro, tb))
    foto = foto_arbol(otro)
    s = Srv(mod, tablero=tb)
    try:
        st, t = s.pedir('GET', '/api/tablero')
        c1 = [x for x in t.get('tarjetas', []) if x['id'] == 1]
        caso('A: el tablero manda ejecuta, su tipo y su rotulo, y la lista de ejecutores',
             c1 and c1[0].get('ejecuta') == 'agente-qa' and c1[0].get('ejecuta_tipo') == 'agente' and
             'persona' in [x.get('id') for x in t.get('ejecutores', [])], t)
        st, d = s.pedir('POST', '/api/editar', {'id': 2, 'campo': 'ejecuta', 'valor': 'persona'})
        st2, d2 = s.pedir('POST', '/api/editar', {'id': 2, 'campo': 'ejecuta', 'valor': 'agente-inventado'})
        caso('A: editar ejecuta desde la pantalla; uno inexistente 409', st == 200 and st2 == 409, (d, d2))
        st, d = s.pedir('POST', '/api/editar', {'id': 2, 'campo': 'ejecuta', 'valor': ''})
        caso('A: vaciar ejecuta pide confirmacion', st == 409 and d.get('requiere_confirmacion'), d)
        st, d = s.pedir('POST', '/api/config', {'accion': 'ejecutor-agregar', 'id': 'agente-datos', 'rotulo': 'Datos'})
        st2, d2 = s.pedir('GET', '/api/config')
        caso('A: ejecutor-agregar desde la configuracion', st == 200 and 'agente-datos' in [x['id'] for x in d2.get('ejecutores', [])], (d, d2))
        st, d = s.pedir('GET', '/api/tarjeta?id=1')
        caso('A: la tarjeta abierta trae ejecuta y las opciones', d.get('campos', {}).get('ejecuta') == 'agente-qa' and
             'agente-datos' in [x.get('id') for x in d.get('ejecutores', [])], d)
        st, d = s.pedir('POST', '/api/vincular-externo', {'id': 1, 'ref': 'tablero-a#1'})
        st2, d2 = s.pedir('GET', '/api/tarjeta?id=1')
        ext = d2.get('externos', [])
        caso('B: vincular-externo y la tarjeta trae la vinculada en vivo', st == 200 and ext and
             ext[0].get('titulo') == 'Reproducir <b>audio</b>' and ext[0].get('grupo') == 'inicial', (d, d2))
        st, t = s.pedir('GET', '/api/tablero')
        caso('B: la tarjeta del tablero trae el contador de vinculadas', [x.get('externos') for x in t['tarjetas'] if x['id'] == 1] == [1], t)
        st, d = s.pedir('POST', '/api/vincular-externo', {'id': 1, 'ref': 'tablero-a#77'})
        caso('B: vincular a una tarjeta inexistente: SIN DATOS (404), no 500', st == 404, d)
        st, d = s.pedir('POST', '/api/desvincular-externo', {'id': 1, 'ref': 'tablero-a#1'})
        caso('B: desvincular sin confirmado pide confirmacion', st == 409 and d.get('requiere_confirmacion'), d)
        os.rename(otro, otro + '-x')
        st, d = s.pedir('GET', '/api/tarjeta?id=1')
        caso('B: el otro backlog no esta: la tarjeta abre y la vinculada dice SIN DATOS', st == 200 and
             d.get('externos') and d['externos'][0].get('sin_datos'), d)
        os.rename(otro + '-x', otro)
        st, foto_html = s.pedir('GET', '/api/exportar')
        caso('A: la foto muestra quien lo hace; B: la foto no lee otros tableros',
             'agente-qa' in str(foto_html) or 'Agente QA' in str(foto_html), str(foto_html)[:200])
        caso('B: la foto no incluye la tarjeta del otro tablero', 'Reproducir' not in str(foto_html))
        caso('B: la pantalla nunca escribio en el otro backlog', foto_arbol(otro) == foto)
    finally:
        s.bajar()
    s = Srv(mod, tablero=tb, compartir=True, compartir_ip='127.0.0.1')
    try:
        cab = {'X-Tablero-Clave': s.app.clave}
        rs = [s.pedir('POST', r, c, cabeceras=cab)[0] for r, c in (
            ('/api/vincular-externo', {'id': 2, 'ref': 'tablero-a#1'}),
            ('/api/desvincular-externo', {'id': 1, 'ref': 'tablero-a#1', 'confirmado': True}),
            ('/api/editar', {'id': 1, 'campo': 'ejecuta', 'valor': 'persona'}),
            ('/api/config', {'accion': 'ejecutor-agregar', 'id': 'agente-w', 'rotulo': 'W'}),
            ('/api/config', {'accion': 'ejecutor-sacar', 'id': 'agente-datos', 'confirmado': True}))]
        st, d = s.pedir('GET', '/api/tarjeta?id=1', cabeceras=cab)
        caso('compartir: vincular/desvincular/editar ejecuta/ejecutores 403; no lee otros tableros',
             rs == [403] * 5 and d.get('externos') == [], (rs, d))
    finally:
        s.bajar()
    js = open(os.path.join(PAGINA, 'app.js'), encoding='utf-8').read()
    caso('app.js: filtro Quien, icono robot y seccion de vinculadas', 'filtro-quien' in js and 'robot' in js and 'p-externos' in js)


def probar_auditoria_m103(mod, tmp):
    """Auditoria de M-103 en la pantalla: M1 (editar sin leer vinculados), M2 (compartir sin rutas), B5, B6, B8."""
    print('== M-103 auditoria en el tablero visual')
    tb = modulo_tmp(tmp, 'maud', DEC_LOCAL)
    otro = modulo_tmp(tmp, 'maudo', DEC_LOCAL)
    local(otro, 'crear', '--tipo', 'Historia', '--titulo', 'Otra')
    local(tb, 'config', 'proyecto-agregar', '--nombre', 'App Web', '--color', 'azul')
    local(tb, 'crear', '--tipo', 'Tarea', '--titulo', 'Una')
    local(tb, 'config', 'vinculado-agregar', '--nombre', 'tablero-a', '--ruta', otro)
    local(tb, 'vincular-externo', '1', 'tablero-a#1')
    p1 = [os.path.join(tb, f) for f in os.listdir(tb) if f.startswith('0001-')][0]
    with open(p1, encoding='utf-8') as h:
        t1 = h.read()
    with open(p1, 'w', encoding='utf-8') as h:   # a mano: proyecto en minusculas, ejecuta en mayusculas
        h.write(t1.replace('etiqueta:', 'proyecto: app web\nejecuta: Agente-QA\netiqueta:', 1))
    local(tb, 'crear', '--tipo', 'Tarea', '--titulo', 'Rara')
    p2 = [os.path.join(tb, f) for f in os.listdir(tb) if f.startswith('0002-')][0]
    with open(p2, encoding='utf-8') as h:
        t2 = h.read()
    with open(p2, 'w', encoding='utf-8') as h:
        h.write(t2.replace('etiqueta:', 'ejecuta: robot-x\netiqueta:', 1))
    s = Srv(mod, tablero=tb)
    try:
        st, t = s.pedir('GET', '/api/tablero')
        c1 = [x for x in t.get('tarjetas', []) if x['id'] == 1]
        c2 = [x for x in t.get('tarjetas', []) if x['id'] == 2]
        caso('B5 el servidor manda el nombre canonico de proyecto y de ejecuta',
             c1 and c1[0].get('proyecto') == 'App Web' and c1[0].get('ejecuta') == 'agente-qa', c1)
        caso('B6 un ejecuta que no es de la lista: tipo desconocido', c2 and c2[0].get('ejecuta_tipo') == 'desconocido', c2)
        st, d = s.pedir('GET', '/api/tarjeta?id=1')
        caso('auditoria 2 B2: el detalle manda ejecuta y proyecto canonicos (Agente-QA a mano se ve como agente)',
             d.get('campos', {}).get('ejecuta') == 'agente-qa' and d.get('campos', {}).get('proyecto') == 'App Web' and
             d.get('ejecuta_tipo') == 'agente', d.get('campos'))
        st, d = s.pedir('GET', '/api/tarjeta?id=2')
        caso('auditoria 2 B2: un ejecuta fuera de la lista llega marcado desconocido en el detalle',
             d.get('ejecuta_tipo') == 'desconocido', d)
        # ejecuta es etiqueta (M-104 abierta): la persona mueve y asigna desde la pantalla una de agente
        local(tb, 'crear', '--tipo', 'Tarea', '--titulo', 'De agente', '--ejecuta', 'agente-desarrollo')
        st, d = s.pedir('POST', '/api/mover', {'id': 3, 'estado': 'Active'})
        st2, d2 = s.pedir('POST', '/api/editar', {'id': 3, 'campo': 'asignado', 'valor': 'ana'})
        caso('etiqueta: mover y asignar desde la pantalla una de agente: 200 y cambia',
             st == 200 and st2 == 200 and json.loads(local(tb, 'ver', '3', '--json')[1])['campos'].get('estado') == 'Active', (d, d2))
        st, d = s.pedir('POST', '/api/editar', {'id': 3, 'campo': 'ejecuta', 'valor': 'agente-qa'})
        caso('auditoria final M1: cambiar el ejecuta desde la pantalla pide confirmacion con ANTES',
             st == 409 and d.get('requiere_confirmacion') and d.get('antes') == 'agente-desarrollo', d)
        local(tb, 'crear', '--tipo', 'Tarea', '--titulo', 'En curso de otra')
        nid = max(int(x['id']) for x in json.loads(local(tb, 'listar', '--json')[1]))
        local(tb, 'tomar', str(nid), '--quien', 'ana')
        st, d = s.pedir('POST', '/api/editar', {'id': nid, 'campo': 'asignado', 'valor': 'otro'})
        caso('ronda 4 MEDIO1 pantalla: reasignar una en curso de otra persona pide confirmacion con ANTES',
             st == 409 and d.get('requiere_confirmacion') and d.get('antes') == 'ana', d)
        st, d = s.pedir('POST', '/api/editar', {'id': nid, 'campo': 'ejecuta', 'valor': 'agente-qa'})
        caso('ronda 4 ALTO pantalla: poner ejecuta a una en curso pide confirmacion', st == 409 and d.get('requiere_confirmacion'), d)
        st, foto = s.pedir('GET', '/api/exportar')
        caso('B6 la foto lo marca desconocido (no como persona)', 'ejecuta-desconocido' in str(foto), str(foto)[:200])
        st, d = s.pedir('POST', '/api/desvincular-externo', {'id': 1, 'ref': 'tablero-a#1'})
        caso('B8 el ANTES de desvincular no arrastra un \\r', st == 409 and '\r' not in d.get('antes', 'x\r') and d.get('antes'), d)
        # M1: /api/editar no lee los tableros vinculados (una ruta de red no la demora)
        with open(os.path.join(tb, 'tablero.json'), encoding='utf-8') as h:
            conf = json.load(h)
        conf['tableros_vinculados'] = [{'nombre': 'tablero-a', 'ruta': r'\\host-que-no-existe\share\backlog'}]
        with open(os.path.join(tb, 'tablero.json'), 'w', encoding='utf-8') as h:
            json.dump(conf, h)
        llamadas = []
        orig = mod.TL.tarjeta_externa
        mod.TL.tarjeta_externa = lambda *a, **k: (llamadas.append(a), orig(*a, **k))[1]
        try:
            st, d = s.pedir('POST', '/api/editar', {'id': 1, 'campo': 'titulo', 'valor': 'Una editada'})
        finally:
            mod.TL.tarjeta_externa = orig
        caso('M1 /api/editar no lee los tableros vinculados', st == 200 and not llamadas, (st, d, len(llamadas)))
    finally:
        s.bajar()
    s = Srv(mod, tablero=tb, compartir=True, compartir_ip='127.0.0.1')
    try:
        st, d = s.pedir('GET', '/api/config', cabeceras={'X-Tablero-Clave': s.app.clave})
        caso('M2 compartir: /api/config no manda la ruta de los tableros vinculados',
             st == 200 and 'host-que-no-existe' not in json.dumps(d) and
             all('ruta' not in x for x in d.get('tableros_vinculados', [])), d)
    finally:
        s.bajar()
    js = open(os.path.join(PAGINA, 'app.js'), encoding='utf-8').read()
    caso('B6 app.js tiene la clase ejecuta-desconocido', 'ejecuta-desconocido' in js)


def correr_casos(tmp):
    # --- proceso real (interfaz de linea de comandos): nunca abierto -> se apaga solo a su tope, con 0
    tb0 = modulo_tmp(tmp, 'mod0', DEC_LOCAL)
    t0 = time.time()
    rc, out, err = _prueba.lanzar(SCRIPT, ['--puerto', '0', '--tablero', tb0, '--tope-arranque', '1'], real=True)
    caso('nunca abierto: se apaga solo a su tope y sale 0', rc == 0 and 'me apago' in out and time.time() - t0 < 30, out + err)

    mod = cargar()
    caso('el destino de Azure sale de tablero/conocimiento/tablero-autorizado.md',
         os.path.normcase(os.path.abspath(mod.FICHA_AUTORIZADO)) ==
         os.path.normcase(os.path.join(RAIZ, 'tablero', 'conocimiento', 'tablero-autorizado.md')))

    # --- local: vacio, crear, mover, terminal, congelada, comentar
    tb = modulo_tmp(tmp, 'mod1', DEC_LOCAL)
    s = Srv(mod, tablero=tb)
    try:
        st, html = s.pedir('GET', '/')
        caso('GET / sirve la pagina', st == 200 and '<html' in str(html).lower())
        st, d = s.pedir('GET', '/api/tablero')
        caso('vacio: modo local, sin tarjetas, columnas del tablero local, texto de como crear la primera',
             st == 200 and d.get('modo') == 'local' and d.get('tarjetas') == [] and
             d.get('columnas') == ['New', 'Active', 'Resolved', 'Closed'] and 'primera' in d.get('vacio', ''), d)
        st, d = s.pedir('POST', '/api/crear', {'titulo': 'Reservas de salas', 'tipo': 'Epica'})
        caso('crear una Epica (por tablero-local)', st == 201 and d.get('id') == 1, d)
        st, d = s.pedir('POST', '/api/crear', {'titulo': 'Crear reserva', 'tipo': 'Historia', 'padre': 1})
        caso('crear una Historia hija', st == 201 and d.get('id') == 2, d)
        st, d = s.pedir('POST', '/api/crear', {'titulo': 'linea\nestado: Closed', 'tipo': 'Tarea'})
        caso('crear con salto de linea: rechazado, sin escribir', st in (400, 409) and len(os.listdir(tb)) == 2, d)
        rc, out = local(tb, 'listar', '--json')
        caso('tablero-local ve las dos tarjetas', rc == 0 and len(json.loads(out)) == 2, out)
        st, d = s.pedir('POST', '/api/mover', {'id': 2, 'estado': 'Active'})
        rc, out = local(tb, 'ver', '2', '--json')
        caso('mover a Active', st == 200 and json.loads(out)['campos']['estado'] == 'Active', d)
        st, d = s.pedir('POST', '/api/mover', {'id': 2, 'estado': 'Closed'})
        rc, out = local(tb, 'ver', '2', '--json')
        caso('estado terminal sin confirmado: 409 y no se mueve', st == 409 and json.loads(out)['campos']['estado'] == 'Active', d)
        st, d = s.pedir('POST', '/api/mover', {'id': 2, 'estado': 'Resolved'})
        caso('Resolved sin confirmado: 409', st == 409, d)
        st, d = s.pedir('POST', '/api/mover', {'id': 2, 'estado': 'Closed', 'confirmado': True})
        rc, out = local(tb, 'ver', '2', '--json')
        caso('estado terminal con confirmado: se cierra', st == 200 and json.loads(out)['campos']['estado'] == 'Closed', d)
        st, d = s.pedir('POST', '/api/mover', {'id': 1, 'estado': 'Removed', 'confirmado': True})
        caso('borrar no existe (Removed): 400', st == 400, d)
        s.pedir('POST', '/api/crear', {'titulo': 'En sprint', 'tipo': 'Historia'})
        local(tb, 'editar', '3', '--campo', 'iteracion', '--valor', 'Sprint 1')
        local(tb, 'estado', '3', 'Active')
        st, d = s.pedir('GET', '/api/tablero')
        t3 = [t for t in d.get('tarjetas', []) if t['id'] == 3]
        caso('local (modo solo): en un sprint y fuera de New es solo una marca, no congela',
             t3 and t3[0].get('congelada') is False and t3[0].get('en_sprint') is True, d)
        st, d = s.pedir('POST', '/api/mover', {'id': 3, 'estado': 'New'})
        caso('local (modo solo): esa tarjeta se mueve', st == 200, d)
        st, d = s.pedir('POST', '/api/comentar', {'id': 3, 'texto': 'cambiar el criterio 2'})
        rc, out = local(tb, 'ver', '3')
        caso('comentar', st == 200 and 'cambiar el criterio 2' in out, d)
        # --- valores que empiezan con "-": van como texto, no como opcion
        st, d = s.pedir('POST', '/api/crear', {'titulo': '--confirmado', 'tipo': 'Tarea'})
        nid_g = d.get('id')
        st2, d2 = s.pedir('POST', '/api/comentar', {'id': 3, 'texto': '-x empieza con guion'})
        rc, out = local(tb, 'ver', str(nid_g or 0), '--json')
        caso('titulo y comentario que empiezan con "-": se escriben tal cual',
             st == 201 and st2 == 200 and json.loads(out)['campos']['titulo'] == '--confirmado', (d, d2, out[:200]))
        # --- la tarjeta completa (M-096 B)
        st, d = s.pedir('POST', '/api/crear', {'titulo': 'Con plantilla', 'tipo': 'Historia', 'padre': 1})
        h = d.get('id')
        st, d = s.pedir('GET', '/api/tarjeta?id=%s' % h)
        caso('abrir: campos, descripcion con la plantilla del tipo, comentarios, hijos y relaciones',
             st == 200 and d.get('campos', {}).get('tipo') == 'Historia' and '## Descripción' in d.get('descripcion', '') and
             isinstance(d.get('comentarios'), list) and 'hijos' in d and 'relaciones' in d, d)
        st, d = s.pedir('GET', '/api/tarjeta?id=1')
        caso('abrir el padre: lista sus hijos', st == 200 and h in [x['id'] for x in d.get('hijos', [])], d)
        # --- la tarjeta en una pestana nueva: /tarjeta/<id> sirve la misma pagina (con latidos), con control de Host
        st, html = s.pedir('GET', '/tarjeta/%s' % h)
        caso('/tarjeta/<id>: sirve la pagina (que manda latidos)', st == 200 and '<html' in str(html).lower() and 'app.js' in str(html), str(html)[:200])
        st, html = s.pedir('GET', '/tarjeta/999')
        st2, d2 = s.pedir('GET', '/api/tarjeta?id=999')
        caso('/tarjeta/<id> inexistente: la pagina carga y la API dice "no existe" (404, sin error del servidor)',
             st == 200 and st2 == 404 and 'no existe' in d2.get('error', ''), (st, d2))
        st, d = s.pedir('GET', '/tarjeta/abc')
        caso('/tarjeta/<no numerico>: 404', st == 404, d)
        st, d = s.pedir('GET', '/tarjeta/%s' % h, host='malo.example')
        caso('/tarjeta/<id> con Host ajeno: 403', st == 403, d)
        # --- adjuntos
        png = b'\x89PNG\r\n\x1a\n' + b'\x01' * 32
        st, d = s.pedir('POST', '/api/adjuntar', {'id': h, 'nombre': '../../captura.png', 'datos': base64.b64encode(png).decode()})
        ruta = d.get('ruta', '')
        caso('adjuntar un png: queda en adjuntos/<id>/, nombre saneado, devuelve el markdown',
             st == 200 and re.fullmatch(r'adjuntos/%d/[A-Za-z0-9._-]+\.png' % h, ruta) and '..' not in ruta and
             d.get('markdown', '').startswith('!['), d)
        r = urllib.request.urlopen(urllib.request.Request(s.base + '/' + ruta))
        caso('el adjunto se sirve con su tipo y nosniff',
             r.read() == png and r.headers.get('Content-Type') == 'image/png' and r.headers.get('X-Content-Type-Options') == 'nosniff')
        st, d = s.pedir('POST', '/api/adjuntar', {'id': h, 'nombre': 'x.png', 'datos': base64.b64encode(b'texto plano').decode()})
        caso('un .png que es texto: rechazado (409)', st == 409, d)
        st, d = s.pedir('POST', '/api/adjuntar', {'id': h, 'nombre': 'g.png',
                                                    'datos': base64.b64encode(b'\x89PNG\r\n\x1a\n' + b'\x00' * (5 * 1024 * 1024 + 10)).decode()})
        caso('adjunto de mas de 5 MB: 413', st == 413, d)
        pdf = b'%PDF-1.4\n%fin\n'
        st, d = s.pedir('POST', '/api/adjuntar', {'id': h, 'nombre': 'informe.pdf', 'datos': base64.b64encode(pdf).decode()})
        r = urllib.request.urlopen(urllib.request.Request(s.base + '/' + d.get('ruta', 'x')))
        caso('un pdf se sirve como descarga (Content-Disposition)', r.headers.get('Content-Type') == 'application/pdf' and
             'attachment' in (r.headers.get('Content-Disposition') or ''), dict(r.headers))
        arch_t = [f for f in os.listdir(tb) if f.startswith('%04d-' % h)][0]
        for mala in ('/adjuntos/%d/../%s' % (h, arch_t), '/adjuntos/../%s' % arch_t, '/adjuntos/%d/..%%2F%s' % (h, arch_t),
                     '/adjuntos/%d/noexiste.png' % h):
            st, d = s.pedir('GET', mala)
            caso('servir %s: 404' % mala, st == 404, d)
        st, d = s.pedir('GET', '/' + ruta, host='malo.example')
        caso('adjunto con Host ajeno: 403', st == 403, d)
        st, d = s.pedir('GET', '/api/tarjeta?id=%s' % h)
        caso('el panel lista los adjuntos de la tarjeta', ruta in [x.get('ruta') for x in d.get('adjuntos', [])], d.get('adjuntos'))
        caso('la pagina trae el enlace "Abrir en pestaña nueva" y arma /tarjeta/<id>',
             'Abrir en pestaña nueva' in open(os.path.join(PAGINA, 'index.html'), encoding='utf-8').read() and
             '/tarjeta/' in open(os.path.join(PAGINA, 'app.js'), encoding='utf-8').read())
        s.pedir('POST', '/api/comentar', {'id': h, 'texto': 'primer comentario'})
        st, d = s.pedir('POST', '/api/cuerpo', {'id': h, 'cuerpo': '## Descripción\n\nComo usuario quiero reservar.\n'})
        caso('cuerpo sobre la plantilla sin tocar: sin confirmacion', st == 200, d)
        st, d = s.pedir('POST', '/api/cuerpo', {'id': h, 'cuerpo': '## Descripción\n\nOtra cosa.\n'})
        caso('pisar una descripcion escrita sin confirmado: 409, pide confirmacion y muestra el ANTES',
             st == 409 and d.get('requiere_confirmacion') and 'reservar' in d.get('antes', ''), d)
        st, d = s.pedir('POST', '/api/cuerpo', {'id': h, 'cuerpo': '## Descripción\n\nOtra cosa.\n', 'confirmado': True})
        st2, d2 = s.pedir('GET', '/api/tarjeta?id=%s' % h)
        caso('pisar con confirmado: cambia y los comentarios quedan (con fecha y autor)',
             st == 200 and 'Otra cosa.' in d2.get('descripcion', '') and
             any(c.get('texto') == 'primer comentario' and c.get('fecha') and c.get('autor') for c in d2.get('comentarios', [])), d2)
        raro = 'Área Í ” y “comillas”'
        st, d = s.pedir('POST', '/api/cuerpo', {'id': h, 'cuerpo': '## Descripción\n\n' + raro + '\n', 'confirmado': True})
        arch = [os.path.join(tb, f) for f in os.listdir(tb) if f.startswith('%04d-' % h)][0]
        with open(arch, encoding='utf-8') as f_:
            txt = f_.read()
        caso('descripcion con "Área Í ”": el archivo queda con ese texto y con sus comentarios',
             st == 200 and raro in txt and 'primer comentario' in txt and 'titulo:' in txt, (d, txt[:300]))
        st, d = s.pedir('POST', '/api/editar', {'id': h, 'campo': 'puntos', 'valor': '5'})
        st2, d2 = s.pedir('POST', '/api/editar', {'id': h, 'campo': 'puntos', 'valor': '4'})
        st3, d3 = s.pedir('GET', '/api/tarjeta?id=%s' % h)
        caso('editar puntos: 5 si, 4 no (409)', st == 200 and st2 == 409 and d3.get('campos', {}).get('puntos') == '5', (d, d2))
        s.pedir('POST', '/api/editar', {'id': h, 'campo': 'etiqueta', 'valor': 'reservas'})
        st, d = s.pedir('POST', '/api/editar', {'id': h, 'campo': 'etiqueta', 'valor': ''})
        caso('vaciar un campo con valor sin confirmado: 409', st == 409 and d.get('requiere_confirmacion'), d)
        st, d = s.pedir('POST', '/api/editar', {'id': h, 'campo': 'puntos', 'valor': '', 'confirmado': True})
        st2, d2 = s.pedir('GET', '/api/tarjeta?id=%s' % h)
        caso('vaciar puntos con confirmado: queda vacio', st == 200 and not d2.get('campos', {}).get('puntos'), (d, d2))
        st, d = s.pedir('POST', '/api/vincular', {'id': h, 'otro': h, 'relacion': 'Parent'})
        caso('padre de si misma: 409', st == 409, d)
        st, d = s.pedir('POST', '/api/editar', {'id': h, 'campo': 'tipo', 'valor': 'Bug'})
        caso('editar un campo que no existe: 400', st == 400, d)
        st, d = s.pedir('POST', '/api/vincular', {'id': h, 'otro': 3, 'relacion': 'Related'})
        st2, d2 = s.pedir('GET', '/api/tarjeta?id=%s' % h)
        caso('vincular una relacion desde el panel', st == 200 and 3 in [x['id'] for x in d2.get('relaciones', [])], d2)
        st, d = s.pedir('POST', '/api/vincular', {'id': h, 'otro': 99, 'relacion': 'Parent'})
        caso('vincular a una tarjeta que no existe: rechazado', st in (404, 409), d)
        # --- barreras de la red
        st, d = s.pedir('POST', '/api/crear', {'titulo': 'x', 'tipo': 'Tarea'}, host='malo.example:%d' % s.puerto)
        caso('Host ajeno: 403', st == 403, d)
        st, d = s.pedir('GET', '/api/tablero', host='malo.example')
        caso('Host ajeno tambien en lectura: 403', st == 403, d)
        st, d = s.pedir('POST', '/api/crear', {'titulo': 'x', 'tipo': 'Tarea'}, origen='http://malo.example')
        caso('Origin ajeno: 403', st == 403, d)
        st, d = s.pedir('POST', '/api/crear', {'titulo': 'x', 'tipo': 'Tarea'}, origen=None)
        caso('sin Origin: 403', st == 403, d)
        st, d = s.pedir('POST', '/api/crear', {'titulo': 'x', 'tipo': 'Tarea'}, tipo='text/plain')
        caso('Content-Type que no es JSON: 415', st == 415, d)
        st, d = s.pedir('POST', '/api/comentar', crudo=b'{"id": 1, "texto": "' + b'a' * 70000 + b'"}')
        caso('cuerpo demasiado grande: 413', st == 413, d)
        rc, out = local(tb, 'listar', '--json')
        caso('ninguna escritura rechazada llego al tablero', len(json.loads(out)) == 5, out)
        r = urllib.request.urlopen(urllib.request.Request(s.base + '/', headers={'Host': '127.0.0.1:%d' % s.puerto}))
        caso("CSP con base-uri 'none'", "base-uri 'none'" in (r.headers.get('Content-Security-Policy') or ''))
        caso('el socket escucha en 127.0.0.1', s.httpd.server_address[0] == '127.0.0.1')
        caso('topes por defecto: 150 s sin latido, 60 s nunca abierta', s.app.tope_latido == 150 and s.app.tope_arranque == 60)
        # --- M-098: la tarjeta del tablero trae lo que muestra (extracto en texto plano, hijos, adjuntos, comentarios)
        st, d = s.pedir('POST', '/api/crear', {'titulo': 'Foto hostil', 'tipo': 'Historia', 'padre': h})
        hx = d.get('id')
        s.pedir('POST', '/api/cuerpo', {'id': hx, 'cuerpo': '# #%s Foto hostil\n\nComo **usuario** quiero <script>alert(9)</script> '
                                                      'ver [el link](/api/tablero).\n\n![captura](adjuntos/%s/captura.png)\n' % (hx, hx),
                                         'confirmado': True})
        st, d = s.pedir('GET', '/api/tablero')
        th = {t['id']: t for t in d.get('tarjetas', [])}
        tx = th.get(hx, {})
        caso('M-098 tablero: extracto en texto plano, sin el encabezado que repite el titulo ni sintaxis markdown',
             'Como usuario quiero' in tx.get('extracto', '') and '**' not in tx.get('extracto', '') and
             'Foto hostil' not in tx.get('extracto', '') and '#' not in tx.get('extracto', ''), tx)
        th_ = th.get(h, {})
        caso('M-098 tablero: contadores de hijos (hechos/total), adjuntos y comentarios',
             th_.get('hijos_total') == 1 and th_.get('hijos_hechos') == 0 and th_.get('adjuntos', 0) >= 1 and
             th_.get('comentarios', 0) >= 1, th_)
        # --- M-099: la foto exportable (un HTML de solo lectura, sin adjuntos ni red)
        st, foto, hd = s.pedir('GET', '/api/exportar', con_cabeceras=True)
        foto = str(foto)
        caso('M-099 foto: 200, HTML, como descarga',
             st == 200 and 'text/html' in hd.get('Content-Type', '') and 'attachment' in hd.get('Content-Disposition', '') and
             '<html' in foto.lower(), (st, hd))
        caso('M-099 foto: trae las tarjetas y su descripcion renderizada',
             'Foto hostil' in foto and 'Reservas de salas' in foto and '<strong>usuario</strong>' in foto, foto[:300])
        caso('M-099 foto: escapa el <script> de una descripcion',
             '&lt;script&gt;alert(9)' in foto and '<script>alert(9)' not in foto, foto[:300])
        caso('M-099 foto: sin fetch, XMLHttpRequest, WebSocket, formularios ni rutas al servidor',
             not any(x in foto for x in ('fetch(', 'XMLHttpRequest', 'WebSocket', '<form', '/api/', '/adjuntos/', 'EventSource')),
             [x for x in ('fetch(', 'XMLHttpRequest', 'WebSocket', '<form', '/api/', '/adjuntos/') if x in foto])
        caso('M-099 foto: sin <img> (adjuntos e imagenes como texto)',
             '<img' not in foto.lower() and '[imagen no incluida: captura]' in foto, foto[:300])
        caso('M-099 foto: no cambio el tablero', len(json.loads(local(tb, 'listar', '--json')[1])) == 6)
    finally:
        s.bajar()

    # --- M-099: modo red local (--compartir), solo lectura y con secreto
    caso('M-099 sin --compartir el bind es 127.0.0.1; con --compartir, 0.0.0.0 o la IP pedida',
         mod.direccion_bind(False, '') == '127.0.0.1' and mod.direccion_bind(True, '') == '0.0.0.0' and
         mod.direccion_bind(True, '192.168.1.20') == '192.168.1.20')
    s = Srv(mod, tablero=tb, compartir=True, compartir_ip='127.0.0.1')
    try:
        clave = s.app.clave
        caso('M-099 compartir: secreto aleatorio largo', isinstance(clave, str) and len(clave) >= 30)
        rs = [s.pedir('GET', r)[0] for r in ('/', '/api/tablero', '/api/tarjeta?id=1', '/api/exportar', '/app.js')]
        caso('M-099 compartir: sin el secreto, todo 403', rs == [403] * 5, rs)
        st, d = s.pedir('GET', '/?k=otra-cosa')
        caso('M-099 compartir: con un secreto equivocado, 403', st == 403, d)
        st, html, hd = s.pedir('GET', '/?k=' + clave, con_cabeceras=True)
        galleta = hd.get('Set-Cookie', '')
        caso('M-099 compartir: con ?k= la pagina carga y deja una cookie HttpOnly SameSite=Strict',
             st == 200 and '<html' in str(html).lower() and 'HttpOnly' in galleta and 'SameSite=Strict' in galleta, (st, galleta))
        cab = {'X-Tablero-Clave': clave}
        st, d = s.pedir('GET', '/api/tablero', cabeceras=cab)
        caso('M-099 compartir: con el secreto el tablero se ve (200) y en solo lectura',
             st == 200 and d.get('tarjetas') and d.get('escribe') is False and d.get('compartido') is True, d)
        st, d = s.pedir('GET', '/api/tablero', cabeceras={'Cookie': galleta.split(';')[0]})
        caso('M-099 compartir: la cookie tambien sirve', st == 200, d)
        st, d = s.pedir('GET', '/api/tarjeta?id=%s' % h, cabeceras=cab)
        caso('M-099 compartir: la tarjeta sin adjuntos y sin escribir', st == 200 and d.get('adjuntos') == [] and d.get('escribe') is False, d)
        st, d = s.pedir('GET', '/' + ruta, cabeceras=cab)
        caso('M-099 compartir: los adjuntos no se sirven', st in (403, 404), st)
        escrituras = (('/api/crear', {'titulo': 'x', 'tipo': 'Tarea'}), ('/api/mover', {'id': 1, 'estado': 'Active'}),
                      ('/api/comentar', {'id': 1, 'texto': 'x'}), ('/api/editar', {'id': 1, 'campo': 'puntos', 'valor': '3'}),
                      ('/api/cuerpo', {'id': 1, 'cuerpo': 'x', 'confirmado': True}),
                      ('/api/vincular', {'id': 1, 'otro': 2, 'relacion': 'Related'}),
                      ('/api/adjuntar', {'id': 1, 'nombre': 'a.png', 'datos': base64.b64encode(b'\x89PNG\r\n\x1a\n').decode()}))
        rs = [s.pedir('POST', r, b, cabeceras=cab)[0] for r, b in escrituras]
        rs += [s.pedir(m, '/api/tarjeta?id=1', {'x': 1}, cabeceras=cab)[0] for m in ('PUT', 'DELETE', 'PATCH')]
        caso('M-099 compartir: toda escritura 403 aun con el secreto', rs == [403] * len(rs), rs)
        caso('M-099 compartir: el tablero no cambio', len(json.loads(local(tb, 'listar', '--json')[1])) == 6)
        st, d = s.pedir('POST', '/api/latido', {'pestana': 'visita'}, cabeceras=cab)
        st2, d2 = s.pedir('POST', '/api/latido', {'pestana': 'visita2'})
        caso('M-099 compartir: el latido de un visitante con secreto cuenta; sin secreto, 403', st == 200 and st2 == 403, (d, d2))
        st, d = s.pedir('GET', '/api/tablero', host='malo.example:%d' % s.puerto, cabeceras=cab)
        caso('M-099 compartir: Host ajeno sigue en 403', st == 403, d)
        # auditoria: en compartir solo cuentan los latidos de quien comparte (esta maquina), y con tope de pestanas
        s.app.latido('de-otra-maquina', local=False)
        caso('M-099 compartir: el latido de una IP no local no prolonga la vida', 'de-otra-maquina' not in s.app.pestanas)
        for k in range(80):
            s.app.latido('p%d' % k, local=True)
        caso('M-099 compartir: las pestanas registradas tienen tope (50, las mas viejas afuera)',
             len(s.app.pestanas) <= 50 and 'p79' in s.app.pestanas and 'p0' not in s.app.pestanas, len(s.app.pestanas))
        caso('M-099 compartir: tope de vida por defecto 60 minutos', s.app.compartir_minutos == 60)
    finally:
        s.bajar()
    s = Srv(mod, tablero=tb, compartir=True, compartir_ip='127.0.0.1', sin_apagado=False, compartir_minutos=0.02)
    vigia = threading.Thread(target=s.app.vigilar, args=(s.httpd,), daemon=True)
    vigia.start()
    cab = {'X-Tablero-Clave': s.app.clave}
    for _ in range(10):   # late cada 0,4 s; vence a los 1,2 s: despues ya no hay a quien pedirle
        if not vigia.is_alive():
            break
        try:
            s.pedir('POST', '/api/latido', {'pestana': 'duena'}, cabeceras=cab)
        except OSError:
            break
        time.sleep(0.4)
    vigia.join(4)
    caso('M-099 compartir: vence por --compartir-minutos aunque haya latidos', not vigia.is_alive())
    s.httpd.server_close()
    rc, out, err = _prueba.lanzar(SCRIPT, ['--puerto', '0', '--tablero', tb, '--compartir', '--compartir-ip', '127.0.0.1',
                                           '--tope-arranque', '1'], real=True)
    caso('M-099 --compartir en consola: imprime el link con ?k=, como cortarlo y el aviso',
         rc == 0 and '?k=' in out and 'Ctrl+C' in out and 'cualquiera' in out.lower(), out + err)
    caso('M-099 --compartir en consola: avisa HTTP sin cifrar, el tope de minutos, y no imprime un link sin clave',
         'sin cifrar' in out and 'minutos' in out and not re.search(r'http://127\.0\.0\.1:\d+/(?!\?k=)', out) and
         'cerra todas' not in out, out)
    rc, out, err = _prueba.lanzar(SCRIPT, ['--puerto', '0', '--tablero', tb, '--compartir', '--compartir-ip', '127.0.0.1',
                                           '--sin-apagado', '--compartir-minutos', '0.02'], real=True)
    caso('M-099 --compartir-minutos: se apaga solo al vencer (aun con --sin-apagado) y lo avisa',
         rc == 0 and 'venci' in out.lower(), out + err)
    caso('docs: la ayuda y el README aclaran la excepcion de --compartir y que va sin cifrar',
         '(solo 127.0.0.1)' not in open(SCRIPT, encoding='utf-8').read() and
         'sin cifrar' in open(os.path.join(AQUI, 'README.md'), encoding='utf-8').read())

    # --- sin asignar: se lee, no se escribe
    tb2 = modulo_tmp(tmp, 'mod2', DEC_LOCAL)
    local(tb2, 'crear', '--tipo', 'Historia', '--titulo', 'Una que ya estaba')
    with open(os.path.join(os.path.dirname(tb2), 'arquitectura', 'decisiones.md'), 'w', encoding='utf-8') as h:
        h.write('## DEC-006 — Modo\n\n**Estado:** %s\n' % DEC_SIN)
    s = Srv(mod, tablero=tb2)
    try:
        st, d = s.pedir('GET', '/api/tablero')
        caso('sin asignar: lee las tarjetas y avisa bin/asignar-tablero.py',
             st == 200 and len(d.get('tarjetas', [])) == 1 and 'asignar-tablero.py' in d.get('aviso', '') and d.get('escribe') is False, d)
        st, d = s.pedir('POST', '/api/crear', {'titulo': 'Otra', 'tipo': 'Historia'})
        st2, d2 = s.pedir('POST', '/api/comentar', {'id': 1, 'texto': 'hola'})
        st3, d3 = s.pedir('POST', '/api/mover', {'id': 1, 'estado': 'Active'})
        caso('sin asignar: crear, comentar y mover rechazados (403)', st == 403 and st2 == 403 and st3 == 403, (d, d2, d3))
        rs = [s.pedir('POST', r, b)[0] for r, b in (('/api/editar', {'id': 1, 'campo': 'puntos', 'valor': '3'}),
                                                       ('/api/cuerpo', {'id': 1, 'cuerpo': 'x', 'confirmado': True}),
                                                       ('/api/vincular', {'id': 1, 'otro': 1, 'relacion': 'Related'}),
                                                       ('/api/adjuntar', {'id': 1, 'nombre': 'a.png', 'datos': base64.b64encode(b'\x89PNG\r\n\x1a\n').decode()}))]
        caso('sin asignar: editar, cuerpo, vincular y adjuntar rechazados (403)', rs == [403, 403, 403, 403], rs)
        caso('sin asignar: el backlog no cambio', len(os.listdir(tb2)) == 1)
    finally:
        s.bajar()

    # --- Azure simulado
    llamadas = []

    def falso(req, timeout=None):
        url = req.full_url
        llamadas.append((req.get_method(), url, req.data))
        if '/_apis/work/teamsettings/iterations' in url:
            return {'value': [{'id': '11111111-2222-3333-4444-555555555555', 'name': 'Sprint 1',
                               'path': 'proyecto-prueba\\Sprint 1', 'attributes': {'timeFrame': 'current'}}]}
        if '/_apis/wit/wiql' in url:
            return {'workItems': [{'id': 10}, {'id': 11}]}
        if '/_apis/wit/workitemsbatch' in url:
            return {'value': [
                {'id': 10, 'fields': {'System.Title': 'Nueva', 'System.WorkItemType': 'Task', 'System.State': 'New',
                                      'System.IterationPath': 'proyecto-prueba\\Sprint 1', 'System.TeamProject': 'proyecto-prueba'}},
                {'id': 11, 'fields': {'System.Title': 'En curso', 'System.WorkItemType': 'Task', 'System.State': 'Active',
                                      'System.IterationPath': 'proyecto-prueba\\Sprint 1', 'System.TeamProject': 'proyecto-prueba'}}]}
        m = re.search(r'/_apis/wit/workitems/(\d+)', url)
        if m:
            i = int(m.group(1))
            estado = 'New' if i == 10 else 'Active'
            return {'id': i, 'fields': {'System.Title': 't', 'System.State': estado, 'System.WorkItemType': 'Task',
                                        'System.IterationPath': 'proyecto-prueba\\Sprint 1', 'System.TeamProject': 'proyecto-prueba'}}
        raise RuntimeError('url no simulada ' + url + ' ' + TOKEN)

    mod._abrir_url = falso
    tba = modulo_tmp(tmp, 'mod3', DEC_AZURE)
    con_ph = ficha(tmp, '{{AZURE_ORG}}', '{{AZURE_PROYECTO}}', '{{AZURE_TEAM}}')
    os.environ['AZDO_PAT'] = TOKEN
    try:
        s = Srv(mod, tablero=tba, ficha=con_ph)
        try:
            st, d = s.pedir('GET', '/api/sprints')
            st2, d2 = s.pedir('POST', '/api/mover', {'id': 10, 'estado': 'Active'})
            caso('azure con placeholders: SIN DATOS, sin un solo pedido', d.get('sin_datos') and st2 in (403, 409) and not llamadas, (d, d2, llamadas))
        finally:
            s.bajar()
        s = Srv(mod, tablero=tba)
        try:
            st, d = s.pedir('GET', '/api/sprints')
            caso('azure con la ficha del template (placeholders): SIN DATOS, sin pedidos', d.get('sin_datos') and not llamadas, d)
        finally:
            s.bajar()
        buena = ficha(tmp, 'org-prueba', 'proyecto-prueba', 'equipo-prueba')
        del os.environ['AZDO_PAT']
        s = Srv(mod, tablero=tba, ficha=buena)
        try:
            st, d = s.pedir('GET', '/api/sprints')
            caso('azure sin AZDO_PAT: SIN DATOS, sin pedidos', d.get('sin_datos') and 'AZDO_PAT' in d.get('motivo', '') and not llamadas, d)
        finally:
            s.bajar()
        os.environ['AZDO_PAT'] = TOKEN
        s = Srv(mod, tablero=tba, ficha=buena)
        try:
            st, d = s.pedir('GET', '/api/sprints')
            caso('azure: lista los sprints', st == 200 and d.get('sprints', [{}])[0].get('nombre') == 'Sprint 1', d)
            st, d = s.pedir('GET', '/api/tablero?sprint=11111111-2222-3333-4444-555555555555')
            cong = {t['id']: t.get('congelada') for t in d.get('tarjetas', [])}
            caso('azure: arma el tablero del sprint; la Active en sprint, congelada', cong == {10: False, 11: True}, d)
            antes = len(llamadas)
            st, d = s.pedir('POST', '/api/mover', {'id': 11, 'estado': 'Resolved', 'confirmado': True})
            caso('azure congelada: mover -> 409 y ningun PATCH', st == 409 and not any(m == 'PATCH' for m, _, _ in llamadas[antes:]), d)
            st, d = s.pedir('POST', '/api/mover', {'id': 10, 'estado': 'Closed'})
            caso('azure terminal sin confirmado: 409', st == 409, d)
            st, d = s.pedir('POST', '/api/mover', {'id': 10, 'estado': 'Active'})
            patch = [x for x in llamadas if x[0] == 'PATCH']
            caso('azure: mover la New hace un PATCH de System.State', st == 200 and patch and b'System.State' in patch[-1][2], (d, patch))
            st, d = s.pedir('GET', '/api/tablero?sprint=no-es-un-sprint')
            caso('azure: sprint invalido, 400', st == 400, d)
            caso('azure: todo pedido va al destino de la ficha',
                 llamadas and all(u.startswith('https://dev.azure.com/org-prueba/proyecto-prueba/') for _, u, _ in llamadas), llamadas)
        finally:
            s.bajar()
        tbs = modulo_tmp(tmp, 'mod3s', DEC_AZURE.replace('modo equipo', 'modo solo'))
        s = Srv(mod, tablero=tbs, ficha=buena)
        try:
            st, d = s.pedir('GET', '/api/tablero?sprint=11111111-2222-3333-4444-555555555555')
            cong = {t['id']: t.get('congelada') for t in d.get('tarjetas', [])}
            caso('azure en modo solo: no congela (la regla es del modo equipo)', cong == {10: False, 11: False}, d)
            st, d = s.pedir('POST', '/api/adjuntar', {'id': 10, 'nombre': 'a.png', 'datos': base64.b64encode(b'\x89PNG\r\n\x1a\n').decode()})
            caso('azure: adjuntar todavia no (403, SIN DATOS)', st == 403 and 'SIN DATOS' in d.get('error', ''), d)
            mod._abrir_url = lambda req, timeout=None: (_ for _ in ()).throw(RuntimeError('fallo con ' + TOKEN))
            st, d = s.pedir('GET', '/api/sprints')
            caso('azure: un error que trae el token no lo devuelve', TOKEN not in json.dumps(d), d)
        finally:
            s.bajar()
    finally:
        os.environ.pop('AZDO_PAT', None)

    tbg = modulo_tmp(tmp, 'mod4', DEC_GITLAB)
    s = Srv(mod, tablero=tbg)
    try:
        st, d = s.pedir('GET', '/api/tablero')
        st2, d2 = s.pedir('POST', '/api/crear', {'titulo': 'x', 'tipo': 'Tarea'})
        caso('gitlab: SIN DATOS, todavia no soportado; no escribe', d.get('sin_datos') and 'soportado' in d.get('motivo', '') and st2 == 403, (d, d2))
    finally:
        s.bajar()

    caso('el token no aparece en ninguna respuesta', RESPUESTAS and not any(TOKEN in r for r in RESPUESTAS))

    # --- apagado por latidos
    s = Srv(mod, tablero=tb, sin_apagado=False, tope_latido=1.0, tope_arranque=60.0)
    vigia = threading.Thread(target=s.app.vigilar, args=(s.httpd,), daemon=True)
    vigia.start()
    for _ in range(8):
        s.pedir('POST', '/api/latido', {'pestana': 'a'})
        time.sleep(0.25)
    caso('con latidos: sigue vivo', vigia.is_alive())
    vigia.join(6)
    caso('sin latidos: se apaga solo', not vigia.is_alive())
    s.httpd.server_close()
    st_l = Srv(mod, tablero=tb)
    try:
        st, d = st_l.pedir('POST', '/api/latido', {'pestana': 'a'}, origen='http://malo.example')
        caso('latido de otro origen: 403', st == 403, d)
    finally:
        st_l.bajar()

    probar_config(mod, tmp, falso)
    probar_proyectos(mod, tmp)
    probar_ejecuta_y_vinculos(mod, tmp)
    probar_comentario_y_depende(mod, tmp)
    probar_auditoria_m103(mod, tmp)

    # --- render del markdown (bin/tablero-visual/md.js) con un DOM minimo en node: sin script, sin on*, sin externos
    probar_render(tmp)

    # --- higiene de los archivos nuevos
    fuente = open(SCRIPT, encoding='utf-8').read()
    caso('el servidor no escribe archivos por su cuenta (todo por tablero-local)',
         not re.search(r"open\([^)]*['\"][wa]b?['\"]", fuente) and 'tablero-local.py' in fuente)
    caso('el servidor no escucha en 0.0.0.0 salvo con --compartir (una sola aparicion, en direccion_bind)',
         fuente.count("'0.0.0.0'") == 1 and "return ip or '0.0.0.0'" in fuente)
    textos = fuente + ''.join(open(os.path.join(PAGINA, f), encoding='utf-8').read() for f in os.listdir(PAGINA))
    caso('sin dependencias ni CDN', not re.search(r"https?://(?!127\.0\.0\.1|localhost|dev\.azure\.com/%s|' \+ x|www\.w3\.org/2000/svg\")", textos), re.findall(r'https?://[^\s\'"]+', textos)[:5])
    caso('ninguna URL de Azure con un valor escrito a mano', not re.search(r'dev\.azure\.com/[A-Za-z0-9]', textos))

    ok = all(CASOS)
    print('OK' if ok else 'FALLA')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
