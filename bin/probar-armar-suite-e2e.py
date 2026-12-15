#!/usr/bin/env python3
"""Prueba de bin/armar-suite-e2e.py (M-108): copia el molde (la copia fiel de la suite de Playwright) sin pisar, fija el atributo de DEC-003, y rechaza un
molde con URLs, correos, IPs o palabras prohibidas. Todo en carpetas temporales; el molde real solo se lee.

Se corre:  python -I bin/probar-armar-suite-e2e.py   -> OK o FALLA, con el detalle de cada caso.

SIN DATOS DE NINGUN CLIENTE EN ESTE ARCHIVO. Las palabras prohibidas de un cliente no se escriben aca: la persona las pasa
por la variable E2E_PALABRAS_PROHIBIDAS_CLIENTE (coma); este archivo las prueba con palabras de mentira. Los casos
usan dominios de ejemplo (example.com, .test) y direcciones de documentacion (192.0.2.x, 10.x).
"""

import os
import re
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _prueba  # noqa: E402  -- M-085: el primer caso lanza `python -I`; el resto corre en este proceso

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
SCRIPT = os.path.join(AQUI, 'armar-suite-e2e.py')
MOLDE_REAL = os.path.join(RAIZ, 'qa', 'plantillas', 'playwright')
ESPERADOS = []

# Palabras de MENTIRA para probar la variable E2E_PALABRAS_PROHIBIDAS_CLIENTE. La lista configurable de la prueba:
# se pueden agregar aca palabras de prueba; las reales de un cliente van por variable de entorno, nunca aca.
PALABRAS_DE_PRUEBA = ['palabra-prohibida-de-prueba']
CASO_PALABRA = PALABRAS_DE_PRUEBA[0]

DEC003_FIJADA = """# Decisiones

## DEC-003 — Stack de prueba

| Tema | Decisión | Estado |
|---|---|---|
| Tipo de aplicación con el atributo de identificación estable (`automation-id`) | web | confirmada |
"""

DEC003_PENDIENTE = DEC003_FIJADA.replace('| confirmada |', '| ⚠ a definir |').replace(
    'estable (`automation-id`)', 'estable (`data-testid` o `automation-id`)')


def caso(nombre, ok, detalle=''):
    ESPERADOS.append((nombre, ok, detalle))
    print('  %s %s%s' % ('ok  ' if ok else 'FALLA', nombre, ('  -- ' + detalle) if (detalle and not ok) else ''))


def revisar_html(texto):
    """Problemas de estructura de un .html del molde (M-108): aperturas y cierres de <section> que no coinciden, y cada
    href="#x" (de un <a> o de un <use>) que no lleva a ningun id="x". Lista vacia = bien."""
    problemas = []
    abre = len(re.findall(r'<section\b', texto))
    cierra = len(re.findall(r'</section\s*>', texto))
    if abre != cierra:
        problemas.append('<section>: %d aperturas y %d cierres' % (abre, cierra))
    ids = set(re.findall(r'\bid="([^"]+)"', texto))
    for ancla in sorted(set(re.findall(r'\bhref="#([^"]+)"', texto))):
        if ancla not in ids:
            problemas.append('href="#%s" no lleva a ningun id' % ancla)
    return problemas


def escribir(p, t):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8', newline='\n') as h:
        h.write(t)


def leer(p):
    with open(p, 'r', encoding='utf-8') as h:
        return h.read()


def correr(*args, env=None):
    rc, o, e = _prueba.lanzar(SCRIPT, args, env=env)
    return rc, o + e


def entorno(**extra):
    e = dict(os.environ)
    e.pop('E2E_PALABRAS_PROHIBIDAS_CLIENTE', None)
    e.update(extra)
    return e


def molde_falso(tmp, contenido_extra=None, nombre='config.ts'):
    """Un molde mínimo: copia de los archivos del molde real + (opcional) un archivo con contenido a probar."""
    molde = tempfile.mkdtemp(prefix='molde-', dir=tmp)
    shutil.rmtree(molde)
    shutil.copytree(MOLDE_REAL, molde, ignore=shutil.ignore_patterns('node_modules', 'resultados', '.auth'))
    if contenido_extra is not None:
        escribir(os.path.join(molde, 'src', 'soporte', nombre), contenido_extra)
    return molde


