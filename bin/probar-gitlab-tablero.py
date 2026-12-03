#!/usr/bin/env python3
"""Prueba de bin/gitlab-tablero.py sin red: exports de issues, fichas de mapeo y de destino de mentira.
Se corre:  python -B bin/probar-gitlab-tablero.py   -> OK o FALLA, con el detalle de cada caso."""

import copy
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _prueba  # noqa: E402  -- M-085: el primer caso lanza `python -I`; el resto corre en este proceso

AQUI = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(AQUI, 'gitlab-tablero.py')
TABLERO_LOCAL = os.path.join(AQUI, 'tablero-local.py')
FICHA_MAPEO = os.path.join(os.path.dirname(AQUI), 'cerebro-digital', 'modulo-ejemplo', 'arquitectura', 'gitlab-tablero.md')
INST = 'https://gitlab.example.com'
PROY = 'grupo-a/app'
# lo que se planta en el export y no puede aparecer nunca en la salida
PLANTADOS = ('DESCRIPCION-PLANTADA', 'glpat-PLANTADOabcdefghijklmnopq')
CASOS = []


def caso(nombre, ok, detalle=''):
    CASOS.append((nombre, ok, detalle))
    print('  %s %s%s' % ('ok  ' if ok else 'FALLA', nombre, ('  -- ' + detalle) if (detalle and not ok) else ''))


def escribir(ruta, texto):
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    with open(ruta, 'w', encoding='utf-8', newline='\n') as h:
        h.write(texto)


def correr(args):
    env = dict(os.environ)
    env.pop('GITLAB_TOKEN', None)
    rc, o, e = _prueba.lanzar(SCRIPT, args, env=env)
    return rc, o + e


def limpio(out):
    return not any(p in out for p in PLANTADOS)


def estados(out):
    try:
        d = json.loads(out)
    except ValueError:
        return {}
    return dict((c['id'], c['estado']) for c in d.get('chequeos', []))


def cargar(out):
    try:
        return json.loads(out)
    except ValueError:
        return {}


# ---------------------------------------------------------------- fixtures

def raiz_nueva(tmp, nombre, mapeo=True, destino=True, ajustes=None, tipos=None, estados_=None):
    """<tmp>/<nombre>/cerebro-digital/mod/arquitectura/{gitlab.md, gitlab-tablero.md}."""
    raiz = os.path.join(tmp, nombre)
    arq = os.path.join(raiz, 'cerebro-digital', 'mod', 'arquitectura')
    os.makedirs(arq)
    # M-097: el modulo temporal trae su DEC-006 asignado; si no, en un proyecto con el tablero sin asignar el bloqueo
    # de M-077 mira los modulos del repo y frena tambien la importacion a esta carpeta.
    escribir(os.path.join(arq, 'decisiones.md'), '## DEC-006 - Modo de trabajo y tablero\n\n'
             '**Estado:** **Confirmado al instanciar (2026-11-13): modo solo, tablero local, autor yo.**\n')
    if destino:
        fila = ('| `%s` | `grupo-a` | propia | Free | 19.5.4 | 2026-11-30 |' % INST) if destino is True else destino
        escribir(os.path.join(arq, 'gitlab.md'), '\n'.join([
            '# GitLab del proyecto', '', '## Destino autorizado', '',
            '| Instancia | Ruta (grupo o proyecto) | Ofrecimiento | Plan | Versi' + chr(0xF3) + 'n | Mirado el |',
            '|---|---|---|---|---|---|', fila, '']))
    if mapeo:
        tipos = tipos if tipos is not None else [('tipo::Epica', 'Epica'), ('tipo::Feature', 'Feature'),
                                                 ('tipo::Historia', 'Historia'), ('tipo::Tarea', 'Tarea'),
                                                 ('tipo::Bug', 'Bug')]
        estados_ = estados_ if estados_ is not None else [('estado::en-curso', 'Active'), ('estado::resuelto', 'Resolved'),
                                                          ('estado::descartado', 'Removed')]
        aj = ajustes if ajustes is not None else [('Fuente del padre', 'descripcion'), ('Sprint', 'milestone'),
                                                  ('Tipos nativos', 'no')]
        lineas = ['---', 'id: gitlab-tablero', '---', '', '# GitLab como tablero', '', '## Tipo por etiqueta', '',
                  '| Etiqueta de GitLab | Tipo del tablero |', '|---|---|']
        lineas += ['| `%s` | %s |' % t for t in tipos]
        lineas += ['', '## Estado por etiqueta', '', '| Etiqueta de GitLab | Estado del tablero |', '|---|---|']
        lineas += ['| `%s` | %s |' % e for e in estados_]
        lineas += ['', '## Ajustes', '', '| Ajuste | Valor |', '|---|---|']
        lineas += ['| %s | `%s` |' % a for a in aj]
        lineas += ['', '## Propuesta del template', '', '| Etiqueta de GitLab | Tipo del tablero |', '|---|---|',
                   '| `otra::cosa` | Historia |', '']
        escribir(os.path.join(arq, 'gitlab-tablero.md'), '\n'.join(lineas))
    return raiz


