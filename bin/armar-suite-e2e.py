#!/usr/bin/env python3
"""Copia el molde de pruebas de punta a punta (qa/plantillas/playwright/) a qa/e2e/ de un proyecto. Sin datos de nadie.

    python bin/armar-suite-e2e.py [--destino qa/e2e] [--nucleo <raiz>] [--molde <carpeta del molde>]
                                  [--atributo data-testid|automation-id]

Tres estados, nunca dos:  0 = OK (copiado, o ya estaba igual)   1 = HALLAZGO (el molde trae URLs, correos, IPs o palabras
prohibidas; o un archivo del destino difiere del molde y NO se toca)   2 = SIN DATOS (no hay molde, o no se pudo leer)

POR QUE EXISTE. Las pruebas de punta a punta de cada proyecto arrancan del mismo molde (M-108): una copia fiel de la suite
de Playwright que se usa en un proyecto real, sin nada de su negocio (src/auth, config, datos, informe, paginas, soporte;
scripts/; tests/; README, MANUAL y las reglas de AGENTS.md). Copiarlo a mano deja a cada proyecto con una version
distinta; copiarlo sin mirar puede llevar datos de un cliente. Este script hace las dos cosas con cuidado:

  - NO PISA. Un archivo que ya existe en el destino se deja como esta. Si difiere del molde, se informa (HALLAZGO) y no
    se cambia: la persona decide.
  - FIJA EL ATRIBUTO DE IDENTIFICACION de DEC-003 si esta decidido (fila "atributo de identificacion estable", sin
    el signo de pendiente). Si no lo esta, deja el default del molde (data-testid) y avisa. --atributo lo fija a mano.
  - REVISA EL MOLDE ANTES DE COPIARLO (.md, .html, .ts, .mjs, .json y .example): URLs que no son de esta maquina, correos,
    direcciones IP, nombres de host con terminacion de red conocida y las palabras que la persona pasa por la variable
    E2E_PALABRAS_PROHIBIDAS_CLIENTE (separadas por coma). La prueba trae patrones genericos; las palabras de un cliente NO
    se escriben en el repositorio. Un hallazgo no muestra el valor, solo el archivo y la linea.
  - NO COPIA LO QUE GENERA UNA CORRIDA: node_modules, resultados, .auth, .back-local y, de evidencias/, todo salvo su
    README.md (que explica como se lee una evidencia).

No ejecuta nada: no instala dependencias, no corre npm ni Playwright. Solo biblioteca estandar. ASCII en el codigo.
"""

import argparse
import glob
import os
import re
import sys

OK, HALLAZGO, SIN_DATOS = 0, 1, 2
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOLDE_RELATIVO = os.path.join('qa', 'plantillas', 'playwright')
DESTINO_POR_DEFECTO = os.path.join('qa', 'e2e')
ATRIBUTOS = ('data-testid', 'automation-id')
ATRIBUTO_ARCHIVO = os.path.join('src', 'soporte', 'atributo.ts')
ATRIBUTO_LINEA = re.compile(r"^export const ATRIBUTO_POR_DEFECTO = '([^']*)';", re.M)
# Lo que nunca se copia aunque aparezca en el molde. De evidencias/ solo se copia su README (ver de_corrida).
EXCLUIDOS_DIR = {'node_modules', 'resultados', '.auth', '.back-local', 'test-results', 'playwright-report', 'blob-report', '__pycache__'}
EXCLUIDOS_ARCHIVO = {'.env'}
CARPETA_EVIDENCIAS = 'evidencias'
README_EVIDENCIAS = 'README.md'


def de_corrida(rel):
    """True si el archivo (ruta relativa al molde) es de evidencias/ y no es su README: lo deja una corrida, no es del molde."""
    partes = rel.replace(os.sep, '/').split('/')
    return partes[0] == CARPETA_EVIDENCIAS and partes[1:] != [README_EVIDENCIAS]

