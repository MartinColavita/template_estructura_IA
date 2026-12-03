#!/usr/bin/env python3
"""Prueba de bin/gitlab-como-codigo.py sin red: archivos declarativos y exports de la configuracion de mentira.
Se corre:  python -B bin/probar-gitlab-como-codigo.py   -> OK o FALLA, con el detalle de cada caso."""

import copy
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
SCRIPT = os.path.join(AQUI, 'gitlab-como-codigo.py')
INST = 'https://gitlab.example.com'
RUTA = 'grupo-a/app'
SI = 's' + chr(0xED)
# lo que se planta y no puede aparecer nunca en la salida
PLANTADOS = ('VALOR-PLANTADO', 'glpat-PLANTADOabcdefghijklmnopq', 'RUNNERS-TOKEN-PLANTADO', 'OTRO-VALOR-PLANTADO')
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


# ---------------------------------------------------------------- fixtures

def secciones_buenas():
    return {
        'Destino': (('Instancia', 'Ruta del proyecto'), [('`%s`' % INST, '`%s`' % RUTA)]),
        'Ajustes del proyecto': (('Atributo (de la API)', 'Valor'), [
            ('`only_allow_merge_if_pipeline_succeeds`', '`true`'), ('`autoclose_referenced_issues`', 'no'),
            ('`ci_pipeline_variables_minimum_override_role`', '`no_one_allowed`'), ('`default_branch`', '`main`'),
            ('`merge_requests_author_approval`', 'false')]),
        'Ramas protegidas': (('Rama', 'Empujan', 'Mergean', 'Force push', 'CODEOWNERS'), [
            ('`main`', 'No one', 'Maintainers', 'no', SI), ('`release/*`', 'Maintainers', 'Maintainers', 'no', chr(0x2014))]),
        'Tags protegidos': (('Tag', 'Crean'), [('`v*`', 'Maintainers')]),
        'Reglas de aprobaci' + chr(0xF3) + 'n': (('Regla', 'Aprobaciones requeridas'), [('`equipo`', '1')]),
        'Ambientes protegidos': (('Ambiente', 'Despliegan', 'Aprobaciones requeridas'), [('`produccion`', 'Maintainers', '1')]),
        'Variables': (('Variable', 'Protegida', 'Enmascarada', 'Ambiente'), [
            ('`CLAVE_DEPLOY`', SI, SI, '`produccion`'), ('`URL_API`', 'no', 'no', '`*`')]),
    }


def declarativo(tmp, nombre, secciones, extra=''):
    lineas = ['---', 'id: gitlab-config', '---', '', '# Configuracion de GitLab como codigo', '']
    for titulo, (encabezado, filas) in secciones.items():
        lineas += ['## ' + titulo, '', '| ' + ' | '.join(encabezado) + ' |', '|' + '---|' * len(encabezado)]
        lineas += ['| ' + ' | '.join(f) + ' |' for f in filas]
        lineas.append('')
    lineas.append(extra)
    ruta = os.path.join(tmp, nombre)
    escribir(ruta, '\n'.join(lineas))
    return ruta


def real_bueno():
    return {
        'proyecto': {'id': 7, 'path_with_namespace': RUTA, 'web_url': '%s/%s' % (INST, RUTA), 'default_branch': 'main',
                     'only_allow_merge_if_pipeline_succeeds': True, 'autoclose_referenced_issues': False,
                     'ci_pipeline_variables_minimum_override_role': 'no_one_allowed',
                     'runners_token': 'RUNNERS-TOKEN-PLANTADO'},
        'aprobaciones': {'merge_requests_author_approval': False, 'merge_requests_disable_committers_approval': True},
        'ramas_protegidas': [
            {'name': 'main', 'allow_force_push': False, 'code_owner_approval_required': True,
             'push_access_levels': [{'access_level': 0, 'access_level_description': 'No one'}],
             'merge_access_levels': [{'access_level': 40, 'access_level_description': 'Maintainers'}]},
            {'name': 'release/*', 'allow_force_push': False, 'code_owner_approval_required': False,
             'push_access_levels': [{'access_level': 40}], 'merge_access_levels': [{'access_level': 40}]}],
        'tags_protegidos': [{'name': 'v*', 'create_access_levels': [{'access_level': 40}]}],
        'reglas_de_aprobacion': [{'id': 1, 'name': 'equipo', 'rule_type': 'regular', 'approvals_required': 1}],
        'ambientes_protegidos': [{'name': 'produccion', 'deploy_access_levels': [{'access_level': 40}],
                                  'required_approval_count': 1}],
        'variables': [{'key': 'CLAVE_DEPLOY', 'protected': True, 'masked': True, 'environment_scope': 'produccion',
                       'value': 'VALOR-PLANTADO'},
                      {'key': 'URL_API', 'protected': False, 'masked': False, 'environment_scope': '*',
                       'value': 'OTRO-VALOR-PLANTADO'}],
    }