def issue(iid, titulo, etiquetas, estado='opened', descripcion='', milestone=None, **extra):
    d = {'id': 1000 + iid, 'iid': iid, 'project_id': 7, 'title': titulo, 'state': estado,
         'description': descripcion + '\n\nDESCRIPCION-PLANTADA',
         'labels': list(etiquetas), 'milestone': ({'id': 5, 'iid': 1, 'title': milestone} if milestone else None),
         'iteration': None, 'assignees': [], 'issue_type': 'issue',
         'web_url': '%s/%s/-/issues/%d' % (INST, PROY, iid)}
    d.update(extra)
    return d


CRITERIOS = '## Criterios de aceptacion\n\nEscenario: alta valida\n  Dado ... Cuando ... Entonces ...'


def export_bueno():
    return [
        issue(1, 'Epica de reservas', ['tipo::Epica']),
        issue(2, 'Feature de alta', ['tipo::Feature'], descripcion='Padre: #1'),
        issue(3, 'Historia: reservar un turno', ['tipo::Historia', 'reservas'], descripcion='Padre: #2\n\n' + CRITERIOS,
              milestone='Sprint 4'),
        issue(4, 'Tarea: endpoint de alta', ['tipo::Tarea', 'estado::en-curso', 'reservas'], descripcion='Padre: #3',
              milestone='Sprint 4', assignees=[{'username': 'dev-uno', 'name': 'Nombre Plantado'}]),
        issue(5, 'Tarea: pantalla de alta', ['tipo::Tarea'], descripcion='Padre: #3', milestone='Sprint 4'),
        issue(6, 'Bug viejo', ['tipo::Bug'], estado='closed'),
    ]


def guardar_export(tmp, nombre, datos):
    ruta = os.path.join(tmp, nombre)
    escribir(ruta, json.dumps(datos))
    return ruta


def items_locales(tablero):
    r = subprocess.run([sys.executable, '-I', TABLERO_LOCAL, '--tablero', tablero, 'listar', '--json'], capture_output=True,
                       text=True, encoding='utf-8', errors='replace', timeout=60)
    try:
        return json.loads(r.stdout)
    except ValueError:
        return []


# ---------------------------------------------------------------- casos

def estaticos():
    print('== estaticos')
    caso('el script existe', os.path.isfile(SCRIPT))
    if not os.path.isfile(SCRIPT):
        return
    with open(SCRIPT, 'rb') as h:
        datos = h.read()
    caso('el script es ASCII puro', all(b < 128 for b in datos))
    with open(os.path.abspath(__file__), 'rb') as h:
        caso('la prueba es ASCII pura', all(b < 128 for b in h.read()))
    codigo = datos.decode('ascii', 'replace')
    caso('no importa nada de red (urllib, http, socket, requests)',
         not re.search(r'^\s*(import|from)\s+(urllib|http|socket|requests|ssl)\b', codigo, re.M))
    caso('no lee GITLAB_TOKEN (trabaja sobre un export, no sobre la API)', 'GITLAB_TOKEN' not in codigo)
    for marca in ('POR QUE EXISTE', 'QUE HACE', 'QUE NO HACE'):
        caso('el docstring tiene %s' % marca, marca in codigo)


