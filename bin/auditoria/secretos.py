"""Como se reconoce un secreto: UN solo criterio para todos los scripts.

Por que existe. Cuatro scripts tenian su propia lista (auditar-diff.py, auditar-iac.py, verificar-pipeline.py y
auditar-gitlab.py) y ya daban resultados distintos sobre lo mismo: un token de runner de GitLab en un .tf no se veia,
una STORAGE_ACCOUNT_KEY en las variables de un pipeline tampoco. Aca estan los formatos de token conocidos, los nombres
de clave que guardan un secreto, y como se tapa un valor antes de imprimir una linea.

Lo usan: auditar-diff.py, auditar-iac.py, verificar-pipeline.py y auditar-gitlab.py. Solo biblioteca estandar. ASCII.

PROCESOS SIN SECRETOS HEREDADOS (M-114). Un proceso hijo hereda TODO el entorno de quien lo lanza, tokens incluidos: un
programa de terceros (un paquete de npm, un escaner) o un modelo que corre ordenes queda a un `printenv` de distancia de
ellos. entorno_minimo() arma el entorno de un proceso con una LISTA DE PERMITIDAS (sistema, red y certificados, y los
prefijos de la herramienta que se lanza) y deja afuera toda variable con nombre de secreto, salvo la credencial propia de
esa herramienta o una que se pida explicita en esa corrida (y entonces avisos_de_extra() la NOMBRA, nunca muestra su valor).
Un codigo de emparejamiento (PAIRING) cuenta como secreto.
LO QUE SE GUARDA, SIN SECRETOS. tapar_todo() tapa, ademas de los formatos de tapar(), el VALOR exacto de cada variable con
nombre de secreto del entorno, escapado como JSON y en base64 de "valor" y de ":valor" (como viaja en un Authorization:
Basic). LIMITES, declarados: un secreto partido en dos lineas, escapado de otra forma (con barra u, urlencoded), el base64 de
"usuario:valor" con un usuario que no sea vacio, o uno de menos de MINIMO_DEL_VALOR caracteres no se reconocen; es la
segunda linea, la primera es que el proceso no lo tenga.
Fuentes de los formatos: docs.gitlab.com/security/tokens/ (prefijos de GitLab), docs.github.com (ghp_, github_pat_),
docs.aws.amazon.com (AKIA), learn.microsoft.com (AccountKey=, firma de acceso compartido sig=).
"""

import base64
import json
import os
import re

TAPADO = '<tapado>'

# (nombre para el informe, expresion). Un formato conocido es secreto aunque la clave no lo diga.
FORMATOS = (
    ('clave privada', re.compile(r'-----BEGIN (?:RSA |EC |OPENSSH |PGP |DSA |ENCRYPTED )?PRIVATE KEY')),
    ('token JWT', re.compile(r'\beyJ[A-Za-z0-9_-]{15,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{5,}')),
    ('clave de acceso de un proveedor de nube', re.compile(r'\bAKIA[0-9A-Z]{16}\b')),
    ('token de GitHub', re.compile(r'\b(?:ghp_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{50,})')),
    ('token de GitLab', re.compile(r'\bgl(?:pat|oas|dt|rt|rtr|cbt|ptt|ft|imt|agent|wt|soat|ffct)-[A-Za-z0-9_-]{20,}')),
    ('token de un chat', re.compile(r'\bxox[baprs]-[A-Za-z0-9-]{10,}')),
    ('clave de API de un servicio de IA', re.compile(r'\bsk-[A-Za-z0-9_-]{32,}')),
    ('cadena de conexion con su clave', re.compile(r'AccountKey=[A-Za-z0-9+/]{40,}={0,2}')),
    ('firma de acceso compartido', re.compile(r'[?&]sig=[A-Za-z0-9%+/]{30,}')),
    ('URL con usuario y clave', re.compile(r'[a-z][a-z0-9+.-]*://[^/\s:@]+:[^/\s@]{3,}@')),
)

# Un nombre es sensible si, sin separadores y en minusculas, TERMINA en una de estas palabras (secret_name, *_FILE o
# password_length nombran algo, no lo guardan).
SENSIBLES = ('password', 'passwd', 'pwd', 'secret', 'token', 'apikey', 'accesskey', 'secretkey', 'privatekey',
             'connectionstring', 'accountkey', 'sastoken', 'secretstring', 'passwordwo', 'secretvalue', 'clientsecret',
             'credentials', 'credential')

