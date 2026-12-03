#!/usr/bin/env python3
"""Prueba de bin/auditar-cluster.py sobre exportes plantados de kubectl y de kube-bench.
Se corre:  python -B bin/probar-auditar-cluster.py   -> OK o FALLA, con el detalle de cada caso.
No usa la red ni un cluster: todo sale de archivos escritos en una carpeta temporal."""

import copy
import io
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _prueba  # noqa: E402  -- M-085: el primer caso lanza `python -I`; el resto corre en este proceso

AQUI = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(AQUI, 'auditar-cluster.py')
ESPERADOS = []
CLAVES = {'veredicto', 'origen', 'generado', 'categorias', 'hallazgos', 'sin_datos', 'no_mira'}
CLAVES_H = {'herramienta', 'categoria', 'regla', 'titulo', 'cwe', 'cve', 'severidad', 'archivo', 'linea', 'paquete',
            'version', 'arreglo', 'activo', 'huella', 'estado', 'motivo_supresion', 'vence'}
CABECERA = ('| Alias | Tipo | Ambiente | Destino | Expuesto a internet | Criticidad | Nivel maximo para la IA | '
            'Pruebas dinamicas | Ventana de cambios | Duenio (rol) |\n|---|---|---|---|---|---|---|---|---|---|\n')
FILAS = ('| `k8s-prueba` | cluster | prueba | `contexto-prueba` | no | media | N0 | no | | plataforma |\n'
         '| `k8s-nada` | cluster | prueba | `contexto-x` | no | baja | nada | no | | plataforma |\n'
         '| `web-prueba-1` | servidor | prueba | `lectura-web-prueba-1` | no | media | N1 | no | | operaciones |\n')
CLAVE_FALSA = 'AKIA' + 'ABCDEFGHIJKLMNOP'          # formato de clave de acceso, inventada
VALOR_FALSO = 'valor-' + 'que-no-debe-salir-1234'


def caso(nombre, ok, detalle=''):
    ESPERADOS.append((nombre, bool(ok), detalle))
    print('  %s %s%s' % ('ok  ' if ok else 'FALLA', nombre, ('  -- ' + str(detalle)[:500]) if (detalle and not ok) else ''))


def escribir(ruta, contenido):
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    with open(ruta, 'wb') as h:
        h.write(contenido if isinstance(contenido, bytes) else
                (contenido if isinstance(contenido, str) else json.dumps(contenido)).encode('utf-8'))
    return ruta


def correr(*args):
    rc, o, e = _prueba.lanzar(SCRIPT, args, env=None)
    return rc, o + e


def como_json(out):
    try:
        return json.loads(out)
    except ValueError:
        return {}


def lista(items):
    return {'apiVersion': 'v1', 'kind': 'List', 'items': list(items), 'metadata': {'resourceVersion': ''}}


def contenedor(nombre='app', imagen='registro.example/app@sha256:' + 'a' * 64, limites=True, cpu=True, sc=None, env=None):
    c = {'name': nombre, 'image': imagen}
    if limites:
        c['resources'] = {'limits': dict({'memory': '256Mi'}, **({'cpu': '500m'} if cpu else {}))}
    c['securityContext'] = sc if sc is not None else {'runAsNonRoot': True, 'allowPrivilegeEscalation': False}
    if env is not None:
        c['env'] = env
    return c


def pod(nombre='app-7d9f8-abcde', ns='equipo', contenedores=None, token=False, sa='app', duenio=('ReplicaSet', 'app-7d9f8'),
        hash_='7d9f8', **spec):
    p = {'apiVersion': 'v1', 'kind': 'Pod',
         'metadata': {'name': nombre, 'namespace': ns, 'labels': {'pod-template-hash': hash_} if hash_ else {}},
         'spec': {'serviceAccountName': sa, 'containers': contenedores or [contenedor()]}}
    if duenio:
        p['metadata']['ownerReferences'] = [{'kind': duenio[0], 'name': duenio[1], 'controller': True}]
    if token:
        p['spec']['volumes'] = [{'name': 'kube-api-access-x', 'projected': {'sources': [{'serviceAccountToken': {'path': 'token'}}]}}]
    p['spec'].update(spec)
    return p


def plugin_pod():
    return pod('calico-node-xyz', 'kube-system', [contenedor('calico-node', 'registro.example/calico/node@sha256:' + 'e' * 64)],
               duenio=('DaemonSet', 'calico-node'), hash_='', sa='calico-node')


def ns(nombre):
    return {'apiVersion': 'v1', 'kind': 'Namespace', 'metadata': {'name': nombre}}


def netpol(nombre, n, tipos=('Ingress', 'Egress'), selector=None, ingress=None):
    spec = {'podSelector': selector if selector is not None else {}, 'policyTypes': list(tipos)}
    if ingress is not None:
        spec['ingress'] = ingress
    return {'apiVersion': 'networking.k8s.io/v1', 'kind': 'NetworkPolicy', 'metadata': {'name': nombre, 'namespace': n}, 'spec': spec}


