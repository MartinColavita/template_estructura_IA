#!/usr/bin/env python3
r"""La configuracion de seguridad de una cuenta de AWS, leida de los exportes de la CLI que guardo una persona,
normalizada al esquema comun de hallazgos (bin/seguridad/normalizar.py). SOLO LECTURA: este script nunca se conecta a
una nube.

    python -I bin/auditar-cuenta-nube.py --cuenta <alias> --carpeta <exportes>
    opciones: --umbral MEDIA|ALTA|BAJA (por defecto MEDIA)  --max-dias-clave 90  --max-dias-exporte 7
              --modulo <slug>  --raiz <repo>  --json

POR QUE AWS Y LA CLI. Es la nube con mas uso y su CLI exporta en JSON todo lo que hace falta con permisos de solo
lectura (la politica administrada SecurityAudit alcanza), sin instalar nada mas. Prowler o ScoutSuite miran mucho mas,
pero son otra herramienta a fijar por version y hash (DEC-009): si una persona los corre, su reporte se suma despues.
Azure y Google Cloud, cuando un proyecto los use.

LO QUE CORRE LA PERSONA (no la IA), con una identidad de SOLO LECTURA (SecurityAudit) sobre la cuenta que el
inventario llama <alias>, en una carpeta nueva. generate-credential-report solo arma el informe (no cambia nada):

    aws sts get-caller-identity                                  (para confirmar la cuenta antes de exportar)
    aws iam get-account-authorization-details --output json > iam-autorizacion.json
    aws iam generate-credential-report ; sleep 10
    aws iam get-credential-report --output json > iam-credenciales.json
    aws ec2 describe-regions --output json > ec2-regiones.json
    for r in $(aws ec2 describe-regions --query 'Regions[].RegionName' --output text); do
      aws ec2 describe-security-groups --region "$r" --output json > "ec2-grupos-$r.json"
    done
    aws s3control get-public-access-block --account-id <cuenta> --output json > s3-cuenta.json
        (si contesta NoSuchPublicAccessBlockConfiguration: echo '{"PublicAccessBlockConfiguration": {}}' > s3-cuenta.json)
    aws s3api list-buckets --output json > s3-lista.json
    o() { r=$(aws s3api "$1" --bucket "$2" --output json 2>&1) && printf '%s' "$r" ||
          printf '{"Error": "%s"}' "$(printf '%s' "$r" | sed -n 's/.*error occurred (\([A-Za-z]*\)).*/\1/p' | head -n 1)"; }
    for b in $(aws s3api list-buckets --query 'Buckets[].Name' --output text); do
      printf '{"Bucket": "%s", "PolicyStatus": %s, "PublicAccessBlock": %s, "Acl": %s}\n' "$b" \
        "$(o get-bucket-policy-status "$b")" "$(o get-public-access-block "$b")" "$(o get-bucket-acl "$b")"
    done > s3-buckets.json
    aws cloudtrail describe-trails --output json > cloudtrail-trails.json
    for t in $(aws cloudtrail describe-trails --query 'trailList[].TrailARN' --output text); do
      printf '{"Trail": "%s", "Status": %s}\n' "$t" "$(aws cloudtrail get-trail-status --name "$t" --output json)"
    done > cloudtrail-estado.json

s3-buckets.json y cloudtrail-estado.json son una secuencia de objetos JSON, uno por bucket o por trail. Un error de
la CLI queda como {"Error": "<codigo>"}: NoSuchBucketPolicy (sin politica) y NoSuchPublicAccessBlockConfiguration (sin
bloqueo) se entienden; cualquier otro (AccessDenied, vacio) deja ese bucket SIN DATOS. s3-lista.json es la lista de
referencia: cada bucket de ahi tiene que tener su fila (si el bucle fallo, s3-buckets.json queda vacio y eso no es
"cero buckets publicos"). La carpeta trae nombres de usuarios, buckets y la forma de la red: va a borrador/seguridad/,
no se versiona ni se publica, y se borra cuando termina la auditoria.

Tres estados, nunca dos:  0 = OK   1 = HALLAZGO (o FRENA: el alias no esta autorizado)   2 = SIN DATOS
Con un HALLAZGO y un chequeo sin datos a la vez sale 1, y la linea de ese chequeo dice SIN DATOS.

LAS REGLAS (categoria nube; severidad fija; frena lo que esta en el umbral o por encima, por defecto MEDIA):
  NUBE-ROOT            CRITICA  la cuenta raiz sin MFA, o con una clave de acceso activa
  NUBE-SIN-MFA         ALTA     un usuario con contrasena de consola y sin MFA
  NUBE-CLAVE-VIEJA     MEDIA    una clave de acceso activa rotada hace mas de --max-dias-clave (90) dias
  NUBE-POLITICA-TOTAL  ALTA     una politica (propia, de AWS o en linea) que permite Action * sobre Resource * y
                                esta adjunta (AdministratorAccess de AWS cuenta aunque no venga su documento)
                       BAJA     la misma sin adjuntar a nadie (aviso)
  RED-ABIERTA          CRITICA  un grupo de seguridad con ingreso desde 0.0.0.0/0 o ::/0 hacia un puerto de
                                administracion o de base, un rango que lo incluya o todo protocolo: la MISMA regla y
                                los MISMOS puertos que auditar-iac.py (22, 3389, 3306, 5432, 1433, 27017, 6379, 9200)
                       BAJA     un protocolo por numero fuera de 6 (tcp), 17 (udp), 1 y 58 (ICMP) abierto a todo
                                internet: no se sabe que abre (aviso, como auditar-iac.py; se revisa a mano)
  NUBE-S3-PUBLICO      ALTA     un bucket con politica publica (PolicyStatus.IsPublic) o con una ACL para AllUsers o
                                AuthenticatedUsers, sin que el bloqueo de acceso publico (del bucket o de la cuenta,
                                RestrictPublicBuckets e IgnorePublicAcls) lo anule
  NUBE-AUDITORIA       ALTA     ningun trail de CloudTrail multi-region que este registrando (un trail de la
                                organizacion vale: vive en la cuenta de gestion y no entra al cotejo de la cuenta)

SIN DATOS, por chequeo: falta su exporte o no se puede leer; el informe de credenciales tiene mas de
--max-dias-exporte (7) dias o no trae la fila de la cuenta raiz; una region de ec2-regiones.json sin su archivo (o no
hay ec2-regiones.json: no se sabe si estan todas); falta s3-lista.json o un bucket de la lista no tiene su fila; un
bucket cuya politica o ACL no se pudo leer y nada la anula; un trail sin su estado. Y TODO es SIN DATOS si los
exportes son de otra cuenta que la del alias, o de mas de una (no se imprime el numero de la otra cuenta).
FRENA (1): el alias no figura en el inventario, no es de tipo nube, no esta autorizado hasta N0 o su Destino no es un
numero de cuenta de 12 digitos; no se informa nada. SIN DATOS (2) si no hay inventario o es solo el molde.

POR QUE EXISTE. La infraestructura como codigo la mira auditar-iac.py; lo que esta en la cuenta puede no ser eso (una
regla abierta a mano en la consola, un bucket de otro equipo, un usuario viejo con su clave). Esto lo cuenta siempre
igual sobre lo que exporto una persona: la IA no toca la nube (GATE de SERVIDOR, GATE de INFRAESTRUCTURA).

QUE NO HACE. No se conecta a ninguna nube ni a la red, no corre la CLI, no escribe nada, no lee ni muestra secretos
(los exportes no los traen). La cuenta se nombra por su alias del inventario autorizado (bin/operacion/inventario.py).
Solo biblioteca estandar. ASCII puro.
"""

