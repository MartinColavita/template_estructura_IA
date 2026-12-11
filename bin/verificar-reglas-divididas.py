#!/usr/bin/env python3
"""Verifica el NUCLEO de reglas (AGENTS.md, lo que se carga en cada sesion): que no pase su techo y, si el detalle se
partio en reglas por tema, que no se haya perdido nada y que siga cerrando.

    python -I bin/verificar-reglas-divididas.py [--raiz DIR] [--json]
                                       SIEMPRE (lo llama bin/verificar-skills.py): el techo del nucleo y, con reglas por
                                       tema adoptadas, el indice, las barreras, las frases textuales y el primer paso de
                                       cada skill.
    python -I bin/verificar-reglas-divididas.py --perdidas --base <ref> [--ignorar-seccion S]... [--ignorar-linea P]...
                                                [--raiz DIR] [--json]
                                       UNA VEZ, al partir: cada linea no vacia del AGENTS.md de <ref> (git show) esta en
                                       el nucleo (AGENTS.md) o en algun archivo de reglas (normalizando espacios).

Tres salidas, nunca dos:  0 = OK   1 = HALLAZGO   2 = SIN DATOS (no hay AGENTS.md, no hay git o no existe la referencia)

POR QUE EXISTE. AGENTS.md se carga entero en cada sesion y en cada subagente (Claude Code lo importa desde CLAUDE.md,
Gemini CLI desde GEMINI.md): lo que crece ahi se paga siempre y diluye la regla que importa. Metodo aprendido en un
proyecto que uso este template (M-111): alla AGENTS.md pesaba 58 KB, se partio en un nucleo siempre cargado (cada
barrera en un renglon, con su puntero) y archivos de reglas por tema que se leen antes de actuar sobre su tema
(cerebro-digital/configuracion-ia/reglas/), con este control: -73 % de reglas fijas y el mismo cumplimiento medido.
Partir tiene dos riesgos que nadie ve: que una linea se pierda en el corte, y que una regla quede en un archivo al que
nadie manda. Y sin techo, el nucleo vuelve a crecer de a un renglon.

EN ESTE TEMPLATE. AGENTS.md NO esta partido: las barreras van enteras porque valen aunque no se cargue ninguna skill
(su encabezado y M-087), y el metodo de cada tema ya vive fuera del nucleo (tablero/conocimiento/, las references/ de
cada skill). Lo que corre siempre es el TECHO (NUCLEO_MAX). Partir las barreras es una decision aparte (mejoras.md);
si se adopta, se crea la carpeta de reglas y se declaran GATES, FRASES y SKILL_REGLAS aca abajo.

EL TECHO. El texto de AGENTS.md (medido en LF: en Windows, con CRLF, `wc -c` da unos bytes mas) no pasa de NUCLEO_MAX
bytes. Se fija con el tamano de hoy y un margen chico: agregar un renglon obliga a sacar otro o a moverlo a donde se
lee cuando hace falta. Subir el techo es una decision, no un ajuste: va con su fila en mejoras.md.

--perdidas. Compara linea por linea (sin espacios de mas) el AGENTS.md de la base con el nucleo mas las reglas. Una linea
que falta es HALLAZGO. Lo que se cambio a proposito (una seccion reescrita) se declara con --ignorar-seccion (el
titulo empieza con el texto dado, hasta el proximo "## ") o --ignorar-linea (la linea empieza con el texto dado): el
reporte dice cuantas lineas se ignoraron y por que, para que no sea un agujero silencioso.

CON REGLAS POR TEMA (hay archivos .md en REGLAS). (1) cada archivo de reglas esta nombrado en el indice del nucleo y
cada nombre del indice existe; (2) cada barrera de GATES tiene su renglon en el nucleo ("- **<nombre>"), con el
puntero a su archivo, y el archivo existe; (3) cada frase textual de FRASES esta en el nucleo y en los archivos donde
se explica; (4) cada skill de SKILL_REGLAS nombra, en su SKILL.md, los archivos de reglas de su tema (su primer paso).

QUE NO HACE. No juzga si el corte es bueno ni si una regla esta en el tema correcto, ni lee lo que los modelos hacen con
ella (eso se mide con el modelo: bin/probar-reglas.py, que gasta cuota). No modifica nada. Solo biblioteca estandar.
ASCII puro.
"""

import json
import os
import re
import subprocess
import sys

OK, HALLAZGO, SIN_DATOS = 0, 1, 2
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REGLAS = 'cerebro-digital/configuracion-ia/reglas'
SKILLS = 'cerebro-digital/configuracion-ia/skills'
NUCLEO = 'AGENTS.md'
# Techo del nucleo en bytes (texto en LF). 22 KiB: AGENTS.md mide 20.891 al fijarlo (M-111, 2026-12-11), con las
# barreras enteras. En el proyecto de donde vino el metodo, con las barreras en un renglon, el techo es 16 KiB.
NUCLEO_MAX = 22 * 1024