def sin_datos(tmp):
    print('== SIN DATOS (nunca OK sin datos)')
    raiz = raiz_nueva(tmp, 'sd')
    exp = guardar_export(tmp, 'sd.json', export_bueno())
    rc, out = correr(['--auditar', '--raiz', raiz])
    caso('sin --issues: SIN DATOS (2)', rc == 2 and 'SIN DATOS' in out, out[:300])
    rc, out = correr(['--auditar', '--raiz', raiz, '--issues', os.path.join(tmp, 'no-existe.json')])
    caso('export ausente: SIN DATOS (2)', rc == 2, out[:300])
    roto = os.path.join(tmp, 'roto.json')
    escribir(roto, '[{"iid": 1,')
    rc, out = correr(['--auditar', '--raiz', raiz, '--issues', roto])
    caso('export ilegible: SIN DATOS (2)', rc == 2, out[:300])
    rc, out = correr(['--auditar', '--raiz', raiz, '--issues', guardar_export(tmp, 'vacio.json', [])])
    caso('export vacio: SIN DATOS (2)', rc == 2 and 'vacio' in out, out[:300])
    rc, out = correr(['--auditar', '--raiz', raiz_nueva(tmp, 'sd-sinmapeo', mapeo=False), '--issues', exp])
    caso('sin la ficha de mapeo: SIN DATOS (2) y lo dice', rc == 2 and 'mapeo' in out, out[:300])
    molde = raiz_nueva(tmp, 'sd-molde', tipos=[('<tipo::Historia>', '<Historia>')], estados_=[('<estado::x>', '<Active>')])
    rc, out = correr(['--auditar', '--raiz', molde, '--issues', exp])
    caso('mapeo con solo el molde: SIN DATOS (2)', rc == 2 and 'molde' in out, out[:300])
    malo = raiz_nueva(tmp, 'sd-tipomalo', tipos=[('tipo::Historia', 'Story')])
    rc, out = correr(['--auditar', '--raiz', malo, '--issues', exp])
    caso('un tipo que el tablero no conoce (Story): SIN DATOS (2), no se adivina', rc == 2 and 'Story' in out, out[:300])
    doble = raiz_nueva(tmp, 'sd-doble', tipos=[('tipo::Historia', 'Historia'), ('tipo::Historia', 'Tarea')])
    rc, out = correr(['--auditar', '--raiz', doble, '--issues', exp])
    caso('la misma etiqueta con dos tipos: SIN DATOS (2)', rc == 2 and 'dos veces' in out, out[:300])
    sindest = raiz_nueva(tmp, 'sd-sindestino', destino=False)
    rc, out = correr(['--auditar', '--raiz', sindest, '--issues', exp, '--json'])
    caso('sin la ficha de GitLab (destino): el chequeo destino es SIN DATOS y la salida 2',
         rc == 2 and estados(out).get('destino') == 'SIN DATOS', out[:400])
    moldedest = raiz_nueva(tmp, 'sd-moldedest', destino='| `<https://host-gitlab>` | `<grupo>` | x | x | x | x |')
    rc, out = correr(['--auditar', '--raiz', moldedest, '--issues', exp, '--json'])
    caso('ficha de GitLab con solo el molde: destino SIN DATOS (2)', rc == 2 and estados(out).get('destino') == 'SIN DATOS', out[:400])
    rc, out = correr(['--raiz', raiz, '--issues', exp])
    caso('sin modo (--auditar o --a-tablero-local): SIN DATOS (2)', rc == 2, out[:300])
    cerr = guardar_export(tmp, 'sd-cerrados.json', [dict(i, state='closed') for i in export_bueno()])
    rc, out = correr(['--auditar', '--raiz', raiz, '--issues', cerr])
    caso('ningun issue abierto: --auditar da SIN DATOS (2), no OK', rc == 2, out[:300])
    rc, out = correr(['--auditar', '--raiz', raiz, '--issues', exp, '--mapeo', os.path.join(tmp, 'no-esta', 'gitlab-tablero.md')])
    caso('--mapeo que no existe: SIN DATOS (2)', rc == 2, out[:300])
    #    caso('sin modo (--auditar o --a-tablero-local): SIN DATOS (2)', rc == 2, out[:300])


