#!/usr/bin/env python3
"""Prueba de bin/auditar-cuenta-nube.py sobre exportes plantados de la CLI de AWS.
Se corre:  python -B bin/probar-auditar-cuenta-nube.py   -> OK o FALLA, con el detalle de cada caso.
No usa la red ni una nube: todo sale de archivos escritos en una carpeta temporal. Las cuentas son las de ejemplo
de la documentacion de AWS (111122223333, 444455556666), no cuentas reales."""

import base64
import importlib.util
import io
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _prueba  # noqa: E402  -- M-085: el primer caso lanza `python -I`; el resto corre en este proceso

AQUI = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(AQUI, 'auditar-cuenta-nube.py')
ESPERADOS = []
AHORA = time.time()
DIA = 86400
CUENTA = '111122223333'
OTRA = '444455556666'
CLAVES = {'veredicto', 'origen', 'generado', 'categorias', 'hallazgos', 'sin_datos', 'no_mira'}
CLAVES_H = {'herramienta', 'categoria', 'regla', 'titulo', 'cwe', 'cve', 'severidad', 'archivo', 'linea', 'paquete',
            'version', 'arreglo', 'activo', 'huella', 'estado', 'motivo_supresion', 'vence'}
CABECERA = ('| Alias | Tipo | Ambiente | Destino | Expuesto a internet | Criticidad | Nivel maximo para la IA | '
            'Pruebas dinamicas | Ventana de cambios | Duenio (rol) |\n|---|---|---|---|---|---|---|---|---|---|\n')
FILAS = ('| `aws-prueba` | nube | prueba | `%s` | si | alta | N0 | no | | plataforma |\n'
         '| `aws-sin-id` | nube | prueba | `cuenta-de-prueba` | si | alta | N0 | no | | plataforma |\n'
         '| `aws-nada` | nube | prueba | `%s` | si | alta | nada | no | | plataforma |\n'
         '| `k8s-prueba` | cluster | prueba | `contexto-prueba` | no | media | N0 | no | | plataforma |\n' % (CUENTA, CUENTA))
COLUMNAS = ('user,arn,user_creation_time,password_enabled,password_last_used,password_last_changed,password_next_rotation,'
            'mfa_active,access_key_1_active,access_key_1_last_rotated,access_key_1_last_used_date,access_key_1_last_used_region,'
            'access_key_1_last_used_service,access_key_2_active,access_key_2_last_rotated,access_key_2_last_used_date,'
            'access_key_2_last_used_region,access_key_2_last_used_service,cert_1_active,cert_1_last_rotated,cert_2_active,'
            'cert_2_last_rotated')


def caso(nombre, ok, detalle=''):
    ESPERADOS.append((nombre, bool(ok), detalle))
    print('  %s %s%s' % ('ok  ' if ok else 'FALLA', nombre, ('  -- ' + str(detalle)[:500]) if (detalle and not ok) else ''))


def iso(t):
    return time.strftime('%Y-%m-%dT%H:%M:%S+00:00', time.gmtime(t))


def escribir(ruta, contenido):
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    with open(ruta, 'wb') as h:
        h.write(contenido if isinstance(contenido, bytes) else
                (contenido if isinstance(contenido, str) else json.dumps(contenido, indent=2)).encode('utf-8'))
    return ruta


def correr(*args):
    rc, o, e = _prueba.lanzar(SCRIPT, args, env=None)
    return rc, o + e


def como_json(out):
    try:
        return json.loads(out)
    except ValueError:
        return {}


