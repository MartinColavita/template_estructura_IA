#!/usr/bin/env python3
"""Dice si cada mejora aplicada del ecosistema paso por su auditoria independiente, si esta en un lote, y si cada
lote cerrado tiene su postmortem (AGENTS.md, regla 8.1; metodo en la skill mejorar-ecosistema,
references/auditoria-y-revisiones.md).

    python bin/verificar-revisiones.py [--mejoras <mejoras.md>] [--revisiones <carpeta>] [--archivo <md>] [--revisiones-archivo <carpeta>] [--desde AAAA-MM-DD] [--json]

Tres estados, nunca dos:  0 = OK   1 = HALLAZGO   2 = SIN DATOS
SIN DATOS no es OK: sin mejoras.md, con una tabla sin las columnas # / Fecha / Estado o sin filas, sin la carpeta
revisiones/ (los lotes no se pudieron mirar), o una mejora cuya auditoria dio SIN DATOS o que quedo "sin auditoria
independiente" (modo de reserva sin otro agente). Cualquier error que no se esperaba tambien da 2. HALLAZGO gana.

QUE MIRA
1. Registro (cerebro-digital/configuracion-ia/mejoras.md).
   - El ESTADO de una fila es el primer verbo de estado de cada tramo de la celda (los tramos se separan con el punto
     medio, U+00B7) y vale el del ultimo tramo que tenga uno: "aceptada 2026-11-14 . aplicada 2026-11-17" es aplicada;
     "rechazada: ya esta aplicada" es rechazada. Verbos: propuesta, aceptada, rechazada, pospuesta, diferida,
     aplicada, descartada, cubierta, absorbida, "en curso". "no"/"sin" delante lo anulan.
   - Una fila APLICADA con fecha de aplicacion >= DESDE tiene que decir, EN LA COLUMNA ESTADO,
     "auditada (<veredicto>)" o "revision independiente (<veredicto>)":
       (OK ...)                         -> OK
       (HALLAZGO ... corregidos ...)    -> OK; sin "corregid", o con "sin corregir" -> HALLAZGO
       (SIN DATOS ...)                  -> SIN DATOS de esa fila
     Sin parentesis con veredicto, HALLAZGO. Negada ("no", "sin", "falta", "pendiente", "no fue" delante), no cuenta.
     "sin auditoria independiente" / "sin revision independiente" es el modo de reserva declarado: SIN DATOS.
   - La fecha de aplicacion es la primera AAAA-MM-DD despues de "aplicada" en su tramo; si no hay, la mas nueva de
     Fecha y Estado; si no hay ninguna, HALLAZGO (no se puede saber si esta exenta).
   - Una fila con otra cantidad de celdas que la cabecera, o cuya primera celda contiene un M-nnn sin ser
     exactamente el ID ("**M-014**", "M-014 (bis)"), es HALLAZGO: nunca se saltea en silencio.
   - El ARCHIVO (historial/mejoras-archivo.md, M-089) guarda lo cerrado con el mismo formato y se lee como parte del
     registro: lo archivado se exige igual. Una M-nnn en los dos lugares, o dos veces en uno, es HALLAZGO. Si no existe, no se exige,
     salvo que mejoras.md enlace a [[mejoras-archivo]]: entonces SIN DATOS.
2. Lotes (cerebro-digital/configuracion-ia/revisiones/ y, si existe, historial/revisiones/ con los lotes cerrados;
   se leen juntas: un tema repetido entre las dos es HALLAZGO). Un lote lo abre un premortem
   AAAA-MM-DD-premortem-<tema>.md cuyo frontmatter lista sus mejoras (mejoras: [M-014, M-015], o en bloque con
   "- M-014"). El lote esta CERRADO cuando todas estan en un estado final (aplicada, rechazada, descartada,
   cubierta, absorbida; "en curso" no). Un lote cerrado necesita AAAA-MM-DD-postmortem-<tema>.md, del mismo tema,
   con fecha >= la del premortem, que nombre cada M-nnn del lote y que tenga una seccion de auditorias con al menos
   una linea (tabla o lista) con veredicto (OK, HALLAZGO o SIN DATOS); "ninguna" no cuenta.
   HALLAZGO tambien: una mejora aplicada desde DESDE que no esta en ningun lote (ni premortem ni postmortem); un
   premortem sin lista o que nombra una mejora que no esta en el registro; un premortem o postmortem con huecos
   del molde sin llenar (<...> o M-nnn fuera de `codigo`).
   AVISO (no cambia la salida): un archivo con nombre fuera de la convencion, un postmortem sin premortem (su lote
   cuenta igual), un estado que no se reconoce.

POR QUE DESDE. La regla entra el 2026-12-01 (DESDE_POR_DEFECTO). Lo aplicado antes no se exige: no se reescribe
la historia.

LO QUE ESTE SCRIPT NO MIRA (lo mira una persona o el auditor):
- Que la auditoria haya existido y sido independiente de verdad: lee lo que dice la fila, no lo comprueba.
- La calidad del premortem y del postmortem: que las causas sean reales y el aprendizaje, util.
- Que la fecha de aplicacion escrita sea la verdadera.
- Sinonimos de estado que no estan en la lista (hecha, terminada, implementada, cerrada, resuelta, integrada,
  mergeada): no se reconocen, salen como AVISO y NO se les exige auditoria. Se escribe "aplicada".
- Estados separados por otra cosa que el punto medio ("aceptada, aplicada"): vale el primer verbo del tramo.

QUE NO HACE. No escribe nada. Solo biblioteca estandar.
"""

