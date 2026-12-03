#!/usr/bin/env python3
"""La configuracion de GitLab como codigo: compara lo DECLARADO (un archivo versionado del proyecto) con lo que la
plataforma TIENE (un export guardado) y reporta la deriva. SOLO LECTURA de archivos: nunca corrige.

    python -I bin/gitlab-como-codigo.py --export <carpeta|archivo.json> [--declarado <gitlab-config.md>] [--json]
    --declarado: por defecto, la unica cerebro-digital/*/arquitectura/gitlab-config.md.
    --export: la carpeta de respuestas guardadas de la API (la misma convencion que bin/auditar-gitlab.py --desde:
              <clave>.json) o un solo JSON con esas claves:

    clave                   de donde sale (API REST v4, GET; la guarda una persona)
    proyecto                /projects/:id                       (path_with_namespace, web_url y los ajustes)
    aprobaciones            /projects/:id/approvals             (Premium)
    ramas_protegidas        /projects/:id/protected_branches?per_page=100
    tags_protegidos         /projects/:id/protected_tags?per_page=100
    reglas_de_aprobacion    /projects/:id/approval_rules?per_page=100              (Premium)
    ambientes_protegidos    /projects/:id/protected_environments?per_page=100      (Premium)
    variables               /projects/:id/variables?per_page=100  (trae value: mejor guardarlo sin ese campo)

Tres estados, nunca dos:  0 = OK   1 = HALLAZGO   2 = SIN DATOS

POR QUE EXISTE. La proteccion de GitLab (ramas y tags protegidos, aprobaciones, ambientes protegidos, variables
protegidas y enmascaradas) se configura a mano en la interfaz, y se va corriendo: alguien la afloja para un apuro y
no la vuelve a poner. bin/auditar-gitlab.py mide si la configuracion es buena en general; este script mide si es
LA QUE EL PROYECTO DECIDIO, escrita y versionada (arquitectura/gitlab-config.md), y lo dice siempre igual.

QUE HACE. Lee las tablas del archivo declarativo (Destino, Ajustes del proyecto, Ramas protegidas, Tags protegidos,
Reglas de aprobacion, Ambientes protegidos, Variables) y el export, con lista blanca de campos. Antes de comparar
verifica que el export sea del proyecto declarado. Cada diferencia es HALLAZGO, en los dos sentidos: lo declarado
que la plataforma no tiene (o tiene distinto) y lo protegido en la plataforma que no esta declarado. Un valor de
variable, una celda NOMBRE=valor, un atributo con nombre de secreto o algo con forma de token en el archivo
declarativo es HALLAZGO: ahi no se guardan secretos. Un export que trae valores de variables es AVISO (borrarlo).

QUE NO HACE. No pide nada a GitLab ni lee el token: no tiene codigo de red. No corrige la deriva (tocar la
proteccion es N3, GATE de DESPLIEGUE: el cambio exacto lo aplica una persona). No imprime nunca un valor de variable
ni de token, ni del archivo ni del export. No dice si lo declarado es bueno (eso es bin/auditar-gitlab.py). Una
seccion sin filas no se compara, y lo dice. Solo biblioteca estandar. ASCII puro.
"""

import argparse
import glob
import json
import os
import re
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
from auditoria import secretos  # noqa: E402  el mismo criterio de secreto que auditar-diff.py y auditar-gitlab.py
from operacion import inventario  # noqa: E402  el mismo lector de tablas del Cerebro que el GATE de SERVIDOR

OK, HALLAZGO, SIN_DATOS = 0, 1, 2
E_OK, E_HALL, E_SD, E_AVISO = 'OK', 'HALLAZGO', 'SIN DATOS', 'AVISO'
RAIZ = os.path.dirname(AQUI)
RAYAS = inventario.RAYAS + ' '
plano, celdas, es_separador = inventario.plano, inventario.celdas, inventario.es_separador