def fila(usuario, password=True, mfa=True, clave1=None, clave2=None, cuenta=CUENTA):
    """Una fila del informe de credenciales. claveN: None (sin clave) o (activa, dias desde la rotacion)."""
    arn = 'arn:aws:iam::%s:root' % cuenta if usuario == '<root_account>' else 'arn:aws:iam::%s:user/%s' % (cuenta, usuario)
    pw = 'not_supported' if usuario == '<root_account>' else ('true' if password else 'false')

    def clave(c):
        if c is None:
            return ['false', 'N/A', 'N/A', 'N/A', 'N/A']
        return ['true' if c[0] else 'false', iso(AHORA - c[1] * DIA), 'N/A', 'N/A', 'N/A']
    v = [usuario, arn, iso(AHORA - 400 * DIA), pw, 'N/A', 'N/A', 'N/A', 'true' if mfa else 'false'] + clave(clave1) + clave(clave2) + ['false', 'N/A', 'false', 'N/A']
    return ','.join(v)


def credenciales(filas, dias=0):
    csv = '\n'.join([COLUMNAS] + list(filas))
    return {'Content': base64.b64encode(csv.encode('utf-8')).decode('ascii'), 'ReportFormat': 'text/csv',
            'GeneratedTime': iso(AHORA - dias * DIA)}


def doc(accion='*', recurso='*', efecto='Allow'):
    return {'Version': '2012-10-17', 'Statement': [{'Effect': efecto, 'Action': accion, 'Resource': recurso}]}


def politica(nombre, documento, adjuntos=1, aws=False):
    arn = 'arn:aws:iam::aws:policy/%s' % nombre if aws else 'arn:aws:iam::%s:policy/%s' % (CUENTA, nombre)
    return {'PolicyName': nombre, 'Arn': arn, 'AttachmentCount': adjuntos, 'DefaultVersionId': 'v2',
            'PolicyVersionList': [{'Document': doc('s3:GetObject'), 'VersionId': 'v1', 'IsDefaultVersion': False},
                                  {'Document': documento, 'VersionId': 'v2', 'IsDefaultVersion': True}]}


def iam(politicas=(), usuarios=(), grupos=(), roles=()):
    return {'UserDetailList': list(usuarios) or [{'UserName': 'operador', 'Arn': 'arn:aws:iam::%s:user/operador' % CUENTA,
                                                  'UserPolicyList': [], 'AttachedManagedPolicies': [], 'GroupList': ['lectores']}],
            'GroupDetailList': list(grupos), 'RoleDetailList': list(roles),
            'Policies': list(politicas) or [politica('lectura-s3', doc('s3:GetObject', 'arn:aws:s3:::x/*'))]}


def regla(puerto_desde, puerto_hasta, cidr='0.0.0.0/0', proto='tcp', v6=False):
    r = {'IpProtocol': proto, 'IpRanges': [], 'Ipv6Ranges': [], 'PrefixListIds': [], 'UserIdGroupPairs': []}
    if proto != '-1':
        r['FromPort'], r['ToPort'] = puerto_desde, puerto_hasta
    if v6:
        r['Ipv6Ranges'] = [{'CidrIpv6': cidr}]
    else:
        r['IpRanges'] = [{'CidrIp': cidr}]
    return r


def grupos(*reglas_, cuenta=CUENTA):
    return {'SecurityGroups': [{'GroupId': 'sg-0123456789abcdef0', 'GroupName': 'borde', 'OwnerId': cuenta, 'VpcId': 'vpc-1',
                                'IpPermissions': list(reglas_) or [regla(443, 443)], 'IpPermissionsEgress': []}]}


def pab(todo=True):
    return {'BlockPublicAcls': todo, 'IgnorePublicAcls': todo, 'BlockPublicPolicy': todo, 'RestrictPublicBuckets': todo}


def bucket(nombre, publico=False, acl_publica=False, error_politica='', error_pab='NoSuchPublicAccessBlockConfiguration', sin_acl=False):
    b = {'Bucket': nombre}
    b['PolicyStatus'] = {'Error': error_politica} if error_politica else {'PolicyStatus': {'IsPublic': publico}}
    b['PublicAccessBlock'] = {'Error': error_pab} if error_pab else {'PublicAccessBlockConfiguration': pab()}
    grants = [{'Grantee': {'Type': 'CanonicalUser', 'ID': 'abc'}, 'Permission': 'FULL_CONTROL'}]
    if acl_publica:
        grants.append({'Grantee': {'Type': 'Group', 'URI': 'http://acs.amazonaws.com/groups/global/AllUsers'}, 'Permission': 'READ'})
    b['Acl'] = {'Error': 'AccessDenied'} if sin_acl else {'Owner': {'ID': 'abc'}, 'Grants': grants}
    return b


