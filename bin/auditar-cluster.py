#!/usr/bin/env python3
r"""La configuracion de un cluster de Kubernetes que ya corre, leida de los exportes de kubectl que guardo una persona
(y, si se pasa, el reporte JSON de kube-bench), normalizada al esquema comun de hallazgos (bin/seguridad/normalizar.py).
SOLO LECTURA: este script nunca se conecta a un cluster.

    python -I bin/auditar-cluster.py --cluster <alias> --carpeta <exportes>  [--kube-bench <kube-bench.json>]
    opciones: --umbral MEDIA|ALTA|BAJA (por defecto MEDIA)  --incluir-sistema  --distribucion kubeadm|aks
              --modulo <slug>  --raiz <repo>  --json

LO QUE CORRE LA PERSONA (no la IA), con una identidad de SOLO LECTURA y SIN permiso sobre secrets (un ClusterRole
propio con get y list de pods, namespaces, networkpolicies, rolebindings y clusterrolebindings; el rol "view" no
alcanza para los dos ultimos), parada en el contexto del cluster que el inventario llama <alias>:

    mkdir exporte-cluster && cd exporte-cluster
    for r in pods namespaces networkpolicies rolebindings clusterrolebindings; do
      kubectl get "$r" -A -o json > "k8s-$r.json"
    done
    kube-bench run --json > kube-bench.json        (opcional: en un nodo, o como Job; lo corre la persona)

CUIDADO CON LA CARPETA. El exporte de pods trae los valores literales de las variables de entorno (justo lo que
K8S-SECRETO-ENV busca) y la anotacion kubectl.kubernetes.io/last-applied-configuration, que repite el manifiesto
entero. Va a borrador/seguridad/, no se versiona ni se publica, y se borra cuando termina la auditoria. Los Secrets
NO se exportan nunca (leer un secreto es N3): un exporte que trae un objeto Secret no vale (SIN DATOS) y de el no se
lee ni se imprime nada.

Tres estados, nunca dos:  0 = OK   1 = HALLAZGO (o FRENA: el alias no esta autorizado)   2 = SIN DATOS
Con un HALLAZGO y un chequeo sin datos a la vez sale 1, y la linea de ese chequeo dice SIN DATOS.

LAS REGLAS (categoria cluster; severidad fija; frena lo que esta en el umbral o por encima, por defecto MEDIA):
  K8S-PRIVILEGIADO   CRITICA  un contenedor (tambien init o efimero) con securityContext.privileged: true
  K8S-HOST           ALTA     el pod comparte la red, los procesos o el IPC del nodo (hostNetwork, hostPID, hostIPC)
  K8S-SIN-LIMITES    MEDIA    un contenedor sin limite de memoria (sin limites, o solo con el de CPU)
                     BAJA     con el de memoria pero sin el de CPU (aviso: hay quien no lo pone a proposito)
                              (los efimeros no cuentan: Kubernetes no les acepta limites)
  K8S-ROOT           ALTA     runAsUser 0 (el del contenedor pisa al del pod)
                     MEDIA    ni runAsNonRoot: true ni un runAsUser distinto de 0: nada asegura que no corra como root
  K8S-IMAGEN-LATEST  ALTA     una imagen sin etiqueta o con :latest, y sin digest
  K8S-IMAGEN-SIN-DIGEST BAJA  una imagen con etiqueta pero sin @sha256: (aviso, como en auditar-iac.py)
  K8S-TOKEN          BAJA     el pod tiene montado el token de su ServiceAccount y esa cuenta no tiene ningun permiso:
                              ningun RoleBinding ni ClusterRoleBinding la nombra, ni a un grupo que la incluye
                              (system:serviceaccounts, system:serviceaccounts:<namespace>, system:authenticated)
  K8S-SECRETO-ENV    ALTA     una variable de entorno con un valor literal cuyo nombre dice que guarda un secreto,
                              o con un valor de formato conocido (criterio comun: bin/auditoria/secretos.py); se
                              imprime el nombre de la variable, nunca el valor. $(OTRA_VARIABLE) sola es una
                              referencia, no un secreto
  K8S-NETPOL         MEDIA    un namespace con pods de la app sin una NetworkPolicy que elija todos sus pods
                              (podSelector vacio) y niegue por defecto la entrada y la salida (sin reglas que dejen
                              pasar; dejar salir solo al DNS, puerto 53, vale como negar, como pide disenar-red.md).
                              Sin policyTypes, Kubernetes asume solo Ingress. Sin un plugin de red que las aplique a la
                              vista, el chequeo es SIN DATOS: las NetworkPolicy no hacen nada (DEC-007). El plugin se
                              reconoce por el repositorio de la imagen (calico/node, cilium/cilium, antrea/antrea-*,
                              weaveworks/weave-kube, cloudnativelabs/kube-router, amazon/aws-network-policy-agent,
                              containernetworking/azure-npm), solo en un pod de sistema o de un DaemonSet
  K8S-CLUSTER-ADMIN  CRITICA  un ClusterRoleBinding al ClusterRole cluster-admin para cualquier sujeto que no este en la
                              lista exacta de componentes (Group system:masters; User system:kube-controller-manager,
                              system:kube-scheduler, system:kube-proxy). Ni el prefijo system: ni kube-system eximen:
                              system:anonymous, system:authenticated o una ServiceAccount de kube-system cuentan
                     ALTA     lo mismo con un RoleBinding (administrador de todo un namespace)
                              Con --distribucion, se exceptuan los bindings que esa distribucion trae, por nombre del
                              binding Y sujeto exactos (lista DISTRIBUCIONES), y se dice cuales se exceptuaron
  kube-bench (categoria host): FAIL puntuado ALTA, FAIL no puntuado MEDIA, WARN BAJA (revisar a mano); PASS e INFO no
  son hallazgos. Regla CIS-<numero>; se copia la descripcion del control, nunca la orden ni el valor actual.

  Los pods de los namespaces kube-system, kube-public y kube-node-lease no cuentan para el endurecimiento de los pods
  (privilegiados, namespaces del host, limites, root): los componentes del sistema necesitan el nodo; --incluir-sistema
  los suma. Las demas reglas los miran siempre. Las replicas de una misma carga se cuentan una vez.

SIN DATOS: falta un exporte o no se puede leer, trae otra clase de objeto (o un Secret), el de pods o el de namespaces
esta vacio, no hay ningun pod de la app para el endurecimiento (cero pods no es un cluster sano), o no se ve el plugin
de red; kube-bench vacio, ilegible o sin resultados. FRENA (1): el alias no figura en el inventario, no es de tipo
cluster o no esta autorizado hasta N0; no se informa nada. SIN DATOS (2) si no hay inventario o es solo el molde.

POR QUE EXISTE. auditar-iac.py mira los manifiestos del repositorio; lo que corre en el cluster puede no ser eso (un
kubectl apply a mano, un Helm de otro equipo, un namespace que nadie declaro). Esto cuenta lo que corre, siempre igual,
sobre lo que exporto una persona: la IA no toca el cluster (GATE de SERVIDOR).

QUE NO HACE. No se conecta a ningun cluster ni a la red, no corre kubectl ni kube-bench, no escribe nada. El cluster se
nombra por su alias del inventario autorizado (bin/operacion/inventario.py). Solo biblioteca estandar. ASCII puro.
"""