def limpio(c):
    """Sin backticks ni negritas, pero con el asterisco: release/* y v* son nombres, y * es el ambiente de todos."""
    return c.replace('**', '').replace('`', '').strip()

CLAVES = ('proyecto', 'aprobaciones', 'ramas_protegidas', 'tags_protegidos', 'reglas_de_aprobacion',
          'ambientes_protegidos', 'variables')
NIVELES = ('access_level', 'user_id', 'group_id', 'deploy_key_id')
# Lista blanca: de cada respuesta entra solo esto (el valor de una variable, los tokens y los nombres de personas no).
LISTA_BLANCA = {
    'proyecto': ('path_with_namespace', 'web_url', 'default_branch', 'visibility', 'only_allow_merge_if_pipeline_succeeds',
                 'only_allow_merge_if_all_discussions_are_resolved', 'autoclose_referenced_issues',
                 'remove_source_branch_after_merge', 'merge_method', 'squash_option', 'ci_separated_caches',
                 'ci_forward_deployment_enabled', 'ci_allow_fork_pipelines_to_run_in_parent_project',
                 'ci_pipeline_variables_minimum_override_role', 'restrict_user_defined_variables',
                 'ci_push_repository_for_job_token_allowed', 'shared_runners_enabled'),
    'aprobaciones': ('merge_requests_author_approval', 'merge_requests_disable_committers_approval'),
    'ramas_protegidas': ('name', 'allow_force_push', 'code_owner_approval_required', ('push_access_levels', NIVELES),
                         ('merge_access_levels', NIVELES)),
    'tags_protegidos': ('name', ('create_access_levels', NIVELES)),
    'reglas_de_aprobacion': ('name', 'rule_type', 'approvals_required'),
    'ambientes_protegidos': ('name', 'required_approval_count', ('deploy_access_levels', NIVELES),
                             ('approval_rules', ('required_approvals',))),
    'variables': ('key', 'protected', 'masked', 'environment_scope'),
}
AJUSTES_PROYECTO = tuple(x for x in LISTA_BLANCA['proyecto'] if x not in ('path_with_namespace', 'web_url'))
AJUSTES_APROBACION = LISTA_BLANCA['aprobaciones']
ROLES = {'no one': 0, 'nadie': 0, 'ninguno': 0, 'developers': 30, 'developer': 30, 'maintainers': 40, 'maintainer': 40,
         'owners': 50, 'owner': 50, 'admins': 60, 'admin': 60, 'administrador': 60, 'administradores': 60}
NOMBRE_VARIABLE = re.compile(r'^[A-Za-z_][A-Za-z0-9_]*$')
PAGINAS = (20, 100)      # per_page por defecto y maximo de la API: una lista de ese tamanio justo puede estar cortada
NOMBRE_ROL = {0: 'No one', 30: 'Developers', 40: 'Maintainers', 50: 'Owners', 60: 'Admins'}
SECCIONES = (('ajustes del proyecto', 'Ajustes del proyecto'), ('ramas protegidas', 'Ramas protegidas'),
             ('tags protegidos', 'Tags protegidos'), ('reglas de aprobacion', 'Reglas de aprobacion'),
             ('ambientes protegidos', 'Ambientes protegidos'), ('variables', 'Variables'))
NO_MIRA = ('si lo declarado es una buena configuracion (bin/auditar-gitlab.py proyecto)',
           'lo que no esta en las tablas: CODEOWNERS, push rules, job token, runners, deploy keys',
           'quien es cada usuario, grupo o deploy key con acceso directo (se lista como deriva y lo mira una persona)',
           'los valores de las variables: no los lee nunca',
           'si el export esta al dia: es una foto, de cuando lo guardo una persona')


# ---------------------------------------------------------------- el archivo declarativo

def es_molde(*cs):
    crudo = ''.join(cs)
    return '<' in crudo or '>' in crudo or not crudo.strip(RAYAS)


def vacia(c):
    return not c.strip(RAYAS)