def carpeta(tmp, nombre, datos, sin=()):
    d = os.path.join(tmp, nombre)
    os.makedirs(d)
    for k, v in datos.items():
        if k not in sin:
            escribir(os.path.join(d, k + '.json'), json.dumps(v))
    return d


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
    caso('no importa nada de red (urllib, http, socket, requests): nunca corrige ni lee la plataforma',
         not re.search(r'^\s*(import|from)\s+(urllib|http|socket|requests|ssl|subprocess)\b', codigo, re.M))
    caso('no lee GITLAB_TOKEN', 'GITLAB_TOKEN' not in codigo)
    for marca in ('POR QUE EXISTE', 'QUE HACE', 'QUE NO HACE'):
        caso('el docstring tiene %s' % marca, marca in codigo)


def sin_datos(tmp):
    print('== SIN DATOS (nunca OK sin datos)')
    dec = declarativo(tmp, 'sd.md', secciones_buenas())
    real = carpeta(tmp, 'sd-real', real_bueno())
    rc, out = correr(['--declarado', os.path.join(tmp, 'no-existe.md'), '--export', real])
    caso('sin el archivo declarativo: SIN DATOS (2)', rc == 2 and 'SIN DATOS' in out, out[:300])
    molde = declarativo(tmp, 'sd-molde.md', {
        'Destino': (('Instancia', 'Ruta del proyecto'), [('`<https://host-gitlab>`', '`<grupo>/<proyecto>`')]),
        'Ajustes del proyecto': (('Atributo (de la API)', 'Valor'), [('`<only_allow_merge_if_pipeline_succeeds>`', '`<true>`')])})
    rc, out = correr(['--declarado', molde, '--export', real])
    caso('declarativo con solo el molde: SIN DATOS (2)', rc == 2 and 'molde' in out, out[:300])
    sindest = dict(secciones_buenas())
    del sindest['Destino']
    rc, out = correr(['--declarado', declarativo(tmp, 'sd-sindest.md', sindest), '--export', real])
    caso('declarativo sin Destino: SIN DATOS (2)', rc == 2 and 'Destino' in out, out[:300])
    rc, out = correr(['--declarado', dec, '--export', os.path.join(tmp, 'no-hay')])
    caso('export ausente: SIN DATOS (2)', rc == 2, out[:300])
    rc, out = correr(['--declarado', dec, '--export', carpeta(tmp, 'sd-sinproy', real_bueno(), sin=('proyecto',))])
    caso('export sin proyecto.json: SIN DATOS (2)', rc == 2 and 'proyecto' in out, out[:300])
    otro = real_bueno()
    otro['proyecto']['path_with_namespace'] = 'grupo-b/otra'
    otro['proyecto']['web_url'] = '%s/grupo-b/otra' % INST
    rc, out = correr(['--declarado', dec, '--export', carpeta(tmp, 'sd-otro', otro)])
    caso('el export es de otro proyecto: SIN DATOS (2), no se compara', rc == 2 and 'otro proyecto' in out, out[:300])
    sinruta = real_bueno()
    del sinruta['proyecto']['path_with_namespace']
    rc, out = correr(['--declarado', dec, '--export', carpeta(tmp, 'sd-sinruta', sinruta)])
    caso('el export no dice de que proyecto es: SIN DATOS (2)', rc == 2, out[:300])
    roto = os.path.join(tmp, 'sd-roto')
    os.makedirs(roto)
    escribir(os.path.join(roto, 'proyecto.json'), '{"id": ')
    rc, out = correr(['--declarado', dec, '--export', roto])
    caso('proyecto.json ilegible: SIN DATOS (2)', rc == 2, out[:300])