import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from auditoria import secretos  # noqa: E402  el criterio comun de que es un secreto
from operacion import inventario  # noqa: E402  el unico lector del inventario
from seguridad import normalizar  # noqa: E402  el esquema comun y sus reglas

OK, HALLAZGO, SIN_DATOS = 0, 1, 2
NOMBRE = {OK: 'OK', HALLAZGO: 'HALLAZGO', SIN_DATOS: 'SIN DATOS'}
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ORIGEN = 'auditar-cluster'
NIVELES = ('INFO', 'BAJA', 'MEDIA', 'ALTA', 'CRITICA')
UMBRALES = ('MEDIA', 'ALTA', 'BAJA')
SISTEMA = ('kube-system', 'kube-public', 'kube-node-lease')
ENDURECIMIENTO = ('privilegiados', 'namespaces del host', 'limites de recursos', 'usuario root')
# recurso exportado -> la clase de objeto que tiene que traer
EXPORTES = (('pods', 'Pod'), ('namespaces', 'Namespace'), ('networkpolicies', 'NetworkPolicy'),
            ('rolebindings', 'RoleBinding'), ('clusterrolebindings', 'ClusterRoleBinding'))
PUEDEN_ESTAR_VACIOS = ('networkpolicies', 'rolebindings')
# El final del repositorio de la imagen de un plugin de red que aplica NetworkPolicy (componentes enteros).
PLUGINS_RED = (('calico', 'node'), ('cilium', 'cilium'), ('antrea', 'antrea-agent-ubuntu'), ('antrea', 'antrea-ubuntu'),
               ('antrea', 'antrea-agent'), ('weaveworks', 'weave-kube'), ('cloudnativelabs', 'kube-router'),
               ('amazon', 'aws-network-policy-agent'), ('containernetworking', 'azure-npm'))
# Los sujetos de sistema que pueden tener cluster-admin: lista exacta, nunca por prefijo.
COMPONENTES = {('Group', 'system:masters'), ('User', 'system:kube-controller-manager'),
               ('User', 'system:kube-scheduler'), ('User', 'system:kube-proxy')}