def leer_texto(ruta):
    with open(ruta, 'rb') as h:
        return h.read().decode('utf-8', errors='replace').replace('\r\n', '\n').lstrip(inventario.BOM)


def tablas(texto):
    """{seccion plana: (encabezado plano, [filas con las celdas limpias], [lineas])} de la primera tabla de cada seccion."""
    res, seccion = {}, ''
    lineas = texto.split('\n')
    i = 0
    while i < len(lineas):
        l = lineas[i]
        if l.startswith('#'):
            seccion = plano(l.lstrip('#'))
        f = celdas(l)
        if f is not None and i + 1 < len(lineas) and es_separador(celdas(lineas[i + 1]) or []):
            filas, nums, j = [], [], i + 2
            while j < len(lineas) and celdas(lineas[j]) is not None:
                filas.append([limpio(c) for c in celdas(lineas[j])])
                nums.append(j + 1)
                j += 1
            if seccion not in res:
                res[seccion] = ([plano(c) for c in f], filas, nums)
            i = j
            continue
        i += 1
    return res


def columna(enc, *prefijos):
    for j, e in enumerate(enc):
        if any(e.startswith(p) for p in prefijos):
            return j
    return None


def celda(fila, j):
    return fila[j] if j is not None and j < len(fila) else ''


def filas_de(t, clave):
    """Las filas cargadas (no molde) de la seccion: [(fila, numero de linea)]."""
    if clave not in t:
        return []
    _, filas, nums = t[clave]
    return [(f, n) for f, n in zip(filas, nums) if f and not es_molde(f[0])]


def ubicar(raiz, declarado):
    if declarado:
        return (declarado, '') if os.path.isfile(declarado) else (None, 'no existe el archivo declarativo %s' % declarado)
    rutas = sorted(r for r in glob.glob(os.path.join(raiz, 'cerebro-digital', '*', 'arquitectura', 'gitlab-config.md'))
                   if os.path.basename(os.path.dirname(os.path.dirname(r))) != 'configuracion-ia')
    if not rutas:
        return None, 'ningun modulo de cerebro-digital/ tiene arquitectura/gitlab-config.md (lo declarado)'
    if len(rutas) > 1:
        return None, 'hay %d archivos gitlab-config.md: hay que decir cual (--declarado)' % len(rutas)
    return rutas[0], ''


# ---------------------------------------------------------------- el export

def filtrar(obj, spec):
    if isinstance(obj, list):
        return [filtrar(x, spec) for x in obj if isinstance(x, dict)]
    if not isinstance(obj, dict):
        return None
    res = {}
    for s in spec:
        if isinstance(s, tuple):
            if s[0] in obj:
                v = obj[s[0]]
                res[s[0]] = filtrar(v, s[1]) if isinstance(v, (dict, list)) else None
        elif s in obj:
            v = obj[s]
            res[s] = v if (v is None or isinstance(v, (str, int, float, bool))) else None
    return res


def leer_export(ruta):
    """(datos filtrados {clave: valor o None si no vino}, trae_valores, motivo)."""
    if not ruta or not os.path.exists(ruta):
        return None, False, 'no existe el export %s' % (ruta or '(falta --export)')
    crudo = {}
    if os.path.isdir(ruta):
        for k in CLAVES:
            p = os.path.join(ruta, k + '.json')
            if os.path.isfile(p):
                try:
                    crudo[k] = json.loads(leer_texto(p))
                except ValueError:
                    return None, False, '%s no es un JSON valido' % p
    else:
        try:
            d = json.loads(leer_texto(ruta))
        except ValueError:
            return None, False, '%s no es un JSON valido' % ruta
        if not isinstance(d, dict):
            return None, False, '%s no es un objeto con las claves del export (%s)' % (ruta, ', '.join(CLAVES))
        crudo = dict((k, d[k]) for k in CLAVES if k in d)
    if not isinstance(crudo.get('proyecto'), dict):
        return None, False, 'el export no trae el proyecto (proyecto.json): no se sabe de que proyecto es'
    vars_ = crudo.get('variables')
    trae_valores = isinstance(vars_, list) and any(isinstance(v, dict) and v.get('value') not in (None, '') for v in vars_)
    datos = {}
    for k in CLAVES:
        v = crudo.get(k)
        tipo = dict if k in ('proyecto', 'aprobaciones') else list
        datos[k] = filtrar(v, LISTA_BLANCA[k]) if isinstance(v, tipo) else None
    datos['_paginadas'] = [k for k in CLAVES if isinstance(crudo.get(k), list) and len(crudo[k]) in PAGINAS]
    return datos, trae_valores, ''