# Patrones GENERICOS de lo que no puede estar en un molde. Las palabras de un cliente no van aca: entran por la variable
# E2E_PALABRAS_PROHIBIDAS_CLIENTE, para que el repositorio no las lleve.
LOCAL = r'(?:localhost|127\.0\.0\.1|\[::1\]|0\.0\.0\.0)'
PATRONES = [
    ('URL que no es de esta maquina', re.compile(r'https?://(?!' + LOCAL + r'[:/\'"`\s])[^\s\'"`)]+', re.I)),
    ('direccion IP', re.compile(r'\b(?!127\.0\.0\.1\b|0\.0\.0\.0\b)\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b')),
    ('correo electronico', re.compile(r'[\w.+-]+@[\w-]+\.[a-z]{2,}', re.I)),
    # Host sin http:// (un dominio interno suelto): con punto y una terminacion de red conocida. example.* (dominio de
    # ejemplo) y localhost pasan: son los de documentacion y de esta maquina.
    ('nombre de host con terminacion conocida (sin http)', re.compile(
        r'(?<![\w@/.\-])(?!example\.)(?!localhost\b)(?:[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.)+(?:ar|com|net|local|corp|internal)(?![\w-])', re.I)),
    ('numero de tarjeta de Azure (AB#)', re.compile(r'AB#\d')),
]
TEXTO = ('.ts', '.mjs', '.js', '.json', '.md', '.html', '.example', '.txt')


def palabras_del_cliente():
    """Las palabras prohibidas que pasa la persona por variable (coma). No se muestran ni se guardan."""
    crudas = os.environ.get('E2E_PALABRAS_PROHIBIDAS_CLIENTE', '')
    return [p.strip() for p in crudas.split(',') if p.strip()]


def revisar_molde(molde):
    """Devuelve [(archivo relativo, linea, tipo de hallazgo)]. Nunca el valor encontrado."""
    hallazgos = []
    palabras = [re.compile(re.escape(p), re.I) for p in palabras_del_cliente()]
    for base, dirs, archivos in os.walk(molde):
        dirs[:] = [d for d in dirs if d not in EXCLUIDOS_DIR]
        for nombre in archivos:
            if nombre in EXCLUIDOS_ARCHIVO or not nombre.endswith(TEXTO):
                continue
            ruta = os.path.join(base, nombre)
            rel = os.path.relpath(ruta, molde).replace(os.sep, '/')
            if de_corrida(rel):
                continue
            with open(ruta, 'r', encoding='utf-8', errors='replace') as h:
                for n, linea in enumerate(h, 1):
                    for tipo, patron in PATRONES:
                        if patron.search(linea):
                            hallazgos.append((rel, n, tipo))
                    for patron in palabras:
                        if patron.search(linea):
                            hallazgos.append((rel, n, 'palabra prohibida del cliente (variable)'))
    return hallazgos


def atributo_de_dec003(nucleo):
    """El atributo que DEC-003 fija, o None si no esta fijado (la fila trae un signo de pendiente) o no se encuentra."""
    for ruta in sorted(glob.glob(os.path.join(nucleo, 'cerebro-digital', '*', 'arquitectura', 'decisiones.md'))):
        with open(ruta, 'r', encoding='utf-8-sig', errors='replace') as h:
            texto = h.read()
        m = re.search(r'^## DEC-003\b.*?(?=^## DEC-|\Z)', texto, re.M | re.S)
        if not m:
            continue
        for fila in m.group(0).split('\n'):
            if not fila.startswith('|') or 'atributo de identificaci' not in fila:
                continue
            if '\u26a0' in fila:
                return None
            for a in ATRIBUTOS:
                if '`%s`' % a in fila or ' %s' % a in fila:
                    return a
    return None


def contenido_esperado(rel, texto_molde, atributo):
    """El contenido que debe tener el archivo en el destino: el del molde, con el atributo fijado si corresponde."""
    if atributo and rel == ATRIBUTO_ARCHIVO:
        return ATRIBUTO_LINEA.sub("export const ATRIBUTO_POR_DEFECTO = '%s';" % atributo, texto_molde, count=1)
    return texto_molde


