#!/usr/bin/env python3
"""Parches pendientes de los servidores del inventario, leidos de capturas del gestor de paquetes. SOLO LECTURA.

    python -I bin/parches-pendientes.py --carpeta borrador/operacion/parches/     (cada *.txt es una captura)
    python -I bin/parches-pendientes.py --archivo <captura> [--archivo <otra>]
    opciones: --alias <alias>  --dias-seguridad 14  --dias-dato 3  --modulo <slug> | --inventario <ruta>  --json

Salidas:  0 = OK (tambien con AVISOS, que se listan)   1 = HALLAZGO   2 = SIN DATOS
Con un HALLAZGO y un servidor sin datos a la vez sale 1, y la linea de ese servidor dice SIN DATOS.

POR QUE EXISTE. "Que falta parchear" lo contestaba el modelo leyendo a ojo la salida de apt o de dnf: cada vez
contaba distinto, no separaba los de seguridad y una salida cortada o con error quedaba como "nada pendiente".
Este script lee siempre igual la captura que deja una persona (o el colector) y cuenta, por alias del
inventario, los pendientes y los de seguridad, con su antiguedad cuando se puede saber.

QUE HACE. Una captura es un archivo <alias>.txt (o <alias>_<lo que sea>.txt) con cuatro partes: la cabecera
(con la fecha de la captura y la de la cache del gestor), la salida del gestor tal cual, su stderr en una
seccion propia y la marca de fin con el codigo de salida. Se arma en el servidor asi (LC_ALL=C: en ingles):

    e=$(mktemp); { echo "# parches-pendientes alias=<alias> fuente=<fuente> fecha=$(date -u +%Y-%m-%dT%H:%M:%SZ)" \\
      "cache=$(date -u -r <cache> +%Y-%m-%dT%H:%M:%SZ)"
      LC_ALL=C <comando> 2>"$e"; c=$?; echo "# stderr"; cat "$e"; echo "# fin codigo=$c"; } > <alias>.txt; rm -f "$e"

    fuente                comando                     <cache>                de seguridad   fecha de emision
    apt-list-upgradable   apt list --upgradable       /var/lib/apt/lists     si (-security) no
    dnf-updateinfo        dnf updateinfo list         /var/cache/dnf         si             dnf5 (dnf advisory list) si; dnf4 no
    yum-updateinfo        yum updateinfo list         /var/cache/yum         si             no
    dnf-check-update      dnf check-update            /var/cache/dnf         no             no
    yum-check-update      yum check-update            /var/cache/yum         no             no
    zypper-list-patches   zypper list-patches         /var/cache/zypp/raw    si (category)  si trae columna Since o Issued
    zypper-list-updates   zypper list-updates         /var/cache/zypp/raw    no             no

La fecha de la cache es la de la carpeta de listas del gestor (la ultima vez que bajo metadatos, aproximada):
una lista vieja no muestra los parches nuevos. dnf4 (RHEL 8 y 9) no trae la fecha de emision en
"updateinfo list" (la trae "updateinfo info --security", en su campo Issued, que este script todavia no lee).
Sin fecha de emision (apt, dnf4, yum) la antiguedad sale de la PERSISTENCIA entre capturas: si el mismo
paquete y version (apt) o el mismo aviso (dnf, yum, zypper) de seguridad ya estaba pendiente en otra captura
del mismo alias de hace mas de --dias-seguridad dias, es HALLAZGO. Por eso conviene guardar las capturas
viejas en la misma carpeta, una por fecha.

HALLAZGO: un pendiente de seguridad emitido (o ya pendiente en una captura) MAS de --dias-seguridad dias antes
de la captura mas nueva (dias de calendario, UTC). SIN DATOS, de ese servidor: el alias no figura en el
inventario (o no es un servidor, o su nivel es "nada"); un servidor del inventario sin captura (sin --alias);
falta la cabecera o la marca de fin; la captura o la cache tienen mas de --dias-dato dias o fecha futura; el
gestor termino con error o lo aviso en stderr (Error, E:, Failed to download o fetch); una linea no se
entiende; hay pendientes y la fuente no dice cuales son de seguridad; hay de seguridad sin fecha ni
persistencia. Varias capturas del mismo alias: vale la de fecha mas nueva; si alguna no tiene fecha legible o
dos empatan, SIN DATOS. AVISO (no cambia la salida): la cabecera sin cache=, la captura sin la seccion
# stderr, o un archivo que no se llama como su alias.

QUE NO HACE. No se conecta a ningun servidor ni a la red, no corre el gestor de paquetes ni aplica nada: lee
archivos. Aplicar parches es un cambio N1 o N2 con su plan (bin/gate-operacion.py). No consulta bases de
vulnerabilidades (eso es de seguridad: bin/priorizar-vulnerabilidades.py).
Solo biblioteca estandar. ASCII puro.
"""