import argparse
import json
import os
import re
import sys
import unicodedata

OK, HALLAZGO, SIN_DATOS = 0, 1, 2
DESDE_POR_DEFECTO = '2026-12-01'
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG = os.path.join(RAIZ, 'cerebro-digital', 'configuracion-ia')
PUNTO_MEDIO = chr(0xb7)

FECHA = re.compile(r'\b(\d{4}-\d{2}-\d{2})\b')
ID = re.compile(r'\bM-\d{3,}\b')
NOMBRE = re.compile(r'^(\d{4}-\d{2}-\d{2})-(premortem|postmortem)-([a-z0-9][a-z0-9-]*)\.md$')
ESTADO = re.compile(r'\b(propuest|aceptad|rechazad|pospuest|diferid|aplicad|descartad|cubiert|absorbid)[ao]s?\b|\b(en curso)\b')
FINALES = ('aplicad', 'rechazad', 'descartad', 'cubiert', 'absorbid')
AUDITADA = re.compile(r'\b(?:auditad[ao]s?|revision(?:es)? independientes?)\b')
SIN_AUDITORIA = re.compile(r'\bsin (?:auditoria|revision) independiente\b')
NEGACION = re.compile(r'\b(?:no|sin|falta|faltan|pendiente|pendientes)\b(?:\s+(?:fue|fueron|de|la|el|una|un|ser))*\s*:?\s*$')
CORREGIDO = re.compile(r'\bcorregid[ao]s?\b')
VEREDICTO = re.compile(r'\b(?:OK|HALLAZGO|SIN DATOS)\b')
HUECO = re.compile(r'<[^<>\n]{1,80}>|\bM-nnn\b')


def normal(s):
    """Minusculas y sin tildes, para que "Revision" y la forma con tilde cuenten igual."""
    s = unicodedata.normalize('NFKD', s)
    return ''.join(c for c in s if not unicodedata.combining(c)).lower()


def afirmadas(patron, texto):
    """Las coincidencias sin una negacion justo delante (no, sin, falta, pendiente, no fue ...)."""
    return [m for m in patron.finditer(texto) if not NEGACION.search(texto[max(0, m.start() - 30):m.start()])]


def estado_de(e):
    """(raiz del verbo, tramo, match) del ultimo tramo con un verbo de estado; None si ninguno se reconoce."""
    ultimo = None
    for tramo in e.split(PUNTO_MEDIO):
        ms = afirmadas(ESTADO, tramo)
        if ms:
            ultimo = (ms[0].group(1) or 'en curso', tramo, ms[0])
    return ultimo


def celdas(linea):
    return [c.strip() for c in re.split(r'(?<!\\)\|', linea.strip().strip('|'))]


def leer_registro(texto):
    """Devuelve (filas, error). filas: lista de (id, fecha, estado, problema)."""
    cab = None
    filas = []
    for linea in texto.splitlines():
        if not linea.lstrip().startswith('|'):
            continue
        c = celdas(linea)
        n = [normal(x) for x in c]
        if cab is None and n and n[0] == '#' and 'fecha' in n and 'estado' in n:
            cab = (len(c), n.index('fecha'), n.index('estado'))
            continue
        if not c or not ID.search(c[0] or ''):
            continue
        if cab is None:
            return None, 'hay filas M-nnn antes de una cabecera con las columnas # / Fecha / Estado'
        if not ID.fullmatch(c[0]):
            filas.append((c[0], '', '', 'la primera celda "%s" no es exactamente el ID M-nnn' % c[0]))
        elif len(c) != cab[0]:
            filas.append((c[0], '', '', 'la fila no tiene la cantidad de celdas de la cabecera'))
        else:
            filas.append((c[0], c[cab[1]], c[cab[2]], None))
    if cab is None:
        return None, 'no encontre la tabla del registro (cabecera con las columnas # / Fecha / Estado)'
    return filas, None