def secuencia(objs):
    """Como la escribe el bucle del docstring: un objeto JSON tras otro, cada uno en varias lineas."""
    return '\n'.join(json.dumps(o, indent=2) for o in objs) + '\n'


def trail(nombre='auditoria', multi=True):
    return {'Name': nombre, 'TrailARN': 'arn:aws:cloudtrail:us-east-1:%s:trail/%s' % (CUENTA, nombre),
            'IsMultiRegionTrail': multi, 'HomeRegion': 'us-east-1', 'IncludeGlobalServiceEvents': True, 'IsOrganizationTrail': False}


def estado_trail(nombre='auditoria', registrando=True):
    return {'Trail': 'arn:aws:cloudtrail:us-east-1:%s:trail/%s' % (CUENTA, nombre), 'Status': {'IsLogging': registrando}}


def base():
    """Una cuenta sana: cada caso cambia lo suyo."""
    return {
        'iam-autorizacion.json': iam(),
        'iam-credenciales.json': credenciales([fila('<root_account>'), fila('operador', clave1=(True, 30))]),
        'ec2-regiones.json': {'Regions': [{'RegionName': 'us-east-1'}, {'RegionName': 'sa-east-1'}]},
        'ec2-grupos-us-east-1.json': grupos(),
        'ec2-grupos-sa-east-1.json': grupos(regla(5432, 5432, '10.0.0.0/16')),
        's3-cuenta.json': {'PublicAccessBlockConfiguration': pab(False)},
        's3-buckets.json': secuencia([bucket('datos-prueba', error_politica='NoSuchBucketPolicy')]),
        's3-lista.json': {'Buckets': [{'Name': 'datos-prueba', 'CreationDate': iso(AHORA - 100 * DIA)}]},
        'cloudtrail-trails.json': {'trailList': [trail()]},
        'cloudtrail-estado.json': secuencia([estado_trail()]),
    }