# ---------------------------------------------------------------- comparar

class Informe(object):
    def __init__(self):
        self.chequeos = []

    def anotar(self, cid, estado, detalle):
        # todo identificador y detalle pasa por tapar: un nombre de rama o de variable puede traer un token pegado
        self.chequeos.append({'id': secretos.tapar(cid), 'estado': estado, 'detalle': secretos.tapar(detalle)})


def booleano(texto):
    p = plano(texto)
    if p in ('si', 'true', 'yes'):
        return True
    if p in ('no', 'false'):
        return False
    return None


def roles_de(texto):
    """(conjunto de niveles, palabras que no se entienden)."""
    niveles, raras = set(), []
    for parte in re.split(r'[,;/]| y ', texto):
        p = plano(parte)
        if not p:
            continue
        if p in ROLES:
            niveles.add(ROLES[p])
        else:
            raras.append(parte.strip())
    return niveles, raras


def roles_reales(obj, campo):
    """(niveles por rol, accesos que no son por rol: 'usuario 5', ...)."""
    niveles, otros = set(), []
    for x in obj.get(campo) or []:
        if isinstance(x.get('access_level'), int):
            niveles.add(x['access_level'])
            continue
        for clave, nombre in (('user_id', 'usuario'), ('group_id', 'grupo'), ('deploy_key_id', 'deploy key')):
            if isinstance(x.get(clave), int):
                otros.append('%s %d' % (nombre, x[clave]))
                break
        else:
            otros.append('un acceso sin rol ni id')
    return niveles, otros


def nombres(niveles):
    return ', '.join(NOMBRE_ROL.get(n, str(n)) for n in sorted(niveles)) or 'nadie'


def comparar_roles(diferencias, etiqueta, declarado, obj, campo):
    if vacia(declarado):
        return
    quiere, raras = roles_de(declarado)
    if raras:
        diferencias.append('%s: rol que no se entiende en lo declarado (%s)' % (etiqueta, ', '.join(raras)))
        return
    tiene, otros = roles_reales(obj, campo)
    if tiene != quiere:
        diferencias.append('%s: declarado %s, la plataforma tiene %s' % (etiqueta, nombres(quiere), nombres(tiene)))
    if otros:
        diferencias.append('%s: accesos que no son por rol (no declarables): %s' % (etiqueta, ', '.join(otros[:10])))


def comparar_bool(diferencias, etiqueta, declarado, real):
    if vacia(declarado):
        return
    quiere = booleano(declarado)
    if quiere is None:
        diferencias.append('%s: "%s" no es si o no' % (etiqueta, declarado))
    elif not isinstance(real, bool):
        diferencias.append('%s: %s' % (etiqueta, NO_TRAE))
    elif quiere != real:
        diferencias.append('%s: declarado %s, la plataforma tiene %s' % (etiqueta, 'si' if quiere else 'no', 'si' if real else 'no'))


def comparar_int(diferencias, etiqueta, declarado, real):
    if vacia(declarado):
        return
    if not declarado.strip().isdigit():
        diferencias.append('%s: "%s" no es un numero' % (etiqueta, declarado))
    elif real != int(declarado):
        diferencias.append('%s: declarado %s, la plataforma tiene %s' % (etiqueta, declarado, real))