import argparse
import base64
import calendar
import csv
import io
import json
import os
import re
import sys
import time
from urllib.parse import unquote

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from operacion import inventario  # noqa: E402  el unico lector del inventario
from seguridad import normalizar  # noqa: E402  el esquema comun y sus reglas

OK, HALLAZGO, SIN_DATOS = 0, 1, 2
NOMBRE = {OK: 'OK', HALLAZGO: 'HALLAZGO', SIN_DATOS: 'SIN DATOS'}
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ORIGEN = 'auditar-cuenta-nube'
NIVELES = ('INFO', 'BAJA', 'MEDIA', 'ALTA', 'CRITICA')
UMBRALES = ('MEDIA', 'ALTA', 'BAJA')
DIA = 86400
# RED-ABIERTA: los mismos puertos que auditar-iac.py (la prueba compara las dos tablas).
PUERTOS_SENSIBLES = {22: 'SSH', 3389: 'RDP', 3306: 'MySQL', 5432: 'PostgreSQL', 1433: 'SQL Server',
                     27017: 'MongoDB', 6379: 'Redis', 9200: 'Elasticsearch'}
ABIERTO = ('0.0.0.0/0', '::/0')
PROTOCOLOS = {'tcp': 'tcp', '6': 'tcp', 'udp': 'udp', '17': 'udp'}
ICMP = ('icmp', 'icmpv6', '1', '58')
ADMIN_AWS = 'arn:aws:iam::aws:policy/AdministratorAccess'
PUBLICOS = ('http://acs.amazonaws.com/groups/global/AllUsers', 'http://acs.amazonaws.com/groups/global/AuthenticatedUsers')
CUENTA = re.compile(r'^\d{12}$')
ARN_CUENTA = re.compile(r'^arn:aws[a-z-]*:[a-z0-9-]+:[a-z0-9-]*:(\d{12}):')
FECHA = re.compile(r'^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2}):(\d{2})(?:\.\d+)?(Z|[+-]\d{2}:?\d{2})?$')
CONTROL = re.compile(r'[\x00-\x1f\x7f-\x9f]')
NO_MIRA = ('que el exporte sea de hoy (solo se mide la fecha del informe de credenciales)',
           'las politicas con NotAction o NotResource, las condiciones, los limites de permisos y las SCP de la organizacion',
           'quien puede asumir cada rol (la relacion de confianza) ni los permisos amplios que no son *:*',
           'si un grupo de seguridad esta asociado a algo, las NACL, las listas de prefijos y la salida a internet',
           'los puntos de acceso de S3 y los permisos de otros servicios publicos (snapshots, imagenes, colas)',
           'que el trail guarde en un bucket protegido, con validacion de integridad y retencion',
           'Azure y Google Cloud (este script lee AWS); ni los reportes de Prowler o ScoutSuite',
           'el estado de la infraestructura como codigo: lo mira auditar-iac.py')


