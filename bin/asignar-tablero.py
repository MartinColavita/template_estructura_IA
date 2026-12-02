#!/usr/bin/env python3
"""Asigna (o cambia) el tablero del proyecto despues de instanciar (M-077). Solo biblioteca estandar.

    python -I bin/asignar-tablero.py --tablero local|azure|gitlab|jira|otro \
        [--azure-org X --azure-proyecto Y --azure-team Z] [--clave PROY] [--autor "<quien>"] [--modulo m] [--confirmado]

POR QUE EXISTE. Instanciar sin --tablero deja DEC-006 con el tablero sin asignar, y mientras tanto nada escribe en
ningun tablero. Este script es la unica forma de asignarlo despues: cambia el destino autorizado del GATE de TABLERO,
y por eso lo decide una persona: sin --confirmado solo muestra la vista previa.

QUE HACE.
  - Lee la linea de Estado de DEC-006 (cerebro-digital/<modulo>/arquitectura/decisiones.md) y su tablero actual.
  - Vista previa por defecto: la linea de DEC-006 antes y despues y, con azure, en que archivos reemplazaria los
    placeholders del tablero. Si ya habia otro tablero, lo dice: el destino autorizado cambia y las tarjetas del
    anterior no se mueven (cuenta las del tablero local, si las hay).
  - Con --confirmado reescribe la linea y el pie de DEC-006 ("Ult. modif.") y, con azure, reemplaza los placeholders
    (lo mismo que hace bin/instanciar.py). Despues relee y verifica: si no quedo escrito, sale con error, nunca OK.
  - azure exige los tres datos; jira y otro exigen --clave. Del azure con los placeholders ya reemplazados a otro
    tablero FRENA: los placeholders no se restauran solos (ver el mensaje).

Tres estados:  0 = OK (vista previa, asignado, o ya estaba asignado)   1 = FRENA   2 = SIN DATOS
Lo que este script NO mira: si el tablero existe o es accesible (no habla con ningun servidor), si los datos de Azure
son los correctos, las tarjetas de un tablero que no es el local, y las columnas de herramientas o el guard de
jira/otro en tablero-autorizado.md (se completan a mano).
Codigo y comentarios en ASCII; los textos de los .md se escriben con sus acentos (escapes \\u).
"""

import argparse
import datetime
import glob
import importlib.util
import os
import re
import subprocess
import sys

OK, FRENA, SIN_DATOS = 0, 1, 2
AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
NO_MIRA = ('si el tablero existe o es accesible (no habla con ningun servidor)', 'si los datos de Azure son los correctos',
           'las tarjetas de un tablero que no es el local',
           'el guard de jira/otro en tablero-autorizado.md y su columna en integracion-azure-mcp/00-index.md (a mano)')


def cargar_instanciar():
    spec = importlib.util.spec_from_file_location('instanciar', os.path.join(AQUI, 'instanciar.py'))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def no_mira():
    print('Lo que este script NO mira: ' + '; '.join(NO_MIRA) + '.')


def ubicar_dec(modulo):
    if modulo:
        p = os.path.join(RAIZ, 'cerebro-digital', modulo, 'arquitectura', 'decisiones.md')
        return p if os.path.isfile(p) else None
    cands = [p for p in glob.glob(os.path.join(RAIZ, 'cerebro-digital', '*', 'arquitectura', 'decisiones.md'))
             # por partes: instanciar.py reemplaza el literal del modulo de ejemplo en todo el repo
             if os.path.basename(os.path.dirname(os.path.dirname(p))) != 'modulo' + '-ejemplo']
    return cands[0] if len(cands) == 1 else None


def tarjetas_locales(dec):
    backlog = os.path.join(os.path.dirname(os.path.dirname(dec)), 'backlog')
    return len(glob.glob(os.path.join(backlog, '[0-9]*.md')))


def org_actual():
    """La organizacion de Azure ya escrita en el guard (para el mensaje de que restaurar), o ''."""
    p = os.path.join(RAIZ, 'tablero', 'conocimiento', 'tablero-autorizado.md')
    try:
        with open(p, encoding='utf-8-sig') as h:
            m = re.search(r'dev\.azure\.com/([^/`\s]+)', h.read())
        return m.group(1) if m else ''
    except OSError:
        return ''