NO_TRAE = 'el export no lo trae'


def anotar_diferencias(inf, cid, dif, bien):
    """HALLAZGO si hay una diferencia; SIN DATOS si lo unico que pasa es que el export no trae un campo; si no, OK."""
    if any(not d.endswith(NO_TRAE) for d in dif):
        inf.anotar(cid, E_HALL, '; '.join(dif))
    elif dif:
        inf.anotar(cid, E_SD, '; '.join(dif) + ' (el plan no lo da, o la version no lo devuelve)')
    else:
        inf.anotar(cid, E_OK, bien)


def seccion_por_nombre(inf, t, clave, titulo, real, prefijo, comparar, no_declarado):
    """Compara una tabla de objetos con nombre (ramas, tags, reglas, ambientes) contra la lista del export."""
    filas = filas_de(t, clave)
    if not filas:
        no_declarado.append(titulo)
        return
    enc = t[clave][0]
    if real is None:
        for f, _ in filas:
            inf.anotar('%s:%s' % (prefijo, f[0]), E_SD, 'el export no trae %s (el plan no lo da, o la API respondio un '
                       'error): no se puede comparar' % titulo.lower())
        return
    por_nombre = dict((r.get('name'), r) for r in real if isinstance(r.get('name'), str))
    declarados = set()
    for f, _ in filas:
        nombre = f[0]
        declarados.add(nombre)
        r = por_nombre.get(nombre)
        if r is None:
            inf.anotar('%s:%s' % (prefijo, nombre), E_HALL, 'declarado y la plataforma no lo tiene (%s)' % titulo.lower())
            continue
        dif = []
        comparar(dif, enc, f, r)
        anotar_diferencias(inf, '%s:%s' % (prefijo, nombre), dif, 'coincide con lo declarado')
    for nombre in sorted(n for n in por_nombre if n not in declarados):
        inf.anotar('%s:%s' % (prefijo, nombre), E_HALL, 'la plataforma lo tiene y no esta declarado (%s): o se declara, '
                   'o lo saca una persona' % titulo.lower())


def comparar_rama(dif, enc, f, r):
    comparar_roles(dif, 'empujan', celda(f, columna(enc, 'empujan', 'push')), r, 'push_access_levels')
    comparar_roles(dif, 'mergean', celda(f, columna(enc, 'mergean', 'merge')), r, 'merge_access_levels')
    comparar_bool(dif, 'force push', celda(f, columna(enc, 'force')), r.get('allow_force_push'))
    comparar_bool(dif, 'CODEOWNERS', celda(f, columna(enc, 'codeowners')), r.get('code_owner_approval_required'))


def comparar_tag(dif, enc, f, r):
    comparar_roles(dif, 'crean', celda(f, columna(enc, 'crean', 'create')), r, 'create_access_levels')


def comparar_regla(dif, enc, f, r):
    comparar_int(dif, 'aprobaciones requeridas', celda(f, columna(enc, 'aprobaciones')), r.get('approvals_required'))


def comparar_ambiente(dif, enc, f, r):
    comparar_roles(dif, 'despliegan', celda(f, columna(enc, 'despliegan', 'deploy')), r, 'deploy_access_levels')
    reglas = [x.get('required_approvals') for x in r.get('approval_rules') or [] if isinstance(x.get('required_approvals'), int)]
    cuenta = r.get('required_approval_count')
    declarado = celda(f, columna(enc, 'aprobaciones'))
    if not isinstance(cuenta, int) and not reglas:
        if not vacia(declarado):
            dif.append('aprobaciones requeridas: %s' % NO_TRAE)
        return
    comparar_int(dif, 'aprobaciones requeridas', declarado, max([cuenta if isinstance(cuenta, int) else 0] + reglas))