def limpio(texto, largo=140):
    t = CONTROL.sub('', str(texto if texto is not None else ''))
    return t if len(t) <= largo else t[:largo - 3] + '...'


def a_epoch(texto):
    m = FECHA.match(str(texto or '').strip())
    if not m:
        return None
    a, me, d, h, mi, s, zona = m.groups()
    try:
        t = calendar.timegm((int(a), int(me), int(d), int(h), int(mi), int(s), 0, 0, 0))
    except (ValueError, OverflowError):
        return None
    if zona and zona != 'Z':
        z = zona[1:].replace(':', '')
        t -= (1 if zona[0] == '+' else -1) * (int(z[:2]) * 3600 + int(z[2:]) * 60)
    return t


def leer_crudo(carpeta, nombre):
    """(texto, motivo). texto None si falta o no se puede leer."""
    ruta = os.path.join(carpeta, nombre)
    if not os.path.isfile(ruta):
        return None, 'falta %s' % nombre
    try:
        with open(ruta, 'rb') as h:
            return h.read().decode('utf-8-sig'), ''
    except (OSError, UnicodeDecodeError) as e:
        return None, 'no se pudo leer %s (%s)' % (nombre, type(e).__name__)


def leer_json(carpeta, nombre):
    texto, motivo = leer_crudo(carpeta, nombre)
    if texto is None:
        return None, motivo
    if not texto.strip():
        return None, '%s esta vacio' % nombre
    try:
        return json.loads(texto), ''
    except ValueError:
        return None, '%s no es un JSON legible' % nombre


def leer_secuencia(carpeta, nombre):
    """([objetos], motivo): una secuencia de objetos JSON, uno tras otro (vacia vale)."""
    texto, motivo = leer_crudo(carpeta, nombre)
    if texto is None:
        return None, motivo
    dec, i, objs = json.JSONDecoder(), 0, []
    while True:
        while i < len(texto) and texto[i].isspace():
            i += 1
        if i >= len(texto):
            return objs, ''
        try:
            o, i = dec.raw_decode(texto, i)
        except ValueError:
            return None, '%s no es una secuencia de objetos JSON legible' % nombre
        if not isinstance(o, dict):
            return None, '%s trae algo que no es un objeto JSON' % nombre
        objs.append(o)


def nuevo(regla, titulo, severidad, activo, donde, clave=''):
    return normalizar.hallazgo(
        herramienta=ORIGEN, categoria='nube', regla=regla, titulo=limpio(titulo, 160), severidad=severidad,
        archivo=limpio(donde, 160), activo=activo,
        huella=normalizar.huella(ORIGEN, regla, limpio(donde, 160), 0, '', 'nube', limpio(clave, 120) or '-'))


# ------------------------------------------------------------------------------------------- usuarios

def leer_credenciales(carpeta, ahora, max_dias):
    """(filas, generado, motivo)."""
    d, motivo = leer_json(carpeta, 'iam-credenciales.json')
    if d is None:
        return None, None, motivo + ' (aws iam get-credential-report --output json)'
    if not isinstance(d, dict) or not d.get('Content'):
        return None, None, 'iam-credenciales.json no es la salida de get-credential-report (le falta Content)'
    try:
        texto = base64.b64decode(str(d['Content']), validate=True).decode('utf-8')
        filas = list(csv.DictReader(io.StringIO(texto)))
    except (ValueError, UnicodeDecodeError, csv.Error):
        return None, None, 'el Content de iam-credenciales.json no es un CSV en base64 legible'
    if not filas or 'mfa_active' not in filas[0] or 'user' not in filas[0]:
        return None, None, 'el informe de credenciales no trae las columnas user y mfa_active'
    generado = a_epoch(d.get('GeneratedTime'))
    if generado is None:
        return None, None, 'el informe de credenciales no dice cuando se genero (GeneratedTime)'
    dias = (ahora - generado) / float(DIA)
    if dias > max_dias:
        return None, None, 'el informe de credenciales es de hace %d dias (tope %d): no dice como esta la cuenta hoy' % (dias, max_dias)
    if not any(f.get('user') == '<root_account>' for f in filas):
        return None, None, 'el informe de credenciales no trae la fila de la cuenta raiz (<root_account>): esta incompleto'
    return filas, generado, ''