import argparse
import calendar
import glob
import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from operacion import inventario  # noqa: E402  el unico lector del inventario

OK, HALLAZGO, SIN_DATOS = 0, 1, 2
CODIGO = {'OK': OK, 'AVISO': OK, 'HALLAZGO': HALLAZGO, 'SIN DATOS': SIN_DATOS}
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIA = 86400
DIAS_SEGURIDAD, DIAS_DATO = 14, 3
FUTURO_TOLERADO = 3600                    # una hora de diferencia de reloj entre el servidor y esta maquina
# fuente -> (lector, codigos de salida del gestor que no son error)
FUENTES = {
    'apt-list-upgradable': ('apt', (0,)),
    'dnf-updateinfo': ('updateinfo', (0,)),
    'yum-updateinfo': ('updateinfo', (0,)),
    'dnf-check-update': ('check-update', (0, 100)),
    'yum-check-update': ('check-update', (0, 100)),
    'zypper-list-patches': ('zypper-lp', (0, 100, 101, 102, 103)),
    'zypper-list-updates': ('zypper-lu', (0, 100, 101, 102, 103)),
}
CABECERA = re.compile(r'^#\s*parches-pendientes(\s.*)?$')
STDERR = re.compile(r'^#\s*stderr\s*$')
FIN = re.compile(r'^#\s*fin\s+codigo=(-?\d+)\s*$')
RE_APT = re.compile(r'^([^/\s]+)/(\S+)\s+(\S+)\s+\S+(\s+\[.*\])?$')
RE_AVISO = re.compile(r'^([A-Za-z][A-Za-z0-9_.-]*?-\d{4}[-:][A-Za-z0-9_.:-]+)\s+(\S+)\s+(.+)$')
RE_FECHA = re.compile(r'(?<![0-9])(\d{4}-\d{2}-\d{2})(?![0-9])')
RE_RESUMEN_ZYPPER = re.compile(r'^(\d+) patch(?:es)? needed(?: \((\d+) security patch(?:es)?\))?')
RE_ESPEJO = re.compile(r'^\*\s+\S+:\s')                 # fastestmirror: " * base: mirror.example.com"
RE_ERROR = re.compile(r'(^E:|^error|failed to (download|fetch|synchroni[sz]e)|cannot (retrieve|download)|could not resolve|curl error)',
                      re.I)
RUIDO_DNF = ('last metadata expiration check', 'updating subscription management', 'loaded plugins', 'loading',
             'updating and loading repositories', 'repositories loaded', 'this system is', 'security:',
             'updateinfo list done', 'no security updates needed')
RUIDO_ZYPPER = ('loading repository data', 'reading installed packages', 'found ', 'refreshing', 'retrieving', 'warning:')
NO_ZYPPER = ('no updates found', 'no patches found')
NO_MIRA = ('si los parches se aplican solos (unattended-upgrades, dnf-automatic): mira lo que quedaba pendiente al capturar',
           'la gravedad real de cada aviso ni si esta en el catalogo KEV: eso es de seguridad (priorizar-vulnerabilidades.py)',
           'si hace falta reiniciar despues de parchear: eso lo mide salud-host.py',
           'el campo Issued de "updateinfo info --security" (dnf4): sin el, la antiguedad sale de capturas anteriores',
           'Windows y los gestores que no estan en la tabla de fuentes (pacman, apk, snap, flatpak, pip)')


class Ilegible(Exception):
    """La salida del gestor no se puede contar con certeza."""


def limpio(texto, largo=100):
    """Lo que viene de un servidor es dato: a la pantalla va sin caracteres de control y acotado."""
    return ''.join(c if 32 <= ord(c) < 127 else '?' for c in str(texto))[:largo]