# Los bindings a cluster-admin que trae cada distribucion: (nombre del binding, clase del sujeto, nombre del sujeto).
DISTRIBUCIONES = {'kubeadm': (('kubeadm:cluster-admins', 'Group', 'kubeadm:cluster-admins'),),   # kubeadm 1.29+
                  'aks': (('aks-cluster-admin-binding', 'User', 'clusterAdmin'),)}                 # cuentas locales de AKS
GRUPOS_DE_CUENTAS = ('system:serviceaccounts', 'system:authenticated')
REFERENCIA = re.compile(r'^\$\([A-Za-z_][A-Za-z0-9_]*\)$')
CONTROL = re.compile(r'[\x00-\x1f\x7f-\x9f]')
NO_MIRA = ('que el exporte sea del cluster del alias y de hoy: lo dice la persona que lo exporto, el exporte no lo trae',
           'los manifiestos del repositorio: los mira auditar-iac.py',
           'los Deployment o CronJob escalados a cero o que todavia no corrieron (se mira lo que corre: los pods)',
           'el token montado por un volumen secret default-token-* de los clusters viejos (antes de 1.24): solo el proyectado',
           'si un token sin permisos se usa para otra cosa (TokenReview, un gestor de secretos): eso lo dice quien lo opera',
           'los permisos amplios que no son cluster-admin (comodines en un Role propio, escalar, impersonar)',
           'si las NetworkPolicy dejan pasar justo los flujos de la ficha red: lo mira una persona contra la ficha',
           'un plugin de red que no esta en la lista (el chequeo da SIN DATOS: lo confirma una persona con DEC-007)',
           'las vulnerabilidades de las imagenes: las mira escanear-imagenes.py',
           'Pod Security Admission, los webhooks de admision, los nodos y el plano de control (eso ultimo, solo con kube-bench)',
           'pods de Windows (sus campos de seguridad son otros)')


def limpio(texto, largo=140):
    """Lo que viene del cluster es dato: a la salida va sin caracteres de control y acotado."""
    t = CONTROL.sub('', str(texto if texto is not None else ''))
    return t if len(t) <= largo else t[:largo - 3] + '...'


def leer_json(ruta, que):
    """(datos, motivo). datos es None si no se pudo leer."""
    if not ruta or not os.path.isfile(ruta):
        return None, 'no existe %s (%s)' % (que, os.path.basename(ruta or 'sin ruta'))
    try:
        with open(ruta, 'rb') as h:
            crudo = h.read()
    except OSError as e:
        return None, 'no se pudo leer %s: %s' % (que, e)
    if not crudo.strip():
        return None, '%s esta vacio' % que
    try:
        return json.loads(crudo.decode('utf-8-sig')), ''
    except (ValueError, UnicodeDecodeError):
        return None, '%s no es un JSON legible' % que


def leer_exportes(carpeta):
    """{recurso: items} de lo que se pudo leer, y {recurso: motivo} de lo que no."""
    datos, faltan = {}, {}
    for recurso, clase in EXPORTES:
        nombre = 'k8s-%s.json' % recurso
        ruta = os.path.join(carpeta, nombre)
        d, motivo = leer_json(ruta, nombre) if os.path.isfile(ruta) else (None, 'falta %s' % nombre)
        if d is None:
            faltan[recurso] = '%s (kubectl get %s -A -o json)' % (motivo, recurso)
            continue
        items = d.get('items') if isinstance(d, dict) else None
        if not isinstance(items, list):
            faltan[recurso] = '%s no es la salida de kubectl get -o json (le falta items)' % nombre
            continue
        clases = sorted(set(str(i.get('kind', '?')) if isinstance(i, dict) else '?' for i in items) - {clase})
        if clases:
            faltan[recurso] = '%s trae objetos de clase %s y tiene que traer solo %s%s' % (
                nombre, limpio(', '.join(clases), 60), clase, ' (un Secret no se exporta nunca: no se lee)' if 'Secret' in clases else '')
            continue
        if not items and recurso not in PUEDEN_ESTAR_VACIOS:
            faltan[recurso] = '%s no trae ningun objeto: cero %s no dice que el cluster este sano' % (nombre, recurso)
            continue
        datos[recurso] = items
    return datos, faltan


def md(obj):
    return obj.get('metadata') or {} if isinstance(obj, dict) else {}


def dueno(p):
    """La ownerReference que controla el pod, o {}."""
    duenos = [o for o in md(p).get('ownerReferences') or [] if isinstance(o, dict)]
    return next((o for o in duenos if o.get('controller')), duenos[0]) if duenos else {}