def reglas_de_usuarios(filas, activo, ahora, max_dias_clave):
    """(raiz, mfa, claves, motivo_claves)."""
    raiz, mfa, claves, dudas = [], [], [], []
    for f in filas:
        usuario = f.get('user', '?')
        es_raiz = usuario == '<root_account>'
        donde = 'iam/%s' % ('cuenta-raiz' if es_raiz else 'user/' + usuario)
        sin_mfa = str(f.get('mfa_active', '')).lower() != 'true'
        for n in ('1', '2'):
            if str(f.get('access_key_%s_active' % n, '')).lower() != 'true':
                continue
            if es_raiz:
                raiz.append(nuevo('NUBE-ROOT', 'la cuenta raiz tiene la clave de acceso %s activa (la raiz no lleva claves)' % n,
                                  'CRITICA', activo, donde, 'clave' + n))
                continue
            t = a_epoch(f.get('access_key_%s_last_rotated' % n))
            if t is None:
                dudas.append('no se sabe cuando se roto la clave %s de %s' % (n, limpio(usuario, 60)))
                continue
            dias = int((ahora - t) / DIA)
            if dias > max_dias_clave:
                claves.append(nuevo('NUBE-CLAVE-VIEJA', 'la clave de acceso %s de %s esta activa y se roto hace %d dias (tope %d)' % (
                    n, usuario, dias, max_dias_clave), 'MEDIA', activo, donde, 'clave' + n))
        if es_raiz and sin_mfa:
            raiz.append(nuevo('NUBE-ROOT', 'la cuenta raiz no tiene MFA', 'CRITICA', activo, donde, 'mfa'))
        elif not es_raiz and sin_mfa and str(f.get('password_enabled', '')).lower() == 'true':
            mfa.append(nuevo('NUBE-SIN-MFA', '%s entra a la consola con contrasena y sin MFA' % usuario, 'ALTA', activo, donde, 'mfa'))
    return raiz, mfa, claves, '; '.join(dudas)


# ------------------------------------------------------------------------------------------- politicas

def documento(d):
    """El documento de una politica como objeto: la CLI lo trae decodificado; la API cruda, codificado como URL."""
    if isinstance(d, dict):
        return d
    if isinstance(d, str):
        for t in (d, unquote(d)):
            try:
                o = json.loads(t)
                if isinstance(o, dict):
                    return o
            except ValueError:
                pass
    return None


def total(doc):
    """True si alguna sentencia permite Action * sobre Resource *."""
    sentencias = doc.get('Statement') if isinstance(doc, dict) else None
    if isinstance(sentencias, dict):
        sentencias = [sentencias]
    for s in sentencias or []:
        if not isinstance(s, dict) or s.get('Effect') != 'Allow':
            continue
        acc, rec = s.get('Action'), s.get('Resource')
        acc = acc if isinstance(acc, list) else [acc]
        rec = rec if isinstance(rec, list) else [rec]
        if any(a in ('*', '*:*') for a in acc) and '*' in rec:
            return True
    return False


def reglas_de_politicas(d, activo):
    """(hallazgos, motivo)."""
    if not isinstance(d, dict) or not any(k in d for k in ('UserDetailList', 'RoleDetailList', 'Policies')):
        return [], 'iam-autorizacion.json no es la salida de get-account-authorization-details'
    hall, adjuntas = [], {}
    principales = [('user', 'UserName', 'UserPolicyList', x) for x in d.get('UserDetailList') or []] + \
                  [('group', 'GroupName', 'GroupPolicyList', x) for x in d.get('GroupDetailList') or []] + \
                  [('role', 'RoleName', 'RolePolicyList', x) for x in d.get('RoleDetailList') or []]
    for tipo, clave, enlinea, p in principales:
        if not isinstance(p, dict):
            continue
        nombre = '%s/%s' % (tipo, p.get(clave, '?'))
        for a in p.get('AttachedManagedPolicies') or []:
            if isinstance(a, dict):
                adjuntas.setdefault(a.get('PolicyArn'), []).append(nombre)
        for pol in p.get(enlinea) or []:
            if isinstance(pol, dict) and total(documento(pol.get('PolicyDocument'))):
                hall.append(nuevo('NUBE-POLITICA-TOTAL', 'la politica en linea %s de %s permite * sobre *' % (pol.get('PolicyName', '?'), nombre),
                                  'ALTA', activo, 'iam/%s' % nombre, str(pol.get('PolicyName', ''))))
    vistas = set()
    for pol in d.get('Policies') or []:
        if not isinstance(pol, dict):
            continue
        arn = pol.get('Arn', '')
        vistas.add(arn)
        version = next((v for v in pol.get('PolicyVersionList') or [] if isinstance(v, dict) and v.get('IsDefaultVersion')), None)
        if not version or not total(documento(version.get('Document'))):
            continue
        quienes = adjuntas.get(arn, [])
        cuantos = max(len(quienes), int(pol.get('AttachmentCount') or 0))
        sev = 'ALTA' if cuantos else 'BAJA'
        a_quien = (' adjunta a %s' % ', '.join(quienes[:5]) + (' y %d mas' % (len(quienes) - 5) if len(quienes) > 5 else '')) if quienes else (
            ' adjunta a %d' % cuantos if cuantos else ' sin adjuntar a nadie')
        hall.append(nuevo('NUBE-POLITICA-TOTAL', 'la politica %s permite * sobre *%s' % (pol.get('PolicyName', '?'), a_quien),
                          sev, activo, 'iam/policy/%s' % pol.get('PolicyName', '?'), arn))
    if ADMIN_AWS in adjuntas and ADMIN_AWS not in vistas:
        hall.append(nuevo('NUBE-POLITICA-TOTAL', 'AdministratorAccess (de AWS, * sobre *) adjunta a %s' % ', '.join(adjuntas[ADMIN_AWS][:5]),
                          'ALTA', activo, 'iam/policy/AdministratorAccess', ADMIN_AWS))
    return hall, ''


# ------------------------------------------------------------------------------------------- red

