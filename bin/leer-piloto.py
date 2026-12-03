#!/usr/bin/env python3
"""Lee un proyecto piloto arrancado desde este template y dice que propuestas de su mejoras.md faltan traer al
mejoras.md del template (M-091, ficha proyectos-piloto.md). Solo lectura: nunca escribe en el piloto ni en el
template, y no corre codigo del piloto.

Uso:  python -I bin/leer-piloto.py --ruta <carpeta del piloto> [--json]

Salida: 0 OK (ninguna propuesta propia y abierta del piloto sin traer) / 1 HALLAZGO (hay propuestas sin traer) /
        2 SIN DATOS (no existe la ruta, el piloto no tiene cerebro-digital/configuracion-ia/mejoras.md, o ni ese
        archivo ni su historial/mejoras-archivo.md tienen una tabla con cabecera "| # |" (o "| ID |") y filas "| M-nnn |").

- Herencia: el piloto nace con el mejoras.md y el archivo del template. Una fila del piloto cuyo ID y propuesta
  (normalizada: minusculas, sin espacios repetidos) ya estan en el template es herencia y no cuenta.
- Abierta = su ultima columna no dice aplicada, descartada, rechazada, diferida, cubierta ni absorbida.
- Traida = una fila del mejoras.md del template, o de su historial/mejoras-archivo.md, dice "M-nnn del piloto".

Lo que este script NO mira: si la propuesta es del ecosistema o del producto (eso lo decide una persona); si la fila
traida dice lo mismo que la original; a que piloto pertenece un "M-nnn del piloto" cuando hay mas de un piloto con
el mismo id; los hallazgos traidos con origen "(sin fila en el piloto)"; una fila heredada que el piloto edito; el
estado del piloto (eso se ve en el piloto con `python -I bin/arrancar-proyecto.py --que-falta`); nada remoto.
"""

import argparse
import json
import os
import re
import sys

OK, HALLAZGO, SIN_DATOS = 0, 1, 2
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REL_MEJORAS = os.path.join('cerebro-digital', 'configuracion-ia', 'mejoras.md')
REL_ARCHIVO = os.path.join('cerebro-digital', 'configuracion-ia', 'historial', 'mejoras-archivo.md')
FILA = re.compile(r'^\|\s*(M-\d+)\s*\|')
CABECERA = re.compile(r'^\|\s*(?:#|ID)\s*\|', re.M | re.I)
CERRADA = re.compile(r'aplicada|descartada|rechazada|diferida|cubierta|absorbida', re.I)


def leer(ruta):
    try:
        with open(ruta, encoding='utf-8') as f:
            return f.read()
    except OSError:
        return None


def norm(texto):
    return ' '.join(texto.lower().split())


def filas(texto):
    if not texto or not CABECERA.search(texto):
        return []
    out = []
    for linea in texto.splitlines():
        m = FILA.match(linea)
        if m:
            celdas = [c.strip() for c in linea.strip().strip('|').split('|')]
            out.append({'id': m.group(1), 'propuesta': celdas[3] if len(celdas) > 3 else '', 'estado': celdas[-1]})
    return out


def main():
    ap = argparse.ArgumentParser(description='Propuestas de un proyecto piloto que faltan traer al template.')
    ap.add_argument('--ruta', required=True, help='carpeta del piloto')
    ap.add_argument('--json', action='store_true')
    ap.add_argument('--template', default=RAIZ, help=argparse.SUPPRESS)
    a = ap.parse_args()
    piloto = os.path.abspath(a.ruta)
    if not os.path.isdir(piloto):
        print('SIN DATOS -- no existe la carpeta del piloto.')
        return SIN_DATOS
    propio = leer(os.path.join(piloto, REL_MEJORAS))
    if propio is None:
        print('SIN DATOS -- el piloto no tiene %s.' % REL_MEJORAS.replace(os.sep, '/'))
        return SIN_DATOS
    todas = filas(propio) + filas(leer(os.path.join(piloto, REL_ARCHIVO)))
    if not todas:
        print('SIN DATOS -- el mejoras.md del piloto no tiene una tabla "| # |" con filas "| M-nnn |".')
        return SIN_DATOS
    tpl_texto = (leer(os.path.join(a.template, REL_MEJORAS)) or '') + '\n' + (leer(os.path.join(a.template, REL_ARCHIVO)) or '')
    herencia = {(f['id'], norm(f['propuesta'])) for f in filas(tpl_texto)}
    propias = [f for f in todas if (f['id'], norm(f['propuesta'])) not in herencia]
    abiertas = [f for f in propias if not CERRADA.search(f['estado'])]
    for f in abiertas:
        f['traida'] = bool(re.search(r'\b%s del piloto\b' % re.escape(f['id']), tpl_texto, re.I))
    pendientes = [f for f in abiertas if not f['traida']]
    rc = HALLAZGO if pendientes else OK
    veredicto = 'HALLAZGO' if pendientes else 'OK'
    if a.json:
        print(json.dumps({'veredicto': veredicto, 'filas': len(todas), 'heredadas': len(todas) - len(propias),
                          'abiertas': abiertas, 'pendientes': pendientes}, ensure_ascii=False, indent=2))
        return rc
    print('%s -- %d fila(s) en el piloto, %d heredada(s) del template; %d propia(s) abierta(s), %d sin traer.' %
          (veredicto, len(todas), len(todas) - len(propias), len(abiertas), len(pendientes)))
    for f in abiertas:
        print('  %s %s: %s [%s]' % ('ya traida' if f['traida'] else 'SIN TRAER', f['id'], f['propuesta'][:100], f['estado'][:40]))
    if pendientes:
        print('Cada una se trae de a una con mejorar-ecosistema, con origen "piloto <nombre>, M-nnn del piloto" (proyectos-piloto.md).')
    return rc


if __name__ == '__main__':
    sys.exit(main())