def carga_de(p):
    """(namespace, clase, nombre) de la carga a la que pertenece un pod: las replicas se cuentan una vez."""
    m = md(p)
    n = m.get('namespace') or 'default'
    d = dueno(p)
    if not d:
        return n, 'Pod', m.get('name', '?')
    clase, nombre = str(d.get('kind', '?')), str(d.get('name', '?'))
    hash_ = str((m.get('labels') or {}).get('pod-template-hash') or '')
    if clase == 'ReplicaSet' and hash_ and nombre.endswith('-' + hash_):
        return n, 'Deployment', nombre[:-len(hash_) - 1]
    if clase == 'Job' and re.search(r'-\d{6,}$', nombre):
        return n, 'CronJob', re.sub(r'-\d{6,}$', '', nombre)
    return n, clase, nombre


def contenedores(spec):
    """(campo, contenedor) de los init, los comunes y los efimeros."""
    for campo in ('initContainers', 'containers', 'ephemeralContainers'):
        for c in spec.get(campo) or []:
            if isinstance(c, dict):
                yield campo, c


def nuevo(regla, titulo, severidad, activo, donde, clave='', categoria='cluster', herramienta=ORIGEN):
    return normalizar.hallazgo(
        herramienta=herramienta, categoria=categoria, regla=regla, titulo=limpio(titulo, 160), severidad=severidad,
        archivo=limpio(donde, 160), activo=activo,
        huella=normalizar.huella(herramienta, regla, limpio(donde, 160), 0, '', categoria, limpio(clave, 120) or '-'))


def repositorio(img):
    """Los componentes del repositorio de una imagen, sin etiqueta ni digest, en minusculas."""
    img = str(img or '').split('@', 1)[0].lower()
    partes = img.split('/')
    if ':' in partes[-1]:
        partes[-1] = partes[-1].rsplit(':', 1)[0]
    return partes


def imagen_mala(img):
    """(regla, severidad) o None. Una imagen con digest esta fijada aunque diga latest."""
    img = str(img or '')
    if '@sha256:' in img:
        return None
    ultimo = img.rsplit('/', 1)[-1]
    if ':' not in ultimo or ultimo.rsplit(':', 1)[1] == 'latest':
        return 'K8S-IMAGEN-LATEST', 'ALTA'
    return 'K8S-IMAGEN-SIN-DIGEST', 'BAJA'


def efectivo(c, spec, campo):
    """El valor del securityContext del contenedor, o el del pod si el contenedor no lo dice."""
    sc = c.get('securityContext') or {}
    if campo in sc:
        return sc[campo]
    return (spec.get('securityContext') or {}).get(campo)


def token_montado(spec):
    if spec.get('automountServiceAccountToken') is False:
        return False
    for v in spec.get('volumes') or []:
        for s in ((v or {}).get('projected') or {}).get('sources') or []:
            if isinstance(s, dict) and 'serviceAccountToken' in s:
                return True
    return False


def con_permisos(datos):
    """({(namespace, cuenta)}, {grupos}) que tienen algun RoleBinding o ClusterRoleBinding."""
    cuentas, grupos = set(), set()
    for b in datos.get('rolebindings', []) + datos.get('clusterrolebindings', []):
        for s in b.get('subjects') or []:
            if not isinstance(s, dict):
                continue
            if s.get('kind') == 'ServiceAccount':
                cuentas.add((s.get('namespace') or md(b).get('namespace') or 'default', s.get('name')))
            elif s.get('kind') == 'Group':
                grupos.add(str(s.get('name', '')))
    return cuentas, grupos


def tiene_permisos(n, cuenta, cuentas, grupos):
    return (n, cuenta) in cuentas or bool(grupos & set(GRUPOS_DE_CUENTAS + ('system:serviceaccounts:' + n,)))


def es_app(n, incluir_sistema):
    return incluir_sistema or n not in SISTEMA