def puertos(perm):
    """(desde, hasta) del permiso, o None si el protocolo no lleva puertos que importen (ICMP)."""
    proto = str(perm.get('IpProtocol', '')).lower()
    if proto in ('-1', 'all'):
        return 0, 65535
    if proto in ICMP:
        return None
    if proto not in PROTOCOLOS:
        return 'desconocido'
    try:
        desde, hasta = int(perm.get('FromPort')), int(perm.get('ToPort'))
    except (TypeError, ValueError):
        return 0, 65535
    if desde == -1 or hasta == -1:
        return 0, 65535
    return desde, hasta


def reglas_de_red(carpeta, activo):
    """(hallazgos, motivo, cuentas)."""
    hall, faltan, cuentas = [], [], set()
    reg, motivo = leer_json(carpeta, 'ec2-regiones.json')
    esperadas = None
    if reg is None:
        faltan.append(motivo + ' (aws ec2 describe-regions): no se sabe si estan todas las regiones')
    elif not isinstance(reg, dict) or not isinstance(reg.get('Regions'), list) or not reg['Regions']:
        faltan.append('ec2-regiones.json no es la salida de describe-regions')
    else:
        esperadas = sorted(str((r or {}).get('RegionName', '')) for r in reg['Regions'])
    archivos = sorted(f for f in os.listdir(carpeta) if re.match(r'^ec2-grupos-[a-z0-9-]+\.json$', f))
    presentes = [f[len('ec2-grupos-'):-len('.json')] for f in archivos]
    if esperadas is not None:
        sin = [r for r in esperadas if r not in presentes]
        if sin:
            faltan.append('regiones sin su ec2-grupos-<region>.json: %s' % ', '.join(sin))
    if not archivos:
        faltan.append('no hay ningun ec2-grupos-<region>.json (aws ec2 describe-security-groups)')
    for f, region in zip(archivos, presentes):
        d, motivo = leer_json(carpeta, f)
        if d is None or not isinstance(d, dict) or not isinstance(d.get('SecurityGroups'), list):
            faltan.append(motivo or '%s no es la salida de describe-security-groups' % f)
            continue
        for g in d['SecurityGroups']:
            if not isinstance(g, dict):
                continue
            if g.get('OwnerId'):
                cuentas.add(str(g['OwnerId']))
            donde = 'ec2/%s/%s (%s)' % (region, g.get('GroupId', '?'), g.get('GroupName', '?'))
            for perm in g.get('IpPermissions') or []:
                if not isinstance(perm, dict):
                    continue
                rango = puertos(perm)
                if rango is None:
                    continue
                origenes = [x.get('CidrIp') for x in perm.get('IpRanges') or [] if isinstance(x, dict)] + \
                           [x.get('CidrIpv6') for x in perm.get('Ipv6Ranges') or [] if isinstance(x, dict)]
                abiertos = sorted(set(o for o in origenes if o in ABIERTO))
                if not abiertos:
                    continue
                if rango == 'desconocido':
                    hall.append(nuevo('RED-ABIERTA', 'ingreso desde %s con el protocolo %s, que no se lee: no se sabe que abre '
                                      '(revisarlo a mano)' % (', '.join(abiertos), limpio(perm.get('IpProtocol'), 10)), 'BAJA',
                                      activo, donde, 'proto|%s|%s' % (perm.get('IpProtocol'), ','.join(abiertos))))
                    continue
                todos = rango == (0, 65535)
                sens = [p for p in sorted(PUERTOS_SENSIBLES) if rango[0] <= p <= rango[1]]
                if not (todos or sens):
                    continue
                hacia = 'todos los puertos' if todos else ', '.join('%d (%s)' % (p, PUERTOS_SENSIBLES[p]) for p in sens)
                hall.append(nuevo('RED-ABIERTA', 'ingreso desde %s hacia %s (la administracion entra por bastion, VPN o el acceso '
                                  'administrado de la nube)' % (', '.join(abiertos), hacia), 'CRITICA', activo, donde,
                                  '%s|%s|%s' % (rango, ','.join(abiertos), perm.get('IpProtocol'))))
    return hall, '; '.join(faltan), cuentas


# ------------------------------------------------------------------------------------------- S3

def error_de(x):
    return str(x.get('Error') or '') if isinstance(x, dict) and 'Error' in x else ''


def bloqueo(x):
    """Los cuatro indicadores de un PublicAccessBlockConfiguration (lo que falta, False), o None si no se sabe."""
    if not isinstance(x, dict):
        return None
    if 'Error' in x:
        return dict.fromkeys(('BlockPublicAcls', 'IgnorePublicAcls', 'BlockPublicPolicy', 'RestrictPublicBuckets'), False) \
            if error_de(x) == 'NoSuchPublicAccessBlockConfiguration' else None
    c = x.get('PublicAccessBlockConfiguration', x)
    if c is None:
        c = {}
    if not isinstance(c, dict):
        return None
    return dict((k, c.get(k) is True) for k in ('BlockPublicAcls', 'IgnorePublicAcls', 'BlockPublicPolicy', 'RestrictPublicBuckets'))


