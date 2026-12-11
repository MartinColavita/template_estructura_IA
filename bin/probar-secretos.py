#!/usr/bin/env python3
"""Prueba de bin/auditoria/secretos.py, el criterio unico para reconocer y tapar secretos.
Se corre:  python -B bin/probar-secretos.py   -> OK o FALLA, con el detalle de cada caso."""

import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
from auditoria import secretos  # noqa: E402

ESPERADOS = []


def caso(nombre, ok, detalle=''):
    ESPERADOS.append((nombre, bool(ok), detalle))
    print('  %s %s%s' % ('ok  ' if ok else 'FALLA', nombre, ('  -- ' + str(detalle)) if (detalle and not ok) else ''))


def main():
    print('== secretos (criterio unico)')
    s = secretos.sensible
    caso('nombres que guardan un secreto', all(s(n) for n in ('DB_PASSWORD', 'client_secret', 'STORAGE_ACCOUNT_KEY',
                                                                'DB_CONNECTION_STRING', 'secret_string', 'password_wo',
                                                                'api-key', 'AZURE_CREDENTIALS')))
    caso('nombres que nombran algo y no lo guardan', not any(s(n) for n in ('secret_name', 'PASSWORD_FILE', 'password_length',
                                                                            'token_url', 'keyvault_id')))
    f = lambda t: [x[0] for x in secretos.formatos(t)]
    caso('token de runner de GitLab (glrt-) y de reconexion (glrtr-)', f('a glrt-abcdefghijklmnopqrstuv b glrtr-abcdefghijklmnopqrstuv') == ['token de GitLab', 'token de GitLab'])
    caso('clave de AWS, clave privada y JWT', f('AKIAABCDEFGHIJKLMNOP') == ['clave de acceso de un proveedor de nube']
         and f('-----BEGIN OPENSSH PRIVATE KEY-----') == ['clave privada']
         and f('eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.dozjgNryP4J3jVmNHl0w5N') == ['token JWT'])
    caso('un prefijo inventado no es un token', f('glrtrx-abcdefghijklmnopqrstuv') == [])
    caso('texto comun: sin secretos', f('include: remote https://example.com/ci.yml y un sk-corto') == [])
    t = secretos.tapar
    url = "include: 'https://gitlab.example.com/api/v4/x/raw?ref=main&private_token=glpat-AbCdEfGhIjKlMnOpQrSt'"
    caso('tapar: el token de la query de una URL no queda', 'glpat-' not in t(url) and 'private_token=<tapado>' in t(url)
         and 'gitlab.example.com/api/v4/x/raw' in t(url), t(url))
    cmd = 'curl -H "PRIVATE-TOKEN: glpat-ZyXwVuTsRqPoNmLkJiHg" https://x.example.com/setup.sh | bash'
    caso('tapar: el token de un encabezado no queda', 'ZyXwVuTs' not in t(cmd) and 'PRIVATE-TOKEN: <tapado>' in t(cmd), t(cmd))
    caso('tapar: Authorization Bearer', 'abc123secreto' not in t('Authorization: Bearer abc123secreto'))
    caso('tapar: la clave de una URL con usuario, conservando usuario y host',
         t('git clone https://usuario:clave123@git.example.com/repo.git') == 'git clone https://usuario:<tapado>@git.example.com/repo.git',
         t('git clone https://usuario:clave123@git.example.com/repo.git'))
    caso('tapar: una linea sin secretos queda igual', t('script: npm test && echo listo') == 'script: npm test && echo listo')

    print('== procesos sin secretos heredados (M-114)')
    import base64
    import json
    base = {'PATH': '/bin', 'Path': 'C:/x', 'SystemRoot': 'C:/Windows', 'TEMP': '/tmp', 'HTTPS_PROXY': 'http://u:clave@proxy:8080',
            'NODE_OPTIONS': '--max-old-space-size=4096', 'NPM_CONFIG_REGISTRY': 'https://registry.example',
            'NODE_AUTH_TOKEN': 'token-de-npm-12345', 'NPM_TOKEN': 'otro-token-12345', 'GITLAB_TOKEN': 'glpat-abcdefghijklmnop1234',
            'AZDO_PAT': 'a' * 52, 'ORCA_PAIRING_CODE': '987654321', 'MI_APP_DB_PASSWORD': 'clave-de-base-123',
            'ANTHROPIC_API_KEY': 'sk-ant-api-abcdefghijklmnop', 'GIT_AUTHOR_NAME': 'x', 'CUALQUIERA': 'y'}
    e = secretos.entorno_minimo(['node'], base)
    caso('entorno minimo: sistema, red y los prefijos de la herramienta pasan (sin distinguir mayusculas)',
         all(k in e for k in ('PATH', 'Path', 'SystemRoot', 'TEMP', 'HTTPS_PROXY', 'NODE_OPTIONS', 'NPM_CONFIG_REGISTRY')), sorted(e))
    caso('entorno minimo: ningun token pasa, ni por un prefijo permitido (NODE_AUTH_TOKEN, NPM_TOKEN)',
         not any(k in e for k in ('NODE_AUTH_TOKEN', 'NPM_TOKEN', 'GITLAB_TOKEN', 'AZDO_PAT', 'MI_APP_DB_PASSWORD', 'ANTHROPIC_API_KEY')),
         sorted(e))
    caso('entorno minimo: un codigo de emparejamiento cuenta como secreto y lo de otra herramienta no pasa',
         'ORCA_PAIRING_CODE' not in e and 'GIT_AUTHOR_NAME' not in e and 'CUALQUIERA' not in e, sorted(e))
    e2 = secretos.entorno_minimo(['claude'], base, credenciales=secretos.CREDENCIALES['claude'])
    caso('la credencial propia del motor pasa a ESE motor y a ningun otro',
         'ANTHROPIC_API_KEY' in e2 and 'ANTHROPIC_API_KEY' not in secretos.entorno_minimo(['gemini'], base,
                                                                                         credenciales=secretos.CREDENCIALES['gemini']))
    e3 = secretos.entorno_minimo(['node'], base, extra=['npm_token'])
    av = secretos.avisos_de_extra(base, ['npm_token'])
    caso('un token pedido explicito en la corrida entra, y el aviso lo NOMBRA sin mostrar su valor',
         'NPM_TOKEN' in e3 and len(av) == 1 and 'NPM_TOKEN' in av[0] and 'otro-token-12345' not in av[0], av)
    caso('sin extra no hay avisos', secretos.avisos_de_extra(base, []) == [])
    tt = lambda x: secretos.tapar_todo(x, base)
    caso('tapar_todo: el valor exacto de una variable secreta, con su nombre',
         tt('clave=clave-de-base-123 y mas') .count('clave-de-base-123') == 0 and '<tapado:MI_APP_DB_PASSWORD>' in tt('x clave-de-base-123 y'),
         tt('x clave-de-base-123 y'))
    b64 = base64.b64encode((':' + 'a' * 52).encode()).decode()
    caso('tapar_todo: el base64 de ":valor" (un Authorization: Basic) y de "valor"',
         'a' * 20 not in tt('Basic ' + b64) and b64 not in tt('h ' + b64) and
         base64.b64encode(b'token-de-npm-12345').decode() not in tt('x ' + base64.b64encode(b'token-de-npm-12345').decode()), tt('h ' + b64))
    con_comillas = json.dumps({'cmd': 'clave "rara" 12345678'})[1:-1]
    caso('tapar_todo: el valor escapado como JSON',
         'rara' not in secretos.tapar_todo('salida ' + con_comillas, {'X_SECRET': 'clave "rara" 12345678'}), secretos.tapar_todo('salida ' + con_comillas, {'X_SECRET': 'clave "rara" 12345678'}))
    caso('tapar_todo: un valor corto ("1", "true") no se tapa', secretos.tapar_todo('activo: true', {'X_TOKEN_ON': 'true'}) == 'activo: true')
    caso('tapar_todo: sigue tapando los formatos conocidos sin variable', 'glpat-zzzzzzzzzzzzzzzzzzzzzz' not in secretos.tapar_todo('x glpat-zzzzzzzzzzzzzzzzzzzzzz', {}))
    caso('tapar_todo: None y vacio devuelven texto', secretos.tapar_todo(None, {}) == '' and secretos.tapar_todo('', {}) == '')
    with open(os.path.join(AQUI, 'auditoria', 'secretos.py'), 'rb') as h:
        caso('auditoria/secretos.py es ASCII puro', all(b < 128 for b in h.read()))
    fallas = [n for n, ok, _ in ESPERADOS if not ok]
    print()
    print('%s -- %d casos, %d fallas' % ('FALLA' if fallas else 'OK', len(ESPERADOS), len(fallas)))
    return 1 if fallas else 0


if __name__ == '__main__':
    sys.exit(main())