def copiar(nucleo, molde, destino, atributo):
    creados, iguales, difieren = [], [], []
    for base, dirs, archivos in os.walk(molde):
        dirs[:] = [d for d in dirs if d not in EXCLUIDOS_DIR]
        for nombre in archivos:
            if nombre in EXCLUIDOS_ARCHIVO:
                continue
            origen = os.path.join(base, nombre)
            rel = os.path.relpath(origen, molde)
            if de_corrida(rel):
                continue
            fin = os.path.join(destino, rel)
            with open(origen, 'rb') as h:
                bruto = h.read()
            texto = bruto.decode('utf-8')
            esperado = contenido_esperado(rel, texto, atributo)
            if os.path.lexists(fin):
                with open(fin, 'rb') as h:
                    actual = h.read()
                if actual == esperado.encode('utf-8'):
                    iguales.append(rel)
                else:
                    difieren.append(rel)
                continue
            os.makedirs(os.path.dirname(fin), exist_ok=True)
            with open(fin, 'wb') as h:
                h.write(esperado.encode('utf-8'))
            creados.append(rel)
    return creados, iguales, difieren


def main():
    ap = argparse.ArgumentParser(description='Copia el molde de pruebas de punta a punta a qa/e2e/ sin pisar nada.')
    ap.add_argument('--destino', default=DESTINO_POR_DEFECTO, help='carpeta de las pruebas del proyecto (por defecto qa/e2e)')
    ap.add_argument('--nucleo', default=RAIZ, help='raiz del proyecto')
    ap.add_argument('--molde', default='', help='carpeta del molde (por defecto qa/plantillas/playwright del nucleo)')
    ap.add_argument('--atributo', default='', choices=('',) + ATRIBUTOS, help='fija el atributo de identificacion (si no, DEC-003)')
    a = ap.parse_args()

    molde = os.path.abspath(a.molde or os.path.join(a.nucleo, MOLDE_RELATIVO))
    if not os.path.isfile(os.path.join(molde, 'playwright.config.ts')):
        print('SIN DATOS -- no encontre el molde en %s (falta playwright.config.ts)' % molde)
        return SIN_DATOS
    destino = os.path.abspath(os.path.join(a.nucleo, a.destino)) if not os.path.isabs(a.destino) else a.destino

    hallazgos = revisar_molde(molde)
    if hallazgos:
        print('HALLAZGO -- el molde trae %d coincidencia(s) con lo que no puede llevar (no se copio nada):' % len(hallazgos))
        for rel, n, tipo in hallazgos[:50]:
            print('  %s:%d  %s' % (rel, n, tipo))
        if len(hallazgos) > 50:
            print('  ... y %d mas' % (len(hallazgos) - 50))
        print('  Se muestra archivo y linea, no el valor. Sacarlo del molde y volver a correr.')
        return HALLAZGO

    if a.atributo:
        atributo, origen_atributo = a.atributo, 'fijado con --atributo'
    else:
        atributo = atributo_de_dec003(a.nucleo)
        origen_atributo = 'fijado por DEC-003'

    try:
        creados, iguales, difieren = copiar(a.nucleo, molde, destino, atributo)
    except (OSError, UnicodeDecodeError) as e:
        print('SIN DATOS -- no pude copiar el molde: %s: %s' % (type(e).__name__, e))
        return SIN_DATOS

    print('OK -- molde copiado a %s: %d archivo(s) nuevo(s), %d ya estaban iguales, %d difieren (no se tocan)' % (
        destino, len(creados), len(iguales), len(difieren)))
    for rel in creados:
        print('  nuevo    %s' % rel.replace(os.sep, '/'))
    if atributo:
        print('  atributo de identificacion: %s (%s)' % (atributo, origen_atributo))
    else:
        print('  AVISO -- DEC-003 no fija el atributo de identificacion (falta o tiene pendiente): queda el default del molde (data-testid).')
        print('           Fijarlo con --atributo, o cuando DEC-003 lo tenga decidido.')
    if difieren:
        print('HALLAZGO -- %d archivo(s) del destino difieren del molde y no se cambiaron:' % len(difieren))
        for rel in difieren:
            print('  %s' % rel.replace(os.sep, '/'))
        return HALLAZGO
    print('  Siguiente: cd %s && copiar .env.example a .env y correr npm install (con la persona).' % destino)
    return OK


if __name__ == '__main__':
    try:
        if hasattr(sys.stdout, 'reconfigure'):
            sys.stdout.reconfigure(errors='replace')
        sys.exit(main())
    except Exception as e:
        print('SIN DATOS -- error del script: %s: %s' % (type(e).__name__, e))
        sys.exit(SIN_DATOS)