def reglas_de_s3(carpeta, activo):
    """(hallazgos, motivo)."""
    d, motivo = leer_json(carpeta, 's3-cuenta.json')
    if d is None:
        return [], motivo + ' (aws s3control get-public-access-block --account-id <cuenta>)'
    cuenta = bloqueo(d)
    if cuenta is None:
        return [], 's3-cuenta.json no es la salida de get-public-access-block'
    if cuenta['IgnorePublicAcls'] and cuenta['RestrictPublicBuckets']:
        return [], ''
    lista, motivo = leer_json(carpeta, 's3-lista.json')
    if lista is None or not isinstance(lista, dict) or not isinstance(lista.get('Buckets'), list):
        return [], (motivo or 's3-lista.json no es la salida de list-buckets') + (
            ' (aws s3api list-buckets): la cuenta no bloquea todo el acceso publico y no se sabe cuales buckets hay')
    esperados = [str((x or {}).get('Name', '')) for x in lista['Buckets'] if isinstance(x, dict)]
    filas, motivo = leer_secuencia(carpeta, 's3-buckets.json')
    if filas is None:
        return [], motivo + ' (el bucle de s3api del docstring): la cuenta no bloquea todo el acceso publico y no se sabe de cada bucket'
    hall, dudas = [], []
    sin_fila = sorted(set(esperados) - set(str(b.get('Bucket', '')) for b in filas))
    if sin_fila:
        dudas.append('buckets de s3-lista.json sin su fila en s3-buckets.json (el bucle fallo o se corto): %s' % (
            ', '.join(limpio(x, 60) for x in sin_fila[:10]) + (' y %d mas' % (len(sin_fila) - 10) if len(sin_fila) > 10 else '')))
    for b in filas:
        nombre = limpio(b.get('Bucket', '?'), 80)
        propio = bloqueo(b.get('PublicAccessBlock'))
        if propio is None:
            propio = dict.fromkeys(cuenta, False)
            if not (cuenta['IgnorePublicAcls'] and cuenta['RestrictPublicBuckets']):
                dudas.append('%s: no se pudo leer su bloqueo de acceso publico' % nombre)
        ignora_acl = cuenta['IgnorePublicAcls'] or propio['IgnorePublicAcls']
        restringe = cuenta['RestrictPublicBuckets'] or propio['RestrictPublicBuckets']
        donde = 's3/%s' % nombre
        if not restringe:
            ps = b.get('PolicyStatus')
            if error_de(ps) == 'NoSuchBucketPolicy':
                pass
            elif isinstance(ps, dict) and isinstance(ps.get('PolicyStatus'), dict) and isinstance(ps['PolicyStatus'].get('IsPublic'), bool):
                if ps['PolicyStatus']['IsPublic']:
                    hall.append(nuevo('NUBE-S3-PUBLICO', 'el bucket %s tiene una politica publica' % nombre, 'ALTA', activo, donde, 'politica'))
            else:
                dudas.append('%s: no se pudo leer si su politica es publica (%s)' % (nombre, limpio(error_de(ps) or 'sin dato', 40)))
        if not ignora_acl:
            acl = b.get('Acl')
            if isinstance(acl, dict) and isinstance(acl.get('Grants'), list):
                publicos = sorted(set(str((g.get('Grantee') or {}).get('URI', '')).rsplit('/', 1)[-1] for g in acl['Grants']
                                      if isinstance(g, dict) and (g.get('Grantee') or {}).get('URI') in PUBLICOS))
                if publicos:
                    hall.append(nuevo('NUBE-S3-PUBLICO', 'el bucket %s le da permiso por ACL a %s' % (nombre, ', '.join(publicos)),
                                      'ALTA', activo, donde, 'acl'))
            else:
                dudas.append('%s: no se pudo leer su ACL (%s)' % (nombre, limpio(error_de(acl) or 'sin dato', 40)))
    return hall, '; '.join(dudas)


# ------------------------------------------------------------------------------------------- CloudTrail

def reglas_de_auditoria(carpeta, activo):
    """(hallazgos, motivo, cuentas)."""
    d, motivo = leer_json(carpeta, 'cloudtrail-trails.json')
    if d is None:
        return [], motivo + ' (aws cloudtrail describe-trails)', set()
    if not isinstance(d, dict) or not isinstance(d.get('trailList'), list):
        return [], 'cloudtrail-trails.json no es la salida de describe-trails', set()
    trails = [t for t in d['trailList'] if isinstance(t, dict)]
    # Un trail de la organizacion vive en la cuenta de gestion: su ARN no es de esta cuenta y no entra al cotejo.
    cuentas = set(m.group(1) for m in (ARN_CUENTA.match(str(t.get('TrailARN', ''))) for t in trails
                                       if t.get('IsOrganizationTrail') is not True) if m)
    if not trails:
        return [nuevo('NUBE-AUDITORIA', 'la cuenta no tiene ningun trail de CloudTrail: no queda registro de quien hizo que',
                      'ALTA', activo, 'cloudtrail', 'sin-trail')], '', cuentas
    estados, motivo = leer_secuencia(carpeta, 'cloudtrail-estado.json')
    if estados is None:
        return [], motivo + ' (aws cloudtrail get-trail-status, el bucle del docstring)', cuentas
    por = dict((str(e.get('Trail', '')), e.get('Status')) for e in estados)
    sin_estado, bien = [], []
    for t in trails:
        st = por.get(str(t.get('TrailARN', ''))) or por.get(str(t.get('Name', '')))
        if not isinstance(st, dict) or not isinstance(st.get('IsLogging'), bool):
            sin_estado.append(limpio(t.get('Name', '?'), 60))
            continue
        if st['IsLogging'] and t.get('IsMultiRegionTrail') is True:
            bien.append(t.get('Name', '?'))
    if bien:
        return [], '', cuentas
    if sin_estado:
        return [], 'trails sin su estado en cloudtrail-estado.json: %s' % ', '.join(sin_estado), cuentas
    return [nuevo('NUBE-AUDITORIA', 'ningun trail de CloudTrail es multi-region y esta registrando (%d trail(s))' % len(trails),
                  'ALTA', activo, 'cloudtrail', 'sin-multiregion')], '', cuentas