# Lo que hay que tapar en una linea antes de imprimirla, ademas de los formatos: el valor de un parametro o de un
# encabezado que lleva un token, y la clave de una URL con usuario.
_TAPAR = (
    re.compile(r'(?i)((?:private_token|access_token|token|apikey|api_key|key|sig|password)=)[^&\s"\'#]+'),
    re.compile(r'(?i)((?:PRIVATE-TOKEN|JOB-TOKEN|Authorization|X-Api-Key|X-Goog-Api-Key)\s*:\s*(?:Bearer\s+|Basic\s+|token\s+)?)[^\s"\']+'),
    re.compile(r'([a-z][a-z0-9+.-]*://[^/\s:@]+:)[^/\s@]+(@)'),
)


def sensible(nombre):
    """True si el nombre de una clave o de una variable dice que guarda un secreto."""
    return re.sub(r'[^a-z0-9]', '', str(nombre).lower()).endswith(SENSIBLES)


def formatos(texto):
    """[(nombre del formato, inicio, fin)] de cada secreto con formato conocido en el texto."""
    res = []
    for nombre, rx in FORMATOS:
        for m in rx.finditer(texto):
            res.append((nombre, m.start(), m.end()))
    return sorted(res, key=lambda x: x[1])


def tapar(texto):
    """El texto con todo valor de secreto reconocible reemplazado por <tapado>: para imprimir una linea sin filtrarlo."""
    t = str(texto)
    t = _TAPAR[2].sub(lambda m: m.group(1) + TAPADO + m.group(2), t)   # la URL conserva esquema, usuario y host
    t = _TAPAR[0].sub(lambda m: m.group(1) + TAPADO, t)
    t = _TAPAR[1].sub(lambda m: m.group(1) + TAPADO, t)
    for nombre, rx in FORMATOS:
        if nombre != 'URL con usuario y clave':
            t = rx.sub(TAPADO, t)
    return t



# --------------------------------------------------------------------------- procesos sin secretos heredados (M-114)

# Un nombre que CONTIENE una de estas partes guarda (o puede guardar) un secreto. Mas amplio que sensible(), que mira como
# termina: aca ante la duda la variable no pasa (dejarla afuera rompe a lo sumo un paso; pasarla puede filtrar un token).
_APARIENCIA = re.compile(r'(TOKEN|SECRET|PASSWORD|PASSWD|PASSPHRASE|CREDENTIAL|API_?KEY|ACCESS_?KEY|PRIVATE_?KEY|'
                         r'AUTH(?!OR)|(^|_)PAT$|_PWD$|PAIRING|COOKIE|SESSION_?KEY)', re.I)

# Lo que cualquier programa necesita para arrancar (Windows tiene su bloque de sistema) y para salir a la red.
SISTEMA = {
    'PATH', 'PATHEXT', 'HOME', 'USERPROFILE', 'HOMEDRIVE', 'HOMEPATH', 'USER', 'USERNAME', 'USERDOMAIN', 'LOGNAME', 'SHELL',
    'SYSTEMROOT', 'SYSTEMDRIVE', 'WINDIR', 'COMSPEC', 'OS', 'COMPUTERNAME', 'ALLUSERSPROFILE', 'PUBLIC',
    'TEMP', 'TMP', 'TMPDIR', 'APPDATA', 'LOCALAPPDATA', 'PROGRAMDATA', 'PROGRAMFILES', 'PROGRAMFILES(X86)', 'PROGRAMW6432',
    'COMMONPROGRAMFILES', 'COMMONPROGRAMFILES(X86)', 'COMMONPROGRAMW6432', 'NUMBER_OF_PROCESSORS', 'PROCESSOR_ARCHITECTURE',
    'PROCESSOR_IDENTIFIER', 'LANG', 'LANGUAGE', 'TZ', 'TERM', 'COLORTERM', 'NO_COLOR', 'FORCE_COLOR', 'PWD', 'CI',
    'MSYSTEM', 'MSYS', 'CHERE_INVOKING', 'EXEPATH',
}
SISTEMA_PREFIJOS = ('LC_', 'XDG_')
# Red: proxy y certificados (un proxy puede traer usuario:clave@: sin el no se sale a internet; al guardar, se tapa).
RED = {'HTTP_PROXY', 'HTTPS_PROXY', 'NO_PROXY', 'ALL_PROXY', 'FTP_PROXY', 'NODE_EXTRA_CA_CERTS', 'SSL_CERT_FILE',
       'SSL_CERT_DIR', 'REQUESTS_CA_BUNDLE', 'CURL_CA_BUNDLE'}