def reglas_de_pods(datos, activo, incluir_sistema):
    """({chequeo: [hallazgos]}, pods de la app evaluados para el endurecimiento)."""
    por = dict((k, []) for k in ENDURECIMIENTO + ('imagenes', 'token de la cuenta', 'secretos en variables'))
    vistos, app = set(), 0
    cuentas, grupos = con_permisos(datos)
    rbac = 'rolebindings' in datos and 'clusterrolebindings' in datos

    def agregar(chequeo, h):
        clave = (h['regla'], h['archivo'], h['huella'])
        if clave not in vistos:
            vistos.add(clave)
            por[chequeo].append(h)

    for p in datos.get('pods', []):
        n, clase, nombre = carga_de(p)
        endurecer = es_app(n, incluir_sistema)
        app += 1 if endurecer else 0
        donde = '%s/%s/%s' % (n, clase, nombre)
        spec = p.get('spec') or {}
        if endurecer:
            for campo in ('hostNetwork', 'hostPID', 'hostIPC'):
                if spec.get(campo) is True:
                    agregar('namespaces del host', nuevo('K8S-HOST', '%s: true (el pod comparte el del nodo)' % campo, 'ALTA', activo, donde, campo))
        cuenta = spec.get('serviceAccountName') or spec.get('serviceAccount') or 'default'
        if rbac and token_montado(spec) and not tiene_permisos(n, cuenta, cuentas, grupos):
            agregar('token de la cuenta', nuevo('K8S-TOKEN', 'token de la ServiceAccount %s montado, y la cuenta no tiene ningun permiso '
                                                '(automountServiceAccountToken: false)' % cuenta, 'BAJA', activo, donde, cuenta))
        for campo, c in contenedores(spec):
            cn = str(c.get('name', '?'))
            sc = c.get('securityContext') or {}
            if endurecer:
                if sc.get('privileged') is True:
                    agregar('privilegiados', nuevo('K8S-PRIVILEGIADO', 'contenedor %s privilegiado (tiene el nodo entero)' % cn, 'CRITICA', activo, donde, cn))
                lim = (c.get('resources') or {}).get('limits') or {}
                if campo == 'ephemeralContainers':
                    pass
                elif not lim.get('memory'):
                    agregar('limites de recursos', nuevo('K8S-SIN-LIMITES', 'contenedor %s sin limite de memoria' % cn, 'MEDIA', activo, donde, cn))
                elif not lim.get('cpu'):
                    agregar('limites de recursos', nuevo('K8S-SIN-LIMITES', 'contenedor %s sin limite de CPU' % cn, 'BAJA', activo, donde, cn + '|cpu'))
                usuario, no_root = efectivo(c, spec, 'runAsUser'), efectivo(c, spec, 'runAsNonRoot')
                if usuario == 0:
                    agregar('usuario root', nuevo('K8S-ROOT', 'contenedor %s corre como root (runAsUser: 0)' % cn, 'ALTA', activo, donde, cn))
                elif no_root is not True and not (isinstance(usuario, int) and usuario > 0):
                    agregar('usuario root', nuevo('K8S-ROOT', 'contenedor %s sin runAsNonRoot ni runAsUser: nada asegura que no corra como root' % cn,
                                                  'MEDIA', activo, donde, cn))
            mala = imagen_mala(c.get('image'))
            if mala:
                que = 'sin etiqueta o con latest' if mala[0] == 'K8S-IMAGEN-LATEST' else 'fijada por etiqueta y no por digest'
                agregar('imagenes', nuevo(mala[0], 'contenedor %s: imagen %s (%s)' % (cn, limpio(c.get('image'), 80), que), mala[1], activo, donde, cn))
            for e in c.get('env') or []:
                if not isinstance(e, dict) or 'value' not in e:
                    continue
                valor = str(e.get('value') or '').strip()
                if not valor or REFERENCIA.match(valor):
                    continue
                var = str(e.get('name', '?'))
                formato = secretos.formatos(valor)
                if secretos.sensible(var) or formato:
                    por_que = ('el valor tiene formato de %s' % formato[0][0]) if formato else 'el nombre dice que guarda un secreto'
                    agregar('secretos en variables', nuevo('K8S-SECRETO-ENV', 'contenedor %s: la variable %s lleva el secreto escrito tal cual (%s; '
                                                           'va por secretKeyRef o un gestor de secretos)' % (cn, var, por_que),
                                                           'ALTA', activo, donde, cn + '|' + var))
    return por, app


def plugin_de_red(pods):
    """El repositorio de la imagen del plugin de red, si un pod de sistema o de un DaemonSet lo corre; '' si no."""
    for p in pods:
        n = md(p).get('namespace') or 'default'
        if n not in SISTEMA and dueno(p).get('kind') != 'DaemonSet':
            continue
        for _, c in contenedores(p.get('spec') or {}):
            partes = repositorio(c.get('image'))
            for sufijo in PLUGINS_RED:
                if tuple(partes[-len(sufijo):]) == sufijo:
                    return '/'.join(sufijo)
    return ''


def solo_dns(regla):
    """True si una regla de salida deja pasar solo al puerto 53 (el DNS del cluster)."""
    puertos = regla.get('ports') if isinstance(regla, dict) else None
    return bool(puertos) and all(isinstance(x, dict) and str(x.get('port')) in ('53', 'dns', 'dns-tcp') and not x.get('endPort')
                                 for x in puertos)