# ------------------------------------------------------------------------------------------- armado

def chequeo(nombre, hall, umbral, falta, ok=''):
    tope = NIVELES.index(umbral)
    sobre = [h for h in hall if h['estado'] == 'nuevo' and NIVELES.index(h['severidad']) >= tope]
    bajo = len(hall) - len(sobre)
    cola = ('; %d aviso(s) por debajo del umbral %s' % (bajo, umbral)) if bajo else ''
    if sobre:
        por = ', '.join('%d %s' % (sum(1 for h in sobre if h['severidad'] == s), s) for s in reversed(NIVELES)
                        if any(h['severidad'] == s for h in sobre))
        return nombre, HALLAZGO, '%d en el umbral %s o por encima (%s)%s%s' % (len(sobre), umbral, por, cola,
                                                                            ('; sin medir: ' + falta) if falta else '')
    if falta:
        return nombre, SIN_DATOS, falta
    return nombre, OK, (ok or 'nada en el umbral %s o por encima' % umbral) + cola


def cuentas_de_arns(*valores):
    return set(m.group(1) for m in (ARN_CUENTA.match(str(v or '')) for v in valores) if m)


def evaluar(carpeta, activo, umbral, max_dias_clave, max_dias_exporte, ahora):
    """(chequeos, hallazgos, cuentas vistas)."""
    chequeos, hall, cuentas = [], [], set()
    filas, _, motivo = leer_credenciales(carpeta, ahora, max_dias_exporte)
    if filas is None:
        for c in ('cuenta raiz', 'MFA de usuarios', 'claves de acceso'):
            chequeos.append((c, SIN_DATOS, motivo))
    else:
        cuentas |= cuentas_de_arns(*[f.get('arn') for f in filas])
        raiz, mfa, claves, dudas = reglas_de_usuarios(filas, activo, ahora, max_dias_clave)
        hall += raiz + mfa + claves
        chequeos += [chequeo('cuenta raiz', raiz, umbral, ''), chequeo('MFA de usuarios', mfa, umbral, ''),
                     chequeo('claves de acceso', claves, umbral, dudas)]
    d, motivo = leer_json(carpeta, 'iam-autorizacion.json')
    if d is None:
        chequeos.append(('politicas *:*', SIN_DATOS, motivo + ' (aws iam get-account-authorization-details)'))
    else:
        pol, motivo = reglas_de_politicas(d, activo)
        if isinstance(d, dict):
            cuentas |= cuentas_de_arns(*[x.get('Arn') for k in ('UserDetailList', 'GroupDetailList', 'RoleDetailList', 'Policies')
                                         for x in d.get(k) or [] if isinstance(x, dict)])
        hall += pol
        chequeos.append(chequeo('politicas *:*', pol, umbral, motivo))
    red, motivo, c = reglas_de_red(carpeta, activo)
    cuentas |= c
    hall += red
    chequeos.append(chequeo('red abierta', red, umbral, motivo))
    s3, motivo = reglas_de_s3(carpeta, activo)
    hall += s3
    chequeos.append(chequeo('buckets publicos', s3, umbral, motivo))
    aud, motivo, c = reglas_de_auditoria(carpeta, activo)
    cuentas |= c
    hall += aud
    chequeos.append(chequeo('registro de auditoria', aud, umbral, motivo))
    return chequeos, hall, cuentas


def informe(chequeos, hall):
    inf = normalizar.nuevo_informe(ORIGEN)
    inf['no_mira'] = list(NO_MIRA)
    inf['hallazgos'] = hall
    normalizar.poner_categoria(inf, 'nube', [ORIGEN] if any(e != SIN_DATOS for _, e, _ in chequeos) else [],
                               ['%s: %s' % (c, m) for c, e, m in chequeos if e == SIN_DATOS],
                               '; '.join('%s: %s' % (c, m) for c, e, m in chequeos if e == HALLAZGO))
    inf['chequeos'] = [{'chequeo': c, 'estado': NOMBRE[e], 'motivo': m} for c, e, m in chequeos]
    return inf, normalizar.cerrar(inf)