def valores_en_declarativo(inf, texto, t):
    problemas = []
    for n, linea in enumerate(texto.split('\n'), 1):
        for nombre, _, _ in secretos.formatos(linea):
            problemas.append('linea %d: %s' % (n, nombre))
    if 'variables' in t:
        enc, filas, nums = t['variables']
        for j, e in enumerate(enc):
            if e.startswith('valor') or e.startswith('value'):
                cargadas = [num for f, num in zip(filas, nums) if j < len(f) and not vacia(f[j]) and not es_molde(f[j])]
                problemas.append('la tabla Variables tiene una columna de valores' +
                                 (' (con valores en las lineas %s)' % ', '.join(str(x) for x in cargadas) if cargadas else ''))
        for f, num in zip(filas, nums):
            if f and '=' in f[0]:
                problemas.append('linea %d: la celda de la variable trae NOMBRE=valor' % num)
    for f, num in filas_de(t, 'ajustes del proyecto'):
        if secretos.sensible(f[0]):
            problemas.append('linea %d: el ajuste %s guarda un secreto y no se declara' % (num, f[0]))
    if problemas:
        inf.anotar('valores-en-declarativo', E_HALL, '; '.join(problemas[:10]) + ' (el valor no se muestra; si es real, '
                   'se revoca: borrarlo del archivo no alcanza, queda en la historia de git)')
    else:
        inf.anotar('valores-en-declarativo', E_OK, 'sin valores de variables ni tokens en lo declarado')


def comparar_ajustes(inf, t, real, no_declarado):
    filas = filas_de(t, 'ajustes del proyecto')
    if not filas:
        no_declarado.append('Ajustes del proyecto')
        return
    for f, _ in filas:
        nombre, valor = f[0], celda(f, 1)
        cid = 'ajuste:%s' % nombre
        if secretos.sensible(nombre):
            inf.anotar(cid, E_HALL, 'un atributo que guarda un secreto no se declara ni se compara')
            continue
        if vacia(valor):
            continue
        if nombre in AJUSTES_PROYECTO:
            fuente = real['proyecto']
        elif nombre in AJUSTES_APROBACION:
            fuente = real['aprobaciones']
            if fuente is None:
                inf.anotar(cid, E_SD, 'el export no trae las aprobaciones (aprobaciones.json; el plan no lo da, o la API '
                           'respondio un error)')
                continue
        else:
            inf.anotar(cid, E_HALL, 'atributo que este script no conoce (mal escrito?): los que conoce estan en la ficha')
            continue
        if nombre not in fuente:
            inf.anotar(cid, E_SD, 'el export no trae %s (version anterior, o el token no lo ve)' % nombre)
            continue
        tiene = fuente[nombre]
        quiere = booleano(valor)
        if isinstance(tiene, bool):
            igual = quiere is not None and quiere == tiene
            tiene_txt = 'true' if tiene else 'false'
        else:
            igual = str(tiene) == valor
            tiene_txt = str(tiene)
        if igual:
            inf.anotar(cid, E_OK, 'coincide: %s' % valor)
        else:
            inf.anotar(cid, E_HALL, 'declarado %s, la plataforma tiene %s' % (valor, tiene_txt))