def auditar(tmp):
    print('== --auditar')
    raiz = raiz_nueva(tmp, 'au')
    rc, out = correr(['--auditar', '--raiz', raiz, '--issues', guardar_export(tmp, 'au-bueno.json', export_bueno())])
    caso('export sano: OK (0)', rc == 0 and 'OK' in out.splitlines()[0], out[:800])
    caso('la salida no repite descripciones ni tokens del export', limpio(out), out[:800])
    caso('termina con lo que el script NO mira', 'Lo que este script NO mira' in out.strip().splitlines()[-1], out[-300:])
    rc, out = correr(['--auditar', '--raiz', raiz, '--issues', guardar_export(tmp, 'au-bueno2.json', export_bueno()), '--json'])
    d = cargar(out)
    caso('--json: es ASCII, sin secretos', all(ord(c) < 128 for c in out) and limpio(out))
    caso('congeladas: la Tarea en sprint y en curso si; la que esta en New, no',
         d.get('congeladas') == [4] and estados(out).get('congeladas') == 'AVISO', str(d.get('congeladas')))
    caso('la tarjeta congelada es AVISO: no cambia la salida (0)', rc == 0, out[:300])
    # etiquetas como objetos (with_labels_details=true) valen igual
    det = export_bueno()
    for i in det:
        i['labels'] = [{'id': 9, 'name': n, 'color': '#fff'} for n in i['labels']]
    rc, out = correr(['--auditar', '--raiz', raiz, '--issues', guardar_export(tmp, 'au-det.json', det)])
    caso('etiquetas con detalle (objetos con name): igual OK (0)', rc == 0, out[:500])
    # cada problema, su HALLAZGO
    malos = export_bueno() + [
        issue(10, 'Sin tipo', ['reservas']),
        issue(11, 'Dos tipos', ['tipo::Historia', 'tipo::Tarea'], descripcion='Padre: #2\n\n' + CRITERIOS),
        issue(12, 'Dos estados', ['tipo::Tarea', 'estado::en-curso', 'estado::resuelto'], descripcion='Padre: #3'),
        issue(13, 'Abierta y descartada', ['tipo::Tarea', 'estado::descartado'], descripcion='Padre: #3'),
        issue(14, 'Historia sin criterios', ['tipo::Historia'], descripcion='Padre: #2\n\nSolo texto.'),
        issue(15, 'Tarea huerfana', ['tipo::Tarea']),
        issue(16, 'Tarea colgada de una Epica', ['tipo::Tarea'], descripcion='Padre: #1'),
        issue(17, 'De otro proyecto', ['tipo::Tarea'], descripcion='Padre: #3',
              web_url='%s/grupo-b/otra/-/issues/17' % INST),
        issue(18, 'Cerrada pero en curso', ['tipo::Tarea', 'estado::en-curso'], estado='closed', descripcion='Padre: #3'),
        issue(19, 'Con un token pegado', ['tipo::Tarea'], descripcion='Padre: #3\n\nusar glpat-PLANTADOabcdefghijklmnopq'),
    ]
    rc, out = correr(['--auditar', '--raiz', raiz, '--issues', guardar_export(tmp, 'au-malo.json', malos), '--json'])
    e = estados(out)
    d = cargar(out)
    esperado = {'sin-tipo': [10], 'tipo-ambiguo': [11], 'estado-ambiguo': [12], 'estado-contradictorio': [13, 18],
                'historia-sin-criterios': [14], 'sin-padre': [15], 'padre-invalido': [16], 'destino': ['grupo-b/otra#17'],
                'secreto-en-descripcion': [19]}
    for cid, iids in sorted(esperado.items()):
        caso('%s: HALLAZGO con %s' % (cid, iids), e.get(cid) == 'HALLAZGO' and d.get('tarjetas', {}).get(cid) == iids,
             '%s %s' % (e.get(cid), d.get('tarjetas', {}).get(cid)))
    caso('con problemas, la salida es 1', rc == 1, str(rc))
    caso('con todo mal, tampoco aparece ningun secreto', limpio(out))
    # el padre que no esta en el export: AVISO (puede estar en otra pagina), no HALLAZGO
    fuera = export_bueno() + [issue(20, 'Tarea de un padre fuera del export', ['tipo::Tarea'], descripcion='Padre: #99')]
    rc, out = correr(['--auditar', '--raiz', raiz, '--issues', guardar_export(tmp, 'au-fuera.json', fuera), '--json'])
    caso('padre que no esta en el export: AVISO y sale 0', rc == 0 and estados(out).get('padre-fuera-del-export') == 'AVISO', out[:500])
    # fuente del padre "ninguna": lo que depende del padre es SIN DATOS
    sinp = raiz_nueva(tmp, 'au-sinpadre', ajustes=[('Fuente del padre', 'ninguna'), ('Sprint', 'milestone')])
    rc, out = correr(['--auditar', '--raiz', sinp, '--issues', guardar_export(tmp, 'au-sp.json', export_bueno()), '--json'])
    caso('Fuente del padre "ninguna": sin-padre SIN DATOS y la salida 2', rc == 2 and estados(out).get('sin-padre') == 'SIN DATOS', out[:500])
    sins = raiz_nueva(tmp, 'au-sinsprint', ajustes=[('Fuente del padre', 'descripcion')])
    rc, out = correr(['--auditar', '--raiz', sins, '--issues', guardar_export(tmp, 'au-ss.json', export_bueno()), '--json'])
    caso('Sprint sin declarar: congeladas SIN DATOS (2), nunca "ninguna congelada"',
         rc == 2 and estados(out).get('congeladas') == 'SIN DATOS', out[:500])
    # padre por campo (jerarquia de work items)
    campo = raiz_nueva(tmp, 'au-campo', ajustes=[('Fuente del padre', 'campo'), ('Sprint', 'milestone')])
    ex = export_bueno()
    for i in ex:
        i['description'] = i['description'].replace('Padre: #', 'Menciona #')
    ex[1]['parent_iid'] = 1
    ex[2]['parent'] = {'iid': 2}
    ex[3]['parent_iid'] = 3
    ex[4]['parent'] = {'iid': 3}
    rc, out = correr(['--auditar', '--raiz', campo, '--issues', guardar_export(tmp, 'au-campo.json', ex)])
    caso('Fuente del padre "campo": parent_iid y parent.iid valen (OK 0)', rc == 0, out[:600])
    # tipos nativos
    nat = raiz_nueva(tmp, 'au-nat', ajustes=[('Fuente del padre', 'descripcion'), ('Sprint', 'milestone'), ('Tipos nativos', 's' + chr(0xED))])
    ex = export_bueno() + [issue(30, 'Tarea nativa', [], descripcion='Padre: #3', issue_type='task')]
    rc, out = correr(['--auditar', '--raiz', nat, '--issues', guardar_export(tmp, 'au-nat.json', ex), '--json'])
    caso('Tipos nativos si: un task sin etiqueta es Tarea (OK 0)', rc == 0 and estados(out).get('sin-tipo') == 'OK', out[:500])
    rc, out = correr(['--auditar', '--raiz', raiz, '--issues', guardar_export(tmp, 'au-nat2.json', ex), '--json'])
    caso('Tipos nativos sin declarar: el mismo task es sin-tipo (HALLAZGO)', rc == 1 and estados(out).get('sin-tipo') == 'HALLAZGO', out[:500])
    # un export de exactamente 100 (o 20): puede estar paginado
    cien = export_bueno()
    while len(cien) < 100:
        n = len(cien) + 100
        cien.append(issue(n, 'Tarea %d' % n, ['tipo::Tarea'], descripcion='Padre: #3'))
    rc, out = correr(['--auditar', '--raiz', raiz, '--issues', guardar_export(tmp, 'au-cien.json', cien), '--json'])
    caso('export de 100 issues justos: AVISO de paginado', estados(out).get('export-completo') == 'AVISO', out[:400])
    # el export como objeto {"issues": [...]} (lo que devuelve un MCP) tambien vale
    rc, out = correr(['--auditar', '--raiz', raiz, '--issues', guardar_export(tmp, 'au-obj.json', {'issues': export_bueno()})])
    caso('export como objeto {"issues": [...]}: OK (0)', rc == 0, out[:400])