def main():
    print('== armar-suite-e2e')
    tmp = tempfile.mkdtemp(prefix='probar-suite-')
    try:
        # 1. El molde real esta limpio (sin URLs no locales, correos, IPs ni palabras de la variable).
        rc, out = correr('--nucleo', RAIZ, '--destino', os.path.join(tmp, 'real'), env=entorno())
        caso('el molde real no trae URLs, correos, IPs ni AB#: copia y sale OK (0)', rc == 0 and out.startswith('OK --'), out[:300])
        dest = os.path.join(tmp, 'real')
        requeridos = ['playwright.config.ts', 'package.json', 'tsconfig.json', '.env.example', '.gitignore', '.npmrc', 'README.md', 'MANUAL.html',
                      'AGENTS.md', 'CLAUDE.md', 'GEMINI.md', os.path.join('evidencias', 'README.md'),
                      os.path.join('src', 'soporte', 'fixtures.ts'), os.path.join('src', 'soporte', 'atributo.ts'),
                      os.path.join('src', 'config', 'velocidad.ts'), os.path.join('src', 'config', 'ambientes.ts'),
                      os.path.join('src', 'auth', 'oidc.config.ts'), os.path.join('src', 'auth', 'oidc.setup.ts'),
                      os.path.join('src', 'datos', 'datos-de-ejemplo.ts'), os.path.join('src', 'paginas', 'ejemplo.page.ts'),
                      os.path.join('src', 'informe', 'informe-reporter.ts'), os.path.join('src', 'informe', 'plantilla.ts'),
                      os.path.join('src', 'informe', 'modelo.ts'), os.path.join('src', 'informe', 'diagnostico-reglas.ts'),
                      os.path.join('src', 'informe', 'diagnostico-ia.ts'), os.path.join('src', 'informe', 'resumen.ts'),
                      os.path.join('src', 'informe', 'evidencia.ts'),
                      os.path.join('scripts', 'correr.mjs'), os.path.join('scripts', 'opciones-corrida.mjs'), os.path.join('scripts', 'evidencia.mjs'),
                      os.path.join('scripts', 'evidencia-resumen.mjs'), os.path.join('scripts', 'cobertura.mjs'), os.path.join('scripts', 'entorno-local.mjs'),
                      os.path.join('scripts', 'levantar-back.mjs'), os.path.join('scripts', 'levantar-front.mjs'), os.path.join('scripts', 'servidor-local.mjs'),
                      os.path.join('tests', 'humo.spec.ts'), os.path.join('tests', 'ejemplo.spec.ts')]
        faltan = [r for r in requeridos if not os.path.isfile(os.path.join(dest, r))]
        caso('copia todos los archivos del molde fiel (config, src/*, scripts, tests, README, MANUAL, AGENTS y evidencias/README.md)', not faltan, ', '.join(faltan))
        caso('no copia .env ni node_modules ni resultados del molde', not os.path.exists(os.path.join(dest, '.env')) and not os.path.exists(os.path.join(dest, 'node_modules')))
        caso('el molde real no trae package-lock.json (lo genera el primer npm install) y deja versiones fijadas, sin ^ ni ~',
             not os.path.exists(os.path.join(dest, 'package-lock.json')) and '^' not in leer(os.path.join(dest, 'package.json')) and '~' not in leer(os.path.join(dest, 'package.json')))
        scripts_npm = ['test', 'test:lento', 'evidencia', 'cobertura', 'test:ui', 'test:debug', 'local:back', 'local:front', 'listar', 'informe', 'reporte-tecnico', 'grabar', 'auth:login', 'tipos']
        paquete = leer(os.path.join(dest, 'package.json'))
        faltan_npm = [c for c in scripts_npm if '"%s":' % c not in paquete]
        caso('el molde trae los mismos comandos npm run que el origen (test, evidencia, cobertura, local:back, grabar, auth:login, tipos...)', not faltan_npm, ', '.join(faltan_npm))
        # Costura con las skills de punta a punta: los datos de ejemplo del molde son los de la ficha de datos de prueba del molde.
        vd = subprocess.run([sys.executable, '-I', os.path.join(AQUI, 'verificar-datos-de-prueba.py'), '--suite', dest], capture_output=True, text=True, encoding='utf-8', errors='replace')
        caso('los datos de ejemplo del molde coinciden con la ficha de datos de prueba: verificar-datos-de-prueba da OK (0) en un proyecto recien armado', vd.returncode == 0, (vd.stdout + vd.stderr)[-300:])
        caso('el molde ubicado por repo-e2e: una carpeta con playwright.config.ts es una suite (la guardia y las skills la reconocen)', os.path.isfile(os.path.join(dest, 'playwright.config.ts')))
        caso('DEC-003 del repo sin fijar (fila con pendiente): queda el default y avisa', 'AVISO -- DEC-003 no fija' in out and
             'ATRIBUTO_POR_DEFECTO = \'data-testid\'' in leer(os.path.join(dest, 'src', 'soporte', 'atributo.ts')))
        rc, out = correr('--nucleo', RAIZ, '--destino', dest, env=entorno())
        caso('segunda corrida: no pisa nada, todo igual, OK (0)', rc == 0 and 'ya estaban iguales' in out and ' 0 archivo(s) nuevo(s)' in out, out[:300])

        # 2. Un archivo del destino que difiere: HALLAZGO y no se toca.
        humo = os.path.join(dest, 'tests', 'humo.spec.ts')
        escribir(humo, "// version local, no se pisa\n")
        rc, out = correr('--nucleo', RAIZ, '--destino', dest, env=entorno())
        caso('un archivo que difiere del molde: HALLAZGO (1), lo nombra y no lo cambia', rc == 1 and 'tests/humo.spec.ts' in out.replace(os.sep, '/') and leer(humo) == "// version local, no se pisa\n", out[:300])
        shutil.copyfile(os.path.join(MOLDE_REAL, 'tests', 'humo.spec.ts'), humo)

        # 3. DEC-003 fijado: el atributo se pone en el destino; y no cambia en la segunda corrida.
        nucleo = os.path.join(tmp, 'nucleo')
        escribir(os.path.join(nucleo, 'cerebro-digital', 'modulo', 'arquitectura', 'decisiones.md'), DEC003_FIJADA)
        dest2 = os.path.join(tmp, 'fijado')
        rc, out = correr('--nucleo', nucleo, '--molde', MOLDE_REAL, '--destino', dest2, env=entorno())
        caso('DEC-003 fijado con automation-id: lo pone en el destino (fijado por DEC-003)', rc == 0 and "ATRIBUTO_POR_DEFECTO = 'automation-id';" in leer(os.path.join(dest2, 'src', 'soporte', 'atributo.ts')) and 'fijado por DEC-003' in out, out[:300])
        rc, out = correr('--nucleo', nucleo, '--molde', MOLDE_REAL, '--destino', dest2, env=entorno())
        caso('DEC-003 fijado: segunda corrida sigue OK (0), sin HALLAZGO por el atributo', rc == 0 and ' 0 archivo(s) nuevo(s)' in out, out[:300])

        # 4. DEC-003 con pendiente (⚠): queda el default, con aviso.
        escribir(os.path.join(nucleo, 'cerebro-digital', 'modulo', 'arquitectura', 'decisiones.md'), DEC003_PENDIENTE)
        dest3 = os.path.join(tmp, 'pendiente')
        rc, out = correr('--nucleo', nucleo, '--molde', MOLDE_REAL, '--destino', dest3, env=entorno())
        caso('DEC-003 con pendiente: queda data-testid y avisa (0)', rc == 0 and 'AVISO -- DEC-003 no fija' in out and "'data-testid'" in leer(os.path.join(dest3, 'src', 'soporte', 'atributo.ts')))

        # 5. --atributo pisa el default aun con DEC-003 pendiente; un valor inválido lo rechaza el argparse (2).
        dest4 = os.path.join(tmp, 'a-mano')
        rc, out = correr('--nucleo', nucleo, '--molde', MOLDE_REAL, '--destino', dest4, '--atributo', 'automation-id', env=entorno())
        caso('--atributo automation-id se fija a mano aunque DEC-003 este en pendiente', rc == 0 and "'automation-id'" in leer(os.path.join(dest4, 'src', 'soporte', 'atributo.ts')) and 'fijado con --atributo' in out, out[:300])
        rc, out = correr('--nucleo', nucleo, '--molde', MOLDE_REAL, '--destino', os.path.join(tmp, 'x'), '--atributo', 'otro', env=entorno())
        caso('un atributo que no es data-testid ni automation-id: rechazado por la linea de comandos (2)', rc == 2)

        # 6. Molde con URL que no es de esta máquina: HALLAZGO, no se copia nada.
        m1 = molde_falso(tmp, "export const URL = 'https://app.example.com/home';\n", 'url.ts')
        dest5 = os.path.join(tmp, 'con-url')
        rc, out = correr('--nucleo', RAIZ, '--molde', m1, '--destino', dest5, env=entorno())
        caso('URL que no es local: HALLAZGO (1), con archivo y linea, y no crea el destino', rc == 1 and 'src/soporte/url.ts:1' in out.replace(os.sep, '/') and not os.path.exists(dest5), out[:300])
        caso('el HALLAZGO no muestra el valor de la URL', 'app.example.com' not in out, out[:300])

        # 7. URL local (localhost, 127.0.0.1) NO es hallazgo.
        m2 = molde_falso(tmp, "export const A = 'http://localhost:3000';\nexport const B = 'http://127.0.0.1:8080/x';\n", 'locales.ts')
        rc, out = correr('--nucleo', RAIZ, '--molde', m2, '--destino', os.path.join(tmp, 'locales'), env=entorno())
        caso('URLs de localhost y 127.0.0.1 no son hallazgo (0)', rc == 0, out[:300])

        # 8. Correo, IP y AB# (cada uno es hallazgo).
        for nombre_caso, linea in [
            ('correo', "export const C = 'persona@example.com';\n"),
            ('IP', "export const I = '192.0.2.17';\n"),
            ('AB#', "// AB#1234\n"),
        ]:
            m = molde_falso(tmp, linea, 'dato-%s.ts' % nombre_caso.replace('#', ''))
            rc, out = correr('--nucleo', RAIZ, '--molde', m, '--destino', os.path.join(tmp, 'dato-%s' % nombre_caso.replace('#', '')), env=entorno())
            caso('%s en el molde: HALLAZGO (1)' % nombre_caso, rc == 1 and 'HALLAZGO' in out, out[:300])

        # 8b. Host sin http:// con una terminacion de red conocida: HALLAZGO. example.* y localhost no lo son.
        m4 = molde_falso(tmp, "export const H = 'api.demo-interna.local';\n", 'host.ts')
        rc, out = correr('--nucleo', RAIZ, '--molde', m4, '--destino', os.path.join(tmp, 'host'), env=entorno())
        caso('host sin http:// con terminacion .local: HALLAZGO (1), sin mostrar el host', rc == 1 and 'src/soporte/host.ts:1' in out and 'demo-interna' not in out, out[:300])
        m5 = molde_falso(tmp, "// ejemplo: example.com, portal.demo.com.ar y localhost:3000\n", 'ejemplo.ts')
        rc, out = correr('--nucleo', RAIZ, '--molde', m5, '--destino', os.path.join(tmp, 'ejemplo'), env=entorno())
        caso('example.com y localhost no son hallazgo, pero portal.demo.com.ar si (1)', rc == 1 and 'src/soporte/ejemplo.ts:1' in out and 'example' not in out, out[:300])
        m5b = molde_falso(tmp, "// ejemplo: example.com y localhost:3000\n", 'ejemplo2.ts')
        rc, out = correr('--nucleo', RAIZ, '--molde', m5b, '--destino', os.path.join(tmp, 'ejemplo2'), env=entorno())
        caso('example.com y localhost solos: no son hallazgo (0)', rc == 0, out[:300])
        # 8c. De evidencias/ del molde solo se copia su README: lo demas es de una corrida, no del molde (ni se revisa).
        m6 = molde_falso(tmp, None)
        os.makedirs(os.path.join(m6, 'evidencias', '12'), exist_ok=True)
        escribir(os.path.join(m6, 'evidencias', 'corrida.txt'), 'https://app.example.com/x\n')
        escribir(os.path.join(m6, 'evidencias', '12', 'informe.json'), '{"url": "https://app.example.com/y"}\n')
        dest6 = os.path.join(tmp, 'evid')
        rc, out = correr('--nucleo', RAIZ, '--molde', m6, '--destino', dest6, env=entorno())
        caso('evidencias/ del molde: se copia su README y no lo que dejo una corrida, que tampoco se revisa (0)',
             rc == 0 and os.path.isfile(os.path.join(dest6, 'evidencias', 'README.md')) and not os.path.exists(os.path.join(dest6, 'evidencias', 'corrida.txt'))
             and not os.path.exists(os.path.join(dest6, 'evidencias', '12')), out[:300])
        # 8d. Lo que genera el entorno local (.back-local) ni se copia ni se revisa.
        m7 = molde_falso(tmp, None)
        escribir(os.path.join(m7, '.back-local', 'back.log'), 'http://app.example.com:8080 jdbc:...\n')
        dest7 = os.path.join(tmp, 'backlocal')
        rc, out = correr('--nucleo', RAIZ, '--molde', m7, '--destino', dest7, env=entorno())
        caso('.back-local/ del molde no se copia ni se revisa (0)', rc == 0 and not os.path.exists(os.path.join(dest7, '.back-local')), out[:300])
        # 8e. El MANUAL.html y los .html entran en la revision: una URL externa ahi es HALLAZGO.
        m8 = molde_falso(tmp, None)
        escribir(os.path.join(m8, 'MANUAL.html'), '<a href="https://app.example.com/x">enlace</a>\n')
        rc, out = correr('--nucleo', RAIZ, '--molde', m8, '--destino', os.path.join(tmp, 'html'), env=entorno())
        caso('una URL externa en MANUAL.html: HALLAZGO (1), con archivo y linea, sin el valor', rc == 1 and 'MANUAL.html:1' in out and 'app.example.com' not in out, out[:300])
        # 9. Palabra prohibida pasada por variable: HALLAZGO; sin la variable, no.
        m3 = molde_falso(tmp, "// dato: %s\n" % CASO_PALABRA, 'palabra.ts')
        rc, out = correr('--nucleo', RAIZ, '--molde', m3, '--destino', os.path.join(tmp, 'palabra'), env=entorno())
        caso('sin la variable E2E_PALABRAS_PROHIBIDAS_CLIENTE, la palabra no es hallazgo (0)', rc == 0, out[:300])
        rc, out = correr('--nucleo', RAIZ, '--molde', m3, '--destino', os.path.join(tmp, 'palabra2'),
                         env=entorno(E2E_PALABRAS_PROHIBIDAS_CLIENTE=CASO_PALABRA))
        caso('con la variable, la palabra es HALLAZGO (1) y no se muestra en la salida', rc == 1 and 'palabra prohibida' in out and CASO_PALABRA not in out, out[:300])

        # 9b. MANUAL.html del molde real (M-108): las aperturas y los cierres de <section> coinciden y cada ancla (la barra
        # lateral incluida) lleva a un id. Los casos de abajo prueban que el control mira de verdad.
        manual = leer(os.path.join(MOLDE_REAL, 'MANUAL.html'))
        caso('MANUAL.html del molde: %d aperturas y %d cierres de <section>, y todas las anclas llevan a un id' % (
            len(re.findall(r'<section\b', manual)), len(re.findall(r'</section\s*>', manual))), not revisar_html(manual), '; '.join(revisar_html(manual)))
        caso('MANUAL.html del molde: las 12 secciones y las 12 anclas de la barra lateral',
             len(re.findall(r'<section class="card" id="', manual)) == 12 and len(re.findall(r'class="sidebar__item" href="#', manual)) == 12)
        caso('el control ve una apertura de <section> que falta', revisar_html(manual.replace('<section class="card" id="usar">', '', 1)) != [])
        caso('el control ve un ancla sin id', any('no lleva' in x for x in revisar_html(manual + '<a href="#no-existe">x</a>')))

        # 10. Sin molde: SIN DATOS (2).
        rc, out = correr('--nucleo', os.path.join(tmp, 'vacio'), env=entorno())
        caso('sin molde: SIN DATOS (2)', rc == 2 and out.startswith('SIN DATOS'), out[:200])

        # 11. El molde real, con las palabras de la variable del operador (si las pasa), sigue limpio.
        rc, out = correr('--nucleo', RAIZ, '--destino', os.path.join(tmp, 'real2'), env=entorno(E2E_PALABRAS_PROHIBIDAS_CLIENTE=os.environ.get('E2E_PALABRAS_PROHIBIDAS_CLIENTE', '')))
        caso('el molde real, revisado con las palabras del operador si las hay, sigue sin hallazgos (0)', rc == 0, out[:300])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    fallas = [n for n, ok, _ in ESPERADOS if not ok]
    print()
    print('%s -- %d de %d casos dieron lo esperado.' % ('OK' if not fallas else 'FALLA', len(ESPERADOS) - len(fallas), len(ESPERADOS)))
    return 1 if fallas else 0


if __name__ == '__main__':
    sys.exit(main())