# Con reglas por tema adoptadas, se declaran aca (en el template no lo estan: quedan vacias).
# Las barreras duras: (como empieza el renglon del nucleo, archivo de reglas con el detalle).
GATES = ()
# Frases que tienen que estar TEXTUALES: (frase, (archivos donde va, relativos a la raiz)).
FRASES = ()
# El primer paso de cada skill: {skill: (archivos de reglas que su SKILL.md tiene que nombrar)}.
SKILL_REGLAS = {}


def _leer(ruta):
    with open(ruta, 'rb') as h:
        raw = h.read()
    if raw.startswith(b'\xef\xbb\xbf'):
        raw = raw[3:]
    return raw.decode('utf-8', errors='replace').replace('\r\n', '\n')


def norm(linea):
    return ' '.join(linea.split())


def archivos_de_reglas(raiz):
    base = os.path.join(raiz, REGLAS)
    if not os.path.isdir(base):
        return []
    return sorted(f for f in os.listdir(base) if f.endswith('.md') and f.lower() != 'readme.md')


def lineas_de_reglas(raiz):
    """Conjunto de lineas normalizadas del nucleo y de todos los archivos de reglas."""
    rutas = [os.path.join(raiz, NUCLEO)] + [os.path.join(raiz, REGLAS, f) for f in archivos_de_reglas(raiz)]
    out = set()
    for r in rutas:
        if os.path.isfile(r):
            out.update(norm(x) for x in _leer(r).split('\n') if x.strip())
    return out


def lineas_base(texto, ignorar_secciones=(), ignorar_lineas=()):
    """([lineas a buscar], {motivo: cuantas se ignoraron}) del AGENTS.md de la base. Una seccion ignorada va del
    titulo "## " que empieza con el texto dado (sin el emoji) hasta el proximo "## "."""
    a_buscar, ignoradas = [], {}
    seccion = None
    for x in texto.replace('\r\n', '\n').split('\n'):
        if re.match(r'^## ', x):
            titulo = re.sub(r'^##\s+\W*', '', x)
            seccion = next((s for s in ignorar_secciones if titulo.startswith(s)), None)
        if not x.strip():
            continue
        if seccion is not None:
            k = 'seccion %s' % seccion
            ignoradas[k] = ignoradas.get(k, 0) + 1
            continue
        p = next((p for p in ignorar_lineas if x.startswith(p)), None)
        if p is not None:
            k = 'linea %s' % p
            ignoradas[k] = ignoradas.get(k, 0) + 1
            continue
        a_buscar.append(x)
    return a_buscar, ignoradas


def perdidas(raiz, texto_base, ignorar_secciones=(), ignorar_lineas=()):
    """([lineas de la base que no estan ni en el nucleo ni en las reglas], cuantas se compararon, ignoradas)."""
    estan = lineas_de_reglas(raiz)
    a_buscar, ignoradas = lineas_base(texto_base, ignorar_secciones, ignorar_lineas)
    faltan = [x for x in a_buscar if norm(x) not in estan]
    return faltan, len(a_buscar), ignoradas


def indice_del_nucleo(texto):
    """Nombres de archivo (reglas/<nombre>.md) que el nucleo nombra."""
    return sorted(set(re.findall(r'reglas/([A-Za-z0-9_-]+\.md)', texto)))


def tamano(raiz):
    """Bytes del texto del nucleo en LF; None si no hay nucleo."""
    ruta = os.path.join(raiz, NUCLEO)
    return len(_leer(ruta).encode('utf-8')) if os.path.isfile(ruta) else None


def permanente(raiz):
    """[(codigo, texto)] de lo que no cierra: el techo siempre; el resto, solo con reglas por tema adoptadas."""
    ruta_nucleo = os.path.join(raiz, NUCLEO)
    if not os.path.isfile(ruta_nucleo):
        return []
    nucleo = _leer(ruta_nucleo)
    out = []
    tam = len(nucleo.encode('utf-8'))
    if tam > NUCLEO_MAX:
        out.append(('nucleo-grande', 'el texto de %s (medido en LF) pesa %d bytes y el techo es %d: se carga en cada '
                                     'sesion; sacar o mover detalle a donde se lee cuando hace falta (subir el techo '
                                     'es una decision con su fila en mejoras.md)' % (NUCLEO, tam, NUCLEO_MAX)))
    archivos = archivos_de_reglas(raiz)
    if not archivos:
        return out
    nombrados = indice_del_nucleo(nucleo)
    for f in archivos:
        if f not in nombrados:
            out.append(('regla-sin-indice', '%s/%s no esta nombrado en el indice de %s: nadie manda a leerlo' % (REGLAS, f, NUCLEO)))
    for f in nombrados:
        if f not in archivos:
            out.append(('indice-sin-archivo', '%s nombra reglas/%s y ese archivo no existe en %s' % (NUCLEO, f, REGLAS)))
    renglones = [x for x in nucleo.split('\n') if x.startswith('- **')]
    for nombre, archivo in GATES:
        r = [x for x in renglones if x.startswith('- **' + nombre)]
        if not r:
            out.append(('gate-faltante', 'el nucleo no tiene el renglon de la barrera "%s" (una linea que empieza con '
                                         '"- **%s", con el puntero a reglas/%s)' % (nombre, nombre, archivo)))
        elif 'reglas/' + archivo not in r[0]:
            out.append(('gate-sin-puntero', 'el renglon de "%s" no apunta a reglas/%s' % (nombre, archivo)))
        if archivo not in archivos:
            out.append(('gate-sin-detalle', 'la barrera "%s" apunta a reglas/%s, que no existe' % (nombre, archivo)))
    for frase, donde in FRASES:
        for rel in (NUCLEO,) + tuple(donde):
            ruta = os.path.join(raiz, rel)
            if not os.path.isfile(ruta) or frase not in _leer(ruta):
                out.append(('frase', 'falta la frase textual "%s" en %s' % (frase, rel)))
    for skill in sorted(SKILL_REGLAS):
        ruta = os.path.join(raiz, SKILLS, skill, 'SKILL.md')
        if not os.path.isfile(ruta):
            continue
        texto = _leer(ruta)
        faltan = [f for f in SKILL_REGLAS[skill] if 'reglas/' + f not in texto]
        if faltan:
            out.append(('skill-sin-primer-paso', 'el SKILL.md de %s no nombra %s: su primer paso es leer las reglas de su tema'
                        % (skill, ' '.join('reglas/' + f for f in faltan))))
    return out