def huella(raiz, exp, extra=()):
    """La huella del dry-run: lo que la persona vio y confirma con su "si"."""
    rc, out = correr(['--a-tablero-local', '--raiz', raiz, '--issues', exp, '--json'] + list(extra))
    return cargar(out).get('huella', '')


def escribir_con_plan(raiz, exp, extra=()):
    h = huella(raiz, exp, extra)
    return correr(['--a-tablero-local', '--raiz', raiz, '--issues', exp, '--escribir', '--plan', h, '--json'] + list(extra))


def cuerpos(backlog):
    res = {}
    for a in sorted(glob.glob(os.path.join(backlog, '[0-9]*.md'))):
        with open(a, encoding='utf-8') as h:
            res[a] = h.read()
    return res


def falla_a_mitad(raiz, exp, plan):
    """Corre el script con tablero-local fallando en la tercera tarjeta (sin tocar el script en disco)."""
    codigo = ("import importlib.util, sys\n"
              "s = importlib.util.spec_from_file_location('gt', %r)\n"
              "m = importlib.util.module_from_spec(s); s.loader.exec_module(m)\n"
              "orig = m.correr_tablero\n"
              "n = [0]\n"
              "def falla(d, *a):\n"
              "    if a and a[0] == 'crear':\n"
              "        n[0] += 1\n"
              "        if n[0] == 3:\n"
              "            return 2, 'SIN DATOS -- error de mentira'\n"
              "    return orig(d, *a)\n"
              "m.correr_tablero = falla\n"
              "sys.argv = ['gitlab-tablero.py', '--a-tablero-local', '--raiz', %r, '--issues', %r, '--escribir', '--plan', %r, '--json']\n"
              "sys.exit(m.main())\n" % (SCRIPT, raiz, exp, plan))
    r = subprocess.run([sys.executable, '-I', '-c', codigo], capture_output=True, text=True, encoding='utf-8',
                       errors='replace', timeout=120)
    return r.returncode, r.stdout + r.stderr