def binding(nombre, rol, sujetos, kind='ClusterRoleBinding', n=None, rol_kind='ClusterRole'):
    md = {'name': nombre}
    if n:
        md['namespace'] = n
    return {'apiVersion': 'rbac.authorization.k8s.io/v1', 'kind': kind, 'metadata': md,
            'roleRef': {'apiGroup': 'rbac.authorization.k8s.io', 'kind': rol_kind, 'name': rol}, 'subjects': sujetos}


def base():
    """Un cluster sano: lo que cada caso cambia sale de aca."""
    return {
        'pods': [pod(), plugin_pod()],
        'namespaces': [ns('equipo'), ns('kube-system'), ns('kube-public'), ns('kube-node-lease'), ns('default')],
        'networkpolicies': [netpol('negar-todo', 'equipo'), netpol('negar-todo', 'default')],
        'rolebindings': [binding('lee-app', 'view', [{'kind': 'ServiceAccount', 'name': 'app', 'namespace': 'equipo'}],
                                 kind='RoleBinding', n='equipo')],
        'clusterrolebindings': [binding('cluster-admin', 'cluster-admin', [{'kind': 'Group', 'name': 'system:masters'}]),
                                binding('system:kube-controller-manager', 'system:kube-controller-manager',
                                        [{'kind': 'User', 'name': 'system:kube-controller-manager'}])],
    }


def kube_bench(resultados, formato='nuevo'):
    control = {'id': '1', 'version': 'cis-1.8', 'text': 'Control Plane Security Configuration', 'node_type': 'master',
               'tests': [{'section': '1.1', 'desc': 'Control Plane Node Configuration Files', 'results': resultados}]}
    if formato == 'lista':
        return [control]
    return {'Controls': [control], 'Totals': {'total_pass': 0, 'total_fail': 0, 'total_warn': 0, 'total_info': 0}}


def resultado(num='1.1.1', estado='FAIL', puntuado=True, desc='Ensure that the API server pod specification file permissions are set'):
    return {'test_number': num, 'test_desc': desc, 'audit': 'stat -c %a /etc/kubernetes/manifests/kube-apiserver.yaml',
            'status': estado, 'scored': puntuado, 'remediation': 'chmod 600 ...', 'actual_value': VALOR_FALSO}