def comparar(tmp):
    print('== comparar')
    dec = declarativo(tmp, 'c.md', secciones_buenas())
    real = carpeta(tmp, 'c-real', real_bueno())
    rc, out = correr(['--declarado', dec, '--export', real])
    caso('lo declarado y lo real coinciden: OK (0)', rc == 0 and out.startswith('GITLAB COMO CODIGO -- OK'), out[:900])
    caso('termina con lo que el script NO mira', 'Lo que este script NO mira' in out.strip().splitlines()[-1], out[-300:])
    caso('ningun valor de variable ni token del export aparece', limpio(out), out[:900])
    rc, out = correr(['--declarado', dec, '--export', real, '--json'])
    e = estados(out)
    caso('--json: ASCII, todos OK salvo los AVISO', all(ord(c) < 128 for c in out) and e
         and all(v in ('OK', 'AVISO') for v in e.values()), str(e))
    caso('el export trae valores de variables: AVISO (borrarlo del disco), sin repetirlos',
         e.get('export-con-valores') == 'AVISO' and limpio(out), str(e))
    # un solo archivo JSON con las mismas claves vale igual que la carpeta
    uno = os.path.join(tmp, 'c-uno.json')
    escribir(uno, json.dumps(real_bueno()))
    rc, out = correr(['--declarado', dec, '--export', uno])
    caso('export como un solo JSON con las mismas claves: OK (0)', rc == 0, out[:500])
    # cada deriva, su HALLAZGO
    derivas = []

    def deriva(nombre, cambio, cid):
        r = real_bueno()
        cambio(r)
        derivas.append((nombre, r, cid))

    deriva('un ajuste distinto', lambda r: r['proyecto'].update(only_allow_merge_if_pipeline_succeeds=False),
           'ajuste:only_allow_merge_if_pipeline_succeeds')
    deriva('un ajuste de aprobacion distinto', lambda r: r['aprobaciones'].update(merge_requests_author_approval=True),
           'ajuste:merge_requests_author_approval')
    deriva('la rama declarada no esta protegida', lambda r: r['ramas_protegidas'].pop(0), 'rama:main')
    deriva('una rama protegida que no esta declarada',
           lambda r: r['ramas_protegidas'].append({'name': 'hotfix', 'allow_force_push': False,
                                                   'push_access_levels': [{'access_level': 40}],
                                                   'merge_access_levels': [{'access_level': 40}]}), 'rama:hotfix')
    deriva('empujan otros roles', lambda r: r['ramas_protegidas'][0].update(push_access_levels=[{'access_level': 30}]), 'rama:main')
    deriva('un acceso por usuario, no por rol',
           lambda r: r['ramas_protegidas'][0]['merge_access_levels'].append({'access_level': None, 'user_id': 5}), 'rama:main')
    deriva('force push distinto', lambda r: r['ramas_protegidas'][0].update(allow_force_push=True), 'rama:main')
    deriva('CODEOWNERS distinto', lambda r: r['ramas_protegidas'][0].update(code_owner_approval_required=False), 'rama:main')
    deriva('un tag que crean otros', lambda r: r['tags_protegidos'][0].update(create_access_levels=[{'access_level': 30}]), 'tag:v*')
    deriva('la regla de aprobacion pide otra cantidad', lambda r: r['reglas_de_aprobacion'][0].update(approvals_required=0),
           'regla:equipo')
    deriva('el ambiente protegido sin aprobacion', lambda r: r['ambientes_protegidos'][0].update(required_approval_count=0),
           'ambiente:produccion')
    deriva('la variable no esta enmascarada', lambda r: r['variables'][0].update(masked=False), 'variable:CLAVE_DEPLOY')
    deriva('la variable no esta protegida', lambda r: r['variables'][0].update(protected=False), 'variable:CLAVE_DEPLOY')
    deriva('la variable declarada no existe', lambda r: r['variables'].pop(1), 'variable:URL_API')
    deriva('una variable que no esta declarada',
           lambda r: r['variables'].append({'key': 'SUELTA', 'protected': False, 'masked': False, 'environment_scope': '*',
                                            'value': 'VALOR-PLANTADO'}), 'variable:SUELTA')
    for i, (nombre, r, cid) in enumerate(derivas):
        rc, out = correr(['--declarado', dec, '--export', carpeta(tmp, 'c-d%d' % i, r), '--json'])
        caso('%s: HALLAZGO en %s (1), sin valores' % (nombre, cid), rc == 1 and estados(out).get(cid) == 'HALLAZGO' and limpio(out),
             '%s %s' % (rc, estados(out).get(cid)))
    # lo declarado con celda vacia o raya no se compara
    r = real_bueno()
    r['ramas_protegidas'][1]['code_owner_approval_required'] = True
    rc, out = correr(['--declarado', dec, '--export', carpeta(tmp, 'c-raya', r), '--json'])
    caso('CODEOWNERS con raya en lo declarado: no se compara (OK)', rc == 0 and estados(out).get('rama:release/*') == 'OK', out[:500])
    # un campo que el export no trae: SIN DATOS, no OK ni HALLAZGO
    r = real_bueno()
    del r['ramas_protegidas'][0]['code_owner_approval_required']
    rc, out = correr(['--declarado', dec, '--export', carpeta(tmp, 'c-sincodeowners', r), '--json'])
    caso('CODEOWNERS declarado y el export no trae code_owner_approval_required: SIN DATOS (2)',
         rc == 2 and estados(out).get('rama:main') == 'SIN DATOS', out[:500])
    r = real_bueno()
    del r['ambientes_protegidos'][0]['required_approval_count']
    rc, out = correr(['--declarado', dec, '--export', carpeta(tmp, 'c-sinaprob', r), '--json'])
    caso('ambiente sin required_approval_count ni approval_rules: SIN DATOS (2), no "0 aprobaciones"',
         rc == 2 and estados(out).get('ambiente:produccion') == 'SIN DATOS', out[:500])
    # un export de 20 o 100 elementos justos puede estar cortado por la paginacion
    r = real_bueno()
    for n in range(18):
        r['variables'].append({'key': 'EXTRA_%d' % n, 'protected': False, 'masked': False, 'environment_scope': '*'})
    sec = secciones_buenas()
    sec['Variables'][1].extend(('`EXTRA_%d`' % n, 'no', 'no', '`*`') for n in range(18))
    rc, out = correr(['--declarado', declarativo(tmp, 'c-pag.md', sec), '--export', carpeta(tmp, 'c-pag', r), '--json'])
    caso('20 variables justas en el export: AVISO de paginado', estados(out).get('export-paginado') == 'AVISO', out[:500])
    # una seccion declarada que el export no trae: SIN DATOS (2), no OK
    rc, out = correr(['--declarado', dec, '--export', carpeta(tmp, 'c-sinamb', real_bueno(), sin=('ambientes_protegidos',)), '--json'])
    caso('ambientes declarados y el export no los trae (Free, o 403): SIN DATOS (2)',
         rc == 2 and estados(out).get('ambiente:produccion') == 'SIN DATOS', out[:500])
    # una seccion que no se declara no se compara, y lo dice
    sec = secciones_buenas()
    del sec['Tags protegidos']
    rc, out = correr(['--declarado', declarativo(tmp, 'c-sintags.md', sec), '--export', real, '--json'])
    d = json.loads(out) if out.strip().startswith('{') else {}
    caso('una seccion sin declarar no se compara y figura en no_declarado', rc == 0 and 'Tags protegidos' in d.get('no_declarado', []),
         out[:500])
    # un atributo que el script no conoce: HALLAZGO (mal escrito), y uno con nombre de secreto no se lee nunca
    sec = secciones_buenas()
    sec['Ajustes del proyecto'][1].append(('`only_allow_merge_if_pipline_succeeds`', 'true'))
    rc, out = correr(['--declarado', declarativo(tmp, 'c-typo.md', sec), '--export', real, '--json'])
    caso('un atributo desconocido (mal escrito): HALLAZGO', rc == 1 and estados(out).get('ajuste:only_allow_merge_if_pipline_succeeds') == 'HALLAZGO',
         out[:500])
    sec = secciones_buenas()
    sec['Ajustes del proyecto'][1].append(('`runners_token`', 'x'))
    rc, out = correr(['--declarado', declarativo(tmp, 'c-tok.md', sec), '--export', real, '--json'])
    caso('declarar runners_token: HALLAZGO y su valor real no aparece', rc == 1 and limpio(out), out[:500])