def main():
    if hasattr(sys.stdout, 'reconfigure'):
        # la instruccion a tipear lleva acentos, comillas y el signo de alerta: en UTF-8, no pasada a ASCII con "??"
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    ap = argparse.ArgumentParser(description='Asigna o cambia el tablero del proyecto (DEC-006).')
    ap.add_argument('--tablero', choices=['local', 'azure', 'gitlab', 'jira', 'otro'], required=True)
    ap.add_argument('--azure-org', default='')
    ap.add_argument('--azure-proyecto', default='')
    ap.add_argument('--azure-team', default='')
    ap.add_argument('--clave', default='', help='clave del proyecto en jira u otro tablero (PROY)')
    ap.add_argument('--autor', default='', help='quien decide el cambio; por defecto git config user.name')
    ap.add_argument('--modulo', default='', help='slug del modulo; por defecto el unico de cerebro-digital/')
    ap.add_argument('--confirmado', action='store_true', help='escribir (sin esto, solo la vista previa)')
    a = ap.parse_args()

    try:
        inst = cargar_instanciar()
    except (OSError, ImportError, SyntaxError) as e:
        print('SIN DATOS -- no pude cargar bin/instanciar.py (%s).' % type(e).__name__)
        return SIN_DATOS
    # los datos se validan ANTES de leer o escribir nada (el mismo validador que instanciar.py)
    if a.tablero == 'azure':
        for nombre, valor in (('--azure-org', a.azure_org), ('--azure-proyecto', a.azure_proyecto), ('--azure-team', a.azure_team)):
            motivo = inst.validar_dato_tablero(nombre, valor)
            if motivo:
                print('FRENA -- con --tablero azure, %s. No se toco nada.' % motivo)
                return FRENA
    if a.tablero in ('jira', 'otro') and inst.validar_clave(a.clave):
        print('FRENA -- con --tablero %s hace falta --clave: %s. No se toco nada.' % (a.tablero, inst.validar_clave(a.clave)))
        return FRENA
    motivo = inst.validar_dato_tablero('--autor', a.autor) if a.autor else None
    if motivo:
        print('FRENA -- %s. No se toco nada.' % motivo)
        return FRENA
    dec = ubicar_dec(a.modulo)
    if dec is None:
        print('SIN DATOS -- no encuentro el decisiones.md del modulo (el template sin instanciar, o varios modulos: '
              'pasa --modulo). Instancia primero con bin/instanciar.py.')
        no_mira()
        return SIN_DATOS
    texto, bom = inst.leer(dec)
    if texto is None:
        print('SIN DATOS -- %s no es UTF-8.' % dec)
        return SIN_DATOS
    m = inst.estado_dec006(texto)
    if m is None:
        print('SIN DATOS -- no reconozco la linea de Estado de DEC-006 en %s ("**Confirmado al instanciar (...): modo ..."). '
              'No adivino: corregila a mano.' % os.path.relpath(dec, RAIZ))
        no_mira()
        return SIN_DATOS
    actual = inst.tablero_de_estado(m)
    nueva_desc = inst.describir_tablero(a.tablero, a.clave.strip())
    actual_desc = (m.group('tablero') or 'sin asignar')
    if actual != 'sin-asignar' and actual_desc == nueva_desc:
        print('OK -- el tablero ya esta asignado: %s. Nada que cambiar.' % actual_desc)
        return OK
    if actual == 'azure':
        org = org_actual()
        print('FRENA -- el tablero actual es azure y los placeholders del tablero ya se reemplazaron%s en todo el repositorio '
              '(guard de tablero-autorizado.md, skills, verificar-sello.py): este script no los restaura solo, y cambiar de '
              'tablero dejaria el GATE apuntando a Azure. Que hacer: restaura esos archivos con git desde antes de la '
              'instanciacion (git log -S "dev.azure.com/%s" para ver donde entraron; git checkout <commit> -- <archivo>), '
              'deja DEC-006 como esta y volve a correr este comando. No se toco nada.' % (
                  (' (org ' + org + ')') if org else '', org or '<org>'))
        no_mira()
        return FRENA

    if a.tablero == 'gitlab':
        # M-083: al arrancar se dijo que el proyecto no usa GitLab y sus fichas quedaron "no aplica". GitLab Issues las
        # necesita: no se asigna en silencio sobre un destino que dice no aplicar; lo reabre una persona.
        arq = os.path.dirname(dec)
        marcadas = []
        for f in ('gitlab.md', 'gitlab-tablero.md'):
            try:
                with open(os.path.join(arq, f), encoding='utf-8-sig') as h:
                    if inst.NO_APLICA_FICHA in h.read():
                        marcadas.append('arquitectura/' + f)
            except OSError:
                pass
        t10 = inst.tramo(texto, 'DEC-010')
        if t10 and '**Estado:** **No aplica**' in texto[t10[0]:t10[1]]:
            marcadas.append('DEC-010 (decisiones.md)')
        if marcadas:
            print('FRENA -- %s dice(n) que GitLab no aplica a este proyecto (se dijo al arrancar), y GitLab Issues las '
                  'necesita. Si ahora si se usa GitLab, revertir a mano: %s Despues, volve a correr este comando. No se '
                  'toco nada.' % (', '.join(marcadas), inst.REABRIR_GITLAB))
            no_mira()
            return FRENA

    linea_vieja = m.group(0)
    linea_nueva = inst.linea_estado(m.group('fecha'), m.group('modo'), nueva_desc, m.group('autor'))
    autor = a.autor.strip()
    if not autor:
        try:
            autor = subprocess.run(['git', 'config', 'user.name'], capture_output=True, text=True, encoding='utf-8',
                                   errors='replace', cwd=RAIZ).stdout.strip()
        except OSError:
            autor = ''
    autor = autor or 'equipo'
    hoy = datetime.date.today().isoformat()
    pie = '_Últ. modif.: %s — @%s — tablero asignado: %s (antes: %s), con `bin/asignar-tablero.py`_' % (
        hoy, autor, nueva_desc, actual_desc)
    pares = []
    archivos = []
    if a.tablero == 'azure':
        pares = inst.pares_azure(a.azure_org.strip(), a.azure_proyecto.strip(), a.azure_team.strip())
        archivos = inst.archivos_con(pares)

    print('ASIGNAR TABLERO -- %s' % ('se escribe (--confirmado)' if a.confirmado else 'VISTA PREVIA (no se toca nada; para escribir, --confirmado)'))
    print('  archivo: %s' % os.path.relpath(dec, RAIZ))
    print('  DEC-006 antes:   %s' % linea_vieja.encode('ascii', 'replace').decode())
    print('  DEC-006 despues: %s' % linea_nueva.encode('ascii', 'replace').decode())
    if actual != 'sin-asignar':
        n = tarjetas_locales(dec) if actual == 'local' else None
        print('  AVISO: ya habia un tablero asignado (%s). El destino autorizado del GATE de TABLERO cambia a %s, y las '
              'tarjetas del anterior no se mueven%s.' % (actual_desc, a.tablero,
                                                         (': el tablero local tiene %d tarjeta(s)' % n) if n is not None else ''))
    if a.tablero == 'azure':
        print('  placeholders del tablero a reemplazar en %d archivo(s): %s' % (
            len(archivos), ', '.join(os.path.relpath(p, RAIZ) for p in archivos) or '(ninguno)'))
    if not a.confirmado:
        no_mira()
        return OK

    # escribir, en orden: primero los placeholders y su verificacion; DEC-006 al final. Si algo falla a mitad, DEC-006
    # sigue diciendo el tablero anterior (o sin asignar): nunca "azure" con el guard sin reemplazar.
    nuevo = inst.reemplazar_pie_dec006(texto.replace(linea_vieja, linea_nueva, 1), pie)
    try:
        if pares:
            inst.reemplazar_en_todo(pares, False)
    except OSError as e:
        print('FRENA -- no se pudieron reemplazar los placeholders (%s: %s). DEC-006 NO se toco; revisa con git status '
              'que archivos cambiaron.' % (type(e).__name__, e))
        return FRENA
    if pares and inst.archivos_con(pares):
        print('FRENA -- quedan placeholders del tablero sin reemplazar en: %s. DEC-006 NO se toco.' % ', '.join(
            os.path.relpath(p, RAIZ) for p in inst.archivos_con(pares)))
        return FRENA
    try:
        inst.escribir(dec, nuevo, bom)
    except OSError as e:
        print('FRENA -- no se pudo escribir DEC-006 (%s: %s).%s' % (type(e).__name__, e,
              ' Los placeholders ya se reemplazaron: volve a correr este comando cuando se pueda escribir.' if pares else ''))
        return FRENA

    # releer y verificar: nunca un OK de algo que no quedo
    texto2, _ = inst.leer(dec)
    m2 = inst.estado_dec006(texto2 or '')
    if m2 is None or (m2.group('tablero') or '') != nueva_desc or pie not in texto2:
        print('FRENA -- escribi pero al releer DEC-006 no dice "tablero %s" con su pie. Revisalo a mano.' % nueva_desc)
        return FRENA
    print('OK -- tablero asignado: %s (verificado al releer).' % nueva_desc)
    if a.tablero in ('jira', 'otro'):
        print('  Falta a mano: su columna en integracion-azure-mcp/00-index.md y el guard en tablero-autorizado.md.')
    elif a.tablero == 'gitlab':
        print('  Falta a mano: el destino autorizado de arquitectura/gitlab.md y el mapeo de arquitectura/gitlab-tablero.md.')
    if a.tablero == 'azure':
        print('  Los espejos .claude/ y .agents/ se reemplazaron junto con la fuente; bin/sync-skills.* los regenera si hace falta.')
    no_mira()
    return OK


if __name__ == '__main__':
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(SIN_DATOS)