def fecha_aplicacion(fecha, estado, tramo, m):
    despues = FECHA.search(tramo, m.end())
    if despues:
        return despues.group(1)
    todas = FECHA.findall(fecha) + FECHA.findall(estado)
    return max(todas) if todas else None


def auditoria(e):
    """(OK | HALLAZGO | SIN_DATOS, motivo) segun lo que el Estado dice de la auditoria."""
    if SIN_AUDITORIA.search(e):
        return SIN_DATOS, 'declarada "sin auditoria independiente" (modo de reserva): falta auditarla'
    ultimo = None
    for m in afirmadas(AUDITADA, e):
        p = re.match(r'\s*\(([^)]*)\)', e[m.end():])
        if p:
            ultimo = (p.group(1).strip(), e[m.end() + p.end():])
    if ultimo is None:
        return HALLAZGO, 'sin auditoria con veredicto en la columna Estado: "auditada (OK | HALLAZGO ... | SIN DATOS ...)"'
    v, resto = ultimo
    if re.match(r'ok\b', v):
        return OK, ''
    if v.startswith('sin datos'):
        return SIN_DATOS, 'la auditoria dio SIN DATOS: no esta aprobada'
    if v.startswith('hallazgo'):
        if afirmadas(CORREGIDO, v) and 'sin corregir' not in v and not re.match(r'[\s,;:]*sin corregir', resto):
            return OK, ''
        return HALLAZGO, 'la auditoria dio HALLAZGO y no dice que se corrigio'
    return HALLAZGO, 'veredicto de auditoria no reconocido ("%s"): OK, HALLAZGO o SIN DATOS' % v


def frontmatter(texto):
    if not texto.startswith('---'):
        return ''
    fin = texto.find('\n---', 3)
    return texto[3:fin] if fin != -1 else ''


def lista_de_mejoras(texto):
    lineas = frontmatter(texto).splitlines()
    for i, linea in enumerate(lineas):
        if not linea.strip().lower().startswith('mejoras:'):
            continue
        ids = ID.findall(linea)
        if ids:
            return ids
        for siguiente in lineas[i + 1:]:
            s = siguiente.strip()
            if s.startswith('-'):
                ids += ID.findall(s)
            elif s:
                break
        return ids
    return []


def huecos(texto):
    """Lo que quedo del molde sin llenar: <...> o M-nnn, fuera de `codigo`."""
    return HUECO.findall(re.sub(r'`[^`\n]*`', '', texto))


def tiene_auditorias(texto):
    dentro = False
    for linea in texto.splitlines():
        if re.match(r'^#{1,6}\s', linea):
            dentro = 'auditor' in normal(linea)
            continue
        if not dentro:
            continue
        l = linea.strip()
        if not (l.startswith('|') or l.startswith('-') or l.startswith('*')) or re.match(r'^\|[\s:|-]+\|?$', l):
            continue
        if 'ningun' in normal(l) or huecos(l):
            continue
        if VEREDICTO.search(l):
            return True
    return False


def leer(p):
    with open(p, 'r', encoding='utf-8-sig', errors='replace') as h:
        return h.read()