def valores(tmp):
    print('== valores en el declarativo (no se guardan secretos)')
    real = carpeta(tmp, 'v-real', real_bueno())
    sec = secciones_buenas()
    sec['Variables'] = (('Variable', 'Protegida', 'Enmascarada', 'Ambiente', 'Valor'),
                        [('`CLAVE_DEPLOY`', SI, SI, '`produccion`', 'VALOR-PLANTADO'), ('`URL_API`', 'no', 'no', '`*`', '')])
    rc, out = correr(['--declarado', declarativo(tmp, 'v-col.md', sec), '--export', real, '--json'])
    caso('una columna Valor en Variables: HALLAZGO (1) y el valor no se repite',
         rc == 1 and estados(out).get('valores-en-declarativo') == 'HALLAZGO' and limpio(out), out[:500])
    sec = secciones_buenas()
    sec['Variables'][1][0] = ('`CLAVE_DEPLOY=VALOR-PLANTADO`', SI, SI, '`produccion`')
    rc, out = correr(['--declarado', declarativo(tmp, 'v-igual.md', sec), '--export', real, '--json'])
    caso('una celda NOMBRE=valor: HALLAZGO (1) y el valor no se repite',
         rc == 1 and estados(out).get('valores-en-declarativo') == 'HALLAZGO' and limpio(out), out[:500])
    rc, out = correr(['--declarado', declarativo(tmp, 'v-tok.md', secciones_buenas(),
                                                 extra='Nota: el token es glpat-PLANTADOabcdefghijklmnopq\n'), '--export', real, '--json'])
    caso('un token en cualquier parte del archivo: HALLAZGO (1) y no se repite',
         rc == 1 and estados(out).get('valores-en-declarativo') == 'HALLAZGO' and limpio(out), out[:500])
    sec = secciones_buenas()
    sec['Variables'][1].append(('`DEPLOY_TOKEN glpat-PLANTADOabcdefghijklmnopq`', SI, SI, '`*`'))
    rc, out = correr(['--declarado', declarativo(tmp, 'v-nombre.md', sec), '--export', real, '--json'])
    caso('un token en el nombre de una variable: HALLAZGO (1) y no aparece ni en el identificador del chequeo',
         rc == 1 and limpio(out), out[:600])
    rc, out = correr(['--declarado', declarativo(tmp, 'v-nombre2.md', sec), '--export', real])
    caso('... ni en la salida de texto', limpio(out), out[:600])
    sec = secciones_buenas()
    sec['Ramas protegidas'][1].append(('`hotfix glpat-PLANTADOabcdefghijklmnopq`', 'No one', 'Maintainers', 'no', ''))
    rc, out = correr(['--declarado', declarativo(tmp, 'v-rama.md', sec), '--export', real, '--json'])
    caso('un token en el nombre de una rama: no aparece en la salida', rc == 1 and limpio(out), out[:600])
    rc, out = correr(['--declarado', declarativo(tmp, 'v-ok.md', secciones_buenas()), '--export', real, '--json'])
    caso('sin valores: valores-en-declarativo OK', estados(out).get('valores-en-declarativo') == 'OK', out[:500])


def main():
    tmp = tempfile.mkdtemp(prefix='probar-gitlab-como-codigo-')
    try:
        estaticos()
        if os.path.isfile(SCRIPT):
            sin_datos(tmp)
            comparar(tmp)
            valores(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    fallas = [n for n, ok, _ in CASOS if not ok]
    print()
    print('%s -- %d casos, %d fallas' % ('OK' if not fallas else 'FALLA', len(CASOS), len(fallas)))
    return 1 if fallas else 0


if __name__ == '__main__':
    sys.exit(main())