# Prefijos por herramienta, para armar el entorno de cada una.
PREFIJOS = {
    'node': ('NODE_', 'NPM_CONFIG_', 'NPM_', 'NPX_', 'PNPM_', 'YARN_', 'COREPACK_', 'NVM_'),
    'git': ('GIT_',),
    'python': ('PYTHON', 'VIRTUAL_ENV', 'PY_'),
    'java': ('JAVA_', 'JDK_', '_JAVA_OPTIONS', 'MAVEN_', 'M2', 'MVN_', 'GRADLE_'),
    'claude': ('ANTHROPIC_', 'CLAUDE_', 'CLAUDECODE'),
    'gemini': ('GEMINI_', 'GOOGLE_', 'CLOUDSDK_'),
}
# La credencial propia de cada motor de IA: lo unico secreto que se le pasa a ESE motor (y a ningun otro).
CREDENCIALES = {
    'claude': ('ANTHROPIC_API_KEY', 'ANTHROPIC_AUTH_TOKEN', 'CLAUDE_CODE_OAUTH_TOKEN'),
    'gemini': ('GEMINI_API_KEY', 'GOOGLE_API_KEY', 'GOOGLE_APPLICATION_CREDENTIALS'),
}
MINIMO_DEL_VALOR = 8   # un valor mas corto ("1", "true") no se tapa: taparia texto comun


def secreta(nombre):
    """True si una variable o clave puede guardar un secreto (sensible() o un nombre que lo contiene)."""
    return sensible(nombre) or bool(_APARIENCIA.search(str(nombre)))


def entorno_minimo(herramientas=(), base=None, extra=(), credenciales=()):
    """El entorno de un proceso hijo: sistema, red y los prefijos de `herramientas` (claves de PREFIJOS), copiados de
    `base` (por defecto os.environ), SIN ninguna variable con nombre de secreto. Pasan igual las de `credenciales` (la
    propia de la herramienta, p. ej. CREDENCIALES['claude']) y las de `extra` (pedidas explicitas en esta corrida).
    Los nombres se comparan sin distinguir mayusculas (Windows no las distingue)."""
    base = os.environ if base is None else base
    prefijos = tuple(p for h in herramientas for p in PREFIJOS[h])
    pedidas = {x.upper() for x in extra if x} | {x.upper() for x in credenciales if x}
    res = {}
    for nombre, valor in base.items():
        n = nombre.upper()
        if n in pedidas:
            res[nombre] = valor
            continue
        if not (n in SISTEMA or n in RED or n.startswith(SISTEMA_PREFIJOS) or n.startswith(prefijos)):
            continue
        if secreta(nombre):
            continue                      # ni siquiera por un prefijo permitido
        res[nombre] = valor
    return res


def avisos_de_extra(base=None, extra=(), credenciales=()):
    """Una linea de AVISO por cada variable con nombre de secreto que entra por `extra`: dice el NOMBRE, nunca el valor."""
    base = os.environ if base is None else base
    presentes = {k.upper() for k in base}
    propias = {x.upper() for x in credenciales}
    return ['AVISO  %s tiene nombre de secreto y entra al proceso porque se pidio en esta corrida: el proceso la puede leer'
            % n for n in sorted({x.upper() for x in extra if x}) if n in presentes and secreta(n) and n not in propias]


def _variantes(valor):
    """El valor y como suele viajar: escapado como texto JSON y en base64 de "valor" y de ":valor", estandar y url-safe,
    con y sin relleno."""
    formas = {valor, json.dumps(valor)[1:-1]}
    for crudo in (valor, ':' + valor):
        b = crudo.encode('utf-8', 'replace')
        for cod in (base64.b64encode(b), base64.urlsafe_b64encode(b)):
            s = cod.decode('ascii')
            formas.update((s, s.rstrip('=')))
    return {f for f in formas if len(f) >= MINIMO_DEL_VALOR}


def tapar_todo(texto, entorno=None, valores=()):
    """`texto` sin secretos, para guardarlo o mostrarlo: el valor exacto (y sus variantes) de cada variable de `entorno`
    (por defecto os.environ) con nombre de secreto -> <tapado:NOMBRE>; los de `valores` -> <tapado>; y despues todo lo de
    tapar() (formatos conocidos, encabezados, clave=valor, usuario:clave@). Siempre devuelve un str."""
    t = '' if texto is None else str(texto)
    if not t:
        return t
    entorno = os.environ if entorno is None else entorno
    reemplazos = {}
    for nombre, valor in entorno.items():
        if valor and len(valor) >= MINIMO_DEL_VALOR and secreta(nombre):
            for v in _variantes(valor):
                reemplazos.setdefault(v, '<tapado:%s>' % nombre.upper())
    for valor in valores:
        if valor and len(valor) >= MINIMO_DEL_VALOR:
            for v in _variantes(valor):
                reemplazos.setdefault(v, TAPADO)
    for v in sorted(reemplazos, key=len, reverse=True):     # el mas largo primero: uno puede contener a otro
        t = t.replace(v, reemplazos[v])
    return tapar(t)