def fecha_de(texto):
    """Epoch UTC de AAAA-MM-DD, AAAA-MM-DDTHH:MM[:SS]Z o AAAA-MM-DD HH:MM:SS; None si no se entiende."""
    t = (texto or '').strip()
    for formato in ('%Y-%m-%dT%H:%M:%SZ', '%Y-%m-%dT%H:%MZ', '%Y-%m-%dT%H:%M:%S', '%Y-%m-%d %H:%M:%S', '%Y-%m-%d'):
        try:
            return calendar.timegm(time.strptime(t, formato))
        except ValueError:
            continue
    return None


def dias_entre(antes, despues):
    """Dias de calendario (UTC) entre dos fechas."""
    return (despues // DIA) - (antes // DIA)


def es_ruido(linea, prefijos):
    l = linea.lower()
    return any(l.startswith(p) for p in prefijos)


def leer_apt(lineas):
    pendientes, seguridad = 0, []
    for l in lineas:
        if not l or l.startswith('WARNING') or re.match(r'^[NW]: ', l) or re.match(r'^\S+\.\.\.(\s+\S+)?$', l):
            continue                            # "Listing... Done", avisos de apt
        m = RE_APT.match(l)
        if not m:
            raise Ilegible('una linea no se entiende: %s' % limpio(l, 80))
        pendientes += 1
        if any(s.endswith('-security') or s == 'security' for s in m.group(2).split(',')):
            seguridad.append({'id': m.group(1), 'clave': '%s %s' % (m.group(1), m.group(3)), 'fecha': None})
    return pendientes, seguridad


def leer_updateinfo(lineas):
    pendientes, avisos = 0, {}
    for l in lineas:
        if not l or es_ruido(l, RUIDO_DNF) or RE_ESPEJO.match(l):
            continue
        partes = l.lower().split()
        if partes[:2] == ['name', 'type'] or (partes and partes[0] in ('advisory', 'name') and 'package' in partes):
            continue                            # el encabezado de dnf5
        m = RE_AVISO.match(l)
        if not m:
            raise Ilegible('una linea no se entiende: %s' % limpio(l, 80))
        pendientes += 1
        tipo = m.group(2).lower()
        if tipo.endswith('/sec.') or tipo == 'security':
            f = RE_FECHA.search(m.group(3))
            fecha = fecha_de(f.group(1)) if f else None
            previo = avisos.get(m.group(1))
            if previo is None or (fecha is not None and (previo['fecha'] is None or fecha < previo['fecha'])):
                avisos[m.group(1)] = {'id': m.group(1), 'clave': m.group(1), 'fecha': fecha}
    return pendientes, sorted(avisos.values(), key=lambda a: a['id'])


def leer_check_update(lineas, codigo):
    pendientes, buf = 0, []
    for l in lineas:
        if not l or es_ruido(l, RUIDO_DNF) or RE_ESPEJO.match(l):
            continue
        if l.lower().startswith('obsoleting packages'):
            break                               # lo que sigue son paquetes que se reemplazan: ya estan contados
        buf += l.split()
        if not re.match(r'^\S+\.\S+$', buf[0]):
            raise Ilegible('una linea no se entiende: %s' % limpio(l, 80))
        if len(buf) == 3:
            pendientes, buf = pendientes + 1, []
        elif len(buf) > 3:
            raise Ilegible('una linea no se entiende: %s' % limpio(l, 80))
    if buf:
        raise Ilegible('la ultima linea esta incompleta: %s' % limpio(' '.join(buf), 80))
    if (codigo == 100) != (pendientes > 0):
        raise Ilegible('el gestor salio con %d y la lista trae %d pendiente(s): no coinciden' % (codigo, pendientes))
    return pendientes, None


def tabla_zypper(lineas):
    """(columnas, filas, resumen). columnas: {nombre en minusculas: indice}."""
    columnas, filas, nada, resumen = None, [], False, None
    for l in lineas:
        if not l:
            continue
        if '|' in l:
            celdas = [c.strip() for c in l.split('|')]
            if columnas is None:
                columnas = dict((c.lower(), i) for i, c in enumerate(celdas))
            elif not re.match(r'^[-+\s]+$', l):
                filas.append(celdas)
            continue
        if re.match(r'^[-+\s]+$', l):
            continue
        m = RE_RESUMEN_ZYPPER.match(l)
        if m:
            resumen = (int(m.group(1)), int(m.group(2) or 0))
            continue
        if es_ruido(l, NO_ZYPPER):
            nada = True
            continue
        if es_ruido(l, RUIDO_ZYPPER):
            continue
        raise Ilegible('una linea no se entiende: %s' % limpio(l, 80))
    if columnas is None and not nada:
        raise Ilegible('no trae la tabla de zypper ni "No updates found"')
    return columnas or {}, filas, resumen


def columna(columnas, *nombres):
    for n in nombres:
        if n in columnas:
            return columnas[n]
    return None


def leer_zypper_lp(lineas):
    columnas, filas, resumen = tabla_zypper(lineas)
    if not filas:
        return 0, []
    i_nom, i_cat, i_est = columna(columnas, 'name'), columna(columnas, 'category'), columna(columnas, 'status')
    i_fec = columna(columnas, 'since', 'issued', 'date')
    if None in (i_nom, i_cat, i_est):
        raise Ilegible('la tabla de zypper no tiene las columnas Name, Category y Status')
    pendientes, seguridad = 0, []
    for f in filas:
        if len(f) <= max(i_nom, i_cat, i_est):
            raise Ilegible('una fila de la tabla esta incompleta: %s' % limpio(' | '.join(f), 80))
        if f[i_est].lower() != 'needed':
            continue                            # applied, not needed, unwanted
        pendientes += 1
        if f[i_cat].lower() == 'security':
            fecha = fecha_de(f[i_fec]) if i_fec is not None and i_fec < len(f) else None
            seguridad.append({'id': f[i_nom], 'clave': f[i_nom], 'fecha': fecha})
    if resumen is not None and resumen != (pendientes, len(seguridad)):
        raise Ilegible('el resumen de zypper dice %d necesarios (%d de seguridad) y la tabla trae %d (%d): salida cortada' % (
            resumen[0], resumen[1], pendientes, len(seguridad)))
    return pendientes, seguridad


def leer_zypper_lu(lineas):
    columnas, filas, _ = tabla_zypper(lineas)
    if filas and columna(columnas, 'name') is None:
        raise Ilegible('la tabla de zypper no tiene la columna Name')
    return len(filas), None


def contar(fuente, salida, codigo):
    """(pendientes, seguridad o None si la fuente no lo dice). Lanza Ilegible."""
    lector = FUENTES[fuente][0]
    if lector == 'apt':
        return leer_apt(salida)
    if lector == 'updateinfo':
        return leer_updateinfo(salida)
    if lector == 'check-update':
        return leer_check_update(salida, codigo)
    if lector == 'zypper-lp':
        return leer_zypper_lp(salida)
    return leer_zypper_lu(salida)


def leer_captura(texto):
    """(cabecera, salida, stderr o None, codigo o None). Lanza Ilegible con el motivo."""
    lineas = [l.strip() for l in texto.replace('\r\n', '\n').replace('\r', '\n').split('\n')]
    llenas = [i for i, l in enumerate(lineas) if l]
    if not llenas:
        raise Ilegible('la captura esta vacia')
    primera = lineas[llenas[0]]
    if not CABECERA.match(primera):
        raise Ilegible('falta la cabecera "# parches-pendientes alias=<alias> fuente=<fuente> fecha=<fecha> cache=<fecha>" en la primera linea')
    cab = dict(t.split('=', 1) for t in primera.split()[2:] if '=' in t)
    salida, stderr, codigo = [], None, None
    for l in lineas[llenas[0] + 1:]:
        m = FIN.match(l)
        if m:
            codigo = int(m.group(1))
            break
        if STDERR.match(l) and stderr is None:
            stderr = []
            continue
        (salida if stderr is None else stderr).append(l)
    return cab, salida, stderr, codigo


def mirar(ruta):
    """Lee una captura: (registro, datos). datos = (salida, stderr, codigo) si la captura esta entera, o None."""
    r = {'archivo': limpio(os.path.basename(ruta), 80), 'alias': '', 'fuente': '', 'fecha': None, 'cache': None,
         'pendientes': None, 'seguridad': None, 'estado': 'SIN DATOS', 'detalle': '', 'avisos': []}
    try:
        with open(ruta, 'rb') as h:
            texto = h.read().decode('utf-8', errors='replace')
    except OSError as e:
        r['detalle'] = 'no se pudo leer %s: %s' % (r['archivo'], e.strerror or type(e).__name__)
        return r, None
    try:
        cab, salida, stderr, codigo = leer_captura(texto)
    except Ilegible as e:
        r['detalle'] = '%s: %s' % (r['archivo'], e)
        return r, None
    r['alias'] = limpio(cab.get('alias', ''), 60)
    if not r['alias']:
        r['detalle'] = '%s: la cabecera no trae alias=' % r['archivo']
        return r, None
    tronco = os.path.splitext(os.path.basename(ruta))[0]
    if tronco != r['alias'] and not tronco.startswith(r['alias'] + '_'):
        r['avisos'].append('el archivo %s no se llama como su alias (%s.txt o %s_<algo>.txt)' % (r['archivo'], r['alias'], r['alias']))
    r['fecha'] = fecha_de(cab.get('fecha', ''))
    r['fuente'] = limpio(cab.get('fuente', ''), 40)
    if r['fuente'] not in FUENTES:
        r['detalle'] = 'la fuente "%s" no la lee este script; las que lee: %s' % (r['fuente'], ', '.join(sorted(FUENTES)))
        return r, None
    if not cab.get('fecha'):
        r['detalle'] = 'la cabecera no trae fecha=: no se sabe de cuando es la captura'
        return r, None
    if r['fecha'] is None:
        r['detalle'] = 'la fecha "%s" no se entiende (va AAAA-MM-DDTHH:MM:SSZ, en UTC)' % limpio(cab['fecha'], 40)
        return r, None
    if 'cache' in cab:
        r['cache'] = fecha_de(cab['cache'])
        if r['cache'] is None:
            r['detalle'] = 'la fecha de la cache "%s" no se entiende (va AAAA-MM-DDTHH:MM:SSZ, en UTC)' % limpio(cab['cache'], 40)
            return r, None
    else:
        r['avisos'].append('la cabecera no trae cache=: no se sabe si la lista del gestor estaba al dia')
    if stderr is None:
        r['avisos'].append('la captura no trae la seccion # stderr: no se vio si el gestor aviso errores')
    if codigo is None:
        r['detalle'] = 'la captura esta cortada: falta la marca "# fin codigo=<n>" despues de la salida del gestor'
        return r, None
    return r, (salida, stderr or [], codigo)


def evaluar(r, datos, ahora, dias_seg, dias_dato, historia):
    """historia: [(fecha, claves de seguridad pendientes)] de las otras capturas del mismo alias."""
    salida, stderr, codigo = datos
    edad = ahora - r['fecha']
    if edad < -FUTURO_TOLERADO:
        r['detalle'] = 'la captura tiene fecha en el futuro (%s): no se puede saber de cuando es' % time.strftime('%Y-%m-%d', time.gmtime(r['fecha']))
        return r
    if edad > dias_dato * DIA:
        r['detalle'] = 'la captura es de hace %d dias (tope %d): no dice que falta parchear hoy' % (edad // DIA, dias_dato)
        return r
    if r['cache'] is not None and ahora - r['cache'] > dias_dato * DIA:
        r['detalle'] = 'la cache del gestor es de hace %d dias (tope %d): la lista no tiene los parches nuevos' % (
            (ahora - r['cache']) // DIA, dias_dato)
        return r
    if codigo not in FUENTES[r['fuente']][1]:
        r['detalle'] = 'el gestor termino con el codigo %d: la lista no es confiable (cero pendientes no es OK)' % codigo
        return r
    errores = [l for l in stderr if RE_ERROR.search(l)]
    if errores:
        r['detalle'] = 'el gestor aviso un error en stderr: %s' % limpio(errores[0], 100)
        return r
    try:
        pendientes, seguridad = contar(r['fuente'], salida, codigo)
    except Ilegible as e:
        r['detalle'] = str(e)
        return r
    r['pendientes'] = pendientes
    cuenta = '%d pendiente(s)' % pendientes
    if seguridad is None:
        if pendientes:
            r['detalle'] = '%s; la fuente %s no dice cuales son de seguridad: no se puede juzgar (capturar con %s)' % (
                cuenta, r['fuente'], 'zypper-list-patches' if r['fuente'].startswith('zypper') else '%s-updateinfo' % r['fuente'].split('-')[0])
            return r
        r.update(seguridad=0, estado='OK', detalle='0 pendientes, 0 de seguridad')
        return r
    r['seguridad'] = len(seguridad)
    cuenta += ', %d de seguridad' % len(seguridad)
    viejos, sin_fecha, edades = [], [], []
    for s in seguridad:
        nombre = limpio(s['clave'], 70)
        if s['fecha'] is not None:
            d = dias_entre(s['fecha'], r['fecha'])
            edades.append(d)
            if d > dias_seg:
                viejos.append((d, '%s pendiente hace %d dias' % (nombre, d)))
            continue
        persiste = [dias_entre(f, r['fecha']) for f, claves in historia if s['clave'] in claves]
        persiste = [d for d in persiste if d > dias_seg]
        if persiste:
            viejos.append((max(persiste), '%s ya estaba pendiente en una captura de hace %d dias' % (nombre, max(persiste))))
        else:
            sin_fecha.append(nombre)
    r['vencidos'] = [{'id': t, 'dias': d} for d, t in sorted(viejos, reverse=True)]
    if viejos:
        viejos.sort(reverse=True)
        r.update(estado='HALLAZGO', detalle='%s; %s (umbral %d)%s' % (
            cuenta, '; '.join(t for _, t in viejos[:8]), dias_seg, ' y %d mas' % (len(viejos) - 8) if len(viejos) > 8 else ''))
        return r
    if sin_fecha:
        r['detalle'] = ('%s; la fuente no trae la fecha de emision de %s, y ninguna captura anterior de hace mas de %d dias lo '
                        'tenia pendiente: no se puede comparar con el umbral') % (
            cuenta, ', '.join(sin_fecha[:8]) + (' y %d mas' % (len(sin_fecha) - 8) if len(sin_fecha) > 8 else ''), dias_seg)
        return r
    r.update(estado='OK', detalle=cuenta + ('; el mas viejo de seguridad, de hace %d dia(s) (umbral %d)' % (max(edades), dias_seg)
                                            if edades else ''))
    return r


def claves_de(r, datos):
    """Las claves de seguridad pendientes de una captura anterior (para la persistencia); vacio si no se puede contar."""
    try:
        _, seguridad = contar(r['fuente'], datos[0], datos[2])
    except Ilegible:
        return set()
    return set(s['clave'] for s in seguridad or [])


def main(argv=None):
    ap = argparse.ArgumentParser(description='Parches pendientes, leidos de capturas del gestor de paquetes (solo lectura).')
    ap.add_argument('--archivo', action='append', default=[], help='una captura (se puede repetir)')
    ap.add_argument('--carpeta', default='', help='una carpeta de capturas: sus *.txt')
    ap.add_argument('--alias', default='', help='mirar solo este alias')
    ap.add_argument('--dias-seguridad', type=int, default=DIAS_SEGURIDAD,
                    help='dias desde la emision de un parche de seguridad pendiente desde los que es HALLAZGO (por defecto %d)' % DIAS_SEGURIDAD)
    ap.add_argument('--dias-dato', type=int, default=DIAS_DATO,
                    help='dias desde los que una captura o la cache del gestor son viejas (por defecto %d)' % DIAS_DATO)
    ap.add_argument('--modulo', default='')
    ap.add_argument('--inventario', default='')
    ap.add_argument('--raiz', default=RAIZ)
    ap.add_argument('--json', action='store_true')
    a = ap.parse_args(argv)
    raiz = os.path.abspath(a.raiz)
    umbrales = {'dias_seguridad': a.dias_seguridad, 'dias_dato': a.dias_dato}

    def salir(motivo):
        if a.json:
            print(json.dumps({'estado': 'SIN DATOS', 'motivo': motivo, 'servidores': [], 'umbrales': umbrales,
                              'no_mira': list(NO_MIRA)}, ensure_ascii=True, indent=1))
        else:
            print('SIN DATOS -- %s' % motivo)
        return SIN_DATOS

    ruta, motivo = (a.inventario, '') if a.inventario else inventario.ubicar(raiz, a.modulo)
    if not ruta:
        return salir('%s. Sin inventario nada esta autorizado' % motivo)
    if not inventario.en_el_cerebro(ruta, raiz):
        return salir('el inventario %s no esta dentro de cerebro-digital/: un inventario armado en otro lado no autoriza nada' % ruta)
    activos, motivo = inventario.cargar(ruta)
    if activos is None:
        return salir(motivo)
    archivos = list(a.archivo)
    if a.carpeta:
        archivos += sorted(glob.glob(os.path.join(a.carpeta, '*.txt')))
    if not archivos:
        return salir('va --archivo <captura> o --carpeta <carpeta con capturas *.txt>: cero capturas no es cero pendientes')

    ahora = int(time.time())
    leidos = [mirar(r) for r in archivos]
    sueltos = [r for r, _ in leidos if not r['alias']]           # sin alias: no se sabe de que servidor son
    por_alias = {}
    for r, datos in leidos:
        if r['alias']:
            por_alias.setdefault(r['alias'], []).append((r, datos))
    if a.alias:
        por_alias = dict((k, v) for k, v in por_alias.items() if k == a.alias)
        sueltos = []
        if not por_alias:
            return salir('no hay ninguna captura de %s' % limpio(a.alias, 60))

    def sin_datos(r, detalle):
        return dict(r, estado='SIN DATOS', pendientes=None, seguridad=None, detalle=detalle)

    resultados = list(sueltos)
    for alias in sorted(por_alias):
        grupo = por_alias[alias]
        if len(grupo) > 1 and any(g[0]['fecha'] is None for g in grupo):
            resultados.append(sin_datos(grupo[0][0], 'hay %d capturas de %s y alguna no tiene fecha legible: no se sabe cual es '
                                        'la mas nueva' % (len(grupo), alias)))
            continue
        grupo = sorted(grupo, key=lambda g: -(g[0]['fecha'] or 0))
        if len(grupo) > 1 and grupo[0][0]['fecha'] == grupo[1][0]['fecha']:
            resultados.append(sin_datos(grupo[0][0], 'hay capturas de %s con la misma fecha: no se puede saber cual vale' % alias))
            continue
        r, datos = grupo[0]
        estado, activo, motivo = inventario.autorizar(ruta, alias, 'N0')
        if estado != inventario.OK:
            r = sin_datos(r, '%s: no se lo juzga' % motivo)
        elif activo['tipo'] != 'servidor':
            r = sin_datos(r, '%s es de tipo %s: los parches son de un servidor' % (alias, activo['tipo'] or '?'))
        elif datos is not None:
            historia = [(g[0]['fecha'], claves_de(g[0], g[1])) for g in grupo[1:] if g[1] is not None]
            r = evaluar(r, datos, ahora, a.dias_seguridad, a.dias_dato, historia)
        if len(grupo) > 1:
            r['detalle'] += ' (se uso la captura mas nueva; %d mas vieja(s) solo cuentan como historia)' % (len(grupo) - 1)
        resultados.append(r)
    if not a.alias:
        for act in activos:
            if act['tipo'] == 'servidor' and act['nivel_ia'] != 'nada' and act['alias'] not in por_alias:
                resultados.append({'archivo': '', 'alias': act['alias'], 'fuente': '', 'fecha': None, 'cache': None, 'pendientes': None,
                                   'seguridad': None, 'estado': 'SIN DATOS', 'avisos': [],
                                   'detalle': 'sin captura: no se sabe que le falta parchear (cero capturas no es cero pendientes)'})

    for r in resultados:
        if r.get('avisos'):
            if r['estado'] == 'OK':
                r['estado'] = 'AVISO'
            r['detalle'] += '; ' + '; '.join(r['avisos'])
        for k in ('fecha', 'cache'):
            if r.get(k) is not None:
                r[k] = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(r[k]))
    estados = [r['estado'] for r in resultados]
    total = ('HALLAZGO' if 'HALLAZGO' in estados else 'SIN DATOS' if ('SIN DATOS' in estados or not estados)
             else 'AVISO' if 'AVISO' in estados else 'OK')
    if a.json:
        print(json.dumps({'estado': total, 'inventario': ruta, 'servidores': resultados, 'umbrales': umbrales,
                          'no_mira': list(NO_MIRA)}, ensure_ascii=True, indent=1))
        return CODIGO[total]
    print('PARCHES pendientes -- %s   (%d servidor(es) o captura(s))' % (total, len(resultados)))
    for r in resultados:
        print('  %-20s %-10s %s' % (r['alias'] or r['archivo'], r['estado'], r['detalle']))
    print('  Umbrales: un parche de seguridad pendiente hace mas de %d dias es HALLAZGO; una captura o una cache de mas de %d '
          'dias son viejas (por defecto 14 y 3; los fija DEC-008).' % (a.dias_seguridad, a.dias_dato))
    print('  Lo que este script NO mira: ' + '; '.join(NO_MIRA) + '.')
    return CODIGO[total]


if __name__ == '__main__':
    try:
        if hasattr(sys.stdout, 'reconfigure'):
            sys.stdout.reconfigure(errors='replace')
        sys.exit(main())
    except Exception as e:
        print('SIN DATOS -- error del script: %s: %s' % (type(e).__name__, e))
        sys.exit(SIN_DATOS)