def revisar(mejoras, revisiones, desde, archivo=None, rev_archivo=None):
    r = {'veredicto': None, 'desde': desde, 'hallazgos': [], 'avisos': [], 'sin_datos': [], 'filas': 0, 'exigidas': 0,
         'lotes': 0, 'lotes_cerrados': 0}
    if not os.path.isfile(mejoras):
        r['sin_datos'].append('no existe el registro de mejoras: %s' % mejoras)
        return r
    texto_mejoras = leer(mejoras)
    filas, error = leer_registro(texto_mejoras)
    if error:
        r['sin_datos'].append(error + ' en ' + mejoras)
        return r
    vistas = set()
    for f in filas:
        if f[0] in vistas:
            r['hallazgos'].append('%s: aparece dos veces en %s; una M-nnn, una fila' % (f[0], mejoras))
        vistas.add(f[0])
    if archivo and not os.path.isfile(archivo) and '[[mejoras-archivo]]' in texto_mejoras:
        r['sin_datos'].append('el registro enlaza a [[mejoras-archivo]] pero no existe %s (lo cerrado no se pudo mirar)' % archivo)
    if archivo and os.path.isfile(archivo):
        viejas, error = leer_registro(leer(archivo))
        if error:
            r['sin_datos'].append(error + ' en ' + archivo)
            return r
        activas = set(f[0] for f in filas)
        vistas = set()
        for f in viejas:
            if f[0] in activas:
                r['hallazgos'].append('%s: esta en el registro y en el archivo de mejoras a la vez; una fila vive en un solo lugar' % f[0])
            elif f[0] in vistas:
                r['hallazgos'].append('%s: aparece dos veces en %s; una M-nnn, una fila' % (f[0], archivo))
            vistas.add(f[0])
        filas = filas + viejas
    if not filas:
        r['sin_datos'].append('la tabla del registro no tiene ninguna fila M-nnn en ' + mejoras)
        return r
    r['filas'] = len(filas)
    estados = {}
    aplicadas_nuevas = []
    for mid, fecha, estado, problema in filas:
        if problema:
            r['hallazgos'].append('%s: %s; no se puede leer su Estado' % (mid, problema))
            continue
        e = normal(estado)
        est = estado_de(e)
        estados[mid] = est[0] if est else None
        if est is None:
            r['avisos'].append('%s: estado no reconocido ("%s"); no se le exige nada' % (mid, estado[:60]))
            continue
        if est[0] != 'aplicad':
            continue
        cuando = fecha_aplicacion(fecha, e, est[1], est[2])
        if cuando is None:
            r['hallazgos'].append('%s: dice aplicada pero no tiene fecha (ni en Fecha ni en Estado); no se puede saber si esta exenta' % mid)
            continue
        if cuando < desde:
            continue
        r['exigidas'] += 1
        aplicadas_nuevas.append(mid)
        rc, motivo = auditoria(e)
        if rc == HALLAZGO:
            r['hallazgos'].append('%s: aplicada %s %s' % (mid, cuando, motivo))
        elif rc == SIN_DATOS:
            r['sin_datos'].append('%s: aplicada %s, %s' % (mid, cuando, motivo))

    if not os.path.isdir(revisiones):
        r['sin_datos'].append('no existe la carpeta de revisiones: %s (los lotes no se pudieron mirar)' % revisiones)
        return r
    pre, post = {}, {}
    carpetas = [revisiones] + ([rev_archivo] if rev_archivo and os.path.isdir(rev_archivo) else [])
    for carpeta, nombre in [(c, n) for c in carpetas for n in sorted(os.listdir(c))]:
        if not nombre.endswith('.md') or nombre == 'index.md' or nombre.startswith('molde-'):
            continue
        m = NOMBRE.match(nombre)
        if not m:
            r['avisos'].append('%s: nombre fuera de la convencion AAAA-MM-DD-premortem|postmortem-<tema>.md (no se mira)' % nombre)
            continue
        destino = pre if m.group(2) == 'premortem' else post
        if m.group(3) in destino:
            r['hallazgos'].append('%s: hay dos %s del tema "%s"; un lote, un tema' % (nombre, m.group(2), m.group(3)))
            continue
        texto = leer(os.path.join(carpeta, nombre))
        h = huecos(texto)
        if h:
            r['hallazgos'].append('%s: quedo del molde sin llenar (%s)' % (nombre, ', '.join(sorted(set(h))[:3])))
        destino[m.group(3)] = (m.group(1), nombre, texto)

    en_lote = set()
    for tema, (fecha, nombre, texto) in sorted(pre.items()):
        r['lotes'] += 1
        ids = lista_de_mejoras(texto)
        en_lote.update(ids)
        if not ids:
            r['hallazgos'].append('%s: el premortem del lote "%s" no lista sus mejoras en el frontmatter (mejoras: [M-nnn, ...])' % (nombre, tema))
            continue
        faltan = [i for i in ids if i not in estados]
        for i in faltan:
            r['hallazgos'].append('%s: el lote "%s" nombra %s, que no esta en el registro de mejoras' % (nombre, tema, i))
        if faltan or not all(estados[i] in FINALES for i in ids):
            continue
        r['lotes_cerrados'] += 1
        if tema not in post:
            r['hallazgos'].append('lote "%s" cerrado (%s) sin su postmortem AAAA-MM-DD-postmortem-%s.md' % (tema, ', '.join(ids), tema))
            continue
        pfecha, pnombre, ptexto = post[tema]
        if pfecha < fecha:
            r['hallazgos'].append('%s: el postmortem del lote "%s" tiene fecha anterior a su premortem (%s)' % (pnombre, tema, fecha))
        for i in ids:
            if not re.search(r'\b%s\b' % re.escape(i), ptexto):
                r['hallazgos'].append('%s: el postmortem del lote "%s" no nombra %s' % (pnombre, tema, i))
    for tema, (pfecha, pnombre, ptexto) in sorted(post.items()):
        if tema not in pre:
            r['avisos'].append('%s: postmortem sin premortem del mismo tema (el lote no empezo con uno)' % pnombre)
            en_lote.update(lista_de_mejoras(ptexto) or ID.findall(ptexto))
        if not tiene_auditorias(ptexto):
            r['hallazgos'].append('%s: el postmortem no tiene una seccion de auditorias con al menos una linea con veredicto (OK, HALLAZGO o SIN DATOS)' % pnombre)
    for mid in aplicadas_nuevas:
        if mid not in en_lote:
            r['hallazgos'].append('%s: aplicada desde %s fuera de todo lote (sin premortem ni postmortem que la nombre)' % (mid, desde))
    return r