def niega(pol):
    """(entrada, salida): si la NetworkPolicy elige todos los pods del namespace y niega cada direccion por defecto."""
    spec = pol.get('spec') or {}
    sel = spec.get('podSelector')
    if not isinstance(sel, dict) or sel.get('matchLabels') or sel.get('matchExpressions'):
        return False, False
    tipos = spec.get('policyTypes')
    if not isinstance(tipos, list):
        tipos = ['Ingress'] + (['Egress'] if 'egress' in spec else [])
    entrada = 'Ingress' in tipos and not spec.get('ingress')
    salida = 'Egress' in tipos and all(solo_dns(r) for r in spec.get('egress') or [])
    return entrada, salida


def reglas_de_red(datos, activo):
    """K8S-NETPOL en cada namespace con pods de la app (los de sistema no)."""
    hall, por_ns = [], {}
    for pol in datos.get('networkpolicies', []):
        e, s = niega(pol)
        x = por_ns.setdefault(md(pol).get('namespace') or 'default', [False, False])
        x[0], x[1] = x[0] or e, x[1] or s
    con_app = set(carga_de(p)[0] for p in datos.get('pods', [])) - set(SISTEMA)
    for nsobj in datos.get('namespaces', []):
        n = md(nsobj).get('name', '?')
        if n not in con_app:
            continue
        e, s = por_ns.get(n, (False, False))
        falta = [x for x, ok in (('entrada', e), ('salida', s)) if not ok]
        if falta:
            hall.append(nuevo('K8S-NETPOL', 'namespace %s sin NetworkPolicy que niegue por defecto la %s' % (n, ' ni la '.join(falta)),
                              'MEDIA', activo, '%s/Namespace/%s' % (n, n), n))
    return hall


def reglas_de_rbac(datos, activo, distribucion):
    """(hallazgos, exceptuados)."""
    hall, exceptuados = [], []
    propios = DISTRIBUCIONES.get(distribucion, ())
    for clase, sev in (('clusterrolebindings', 'CRITICA'), ('rolebindings', 'ALTA')):
        for b in datos.get(clase, []):
            ref = b.get('roleRef') or {}
            if ref.get('kind') != 'ClusterRole' or ref.get('name') != 'cluster-admin':
                continue
            nb = str(md(b).get('name', '?'))
            for s in b.get('subjects') or []:
                if not isinstance(s, dict):
                    continue
                tipo, nombre = str(s.get('kind', '?')), str(s.get('name', '?'))
                if (tipo, nombre) in COMPONENTES:
                    continue
                if clase == 'clusterrolebindings' and (nb, tipo, nombre) in propios:
                    exceptuados.append('%s (%s %s, lo trae %s)' % (limpio(nb, 60), tipo, limpio(nombre, 60), distribucion))
                    continue
                n = md(b).get('namespace') or ''
                alcance = 'en el namespace %s' % n if n else 'en todo el cluster'
                donde = '%s%s/%s' % (n + '/' if n else '', 'RoleBinding' if n else 'ClusterRoleBinding', nb)
                hall.append(nuevo('K8S-CLUSTER-ADMIN', 'cluster-admin %s para %s %s' % (alcance, tipo, nombre),
                                  sev, activo, donde, tipo + '|' + nombre))
    return hall, exceptuados


def de_kube_bench(rep, activo):
    """(hallazgos, resultados_vistos, motivo). motivo no vacio = no se pudo leer como kube-bench."""
    if isinstance(rep, dict) and isinstance(rep.get('Controls'), list):
        controles = rep['Controls']
    elif isinstance(rep, list) and rep and all(isinstance(c, dict) and 'tests' in c for c in rep):
        controles = rep
    else:
        return [], 0, 'no es un reporte JSON de kube-bench (le faltan Controls)'
    hall, vistos = [], 0
    for c in controles:
        if not isinstance(c, dict):
            continue
        nodo = str(c.get('node_type') or c.get('id') or '?')
        for t in c.get('tests') or []:
            for r in (t or {}).get('results') or []:
                if not isinstance(r, dict):
                    continue
                vistos += 1
                estado = str(r.get('status', '')).upper()
                if estado == 'FAIL':
                    sev = 'ALTA' if r.get('scored') is not False else 'MEDIA'
                elif estado == 'WARN':
                    sev = 'BAJA'
                else:
                    continue
                num = limpio(r.get('test_number', '?'), 20)
                hall.append(nuevo('CIS-%s' % num, '%s (%s)' % (limpio(r.get('test_desc', ''), 130), estado), sev, activo,
                                  '%s/%s' % (nodo, limpio(t.get('section', '?'), 20)), num, categoria='host', herramienta='kube-bench'))
    if not vistos:
        return [], 0, 'el reporte de kube-bench no trae ningun resultado: no comparo nada'
    return hall, vistos, ''