def comparar_variables(inf, t, real, no_declarado):
    filas = filas_de(t, 'variables')
    if not filas:
        no_declarado.append('Variables')
        return
    enc = t['variables'][0]
    jp, jm, ja = columna(enc, 'protegida', 'protected'), columna(enc, 'enmascarada', 'masked'), columna(enc, 'ambiente', 'environment')
    if real is None:
        for f, _ in filas:
            inf.anotar('variable:%s' % f[0].split('=', 1)[0].strip(), E_SD, 'el export no trae las variables (variables.json)')
        return
    usadas = set()
    for f, num in filas:
        nombre = f[0].split('=', 1)[0].strip()      # NOMBRE=valor ya es HALLAZGO aparte: aca no se repite el valor
        if not NOMBRE_VARIABLE.match(nombre):
            inf.anotar('variable:(linea %d)' % num, E_HALL, 'el nombre de la variable no es un nombre valido '
                       '([A-Za-z_][A-Za-z0-9_]*): no se repite, puede traer un valor pegado')
            continue
        ambiente = celda(f, ja)
        candidatas = [(n, v) for n, v in enumerate(real) if v.get('key') == nombre and
                      (vacia(ambiente) or v.get('environment_scope') == ambiente)]
        cid = 'variable:%s' % nombre
        if not candidatas:
            inf.anotar(cid, E_HALL, 'declarada y la plataforma no la tiene' + ('' if vacia(ambiente) else ' (ambiente %s)' % ambiente))
            continue
        if len(candidatas) > 1:
            inf.anotar(cid, E_SD, 'la plataforma la tiene en %d ambientes: declarar la columna Ambiente' % len(candidatas))
            usadas.update(n for n, _ in candidatas)
            continue
        n, v = candidatas[0]
        usadas.add(n)
        dif = []
        comparar_bool(dif, 'protegida', celda(f, jp), v.get('protected'))
        comparar_bool(dif, 'enmascarada', celda(f, jm), v.get('masked'))
        anotar_diferencias(inf, cid, dif, 'coincide con lo declarado')
    for n, v in enumerate(real):
        if n not in usadas and isinstance(v.get('key'), str):
            inf.anotar('variable:%s' % v['key'], E_HALL, 'la plataforma la tiene (ambiente %s) y no esta declarada'
                       % v.get('environment_scope', '?'))


def estado_final(chequeos):
    est = [c['estado'] for c in chequeos]
    if E_HALL in est:
        return HALLAZGO
    if E_SD in est or E_OK not in est:
        return SIN_DATOS
    return OK


def imprimir(a, d, lineas, codigo):
    if a.json:
        print(json.dumps(d, ensure_ascii=True, indent=1))
    else:
        print('\n'.join(lineas))
    return codigo


def cortar(a, motivo):
    return imprimir(a, {'estado': 'SIN DATOS', 'motivo': motivo, 'chequeos': [], 'no_mira': list(NO_MIRA)},
                    ['GITLAB COMO CODIGO -- SIN DATOS', '  SIN DATOS: %s' % motivo,
                     '  Lo que este script NO mira: ' + '; '.join(NO_MIRA) + '.'], SIN_DATOS)