def main():
    tmp = tempfile.mkdtemp(prefix='probar-nube-')
    raiz = os.path.join(tmp, 'repo')
    escribir(os.path.join(raiz, 'cerebro-digital', 'modulo-a', 'operacion', 'inventario.md'), '# Inventario\n\n' + CABECERA + FILAS)
    n = [0]

    def carpeta(datos, quitar=()):
        n[0] += 1
        c = os.path.join(tmp, 'exporte-%d' % n[0])
        os.makedirs(c)
        for nombre, contenido in datos.items():
            if nombre not in quitar:
                escribir(os.path.join(c, nombre), contenido)
        return c

    def auditar(datos, *extra, **kw):
        alias = kw.pop('alias', 'aws-prueba')
        return correr('--cuenta', alias, '--carpeta', carpeta(datos, **kw), '--raiz', raiz, *extra)

    def con(nombre, contenido, *extra):
        d = base()
        d[nombre] = contenido
        return auditar(d, '--json', *extra)

    def reglas(out):
        return [(h['regla'], h['severidad']) for h in como_json(out).get('hallazgos', [])]

    # --- el inventario manda
    rc, out = correr('--carpeta', carpeta(base()), '--raiz', raiz)
    caso('sin --cuenta: SIN DATOS (2)', rc == 2 and 'SIN DATOS' in out, out)
    d = base()
    d['iam-credenciales.json'] = credenciales([fila('<root_account>', mfa=False)])
    rc, out = auditar(d, alias='aws-otra')
    caso('alias que no esta en el inventario: FRENA (1) y no informa nada', rc == 1 and 'FRENA' in out and 'NUBE-ROOT' not in out, out)
    rc, out = auditar(base(), '--json', alias='aws-otra')
    d = como_json(out)
    caso('--json con FRENA: veredicto FRENA, sin hallazgos y con el motivo', rc == 1 and d.get('veredicto') == 'FRENA'
         and d.get('hallazgos') == [] and d.get('motivo'), out[:300])
    rc, out = auditar(base(), alias='k8s-prueba')
    caso('alias de un cluster (no de tipo nube): FRENA (1)', rc == 1 and 'FRENA' in out and 'nube' in out, out)
    rc, out = auditar(base(), alias='aws-nada')
    caso('alias con nivel nada: FRENA (1)', rc == 1 and 'FRENA' in out, out)
    molde = os.path.join(tmp, 'repo-molde')
    escribir(os.path.join(molde, 'cerebro-digital', 'modulo-a', 'operacion', 'inventario.md'),
             CABECERA + '| `<alias>` | nube | prueba | | | | N0 | | | |\n')
    rc, out = correr('--cuenta', 'aws-prueba', '--carpeta', carpeta(base()), '--raiz', molde)
    caso('inventario que es solo el molde: SIN DATOS (2)', rc == 2, out)
    rc, out = correr('--cuenta', 'aws-prueba', '--carpeta', carpeta(base()), '--raiz', os.path.join(tmp, 'sin-repo'))
    caso('sin inventario: SIN DATOS (2)', rc == 2, out)
    rc, out = correr('--cuenta', 'aws-prueba', '--raiz', raiz)
    caso('sin --carpeta: SIN DATOS (2)', rc == 2, out)

    # --- la cuenta sana
    rc, out = auditar(base())
    caso('cuenta sana: OK (0)', rc == 0, out)
    caso('el reporte termina con lo que no mira', 'Lo que este script NO mira' in (out.strip().splitlines() or [''])[-1], out[-300:])
    rc, out = auditar(base(), '--json')
    d = como_json(out)
    caso('--json: el esquema comun y veredicto OK', rc == 0 and CLAVES <= set(d) and d.get('veredicto') == 'OK', out[:400])
    caso('--json es ASCII y trae los chequeos', all(ord(c) < 128 for c in out) and len(d.get('chequeos', [])) >= 7, out[:300])

    # --- la cuenta del exporte tiene que ser la del alias
    d = base()
    d['iam-credenciales.json'] = credenciales([fila('<root_account>', cuenta=OTRA), fila('operador', cuenta=OTRA)])
    d['ec2-grupos-us-east-1.json'] = grupos(cuenta=OTRA)
    rc, out = auditar(d)
    caso('exporte de otra cuenta que la del alias: SIN DATOS (2), sin imprimir el numero de la otra cuenta', rc == 2
         and OTRA not in out and 'otra cuenta' in out, out[-600:])
    d = base()
    d['ec2-grupos-us-east-1.json'] = grupos(regla(22, 22), cuenta=OTRA)
    rc, out = auditar(d)
    caso('exportes de dos cuentas mezclados: SIN DATOS (2)', rc == 2 and OTRA not in out, out[-600:])
    rc, out = auditar(base(), alias='aws-sin-id')
    caso('Destino del inventario que no es un numero de cuenta: no se puede cotejar, FRENA (1)', rc == 1 and 'cotejar' in out, out[-600:])
    d = base()
    org = trail('organizacion')
    org.update(IsOrganizationTrail=True, TrailARN='arn:aws:cloudtrail:us-east-1:%s:trail/organizacion' % OTRA)
    d['cloudtrail-trails.json'] = {'trailList': [org]}
    d['cloudtrail-estado.json'] = secuencia([{'Trail': org['TrailARN'], 'Status': {'IsLogging': True}}])
    rc, out = auditar(d)
    caso('trail de la organizacion (de la cuenta de gestion): no entra al cotejo y vale para la auditoria', rc == 0
         and OTRA not in out, out[-600:])

    # --- usuarios: MFA, claves viejas, la cuenta raiz
    rc, out = con('iam-credenciales.json', credenciales([fila('<root_account>'), fila('ana', mfa=False)]))
    caso('usuario con contrasena y sin MFA: NUBE-SIN-MFA ALTA', rc == 1 and ('NUBE-SIN-MFA', 'ALTA') in reglas(out), out[:400])
    h = [x for x in como_json(out).get('hallazgos', []) if x['regla'] == 'NUBE-SIN-MFA']
    caso('el hallazgo trae el esquema comun, el alias y categoria nube', h and set(h[0]) == CLAVES_H and h[0]['activo'] == 'aws-prueba'
         and h[0]['categoria'] == 'nube' and 'ana' in h[0]['archivo'], h)
    rc, out = con('iam-credenciales.json', credenciales([fila('<root_account>'), fila('servicio', password=False, mfa=False, clave1=(True, 10))]))
    caso('usuario sin contrasena (solo clave) y sin MFA: no es NUBE-SIN-MFA', rc == 0, out[:400])
    rc, out = con('iam-credenciales.json', credenciales([fila('<root_account>', mfa=False)]))
    caso('cuenta raiz sin MFA: NUBE-ROOT CRITICA', rc == 1 and ('NUBE-ROOT', 'CRITICA') in reglas(out), out[:400])
    rc, out = con('iam-credenciales.json', credenciales([fila('<root_account>', clave2=(True, 5))]))
    caso('cuenta raiz con una clave de acceso activa: NUBE-ROOT CRITICA', rc == 1 and ('NUBE-ROOT', 'CRITICA') in reglas(out), out[:400])
    rc, out = con('iam-credenciales.json', credenciales([fila('<root_account>'), fila('ana', clave1=(True, 120))]))
    caso('clave activa de 120 dias: NUBE-CLAVE-VIEJA MEDIA', rc == 1 and ('NUBE-CLAVE-VIEJA', 'MEDIA') in reglas(out), out[:400])
    rc, out = con('iam-credenciales.json', credenciales([fila('<root_account>'), fila('ana', clave1=(True, 120))]), '--max-dias-clave', '180')
    caso('con --max-dias-clave 180, la de 120 dias no frena', rc == 0, out[:400])
    rc, out = con('iam-credenciales.json', credenciales([fila('<root_account>'), fila('ana', clave1=(False, 400))]))
    caso('clave vieja pero inactiva: sin hallazgo', rc == 0, out[:400])
    rc, out = con('iam-credenciales.json', credenciales([fila('<root_account>'), fila('ana', clave1=(True, 120))], dias=10))
    caso('informe de credenciales de hace 10 dias: SIN DATOS de sus chequeos', rc == 2 and 'credenciales' in out, out[-800:])
    rc, out = con('iam-credenciales.json', credenciales([fila('ana')]))
    caso('informe sin la fila de la cuenta raiz: SIN DATOS (2)', rc == 2, out[-800:])
    rc, out = con('iam-credenciales.json', {'Content': 'no-es-base64!!', 'GeneratedTime': iso(AHORA)})
    caso('informe de credenciales ilegible: SIN DATOS (2)', rc == 2, out[-800:])

    # --- politicas con *:*
    rc, out = con('iam-autorizacion.json', iam([politica('todo', doc())]))
    caso('politica propia con Action * y Resource * adjunta: NUBE-POLITICA-TOTAL ALTA', rc == 1 and ('NUBE-POLITICA-TOTAL', 'ALTA') in reglas(out), out[:400])
    rc, out = con('iam-autorizacion.json', iam([politica('todo', doc(), adjuntos=0)]))
    caso('la misma sin adjuntar: BAJA, no frena', rc == 0 and ('NUBE-POLITICA-TOTAL', 'BAJA') in reglas(out), out[:400])
    rc, out = con('iam-autorizacion.json', iam([politica('todo', doc(['s3:GetObject', '*']))]))
    caso('Action como lista que incluye *: cuenta', rc == 1 and ('NUBE-POLITICA-TOTAL', 'ALTA') in reglas(out), out[:400])
    rc, out = con('iam-autorizacion.json', iam([politica('s3', doc('s3:*'))]))
    caso('s3:* sobre *: no es *:* (sin hallazgo)', rc == 0, out[:400])
    rc, out = con('iam-autorizacion.json', iam([politica('niega', doc(efecto='Deny'))]))
    caso('Deny * sobre *: sin hallazgo', rc == 0, out[:400])
    v1 = politica('vieja', doc())
    v1['PolicyVersionList'][0]['Document'], v1['PolicyVersionList'][1]['Document'] = doc(), doc('s3:GetObject')
    rc, out = con('iam-autorizacion.json', iam([v1]))
    caso('solo cuenta la version por defecto de la politica', rc == 0, out[:400])
    u = {'UserName': 'ana', 'Arn': 'arn:aws:iam::%s:user/ana' % CUENTA, 'AttachedManagedPolicies': [],
         'UserPolicyList': [{'PolicyName': 'en-linea', 'PolicyDocument': doc()}]}
    rc, out = con('iam-autorizacion.json', iam(usuarios=[u]))
    caso('politica en linea de un usuario con *:*: ALTA', rc == 1 and ('NUBE-POLITICA-TOTAL', 'ALTA') in reglas(out), out[:400])
    r = {'RoleName': 'admin', 'Arn': 'arn:aws:iam::%s:role/admin' % CUENTA, 'RolePolicyList': [],
         'AttachedManagedPolicies': [{'PolicyName': 'AdministratorAccess', 'PolicyArn': 'arn:aws:iam::aws:policy/AdministratorAccess'}]}
    rc, out = con('iam-autorizacion.json', iam(roles=[r]))
    caso('AdministratorAccess de AWS adjunta (aunque no venga su documento): ALTA', rc == 1 and ('NUBE-POLITICA-TOTAL', 'ALTA') in reglas(out), out[:400])
    from urllib.parse import quote
    rc, out = con('iam-autorizacion.json', iam([politica('codificada', quote(json.dumps(doc())))]))
    caso('documento codificado como URL (la API cruda): se lee', rc == 1 and ('NUBE-POLITICA-TOTAL', 'ALTA') in reglas(out), out[:400])
    rc, out = con('iam-autorizacion.json', {'algo': 1})
    caso('iam-autorizacion.json que no es de get-account-authorization-details: SIN DATOS', rc == 2, out[-800:])

    # --- grupos de seguridad (RED-ABIERTA)
    for r_, que in ((regla(22, 22), 'SSH'), (regla(3389, 3389, '::/0', v6=True), 'RDP por IPv6'), (regla(0, 65535), 'todos los puertos'),
                    (regla(None, None, proto='-1'), 'todo protocolo'), (regla(3000, 4000), 'un rango que incluye 3306'),
                    (regla(6379, 6379, proto='6'), 'Redis con el protocolo por numero')):
        rc, out = con('ec2-grupos-us-east-1.json', grupos(r_))
        caso('ingreso desde todo internet a %s: RED-ABIERTA CRITICA' % que, rc == 1 and ('RED-ABIERTA', 'CRITICA') in reglas(out), out[:400])
    for r_, que in ((regla(443, 443), '443'), (regla(22, 22, '10.0.0.0/8'), 'SSH desde una red privada'),
                    (regla(None, None, proto='icmp'), 'ICMP')):
        rc, out = con('ec2-grupos-us-east-1.json', grupos(r_))
        caso('%s: sin hallazgo' % que, rc == 0, out[:400])
    rc, out = con('ec2-grupos-us-east-1.json', grupos(regla(22, 22, proto='132')))
    caso('protocolo por numero que no se lee (132) abierto a internet: aviso BAJA, como auditar-iac.py', rc == 0
         and ('RED-ABIERTA', 'BAJA') in reglas(out), out[:400])
    rc, out = auditar(base(), quitar=('ec2-grupos-sa-east-1.json',))
    caso('una region de ec2-regiones.json sin su archivo: SIN DATOS (2)', rc == 2 and 'sa-east-1' in out, out[-800:])
    rc, out = auditar(base(), quitar=('ec2-regiones.json',))
    caso('sin ec2-regiones.json no se sabe si estan todas: SIN DATOS (2)', rc == 2 and 'ec2-regiones' in out, out[-800:])
    try:
        spec = importlib.util.spec_from_file_location('iac', os.path.join(AQUI, 'auditar-iac.py'))
        iac = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(iac)
        spec = importlib.util.spec_from_file_location('nube', SCRIPT)
        nube = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(nube)
        caso('los puertos de RED-ABIERTA son los mismos que en auditar-iac.py', nube.PUERTOS_SENSIBLES == iac.PUERTOS_SENSIBLES)
    except Exception as e:
        caso('los puertos de RED-ABIERTA son los mismos que en auditar-iac.py', False, '%s: %s' % (type(e).__name__, e))

    # --- buckets publicos
    def con_buckets(filas, lista=None, *extra, **kw):
        d = base()
        d['s3-buckets.json'] = secuencia(filas)
        d['s3-lista.json'] = {'Buckets': [{'Name': b['Bucket']} for b in filas] if lista is None else [{'Name': x} for x in lista]}
        return auditar(d, '--json', *extra, **kw)

    rc, out = con_buckets([bucket('publico', publico=True)])
    caso('bucket con politica publica: NUBE-S3-PUBLICO ALTA', rc == 1 and ('NUBE-S3-PUBLICO', 'ALTA') in reglas(out), out[:400])
    rc, out = con_buckets([bucket('acl', acl_publica=True, error_politica='NoSuchBucketPolicy')])
    caso('bucket con ACL para AllUsers: NUBE-S3-PUBLICO ALTA', rc == 1 and ('NUBE-S3-PUBLICO', 'ALTA') in reglas(out), out[:400])
    rc, out = con_buckets([bucket('protegido', publico=True, acl_publica=True, error_pab='')])
    caso('el bloqueo de acceso publico del bucket lo protege: sin hallazgo', rc == 0, out[:400])
    d = base()
    d['s3-cuenta.json'] = {'PublicAccessBlockConfiguration': pab(True)}
    d['s3-buckets.json'] = secuencia([bucket('publico', publico=True, acl_publica=True)])
    rc, out = auditar(d)
    caso('el bloqueo de la cuenta lo protege: sin hallazgo', rc == 0, out[:400])
    rc, out = auditar(d, quitar=('s3-buckets.json', 's3-lista.json'))
    caso('con el bloqueo de la cuenta completo no hace falta la lista de buckets: OK', rc == 0, out[:400])
    rc, out = con_buckets([bucket('sin-permiso', error_politica='AccessDenied')])
    caso('bucket cuya politica no se pudo leer: SIN DATOS (2)', rc == 2 and 'sin-permiso' in out, out[-800:])
    rc, out = con_buckets([bucket('sin-acl', error_politica='NoSuchBucketPolicy', sin_acl=True)])
    caso('bucket cuya ACL no se pudo leer: SIN DATOS (2)', rc == 2, out[-800:])
    rc, out = auditar(base(), quitar=('s3-cuenta.json',))
    caso('sin s3-cuenta.json: SIN DATOS (2)', rc == 2 and 's3-cuenta' in out, out[-800:])
    rc, out = con('s3-buckets.json', 'esto no es json')
    caso('s3-buckets.json ilegible: SIN DATOS (2)', rc == 2, out[-800:])
    rc, out = con_buckets([bucket('datos-prueba', error_politica='NoSuchBucketPolicy')], ['datos-prueba', 'otro-bucket'])
    caso('un bucket de la lista sin su fila: SIN DATOS (2) y lo nombra', rc == 2 and 'otro-bucket' in out, out[-800:])
    rc, out = con_buckets([], ['datos-prueba'])
    caso('secuencia vacia (el bucle fallo) con buckets en la lista: SIN DATOS (2)', rc == 2 and 'datos-prueba' in out, out[-800:])
    rc, out = con_buckets([], [])
    caso('ningun bucket en la lista y secuencia vacia: OK (no hay buckets)', rc == 0, out[-800:])
    rc, out = auditar(base(), quitar=('s3-lista.json',))
    caso('sin s3-lista.json no se sabe si estan todos los buckets: SIN DATOS (2)', rc == 2 and 's3-lista' in out, out[-800:])

    # --- registro de auditoria (CloudTrail)
    d = base()
    d['cloudtrail-trails.json'] = {'trailList': []}
    d['cloudtrail-estado.json'] = ''
    rc, out = auditar(d, '--json')
    caso('ningun trail: NUBE-AUDITORIA ALTA', rc == 1 and ('NUBE-AUDITORIA', 'ALTA') in reglas(out), out[:400])
    rc, out = con('cloudtrail-estado.json', secuencia([estado_trail(registrando=False)]))
    caso('el trail no esta registrando: NUBE-AUDITORIA ALTA', rc == 1 and ('NUBE-AUDITORIA', 'ALTA') in reglas(out), out[:400])
    rc, out = con('cloudtrail-trails.json', {'trailList': [trail(multi=False)]})
    caso('solo un trail de una region: NUBE-AUDITORIA ALTA', rc == 1 and ('NUBE-AUDITORIA', 'ALTA') in reglas(out), out[:400])
    rc, out = con('cloudtrail-estado.json', '')
    caso('trail sin su estado: SIN DATOS (2)', rc == 2, out[-800:])
    rc, out = auditar(base(), quitar=('cloudtrail-trails.json',))
    caso('sin cloudtrail-trails.json: SIN DATOS (2)', rc == 2 and 'cloudtrail-trails' in out, out[-800:])

    # --- combinaciones y salida
    d = base()
    d['ec2-grupos-us-east-1.json'] = grupos(regla(22, 22))
    rc, out = auditar(d, quitar=('cloudtrail-trails.json',))
    caso('HALLAZGO y un chequeo sin datos a la vez: sale 1 y dice SIN DATOS', rc == 1 and 'SIN DATOS' in out and 'RED-ABIERTA' in out, out[-800:])
    rc, out = auditar(base(), quitar=tuple(base()))
    caso('carpeta vacia: SIN DATOS (2), nunca OK', rc == 2, out[-400:])
    d = base()
    d['iam-credenciales.json'] = credenciales([fila('<root_account>'), fila('ana\x1b[31m', mfa=False)])
    rc, out = auditar(d)
    caso('lo que viene de la nube es dato: sin caracteres de control', rc == 1 and '\x1b' not in out, repr(out[:300]))

    with open(SCRIPT, 'rb') if os.path.isfile(SCRIPT) else io.BytesIO(b'\xff') as h:
        texto = h.read()
    caso('auditar-cuenta-nube.py es ASCII puro', all(b < 128 for b in texto))
    caso('el docstring es crudo (r"""): el bucle se copia tal cual (\\( y \\n literales)', b'\nr"""' in texto
         and b"(\\([A-Za-z]*\\))" in texto and b'\\\\n' not in texto)
    caso('el docstring exporta la lista de buckets (s3-lista.json)', b'list-buckets --output json > s3-lista.json' in texto)
    caso('auditar-cuenta-nube.py no llama a la CLI ni abre la red', b'subprocess' not in texto and b'socket' not in texto
         and b'urlopen' not in texto and b'boto' not in texto)

    shutil.rmtree(tmp, onerror=lambda f, p, e: (os.chmod(p, stat.S_IWRITE), f(p)))
    fallas = [x for x, ok, _ in ESPERADOS if not ok]
    print()
    print('%s -- %d casos, %d fallas' % ('FALLA' if fallas else 'OK', len(ESPERADOS), len(fallas)))
    return 1 if fallas else 0


if __name__ == '__main__':
    sys.exit(main())