def chequeo(nombre, hall, umbral, falta, categoria='cluster', ok=''):
    """(nombre, estado, motivo, categoria). HALLAZGO si algo nuevo llega al umbral; si no, SIN DATOS si falta algo."""
    tope = NIVELES.index(umbral)
    sobre = [h for h in hall if h['estado'] == 'nuevo' and NIVELES.index(h['severidad']) >= tope]
    bajo = len(hall) - len(sobre)
    cola = ('; %d aviso(s) por debajo del umbral %s' % (bajo, umbral)) if bajo else ''
    if sobre:
        por = ', '.join('%d %s' % (sum(1 for h in sobre if h['severidad'] == s), s) for s in reversed(NIVELES)
                        if any(h['severidad'] == s for h in sobre))
        return nombre, HALLAZGO, '%d en el umbral %s o por encima (%s)%s%s%s' % (len(sobre), umbral, por, cola,
                                                                              ('; ' + ok) if ok else '',
                                                                              ('; sin medir: ' + falta) if falta else ''), categoria
    if falta:
        return nombre, SIN_DATOS, falta, categoria
    return nombre, OK, (ok or 'nada en el umbral %s o por encima' % umbral) + cola, categoria


def evaluar(datos, faltan, activo, umbral, incluir_sistema, distribucion='', bench=None, bench_motivo=''):
    """(chequeos, hallazgos)."""
    chequeos, hall = [], []

    def falta(*recursos):
        return '; '.join(faltan[r] for r in recursos if r in faltan)

    por, app = reglas_de_pods(datos, activo, incluir_sistema)
    sin_app = '' if (app or 'pods' not in datos) else (
        'no hay ningun pod de la app fuera de %s: cero pods evaluados no es un cluster sano (para mirar los de sistema, '
        '--incluir-sistema)' % ', '.join(SISTEMA))
    for nombre in ENDURECIMIENTO + ('imagenes', 'secretos en variables'):
        hall += por[nombre]
        faltante = falta('pods') or (sin_app if nombre in ENDURECIMIENTO else '')
        chequeos.append(chequeo(nombre, por[nombre], umbral, faltante))
    hall += por['token de la cuenta']
    chequeos.append(chequeo('token de la cuenta', por['token de la cuenta'], umbral, falta('pods', 'rolebindings', 'clusterrolebindings')))

    red = reglas_de_red(datos, activo) if 'namespaces' in datos and 'networkpolicies' in datos else []
    hall += red
    sin_red = falta('namespaces', 'networkpolicies', 'pods')
    plugin = plugin_de_red(datos.get('pods', []))
    if not plugin and 'pods' in datos:
        sin_red = '; '.join(x for x in (sin_red, 'no se ve un plugin de red que aplique las NetworkPolicy (por el repositorio de la '
                                        'imagen, en un pod de sistema o de un DaemonSet): sin el, no hacen nada; lo dice DEC-007') if x)
    chequeos.append(chequeo('NetworkPolicy negar', red, umbral, sin_red, ok='cada namespace con pods niega por defecto (plugin: %s)' % plugin))

    rbac, exceptuados = reglas_de_rbac(datos, activo, distribucion)
    hall += rbac
    ok = ('exceptuado(s) por la distribucion %s: %s' % (distribucion, ', '.join(exceptuados))) if exceptuados else ''
    chequeos.append(chequeo('cluster-admin', rbac, umbral, falta('clusterrolebindings', 'rolebindings'), ok=ok))

    if bench is not None or bench_motivo:
        kb = bench or []
        hall += kb
        chequeos.append(chequeo('kube-bench', kb, umbral, bench_motivo, categoria='host'))
    return chequeos, hall


def informe(chequeos, hall):
    inf = normalizar.nuevo_informe(ORIGEN)
    inf['no_mira'] = list(NO_MIRA)
    inf['hallazgos'] = hall
    for cat in ('cluster', 'host'):
        propios = [(c, e, m) for c, e, m, k in chequeos if k == cat]
        if not propios:
            continue
        herramienta = ORIGEN if cat == 'cluster' else 'kube-bench'
        normalizar.poner_categoria(inf, cat, [herramienta] if any(e != SIN_DATOS for _, e, _ in propios) else [],
                                   ['%s: %s' % (c, m) for c, e, m in propios if e == SIN_DATOS],
                                   '; '.join('%s: %s' % (c, m) for c, e, m in propios if e == HALLAZGO))
    inf['chequeos'] = [{'chequeo': c, 'estado': NOMBRE[e], 'motivo': m} for c, e, m, _ in chequeos]
    return inf, normalizar.cerrar(inf)