def main():
    ap = argparse.ArgumentParser(description='Auditoria independiente de cada mejora aplicada y postmortem de cada lote cerrado.')
    ap.add_argument('--mejoras', default=os.path.join(CONFIG, 'mejoras.md'))
    ap.add_argument('--revisiones', default=None, help='por defecto, la carpeta revisiones/ junto a mejoras.md')
    ap.add_argument('--archivo', default=None, help='lo cerrado; por defecto historial/mejoras-archivo.md junto a mejoras.md')
    ap.add_argument('--revisiones-archivo', default=None, help='lotes cerrados; por defecto historial/revisiones/ junto a mejoras.md')
    ap.add_argument('--desde', default=DESDE_POR_DEFECTO, help='fecha de corte AAAA-MM-DD (por defecto %s)' % DESDE_POR_DEFECTO)
    ap.add_argument('--json', action='store_true')
    a = ap.parse_args()
    if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', a.desde):
        print('SIN DATOS -- --desde tiene que ser AAAA-MM-DD')
        return SIN_DATOS
    revisiones = a.revisiones or os.path.join(os.path.dirname(os.path.abspath(a.mejoras)), 'revisiones')
    base = os.path.dirname(os.path.abspath(a.mejoras))
    archivo = a.archivo or os.path.join(base, 'historial', 'mejoras-archivo.md')
    rev_archivo = a.revisiones_archivo or os.path.join(base, 'historial', 'revisiones')
    r = revisar(a.mejoras, revisiones, a.desde, archivo, rev_archivo)
    rc = HALLAZGO if r['hallazgos'] else (SIN_DATOS if r['sin_datos'] else OK)
    r['veredicto'] = {OK: 'OK', HALLAZGO: 'HALLAZGO', SIN_DATOS: 'SIN DATOS'}[rc]
    if a.json:
        print(json.dumps(r, ensure_ascii=True, indent=2))
        return rc
    print('%s -- %d mejora(s) en el registro, %d aplicada(s) desde %s (se les exige auditoria y lote); %d lote(s), %d cerrado(s).'
          % (r['veredicto'], r['filas'], r['exigidas'], a.desde, r['lotes'], r['lotes_cerrados']))
    for clave, rotulo in (('hallazgos', 'HALLAZGO'), ('sin_datos', 'SIN DATOS'), ('avisos', 'AVISO')):
        for x in r[clave]:
            print('  %s %s' % (rotulo, x))
    print('  Lo que este script NO mira: que la auditoria haya sido independiente de verdad, la calidad del premortem y del')
    print('  postmortem, que la fecha escrita sea la real, ni sinonimos de estado fuera de la lista (salen como AVISO).')
    return rc


if __name__ == '__main__':
    try:
        sys.exit(main())
    except SystemExit:
        raise
    except Exception as ex:  # cualquier cosa que no se esperaba: SIN DATOS, nunca OK
        print('SIN DATOS -- error inesperado: %s: %s' % (type(ex).__name__, ex))
        sys.exit(SIN_DATOS)