def main():
    tmp = tempfile.mkdtemp(prefix='probar-cluster-')
    raiz = os.path.join(tmp, 'repo')
    escribir(os.path.join(raiz, 'cerebro-digital', 'modulo-a', 'operacion', 'inventario.md'), '# Inventario\n\n' + CABECERA + FILAS)
    n = [0]

    def carpeta(datos, quitar=(), crudo=None):
        n[0] += 1
        c = os.path.join(tmp, 'exporte-%d' % n[0])
        os.makedirs(c)
        for recurso, items in datos.items():
            if recurso in quitar:
                continue
            escribir(os.path.join(c, 'k8s-%s.json' % recurso), lista(items))
        for nombre, contenido in (crudo or {}).items():
            escribir(os.path.join(c, nombre), contenido)
        return c

    def auditar(datos, *extra, **kw):
        return correr('--cluster', 'k8s-prueba', '--carpeta', carpeta(datos, **kw), '--raiz', raiz, *extra)

    def con_pod(p, **kw):
        d = base()
        d['pods'] = [p, plugin_pod()]
        return auditar(d, '--json', **kw)

    def reglas(d):
        return [(h['regla'], h['severidad']) for h in d.get('hallazgos', [])]

    # --- el inventario manda: sin alias autorizado de tipo cluster, no se informa nada
    rc, out = correr('--carpeta', carpeta(base()), '--raiz', raiz)
    caso('sin --cluster: SIN DATOS (2)', rc == 2 and 'SIN DATOS' in out, out)
    d = base()
    d['pods'][0]['spec']['containers'][0]['securityContext'] = {'privileged': True}
    rc, out = correr('--cluster', 'k8s-otro', '--carpeta', carpeta(d), '--raiz', raiz)
    caso('alias que no esta en el inventario: FRENA (1) y no informa nada', rc == 1 and 'FRENA' in out
         and 'K8S-PRIVILEGIADO' not in out, out)
    rc, out = correr('--cluster', 'k8s-otro', '--carpeta', carpeta(base()), '--raiz', raiz, '--json')
    d = como_json(out)
    caso('--json con FRENA: veredicto FRENA, sin hallazgos y con el motivo', rc == 1 and d.get('veredicto') == 'FRENA'
         and d.get('hallazgos') == [] and d.get('motivo'), out[:300])
    rc, out = correr('--cluster', 'web-prueba-1', '--carpeta', carpeta(base()), '--raiz', raiz)
    caso('alias de un servidor (no de tipo cluster): FRENA (1)', rc == 1 and 'FRENA' in out and 'cluster' in out, out)
    rc, out = correr('--cluster', 'k8s-nada', '--carpeta', carpeta(base()), '--raiz', raiz)
    caso('alias con nivel nada (ni leer): FRENA (1)', rc == 1 and 'FRENA' in out, out)
    rc, out = correr('--cluster', 'k8s-prueba', '--carpeta', carpeta(base()), '--raiz', os.path.join(tmp, 'sin-repo'))
    caso('sin inventario: SIN DATOS (2)', rc == 2 and 'SIN DATOS' in out, out)
    molde = os.path.join(tmp, 'repo-molde')
    escribir(os.path.join(molde, 'cerebro-digital', 'modulo-a', 'operacion', 'inventario.md'),
             CABECERA + '| `<alias>` | cluster | prueba | | | | N0 | | | |\n')
    rc, out = correr('--cluster', 'k8s-prueba', '--carpeta', carpeta(base()), '--raiz', molde)
    caso('inventario que es solo el molde: SIN DATOS (2)', rc == 2 and 'SIN DATOS' in out, out)
    rc, out = correr('--cluster', 'k8s-prueba', '--raiz', raiz)
    caso('sin --carpeta: SIN DATOS (2)', rc == 2 and 'SIN DATOS' in out, out)
    rc, out = correr('--cluster', 'k8s-prueba', '--carpeta', os.path.join(tmp, 'no-existe'), '--raiz', raiz)
    caso('--carpeta que no existe: SIN DATOS (2)', rc == 2, out)

    # --- el cluster sano
    rc, out = auditar(base())
    caso('cluster sano: OK (0)', rc == 0 and 'OK' in out, out)
    caso('el reporte termina con lo que no mira', 'Lo que este script NO mira' in out.strip().splitlines()[-1], out[-300:])
    rc, out = auditar(base(), '--json')
    d = como_json(out)
    caso('--json: el esquema comun, veredicto OK', rc == 0 and CLAVES <= set(d) and d.get('veredicto') == 'OK', out[:400])
    caso('--json es ASCII', all(ord(c) < 128 for c in out))
    caso('--json trae los chequeos y el activo', d.get('activo') == 'k8s-prueba' and len(d.get('chequeos', [])) >= 9, out[:400])

    # --- contenedores privilegiados y namespaces del host
    rc, out = con_pod(pod(contenedores=[contenedor(sc={'privileged': True, 'runAsNonRoot': True})]))
    d = como_json(out)
    caso('contenedor privilegiado: HALLAZGO (1), K8S-PRIVILEGIADO CRITICA', rc == 1 and ('K8S-PRIVILEGIADO', 'CRITICA') in reglas(d), out[:400])
    h = [x for x in d.get('hallazgos', []) if x['regla'] == 'K8S-PRIVILEGIADO']
    caso('el hallazgo trae el esquema comun, el alias y donde (namespace/carga)', h and CLAVES_H == set(h[0]) and h[0]['activo'] == 'k8s-prueba'
         and h[0]['categoria'] == 'cluster' and 'equipo/Deployment/app' in h[0]['archivo'] and len(h[0]['huella']) >= 12, h)
    p = pod(contenedores=[contenedor()], initContainers=[contenedor('init', sc={'privileged': True})])
    rc, out = con_pod(p)
    caso('initContainer privilegiado tambien cuenta', rc == 1 and ('K8S-PRIVILEGIADO', 'CRITICA') in reglas(como_json(out)), out[:300])
    for campo in ('hostNetwork', 'hostPID', 'hostIPC'):
        rc, out = con_pod(pod(**{campo: True}))
        caso('%s: HALLAZGO, K8S-HOST ALTA' % campo, rc == 1 and ('K8S-HOST', 'ALTA') in reglas(como_json(out)), out[:300])
    rc, out = con_pod(pod(hostNetwork=False))
    caso('hostNetwork: false no es hallazgo', rc == 0, out[:300])

    # --- limites de recursos
    rc, out = con_pod(pod(contenedores=[contenedor(limites=False)]))
    caso('sin limites: HALLAZGO, K8S-SIN-LIMITES MEDIA', rc == 1 and ('K8S-SIN-LIMITES', 'MEDIA') in reglas(como_json(out)), out[:300])
    rc, out = con_pod(pod(contenedores=[contenedor(cpu=False)]))
    caso('sin limite de CPU (con el de memoria): aviso BAJA, no frena con el umbral MEDIA', rc == 0
         and ('K8S-SIN-LIMITES', 'BAJA') in reglas(como_json(out)), out[:300])
    d = base()
    d['pods'][0]['spec']['containers'] = [contenedor(cpu=False)]
    rc, out = auditar(d, '--umbral', 'BAJA')
    caso('con --umbral BAJA el aviso de CPU frena', rc == 1, out[:300])

    # --- usuario root
    rc, out = con_pod(pod(contenedores=[contenedor(sc={'runAsUser': 0})]))
    caso('runAsUser 0: K8S-ROOT ALTA', rc == 1 and ('K8S-ROOT', 'ALTA') in reglas(como_json(out)), out[:300])
    rc, out = con_pod(pod(contenedores=[contenedor(sc={})]))
    caso('sin runAsNonRoot ni runAsUser: K8S-ROOT MEDIA (no se asegura)', rc == 1 and ('K8S-ROOT', 'MEDIA') in reglas(como_json(out)), out[:300])
    rc, out = con_pod(pod(contenedores=[contenedor(sc={})], securityContext={'runAsNonRoot': True, 'runAsUser': 1000}))
    caso('el securityContext del pod vale para el contenedor: sin hallazgo', rc == 0, out[:300])
    rc, out = con_pod(pod(contenedores=[contenedor(sc={'runAsUser': 0})], securityContext={'runAsNonRoot': True}))
    caso('el contenedor pisa al pod: runAsUser 0 cuenta', rc == 1 and ('K8S-ROOT', 'ALTA') in reglas(como_json(out)), out[:300])

    # --- imagenes
    for img, regla, sev, cod in (('registro.example/app:latest', 'K8S-IMAGEN-LATEST', 'ALTA', 1),
                                 ('registro.example/app', 'K8S-IMAGEN-LATEST', 'ALTA', 1),
                                 ('registro.example:5000/app', 'K8S-IMAGEN-LATEST', 'ALTA', 1),
                                 ('registro.example/app:1.4.2', 'K8S-IMAGEN-SIN-DIGEST', 'BAJA', 0)):
        rc, out = con_pod(pod(contenedores=[contenedor(imagen=img)]))
        caso('imagen %s: %s %s (sale %d)' % (img, regla, sev, cod), rc == cod and (regla, sev) in reglas(como_json(out)), out[:300])
    rc, out = con_pod(pod(contenedores=[contenedor(imagen='registro.example/app:latest@sha256:' + 'b' * 64)]))
    caso('latest con digest esta fijada: sin hallazgo', rc == 0 and not reglas(como_json(out)), out[:300])

    # --- token de la ServiceAccount
    rc, out = con_pod(pod(token=True, sa='sin-permisos'))
    caso('token montado de una cuenta sin ningun permiso: K8S-TOKEN BAJA (aviso, no frena)', rc == 0
         and ('K8S-TOKEN', 'BAJA') in reglas(como_json(out)), out[:300])
    rc, out = con_pod(pod(token=True, sa='app'))
    caso('token montado de una cuenta con un RoleBinding: sin hallazgo', rc == 0 and not reglas(como_json(out)), out[:300])
    rc, out = con_pod(pod(token=False, sa='sin-permisos'))
    caso('sin el token montado: sin hallazgo', rc == 0 and not reglas(como_json(out)), out[:300])
    rc, out = con_pod(pod(token=True, sa=''))
    caso('sin serviceAccountName es la default: token sin permisos cuenta', ('K8S-TOKEN', 'BAJA') in reglas(como_json(out)), out[:300])
    for grupo in ('system:serviceaccounts', 'system:serviceaccounts:equipo', 'system:authenticated'):
        d = base()
        d['pods'] = [pod(token=True, sa='otra'), plugin_pod()]
        d['clusterrolebindings'].append(binding('grupo-lee', 'view', [{'kind': 'Group', 'name': grupo}]))
        rc, out = auditar(d, '--json')
        caso('permisos por el grupo %s: la cuenta los tiene, sin K8S-TOKEN' % grupo, rc == 0 and not reglas(como_json(out)), out[:300])
    d = base()
    d['pods'] = [pod(token=True, sa='otra'), plugin_pod()]
    d['clusterrolebindings'].append(binding('otra-lee', 'view', [{'kind': 'ServiceAccount', 'name': 'otra', 'namespace': 'equipo'}]))
    rc, out = auditar(d, '--json')
    caso('cuenta con un ClusterRoleBinding: el token se necesita', rc == 0, out[:300])
    rc, out = auditar(base(), quitar=('rolebindings',))
    caso('sin el exporte de rolebindings: el chequeo del token es SIN DATOS (2)', rc == 2 and 'rolebindings' in out, out[-800:])

    # --- secretos en variables de entorno
    env = [{'name': 'DB_PASSWORD', 'value': VALOR_FALSO}, {'name': 'MODO', 'value': 'prueba'},
           {'name': 'API_TOKEN', 'valueFrom': {'secretKeyRef': {'name': 's', 'key': 'k'}}}]
    rc, out = con_pod(pod(contenedores=[contenedor(env=env)]))
    d = como_json(out)
    caso('una contrasena literal en env: K8S-SECRETO-ENV ALTA', rc == 1 and reglas(d).count(('K8S-SECRETO-ENV', 'ALTA')) == 1, out[:400])
    caso('el valor del secreto no sale nunca (json)', VALOR_FALSO not in out, out[:300])
    caso('nombra la variable, no el valor', any('DB_PASSWORD' in h['titulo'] for h in d.get('hallazgos', [])), out[:300])
    d0 = base()
    d0['pods'][0]['spec']['containers'] = [contenedor(env=env)]
    rc, out = auditar(d0)
    caso('el valor del secreto no sale nunca (texto)', rc == 1 and VALOR_FALSO not in out and 'K8S-SECRETO-ENV' in out, out[:300])
    rc, out = con_pod(pod(contenedores=[contenedor(env=[{'name': 'CONFIG_X', 'value': 'x ' + CLAVE_FALSA}])]))
    caso('un valor con formato de clave, aunque el nombre no lo diga: ALTA', rc == 1 and ('K8S-SECRETO-ENV', 'ALTA') in reglas(como_json(out))
         and CLAVE_FALSA not in out, out[:300])
    rc, out = con_pod(pod(contenedores=[contenedor(env=[{'name': 'PASSWORD_FILE', 'value': '/run/secrets/db'}])]))
    caso('PASSWORD_FILE nombra un archivo, no guarda el secreto: sin hallazgo', rc == 0, out[:300])
    rc, out = con_pod(pod(contenedores=[contenedor(env=[{'name': 'DB_PASSWORD', 'value': '$(CLAVE_MONTADA)'}])]))
    caso('$(VAR) sola es una referencia a otra variable, no un secreto: sin hallazgo', rc == 0 and not reglas(como_json(out)), out[:300])
    d = base()
    d['pods'].append(pod('agente-abc', 'kube-system', [contenedor('agente', env=[{'name': 'API_TOKEN', 'value': VALOR_FALSO}])],
                         duenio=('DaemonSet', 'agente'), hash_=''))
    rc, out = auditar(d, '--json')
    caso('un secreto literal en kube-system cuenta igual (solo el endurecimiento excluye el sistema)', rc == 1
         and ('K8S-SECRETO-ENV', 'ALTA') in reglas(como_json(out)), out[:300])
    d = base()
    d['pods'].append(pod('agente-abc', 'kube-system', [contenedor('agente', imagen='registro.example/agente:latest')],
                         duenio=('DaemonSet', 'agente'), hash_=''))
    rc, out = auditar(d, '--json')
    caso('una imagen latest en kube-system cuenta igual', rc == 1 and ('K8S-IMAGEN-LATEST', 'ALTA') in reglas(como_json(out)), out[:300])

    # --- NetworkPolicy de negar por defecto (solo en los namespaces con pods de la app)
    d = base()
    d['networkpolicies'] = [netpol('negar-todo', 'equipo')]
    rc, out = auditar(d, '--json')
    caso('namespace sin pods de la app y sin NetworkPolicy: no es hallazgo', rc == 0, out[:400])
    d['pods'].append(pod('web-1', 'default', duenio=None, hash_=''))
    rc, out = auditar(d, '--json')
    h = [x for x in como_json(out).get('hallazgos', []) if x['regla'] == 'K8S-NETPOL']
    caso('namespace con pods y sin NetworkPolicy: K8S-NETPOL (default), no los de sistema', rc == 1 and len(h) == 1 and 'default' in h[0]['archivo'], out[:400])
    d = base()
    dns = netpol('negar-todo', 'equipo')
    dns['spec']['egress'] = [{'to': [{'namespaceSelector': {}}], 'ports': [{'protocol': 'UDP', 'port': 53}, {'protocol': 'TCP', 'port': 53}]}]
    d['networkpolicies'] = [dns, netpol('negar-todo', 'default')]
    rc, out = auditar(d, '--json')
    caso('niega todo y deja salir solo al DNS (53): no es hallazgo (lo recomienda disenar-red.md)', rc == 0, out[:400])
    d = base()
    web = netpol('negar-todo', 'equipo')
    web['spec']['egress'] = [{'ports': [{'protocol': 'UDP', 'port': 53}, {'protocol': 'TCP', 'port': 443}]}]
    d['networkpolicies'] = [web]
    rc, out = auditar(d, '--json')
    h = [x for x in como_json(out).get('hallazgos', []) if x['regla'] == 'K8S-NETPOL']
    caso('deja salir a 443 ademas del DNS: K8S-NETPOL (salida)', rc == 1 and len(h) == 1 and 'salida' in h[0]['titulo'], out[:400])
    d = base()
    d['networkpolicies'] = [netpol('negar-entrada', 'equipo', tipos=('Ingress',)), netpol('negar-todo', 'default')]
    rc, out = auditar(d, '--json')
    h = [x for x in como_json(out).get('hallazgos', []) if x['regla'] == 'K8S-NETPOL']
    caso('niega la entrada pero no la salida: K8S-NETPOL (salida)', rc == 1 and len(h) == 1 and 'salida' in h[0]['titulo'], out[:400])
    d = base()
    d['networkpolicies'] = [netpol('deja-pasar', 'equipo', ingress=[{}]), netpol('negar-todo', 'default'),
                            netpol('elige-unos', 'equipo', selector={'matchLabels': {'app': 'x'}})]
    rc, out = auditar(d, '--json')
    h = [x for x in como_json(out).get('hallazgos', []) if x['regla'] == 'K8S-NETPOL']
    caso('una politica que deja pasar o que elige solo unos pods no niega por defecto', rc == 1 and len(h) == 1 and 'equipo' in h[0]['archivo'], out[:400])
    d = base()
    d['networkpolicies'].append(netpol('sin-tipos', 'otro'))
    d['networkpolicies'][-1]['spec'].pop('policyTypes')
    d['namespaces'].append(ns('otro'))
    d['pods'].append(pod('x-1', 'otro', duenio=None, hash_=''))
    rc, out = auditar(d, '--json')
    h = [x for x in como_json(out).get('hallazgos', []) if x['regla'] == 'K8S-NETPOL']
    caso('sin policyTypes niega solo la entrada (Kubernetes asume Ingress)', rc == 1 and len(h) == 1 and 'otro' in h[0]['archivo']
         and 'salida' in h[0]['titulo'], out[:400])
    d = base()
    d['pods'] = [pod()]
    rc, out = auditar(d)
    caso('sin un plugin de red que aplique las NetworkPolicy: SIN DATOS (2)', rc == 2 and 'plugin' in out, out[-800:])
    d = base()
    d['pods'] = [pod(), pod('canal-ventas-1', 'equipo', [contenedor('canal-ventas', 'registro.example/canal-ventas@sha256:' + 'c' * 64)],
                         duenio=('ReplicaSet', 'canal-ventas-5f6'), hash_='5f6')]
    rc, out = auditar(d)
    caso('una app que se llama canal-ventas no es el plugin canal: SIN DATOS (2)', rc == 2 and 'plugin' in out, out[-800:])
    d = base()
    d['pods'] = [pod(), pod('red-1', 'equipo', [contenedor('red', 'registro.example/calico/node:v3.29.1')],
                         duenio=('ReplicaSet', 'red-5f6'), hash_='5f6')]
    rc, out = auditar(d)
    caso('la imagen del plugin en un pod comun (ni de sistema ni DaemonSet) no cuenta: SIN DATOS (2)', rc == 2, out[-800:])
    d = base()
    d['pods'] = [pod(), pod('cilium-x', 'cilium-red', [contenedor('agente', 'quay.example/cilium/cilium:v1.16.1')],
                         duenio=('DaemonSet', 'cilium'), hash_='')]
    rc, out = auditar(d)
    caso('un DaemonSet con la imagen cilium/cilium en otro namespace: plugin visto, OK', rc == 0, out[-800:])
    d = base()
    d['pods'] = [plugin_pod()]
    rc, out = auditar(d)
    caso('cero pods de la app evaluados: SIN DATOS (2) y sugiere --incluir-sistema', rc == 2 and '--incluir-sistema' in out, out[-800:])
    rc, out = auditar(base(), quitar=('networkpolicies',))
    caso('sin el exporte de networkpolicies: SIN DATOS (2)', rc == 2 and 'networkpolicies' in out, out[-800:])

    # --- cluster-admin
    d = base()
    d['clusterrolebindings'].append(binding('admin-de-alguien', 'cluster-admin', [{'kind': 'User', 'name': 'persona@example.com'}]))
    rc, out = auditar(d, '--json')
    caso('cluster-admin a un usuario que no es de sistema: K8S-CLUSTER-ADMIN CRITICA', rc == 1
         and ('K8S-CLUSTER-ADMIN', 'CRITICA') in reglas(como_json(out)), out[:300])
    d = base()
    d['clusterrolebindings'].append(binding('ci', 'cluster-admin', [{'kind': 'ServiceAccount', 'name': 'despliegue', 'namespace': 'ci'}]))
    rc, out = auditar(d, '--json')
    caso('cluster-admin a una ServiceAccount fuera de kube-system: CRITICA', rc == 1
         and ('K8S-CLUSTER-ADMIN', 'CRITICA') in reglas(como_json(out)), out[:300])
    d = base()
    d['rolebindings'].append(binding('admin-ns', 'cluster-admin', [{'kind': 'Group', 'name': 'equipo-dev'}], kind='RoleBinding', n='equipo'))
    rc, out = auditar(d, '--json')
    caso('RoleBinding a cluster-admin en un namespace: ALTA', rc == 1 and ('K8S-CLUSTER-ADMIN', 'ALTA') in reglas(como_json(out)), out[:300])
    d = base()
    d['rolebindings'].append(binding('rol-propio', 'cluster-admin', [{'kind': 'User', 'name': 'x'}], kind='RoleBinding', n='equipo', rol_kind='Role'))
    rc, out = auditar(d, '--json')
    caso('un Role que se llama cluster-admin no es el ClusterRole: sin hallazgo', rc == 0, out[:300])
    rc, out = auditar(base(), quitar=('clusterrolebindings',))
    caso('sin el exporte de clusterrolebindings: SIN DATOS (2)', rc == 2 and 'clusterrolebindings' in out, out[-800:])
    for tipo, nombre in (('Group', 'system:anonymous'), ('Group', 'system:unauthenticated'), ('Group', 'system:authenticated'),
                         ('Group', 'system:serviceaccounts'), ('User', 'system:kube-inventado'),
                         ('ServiceAccount', 'tiller')):
        d = base()
        suj = {'kind': tipo, 'name': nombre}
        if tipo == 'ServiceAccount':
            suj['namespace'] = 'kube-system'
        d['clusterrolebindings'].append(binding('peligro', 'cluster-admin', [suj]))
        rc, out = auditar(d, '--json')
        caso('cluster-admin a %s %s: CRITICA (no se exime por el prefijo ni por kube-system)' % (tipo, nombre), rc == 1
             and ('K8S-CLUSTER-ADMIN', 'CRITICA') in reglas(como_json(out)), out[:300])
    d = base()
    d['clusterrolebindings'].append(binding('ccm', 'cluster-admin', [{'kind': 'User', 'name': 'system:kube-controller-manager'}]))
    rc, out = auditar(d)
    caso('cluster-admin a system:kube-controller-manager (componente conocido): sin hallazgo', rc == 0, out[:300])
    kubeadm = binding('kubeadm:cluster-admins', 'cluster-admin', [{'kind': 'Group', 'name': 'kubeadm:cluster-admins'}])
    aks = binding('aks-cluster-admin-binding', 'cluster-admin', [{'kind': 'User', 'name': 'clusterAdmin'}])
    for nombre, b, dist in (('kubeadm', kubeadm, 'kubeadm'), ('AKS', aks, 'aks')):
        d = base()
        d['clusterrolebindings'].append(b)
        rc, out = auditar(d)
        caso('el binding que trae %s, sin --distribucion: CRITICA' % nombre, rc == 1 and 'K8S-CLUSTER-ADMIN' in out, out[:300])
        rc, out = auditar(d, '--distribucion', dist)
        caso('el binding que trae %s, con --distribucion %s: exceptuado y dicho' % (nombre, dist), rc == 0 and 'exceptuado' in out, out[:600])
    d = base()
    d['clusterrolebindings'].append(binding('kubeadm:cluster-admins', 'cluster-admin', [{'kind': 'User', 'name': 'persona'}]))
    rc, out = auditar(d, '--distribucion', 'kubeadm')
    caso('con el nombre de la distribucion pero otro sujeto: CRITICA igual', rc == 1 and 'K8S-CLUSTER-ADMIN' in out, out[:300])

    # --- lo de sistema se excluye; los pods de una misma carga se cuentan una vez
    d = base()
    d['pods'].append(pod('kube-proxy-abc', 'kube-system', [contenedor('kube-proxy', sc={'privileged': True})], hostNetwork=True,
                         duenio=('DaemonSet', 'kube-proxy'), hash_=''))
    rc, out = auditar(d)
    caso('kube-system se excluye por defecto', rc == 0, out[:300])
    rc, out = auditar(d, '--incluir-sistema')
    caso('con --incluir-sistema, kube-system cuenta', rc == 1 and 'K8S-PRIVILEGIADO' in out, out[:300])
    rc, out = con_pod(pod(ephemeralContainers=[{'name': 'depurar', 'image': 'registro.example/depurar@sha256:' + 'd' * 64,
                                                'securityContext': {'runAsNonRoot': True}}]))
    caso('un contenedor efimero no lleva limites (Kubernetes no los acepta): sin K8S-SIN-LIMITES', rc == 0
         and not reglas(como_json(out)), out[:300])
    d = base()
    priv = [contenedor(sc={'privileged': True, 'runAsNonRoot': True})]
    d['pods'] = [pod('app-7d9f8-aaaaa', contenedores=priv), pod('app-7d9f8-bbbbb', contenedores=copy.deepcopy(priv)), plugin_pod()]
    rc, out = auditar(d, '--json')
    caso('dos replicas del mismo Deployment: un solo hallazgo', rc == 1 and reglas(como_json(out)).count(('K8S-PRIVILEGIADO', 'CRITICA')) == 1, out[:300])

    # --- exportes que no sirven
    rc, out = auditar(base(), quitar=('pods',))
    caso('sin el exporte de pods: SIN DATOS (2)', rc == 2 and 'pods' in out, out[-800:])
    d = base()
    d['pods'] = []
    rc, out = auditar(d)
    caso('exporte de pods vacio: SIN DATOS (2), cero pods no es un cluster sano', rc == 2, out[-800:])
    d = base()
    d['pods'] = [ns('equipo')]
    rc, out = auditar(d)
    caso('k8s-pods.json con otra clase de objeto: SIN DATOS (2)', rc == 2, out[-800:])
    rc, out = auditar(base(), quitar=('pods',), crudo={'k8s-pods.json': 'esto no es json'})
    caso('k8s-pods.json ilegible: SIN DATOS (2)', rc == 2, out[-800:])
    d = base()
    d['pods'][0]['spec']['containers'][0]['securityContext'] = {'privileged': True, 'runAsNonRoot': True}
    rc, out = auditar(d, quitar=('networkpolicies',))
    caso('HALLAZGO y un chequeo sin datos a la vez: sale 1 y dice SIN DATOS', rc == 1 and 'SIN DATOS' in out, out[-800:])
    d = base()
    d['pods'].append({'apiVersion': 'v1', 'kind': 'Secret', 'metadata': {'name': 's', 'namespace': 'equipo'},
                      'data': {'clave': VALOR_FALSO}})
    rc, out = auditar(d)
    caso('un Secret metido en el exporte: no se lee, no se imprime y el exporte no vale', rc == 2 and VALOR_FALSO not in out
         and 'Secret' in out, out[-600:])
    d = base()
    d['pods'][0]['metadata']['namespace'] = 'equipo\x1b[31m'
    d['pods'][0]['spec']['containers'][0]['securityContext'] = {'privileged': True}
    d['namespaces'].append(ns('equipo\x1b[31m'))
    d['networkpolicies'].append(netpol('negar-todo', 'equipo\x1b[31m'))
    rc, out = auditar(d)
    caso('lo que viene del cluster es dato: sin caracteres de control', '\x1b' not in out, repr(out[:300]))

    # --- kube-bench
    def con_bench(contenido, *extra):
        c = carpeta(base())
        ruta = escribir(os.path.join(c, 'kb.json'), contenido)
        return correr('--cluster', 'k8s-prueba', '--carpeta', c, '--kube-bench', ruta, '--raiz', raiz, *extra)

    rc, out = con_bench(kube_bench([resultado(), resultado('1.1.2', 'PASS'), resultado('1.1.3', 'WARN', False)]), '--json')
    d = como_json(out)
    h = [x for x in d.get('hallazgos', []) if x['herramienta'] == 'kube-bench']
    caso('kube-bench con un FAIL puntuado: HALLAZGO, categoria host, ALTA', rc == 1 and d.get('categorias', {}).get('host', {}).get('estado') == 'HALLAZGO'
         and any(x['regla'] == 'CIS-1.1.1' and x['severidad'] == 'ALTA' and x['categoria'] == 'host' and x['activo'] == 'k8s-prueba' for x in h), out[:500])
    caso('kube-bench: el PASS no es hallazgo y el WARN queda BAJA', not any(x['regla'] == 'CIS-1.1.2' for x in h)
         and any(x['regla'] == 'CIS-1.1.3' and x['severidad'] == 'BAJA' for x in h), h)
    caso('kube-bench: el valor actual y la orden de auditoria no se copian', VALOR_FALSO not in out and 'stat -c' not in out, out[:300])
    rc, out = con_bench(kube_bench([resultado(estado='FAIL', puntuado=False)]), '--json')
    caso('kube-bench FAIL no puntuado: MEDIA', rc == 1 and ('CIS-1.1.1', 'MEDIA') in reglas(como_json(out)), out[:300])
    rc, out = con_bench(kube_bench([resultado(estado='PASS')]))
    caso('kube-bench todo PASS: OK (0)', rc == 0, out[:400])
    rc, out = con_bench(kube_bench([resultado()], formato='lista'), '--json')
    caso('kube-bench en el formato viejo (lista de controles): se lee', rc == 1 and ('CIS-1.1.1', 'ALTA') in reglas(como_json(out)), out[:300])
    rc, out = con_bench(kube_bench([]))
    caso('kube-bench sin resultados: SIN DATOS (2)', rc == 2 and 'kube-bench' in out, out[-600:])
    rc, out = con_bench('')
    caso('kube-bench vacio: SIN DATOS (2)', rc == 2, out[-600:])
    rc, out = con_bench({'otra': 'cosa'})
    caso('un JSON que no es de kube-bench: SIN DATOS (2)', rc == 2, out[-600:])
    rc, out = correr('--cluster', 'k8s-prueba', '--carpeta', carpeta(base()), '--kube-bench', os.path.join(tmp, 'no.json'), '--raiz', raiz)
    caso('--kube-bench que no existe: SIN DATOS (2)', rc == 2, out[-600:])

    with open(SCRIPT, 'rb') if os.path.isfile(SCRIPT) else io.BytesIO(b'\xff') as h:
        texto = h.read()
    caso('auditar-cluster.py es ASCII puro', all(b < 128 for b in texto))
    caso('el docstring es crudo (r"""): los comandos se copian tal cual', b'\nr"""' in texto or texto.startswith(b'r"""'))
    caso('el docstring avisa que el exporte trae valores literales y last-applied, y que la carpeta se borra',
         b'last-applied' in texto and b'se borra' in texto)
    rc, out = auditar(base())
    caso('lo que no mira nombra el token por volumen default-token-* de los clusters viejos', 'default-token' in out, out[-400:])
    caso('auditar-cluster.py no llama a kubectl ni abre la red', b'subprocess' not in texto and b'urllib' not in texto and b'socket' not in texto)

    shutil.rmtree(tmp, onerror=lambda f, p, e: (os.chmod(p, stat.S_IWRITE), f(p)))
    fallas = [x for x, ok, _ in ESPERADOS if not ok]
    print()
    print('%s -- %d casos, %d fallas' % ('FALLA' if fallas else 'OK', len(ESPERADOS), len(fallas)))
    return 1 if fallas else 0


if __name__ == '__main__':
    sys.exit(main())