def autorizado(raiz, modulo, alias):
    """(estado, fila, motivo): OK, FRENA (el alias no esta autorizado) o SIN DATOS (no hay de donde decidir)."""
    if not alias:
        return inventario.SIN_DATOS, None, 'falta --cluster <alias>: el cluster se nombra por su alias del inventario autorizado'
    ruta, motivo = inventario.ubicar(raiz, modulo)
    if not ruta:
        return inventario.SIN_DATOS, None, motivo + '. Sin inventario, nada esta autorizado'
    if not inventario.en_el_cerebro(ruta, raiz):
        return inventario.SIN_DATOS, None, 'el inventario no esta adentro de cerebro-digital/: no autoriza nada'
    estado, fila, motivo = inventario.autorizar(ruta, alias, 'N0')
    if estado == inventario.OK and fila['tipo'] != 'cluster':
        return inventario.FRENA, fila, '%s es de tipo %s: este script audita un activo de tipo cluster' % (alias, fila['tipo'] or '?')
    return estado, fila, motivo


def main(argv=None):
    ap = argparse.ArgumentParser(description='La configuracion de un cluster, de los exportes de kubectl de una persona (solo lectura).')
    ap.add_argument('--cluster', default='', help='alias del cluster en el inventario autorizado')
    ap.add_argument('--carpeta', default='', help='la carpeta con los k8s-<recurso>.json')
    ap.add_argument('--kube-bench', default='', dest='kube_bench')
    ap.add_argument('--umbral', default='MEDIA', choices=UMBRALES)
    ap.add_argument('--incluir-sistema', action='store_true')
    ap.add_argument('--distribucion', default='', choices=('',) + tuple(sorted(DISTRIBUCIONES)))
    ap.add_argument('--modulo', default='')
    ap.add_argument('--raiz', default=RAIZ)
    ap.add_argument('--json', action='store_true')
    a = ap.parse_args(argv)
    raiz = os.path.abspath(a.raiz)

    def sin_datos(motivo):
        if a.json:
            inf, _ = informe([('exporte', SIN_DATOS, motivo, 'cluster')], [])
            inf['activo'] = a.cluster
            print(normalizar.a_json(inf))
        else:
            print('AUDITORIA DE CLUSTER -- SIN DATOS: %s' % limpio(motivo, 400))
            print('  Lo que este script NO mira: ' + '; '.join(NO_MIRA) + '.')
        return SIN_DATOS

    estado, fila, motivo = autorizado(raiz, a.modulo, a.cluster)
    if estado == inventario.SIN_DATOS:
        return sin_datos(motivo)
    if estado != inventario.OK:
        if a.json:
            inf = normalizar.nuevo_informe(ORIGEN)
            inf.update(veredicto=normalizar.FRENA, motivo=motivo, no_mira=list(NO_MIRA), activo=a.cluster)
            print(normalizar.a_json(inf))
        else:
            print('AUDITORIA DE CLUSTER %s -- FRENA: %s' % (limpio(a.cluster, 60), limpio(motivo, 400)))
            print('  Lo que este script NO mira: ' + '; '.join(NO_MIRA) + '.')
        return HALLAZGO
    if not a.carpeta or not os.path.isdir(a.carpeta):
        return sin_datos('falta --carpeta con los exportes de kubectl (o no existe): %s' % (a.carpeta or 'sin ruta'))
    datos, faltan = leer_exportes(a.carpeta)
    bench, bench_motivo = None, ''
    if a.kube_bench:
        rep, bench_motivo = leer_json(a.kube_bench, 'el reporte de kube-bench')
        if rep is not None:
            bench, _, bench_motivo = de_kube_bench(rep, a.cluster)
    chequeos, hall = evaluar(datos, faltan, a.cluster, a.umbral, a.incluir_sistema, a.distribucion, bench, bench_motivo)
    inf, codigo = informe(chequeos, hall)
    inf['activo'] = a.cluster
    if a.json:
        print(normalizar.a_json(inf))
        return codigo
    print('AUDITORIA DE CLUSTER %s -- %s  [umbral %s%s%s]' % (a.cluster, inf['veredicto'], a.umbral,
                                                           '; con los namespaces de sistema' if a.incluir_sistema else '',
                                                           ('; distribucion ' + a.distribucion) if a.distribucion else ''))
    for c, e, m, _ in chequeos:
        print('  %-22s %-9s -- %s' % (c, NOMBRE[e], limpio(m, 400)))
    tope = NIVELES.index(a.umbral)
    mostrar = sorted((h for h in hall if NIVELES.index(h['severidad']) >= tope), key=lambda h: -NIVELES.index(h['severidad']))
    for h in mostrar[:30]:
        print('    - %-7s %-22s %s -- %s' % (h['severidad'], h['regla'], h['archivo'], h['titulo']))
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