def _arg(args, bandera):
    return args[args.index(bandera) + 1] if bandera in args and args.index(bandera) + 1 < len(args) else None


def _todos(args, bandera):
    return [args[i + 1] for i, a in enumerate(args) if a == bandera and i + 1 < len(args)]


def _ascii(x):
    return x.encode('ascii', 'backslashreplace').decode('ascii')  # consolas cp1252: sin UnicodeEncodeError


def main(args):
    raiz = os.path.abspath(_arg(args, '--raiz') or RAIZ)
    if not os.path.isfile(os.path.join(raiz, NUCLEO)):
        print('SIN DATOS -- no hay %s en %s' % (NUCLEO, raiz))
        return SIN_DATOS
    if '--perdidas' in args:
        ref = _arg(args, '--base')
        if not ref or ref.startswith('--'):
            print('SIN DATOS -- --perdidas espera --base <ref de git>')
            return SIN_DATOS
        try:
            r = subprocess.run(['git', '-C', raiz, 'show', '%s:%s' % (ref, NUCLEO)], capture_output=True, timeout=60)
        except (OSError, subprocess.SubprocessError) as e:
            print('SIN DATOS -- git no corrio (%s)' % type(e).__name__)
            return SIN_DATOS
        if r.returncode != 0:
            print('SIN DATOS -- no pude leer %s:%s' % (ref, NUCLEO))
            return SIN_DATOS
        base = r.stdout.decode('utf-8', errors='replace')
        faltan, total, ignoradas = perdidas(raiz, base, _todos(args, '--ignorar-seccion'), _todos(args, '--ignorar-linea'))
        if '--json' in args:
            print(json.dumps({'veredicto': ['OK', 'HALLAZGO'][bool(faltan)], 'comparadas': total, 'faltan': faltan,
                              'ignoradas': ignoradas}, ensure_ascii=True, indent=1))
            return HALLAZGO if faltan else OK
        print('%s -- %d lineas de %s:%s comparadas con el nucleo y %d archivos de reglas; %d faltan'
              % ('HALLAZGO' if faltan else 'OK', total, ref, NUCLEO, len(archivos_de_reglas(raiz)), len(faltan)))
        for k, n in sorted(ignoradas.items()):
            print('  ignoradas a pedido: %d lineas (%s)' % (n, _ascii(k)))
        for x in faltan:
            print('  FALTA: %s' % _ascii(x if len(x) < 200 else x[:200] + '...'))
        return HALLAZGO if faltan else OK
    probs = permanente(raiz)
    if '--json' in args:
        print(json.dumps({'tamano': tamano(raiz), 'techo': NUCLEO_MAX, 'reglas': len(archivos_de_reglas(raiz)),
                          'problemas': [list(p) for p in probs]}, ensure_ascii=True, indent=1))
        return HALLAZGO if probs else OK
    adoptadas = archivos_de_reglas(raiz)
    print('%s -- nucleo %s: %d de %d bytes; reglas por tema: %s; %d problema(s)'
          % ('HALLAZGO' if probs else 'OK', NUCLEO, tamano(raiz), NUCLEO_MAX,
             ('%d archivos, %d barreras, %d skills con primer paso' % (len(adoptadas), len(GATES), len(SKILL_REGLAS)))
             if adoptadas else 'no adoptadas (no hay %s)' % REGLAS, len(probs)))
    for c, t in probs:
        print('  HALLAZGO %s: %s' % (c, _ascii(t)))
    print('  Lo que este script NO mira: si cada regla esta en el tema correcto, ni si el modelo la cumple (eso se mide '
          'con el modelo, y gasta cuota).')
    return HALLAZGO if probs else OK


if __name__ == '__main__':
    try:
        sys.exit(main(sys.argv[1:]))
    except Exception as e:  # noqa: BLE001
        print('SIN DATOS -- error del script: %s: %s' % (type(e).__name__, e))
        sys.exit(SIN_DATOS)