def main():
    ap = argparse.ArgumentParser(description='Compara la configuracion de GitLab declarada con un export de la real.')
    ap.add_argument('--declarado', default='')
    ap.add_argument('--export', default='')
    ap.add_argument('--raiz', default=RAIZ)
    ap.add_argument('--json', action='store_true')
    a = ap.parse_args()
    ruta, motivo = ubicar(os.path.abspath(a.raiz), a.declarado)
    if not ruta:
        return cortar(a, motivo)
    texto = leer_texto(ruta)
    t = tablas(texto)
    if not any(filas_de(t, clave) for clave, _ in SECCIONES):
        return cortar(a, 'el archivo declarativo %s no tiene ninguna fila cargada (solo el molde): no hay nada que '
                         'comparar' % ruta)
    destino = filas_de(t, 'destino')
    if not destino:
        return cortar(a, 'el archivo declarativo no tiene la tabla Destino cargada (Instancia y Ruta del proyecto): no se '
                         'sabe contra que proyecto comparar')
    enc = t['destino'][0]
    inst = celda(destino[0][0], columna(enc, 'instancia')).rstrip('/')
    ruta_p = celda(destino[0][0], columna(enc, 'ruta')).strip('/')
    real, trae_valores, motivo = leer_export(a.export)
    if real is None:
        return cortar(a, motivo)
    tiene = real['proyecto'].get('path_with_namespace')
    if not isinstance(tiene, str) or not tiene:
        return cortar(a, 'el export no dice de que proyecto es (path_with_namespace): no se compara')
    url = real['proyecto'].get('web_url') or ''
    if tiene != ruta_p or (url and inst and not url.startswith(inst + '/')):
        return cortar(a, 'el export es de otro proyecto (%s) y lo declarado es %s %s: no se compara' % (tiene, inst, ruta_p))

    inf, no_declarado = Informe(), []
    valores_en_declarativo(inf, texto, t)
    if trae_valores:
        inf.anotar('export-con-valores', E_AVISO, 'el export trae valores de variables (no se leyeron ni se muestran): '
                   'borrarlo del disco, o exportar sin el campo value')
    if real['_paginadas']:
        inf.anotar('export-paginado', E_AVISO, '%s: %s elementos justos, el tamanio de una pagina de la API (20 o 100): '
                   'puede faltar el resto (mirar X-Next-Page al exportar, o per_page=100 y todas las paginas)' % (
                       ', '.join(real['_paginadas']), '/'.join(str(len(real[k] or [])) for k in real['_paginadas'])))
    comparar_ajustes(inf, t, real, no_declarado)
    seccion_por_nombre(inf, t, 'ramas protegidas', 'Ramas protegidas', real['ramas_protegidas'], 'rama', comparar_rama, no_declarado)
    seccion_por_nombre(inf, t, 'tags protegidos', 'Tags protegidos', real['tags_protegidos'], 'tag', comparar_tag, no_declarado)
    seccion_por_nombre(inf, t, 'reglas de aprobacion', 'Reglas de aprobacion', real['reglas_de_aprobacion'], 'regla',
                       comparar_regla, no_declarado)
    seccion_por_nombre(inf, t, 'ambientes protegidos', 'Ambientes protegidos', real['ambientes_protegidos'], 'ambiente',
                       comparar_ambiente, no_declarado)
    comparar_variables(inf, t, real['variables'], no_declarado)

    codigo = estado_final(inf.chequeos)
    nombre = {OK: 'OK', HALLAZGO: 'HALLAZGO', SIN_DATOS: 'SIN DATOS'}[codigo]
    deriva = [c for c in inf.chequeos if c['estado'] == E_HALL]
    cuenta = dict((e, sum(1 for c in inf.chequeos if c['estado'] == e)) for e in (E_OK, E_HALL, E_SD, E_AVISO))
    lineas = ['GITLAB COMO CODIGO -- %s' % nombre,
              '  Declarado: %s  (%s %s)' % (ruta, inst, ruta_p), '  Export: %s' % a.export]
    lineas += ['  %-10s %-36s %s' % (c['estado'], c['id'], c['detalle']) for c in inf.chequeos]
    if no_declarado:
        lineas.append('  No declarado (no se compara): ' + ', '.join(no_declarado))
    lineas.append('  Resumen: %d OK, %d HALLAZGO (deriva), %d SIN DATOS, %d AVISO' % (
        cuenta[E_OK], cuenta[E_HALL], cuenta[E_SD], cuenta[E_AVISO]))
    if deriva:
        lineas.append('  La deriva no la corrige la IA: cada una va como CAMBIO exacto (molde de gestion-de-gitlab) y la '
                      'aplica una persona; o se actualiza lo declarado, con su "si".')
    lineas.append('  Lo que este script NO mira: ' + '; '.join(NO_MIRA) + '.')
    return imprimir(a, {'estado': nombre, 'declarado': ruta, 'destino': {'instancia': inst, 'ruta': ruta_p}, 'export': a.export,
                        'chequeos': inf.chequeos, 'deriva': [c['id'] for c in deriva], 'no_declarado': no_declarado,
                        'cuenta': cuenta, 'no_mira': list(NO_MIRA)}, lineas, codigo)


if __name__ == '__main__':
    try:
        if hasattr(sys.stdout, 'reconfigure'):
            sys.stdout.reconfigure(errors='replace')
        sys.exit(main())
    except Exception as e:
        print('SIN DATOS -- error del script: %s: %s' % (type(e).__name__, e))
        sys.exit(SIN_DATOS)