def a_tablero(tmp):
    print('== --a-tablero-local')
    raiz = raiz_nueva(tmp, 'tl')
    backlog = os.path.join(raiz, 'cerebro-digital', 'mod', 'backlog')
    exp = guardar_export(tmp, 'tl.json', export_bueno())
    rc, out = correr(['--a-tablero-local', '--raiz', raiz, '--issues', exp])
    caso('por defecto es dry-run: sale 0, dice "crearia" y no escribe nada',
         rc == 0 and 'crearia' in out and not os.path.exists(backlog), out[:800])
    caso('el dry-run no repite descripciones ni tokens', limpio(out))
    caso('el dry-run imprime la huella de la lista mostrada', re.search(r'Huella: [0-9a-f]{12}', out) is not None, out[-600:])
    caso('el dry-run no dice "queda sin padre" de un hijo cuyo padre tambien se importa', 'sin padre' not in out, out[:900])
    d = cargar(correr(['--a-tablero-local', '--raiz', raiz, '--issues', exp, '--json'])[1])
    t4 = [c for c in d.get('crearia', []) if c.get('ref') == 4]
    caso('dry-run --json: el padre de un nuevo es "(nuevo #3)", no 0 ni nada',
         t4 and t4[0].get('padre_local') == '(nuevo #3)', str(t4))
    rc, out = correr(['--a-tablero-local', '--raiz', raiz, '--issues', exp, '--dry-run', '--escribir'])
    caso('--dry-run y --escribir juntos: SIN DATOS (2) y no escribe', rc == 2 and not os.path.exists(backlog), out[:300])
    # el "si": --escribir exige la huella del dry-run
    rc, out = correr(['--a-tablero-local', '--raiz', raiz, '--issues', exp, '--escribir'])
    caso('--escribir sin --plan: FRENA (1) y no escribe', rc == 1 and 'FRENA' in out and not os.path.exists(backlog), out[:400])
    rc, out = correr(['--a-tablero-local', '--raiz', raiz, '--issues', exp, '--escribir', '--plan', '000000000000'])
    caso('--escribir con una huella que no es la del dry-run: FRENA (1) y no escribe',
         rc == 1 and 'FRENA' in out and not os.path.exists(backlog), out[:400])
    otro_exp = guardar_export(tmp, 'tl-otro.json', export_bueno()[:3])
    rc, out = correr(['--a-tablero-local', '--raiz', raiz, '--issues', exp, '--escribir', '--plan', huella(raiz, otro_exp)])
    caso('la huella de otro dry-run (otra lista) no sirve: FRENA (1)', rc == 1 and not os.path.exists(backlog), out[:400])
    # GATE de TABLERO
    h = huella(raiz, exp)
    afuera = os.path.join(tmp, 'otro-lado', 'backlog')
    rc, out = correr(['--a-tablero-local', '--raiz', raiz, '--issues', exp, '--escribir', '--plan', h, '--tablero', afuera])
    caso('--escribir fuera de cerebro-digital/<modulo>/backlog: FRENA (1) y no escribe (GATE de TABLERO)',
         rc == 1 and 'FRENA' in out and not os.path.exists(afuera), out[:400])
    otro_mod = os.path.join(raiz, 'cerebro-digital', 'mod', 'funcional')
    rc, out = correr(['--a-tablero-local', '--raiz', raiz, '--issues', exp, '--escribir', '--plan', h, '--tablero', otro_mod])
    caso('--escribir en otra carpeta del modulo (no backlog/): FRENA (1)', rc == 1 and 'FRENA' in out, out[:400])
    fuera = os.path.join(tmp, 'fuera', 'arquitectura')
    os.makedirs(fuera)
    shutil.copy(os.path.join(raiz, 'cerebro-digital', 'mod', 'arquitectura', 'gitlab-tablero.md'), fuera)
    mapeo_fuera = os.path.join(fuera, 'gitlab-tablero.md')
    for extra in ([], ['--escribir', '--plan', h]):
        rc, out = correr(['--a-tablero-local', '--raiz', raiz, '--issues', exp, '--mapeo', mapeo_fuera] + extra)
        caso('una ficha de mapeo fuera de <raiz>/cerebro-digital/<modulo>/arquitectura/ %s: FRENA (1) y no escribe'
             % ('(escribiendo)' if extra else '(dry-run)'),
             rc == 1 and 'FRENA' in out and not os.path.exists(os.path.join(tmp, 'fuera', 'backlog')), out[:400])
    otro = os.path.join(raiz, 'cerebro-digital', 'otro', 'arquitectura')
    os.makedirs(otro)
    shutil.copy(os.path.join(raiz, 'cerebro-digital', 'mod', 'arquitectura', 'gitlab.md'), otro)
    rc, out = correr(['--a-tablero-local', '--raiz', raiz, '--issues', exp, '--mapeo',
                      os.path.join(raiz, 'cerebro-digital', 'mod', 'arquitectura', 'gitlab-tablero.md'),
                      '--ficha', os.path.join(otro, 'gitlab.md')])
    caso('la ficha de GitLab de otro modulo que el mapeo: FRENA (1)', rc == 1 and 'FRENA' in out, out[:400])
    # lo que no se puede traducir
    sinmapeo = raiz_nueva(tmp, 'tl-sinmapeo', mapeo=False)
    rc, out = correr(['--a-tablero-local', '--raiz', sinmapeo, '--issues', exp, '--escribir', '--plan', h])
    caso('sin mapeo y con --escribir: SIN DATOS (2) y no escribe',
         rc == 2 and not os.path.exists(os.path.join(sinmapeo, 'cerebro-digital', 'mod', 'backlog')), out[:300])
    sindest = raiz_nueva(tmp, 'tl-sindest', destino=False)
    rc, out = correr(['--a-tablero-local', '--raiz', sindest, '--issues', exp, '--escribir', '--plan', h])
    caso('sin destino autorizado y con --escribir: SIN DATOS (2) y no escribe',
         rc == 2 and not os.path.exists(os.path.join(sindest, 'cerebro-digital', 'mod', 'backlog')), out[:300])
    malos = guardar_export(tmp, 'tl-malo.json', export_bueno() + [issue(10, 'Sin tipo', ['reservas'])])
    rc, out = correr(['--a-tablero-local', '--raiz', raiz, '--issues', malos])
    caso('un issue abierto que no se puede traducir: HALLAZGO (1) ya en el dry-run, con el #', rc == 1 and '#10' in out, out[:500])
    rc, out = correr(['--a-tablero-local', '--raiz', raiz, '--issues', malos, '--escribir', '--plan', h])
    caso('... y con --escribir no escribe ninguno (la validacion es antes de escribir)', rc == 1 and not os.path.exists(backlog), out[:500])
    tok = guardar_export(tmp, 'tl-tokt.json', export_bueno() + [issue(19, 'usar glpat-PLANTADOabcdefghijklmnopq', ['tipo::Bug'])])
    rc, out = correr(['--a-tablero-local', '--raiz', raiz, '--issues', tok, '--escribir', '--plan', huella(raiz, tok)])
    caso('un secreto en un titulo: HALLAZGO (1), no escribe y no se repite', rc == 1 and not os.path.exists(backlog) and limpio(out),
         out[:500])
    cerrados = [dict(i, state='closed') for i in export_bueno()]
    rc, out = correr(['--a-tablero-local', '--raiz', raiz, '--issues', guardar_export(tmp, 'tl-cerr.json', cerrados)])
    caso('ningun issue abierto: SIN DATOS (2), no "OK sin nada que hacer"', rc == 2, out[:300])
    res = export_bueno() + [issue(21, 'Tarea resuelta pero abierta', ['tipo::Tarea', 'estado::resuelto'], descripcion='Padre: #3')]
    rc, out = correr(['--a-tablero-local', '--raiz', raiz, '--issues', guardar_export(tmp, 'tl-res.json', res)])
    caso('abierto en GitLab y Resolved por etiqueta: destacado en la vista previa', rc == 0 and 'REVISAR' in out, out[:900])
    # escribir de verdad
    rc, out = escribir_con_plan(raiz, exp)
    its = items_locales(backlog)
    caso('--escribir con la huella: sale 0 y crea los 5 abiertos (el cerrado no se importa)', rc == 0 and len(its) == 5, out[:800])
    por_titulo = dict((i['titulo'], i) for i in its)
    t4 = por_titulo.get('Tarea: endpoint de alta', {})
    t3 = por_titulo.get('Historia: reservar un turno', {})
    caso('tipo, estado y etiqueta traducidos (la Tarea en curso queda Active, con la etiqueta reservas)',
         t4.get('tipo') == 'Tarea' and t4.get('estado') == 'Active' and t4.get('etiqueta') == 'reservas', str(t4))
    caso('el padre queda con el #ID local de la Historia', str(t4.get('padre')) == str(t3.get('id')) and t3.get('id'), '%s %s' % (t4, t3))
    caso('la Historia sin estado queda New', t3.get('estado') == 'New', str(t3))
    caso('no se copia el asignado (es una persona)', not t4.get('asignado'), str(t4))
    # M-100: con columnas propias, el estado canonico del mapeo se traduce por su grupo a la columna del tablero
    raizc = raiz_nueva(tmp, 'tl-cfg')
    backc = os.path.join(raizc, 'cerebro-digital', 'mod', 'backlog')
    os.makedirs(backc)
    escribir(os.path.join(backc, 'tablero.json'), json.dumps({'nombre': '', 'logo': '', 'columnas': [
        {'nombre': 'Por hacer', 'grupo': 'inicial'}, {'nombre': 'Bloqueado', 'grupo': 'en_curso', 'pide_motivo': True},
        {'nombre': 'Haciendo', 'grupo': 'en_curso'}, {'nombre': 'Hecho', 'grupo': 'terminal'}]}))
    rc, out = escribir_con_plan(raizc, exp)
    porc = dict((i['titulo'], i) for i in items_locales(backc))
    caso('M-100: con columnas propias, New -> la inicial (Por hacer) y Active -> la primera en curso sin motivo (Haciendo)',
         rc == 0 and porc.get('Historia: reservar un turno', {}).get('estado') == 'Por hacer' and
         porc.get('Tarea: endpoint de alta', {}).get('estado') == 'Haciendo', out[:600] + str(porc))
    todo = '\n'.join(cuerpos(backlog).values())
    cuerpo = [t for t in cuerpos(backlog).values() if 'endpoint de alta' in t]
    cuerpo = cuerpo[0] if cuerpo else ''
    caso('el cuerpo dice de donde viene (la URL del issue)', '%s/%s/-/issues/4' % (INST, PROY) in cuerpo, cuerpo[:400])
    caso('el milestone pasa como iteracion', 'iteracion: Sprint 4' in cuerpo, cuerpo[:400])
    caso('la descripcion del issue NO se copia al backlog versionado (datos de personas)',
         'DESCRIPCION-PLANTADA' not in todo and 'Criterios' not in todo and 'dev-uno' not in todo, cuerpo[:400])
    caso('la salida avisa que la descripcion no se copia', 'descripcion' in out.lower(), out[-500:])
    rc, out = escribir_con_plan(raiz, exp)
    d = cargar(out)
    caso('idempotente: la segunda vez no crea nada y dice cuales ya estaban',
         rc == 0 and len(items_locales(backlog)) == 5 and len(d.get('ya_estaban', [])) == 5 and not d.get('creados'), out[:500])
    # deduplicacion: una tarjeta hecha a mano con el mismo titulo es candidata, y ante la duda es duplicado
    subprocess.run([sys.executable, '-I', TABLERO_LOCAL, '--tablero', backlog, 'crear', '--tipo', 'Tarea', '--titulo',
                    'Tarea: revisar permisos'], capture_output=True, timeout=60)
    dup = guardar_export(tmp, 'tl-dup.json', export_bueno() + [issue(40, 'Tarea: revisar permisos', ['tipo::Tarea'],
                                                                     descripcion='Padre: #3')])
    rc, out = correr(['--a-tablero-local', '--raiz', raiz, '--issues', dup, '--json'])
    d = cargar(out)
    c40 = [c for c in d.get('crearia', []) if c.get('ref') == 40]
    caso('dedup: el dry-run marca la tarjeta local con el mismo titulo como candidata', c40 and c40[0].get('candidatos') == [6],
         str(c40))
    rc, out = correr(['--a-tablero-local', '--raiz', raiz, '--issues', dup, '--escribir', '--plan', d.get('huella', '')])
    caso('dedup: con un candidato, --escribir FRENA (1) y no crea (ante la duda, es duplicado)',
         rc == 1 and 'FRENA' in out and len(items_locales(backlog)) == 6, out[:500])
    # idempotencia no falseable: una linea "Origen" en una tarjeta hecha a mano no cuenta
    with open(os.path.join(backlog, '0099-a-mano.md'), 'w', encoding='utf-8', newline='\n') as hh:
        hh.write('---\nid: 99\ntipo: Tarea\nestado: New\ntitulo: "A mano"\n---\n# A mano\n\nnota\n\n**Origen (GitLab):** %s/%s/-/issues/50\n'
                 % (INST, PROY))
    nuevo = guardar_export(tmp, 'tl-50.json', export_bueno() + [issue(50, 'Tarea cincuenta', ['tipo::Tarea'], descripcion='Padre: #3')])
    rc, out = escribir_con_plan(raiz, nuevo)
    caso('una linea "Origen (GitLab)" escrita a mano no hace pasar un issue por importado: se crea',
         rc == 0 and 'Tarea cincuenta' in [i['titulo'] for i in items_locales(backlog)], out[:600])
    # campos con saltos de linea: no inyectan metadatos en la tarjeta
    iny = guardar_export(tmp, 'tl-iny.json', export_bueno() + [
        issue(60, 'Titulo\nestado: Closed\nasignado: otro', ['tipo::Tarea', 'reservas\nestado: Closed'],
              descripcion='Padre: #3', milestone='Sprint\r\npadre: 1')])
    rc, out = escribir_con_plan(raiz, iny)
    t60 = [i for i in items_locales(backlog) if i['titulo'].startswith('Titulo')]
    caso('saltos de linea en titulo, etiqueta o milestone: se aplanan y la tarjeta queda New, sin asignado ni padre inyectado',
         rc == 0 and t60 and t60[0]['estado'] == 'New' and not t60[0].get('asignado') and '\n' not in t60[0]['titulo']
         and str(t60[0].get('padre')) != '1', str(t60) + out[:300])
    # escritura parcial: HALLAZGO con la lista de lo escrito
    raiz2 = raiz_nueva(tmp, 'tl-parcial')
    rc, out = falla_a_mitad(raiz2, exp, huella(raiz2, exp))
    d = cargar(out)
    caso('una escritura que falla a mitad: HALLAZGO (1) con la lista de lo ya escrito',
         rc == 1 and d.get('estado') == 'HALLAZGO' and len(d.get('creados', [])) == 2, out[:600])