def autorizado(raiz, modulo, alias):
    """(estado, fila, motivo): OK, FRENA (el alias no esta autorizado) o SIN DATOS (no hay de donde decidir)."""
    if not alias:
        return inventario.SIN_DATOS, None, 'falta --cuenta <alias>: la cuenta se nombra por su alias del inventario autorizado'
    ruta, motivo = inventario.ubicar(raiz, modulo)
    if not ruta:
        return inventario.SIN_DATOS, None, motivo + '. Sin inventario, nada esta autorizado'
    if not inventario.en_el_cerebro(ruta, raiz):
        return inventario.SIN_DATOS, None, 'el inventario no esta adentro de cerebro-digital/: no autoriza nada'
    estado, fila, motivo = inventario.autorizar(ruta, alias, 'N0')
    if estado != inventario.OK:
        return estado, fila, motivo
    if fila['tipo'] != 'nube':
        return inventario.FRENA, fila, '%s es de tipo %s: este script audita un activo de tipo nube' % (alias, fila['tipo'] or '?')
    if not CUENTA.match(fila['destino']):
        return inventario.FRENA, fila, ('el Destino de %s en el inventario no es un numero de cuenta de AWS (12 digitos): no se '
                                        'puede cotejar que los exportes sean de esa cuenta' % alias)
    return inventario.OK, fila, ''


def main(argv=None):
    ap = argparse.ArgumentParser(description='La seguridad de una cuenta de AWS, de los exportes de la CLI de una persona (solo lectura).')
    ap.add_argument('--cuenta', default='', help='alias de la cuenta en el inventario autorizado')
    ap.add_argument('--carpeta', default='', help='la carpeta con los exportes')
    ap.add_argument('--umbral', default='MEDIA', choices=UMBRALES)
    ap.add_argument('--max-dias-clave', type=int, default=90)
    ap.add_argument('--max-dias-exporte', type=int, default=7)
    ap.add_argument('--modulo', default='')
    ap.add_argument('--raiz', default=RAIZ)
    ap.add_argument('--json', action='store_true')
    a = ap.parse_args(argv)
    raiz = os.path.abspath(a.raiz)

    def sin_datos(motivo):
        if a.json:
            inf, _ = informe([('exporte', SIN_DATOS, motivo)], [])
            inf['activo'] = a.cuenta
            print(normalizar.a_json(inf))
        else:
            print('AUDITORIA DE CUENTA DE NUBE -- SIN DATOS: %s' % limpio(motivo, 400))
            print('  Lo que este script NO mira: ' + '; '.join(NO_MIRA) + '.')
        return SIN_DATOS

    estado, fila, motivo = autorizado(raiz, a.modulo, a.cuenta)
    if estado == inventario.SIN_DATOS:
        return sin_datos(motivo)
    if estado != inventario.OK:
        if a.json:
            inf = normalizar.nuevo_informe(ORIGEN)
            inf.update(veredicto=normalizar.FRENA, motivo=motivo, no_mira=list(NO_MIRA), activo=a.cuenta)
            print(normalizar.a_json(inf))
        else:
            print('AUDITORIA DE CUENTA DE NUBE %s -- FRENA: %s' % (limpio(a.cuenta, 60), limpio(motivo, 400)))
            print('  Lo que este script NO mira: ' + '; '.join(NO_MIRA) + '.')
        return HALLAZGO
    if not a.carpeta or not os.path.isdir(a.carpeta):
        return sin_datos('falta --carpeta con los exportes de la CLI (o no existe): %s' % (a.carpeta or 'sin ruta'))
    chequeos, hall, cuentas = evaluar(a.carpeta, a.cuenta, a.umbral, a.max_dias_clave, a.max_dias_exporte, time.time())
    otras = cuentas - {fila['destino']}
    if otras:
        # El numero de la otra cuenta no se imprime: es dato de un tercero y no hace falta para decidir.
        return sin_datos('los exportes traen %d cuenta(s) distinta(s) de la que el alias %s nombra en el inventario: son de otra '
                         'cuenta, o mezclan varias; se vuelven a exportar con la identidad de esa cuenta' % (len(otras), a.cuenta))
    inf, codigo = informe(chequeos, hall)
    inf['activo'] = a.cuenta
    if a.json:
        print(normalizar.a_json(inf))
        return codigo
    print('AUDITORIA DE CUENTA DE NUBE %s (AWS) -- %s  [umbral %s]' % (a.cuenta, inf['veredicto'], a.umbral))
    for c, e, m in chequeos:
        print('  %-22s %-9s -- %s' % (c, NOMBRE[e], limpio(m, 400)))
    tope = NIVELES.index(a.umbral)
    mostrar = sorted((h for h in hall if NIVELES.index(h['severidad']) >= tope), key=lambda h: -NIVELES.index(h['severidad']))
    for h in mostrar[:30]:
        print('    - %-7s %-20s %s -- %s' % (h['severidad'], h['regla'], h['archivo'], h['titulo']))
    if len(mostrar) > 30:
        print('    ... y %d mas (--json trae todos)' % (len(mostrar) - 30))
    print('  Lo que este script NO mira: ' + '; '.join(NO_MIRA) + '.')
    return codigo


if __name__ == '__main__':
    try:
        if hasattr(sys.stdout, 'reconfigure'):
            sys.stdout.reconfigure(errors='replace')
        sys.exit(main())
    except Exception as e:
        print('SIN DATOS -- error del script: %s: %s' % (type(e).__name__, e))
        sys.exit(SIN_DATOS)