def mapeo_real(tmp):
    print('== la ficha de mapeo del template, completada')
    raiz = os.path.join(tmp, 'real')
    arq = os.path.join(raiz, 'cerebro-digital', 'mod', 'arquitectura')
    os.makedirs(arq)
    raiz_nueva(tmp, 'real-aux')
    shutil.copy(os.path.join(tmp, 'real-aux', 'cerebro-digital', 'mod', 'arquitectura', 'gitlab.md'), arq)
    with open(FICHA_MAPEO, encoding='utf-8') as h:
        lineas = h.read().split('\n')
    tipos = ['| `tipo::%s` | %s |' % (t, t) for t in ('Epica', 'Feature', 'Historia', 'Tarea', 'Bug')]
    res = []
    for l in lineas:
        if l.startswith('| `<tipo::'):
            res += tipos
        elif l.startswith('| `<estado::'):
            res += ['| `estado::en-curso` | Active |', '| `estado::resuelto` | Resolved |', '| `estado::descartado` | Removed |']
        elif l.startswith('| Fuente del padre |'):
            res.append('| Fuente del padre | `descripcion` |')
        elif l.startswith('| Sprint |'):
            res.append('| Sprint | `milestone` |')
        elif l.startswith('| Tipos nativos |'):
            res.append('| Tipos nativos | `no` |')
        else:
            res.append(l)
    escribir(os.path.join(arq, 'gitlab-tablero.md'), '\n'.join(res))
    rc, out = correr(['--auditar', '--raiz', raiz, '--issues', guardar_export(tmp, 'real.json', export_bueno()), '--json'])
    e = estados(out)
    caso('la ficha real completada se lee bien: la segunda tabla de Ajustes no pisa los valores (OK 0)',
         rc == 0 and e.get('sin-padre') == 'OK' and e.get('congeladas') == 'AVISO', str(e) + out[:300])


def main():
    tmp = tempfile.mkdtemp(prefix='probar-gitlab-tablero-')
    try:
        estaticos()
        if os.path.isfile(SCRIPT):
            sin_datos(tmp)
            auditar(tmp)
            a_tablero(tmp)
            mapeo_real(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    fallas = [n for n, ok, _ in CASOS if not ok]
    print()
    print('%s -- %d casos, %d fallas' % ('OK' if not fallas else 'FALLA', len(CASOS), len(fallas)))
    return 1 if fallas else 0


if __name__ == '__main__':
    sys.exit(main())
