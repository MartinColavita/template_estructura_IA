#!/usr/bin/env python3
"""Arranca un proyecto con el template en UN comando, con las respuestas que la skill arrancar-proyecto ya pregunto.

    python -I bin/arrancar-proyecto.py --proyecto "Mi proyecto" --producto "Mi app" --organizacion "Yo" --modulo mi-proyecto \
        --modo solo --tablero local [--autor martin] \
        [--existente <ruta de la carpeta con codigo> --como back|front|infra [--mover] [--importar-reglas]] \
        [--azure-org X --azure-proyecto Y --azure-team Z] [--sin-informe] [--dry-run] \
        [--forma back|front|ambos|monorepo] [--repos github|gitlab|otro] [--pipeline github-actions|gitlab-ci|azure-pipelines|otro] [--infra si|no]

    python -I bin/arrancar-proyecto.py --que-falta [--modulo m]   (UNA lista: que falta y que etapa frena, de los archivos)

M-083: las cuatro banderas nuevas son respuestas EXPLICITAS; sin ellas queda a definir (el modo desatendido no
pregunta). Lo que una respuesta deja afuera queda "no aplica" (instanciar.py). Al cerrar se imprime una sola lista,
la de --que-falta: instanciar.py corre con --sin-que-sigue y la linea "Lo que sigue" del instalador no se repite.

Tres estados, nunca dos:  0 = proyecto arrancado   1 = FRENA (un paso fallo; se dice cual y como seguir)   2 = SIN DATOS (esto no es un template, o instanciar no pudo regenerar los espejos)

POR QUE EXISTE. Arrancar un proyecto eran seis pasos en tres scripts, y cada sesion los hacia en distinto orden. La
skill arrancar-proyecto pregunta lo basico en un solo mensaje y, con el "si", corre ESTO. Orden fijo:
  1. instanciar.py      placeholders, modulo, modo (DEC-006), stack si se dijo (DEC-003), fechas, espejos
  2. git init           si la carpeta no es un repositorio todavia
  3. instalar.py        hook, agentes, espejos, especificacion de skills
  4. adoptar-proyecto   si ya existe una carpeta con codigo: enlace, relevamiento, inventario, radiografia, reglas
  5. generar-informe    el informe visual, en modo rapido
Para en el primer paso que falla y dice como seguir a mano. Idempotente: si ya esta instanciado, lo dice y sigue.

QUE NO HACE. No pregunta nada (eso es la skill), no toca el codigo del proyecto existente, no commitea, no escribe el
Cerebro con conocimiento (eso es absorber-aplicacion, item por item). Solo biblioteca estandar.
"""

import argparse
import os
import re
import subprocess
import sys

OK, FRENA, SIN_DATOS = 0, 1, 2
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def correr(args, titulo):
    print('--- %s' % titulo)
    print('    $ ' + ' '.join(('"%s"' % a) if ' ' in a else a for a in args))
    r = subprocess.run(args, capture_output=True, text=True, encoding='utf-8', errors='replace', cwd=RAIZ)
    salida = (r.stdout or '') + (r.stderr or '')
    # la lista de lo que sigue es UNA, la de este script (--que-falta): la del instalador no se repite
    lineas = [l for l in salida.strip().splitlines() if not l.startswith('Lo que sigue:')]
    for linea in lineas[-12:]:
        print('    ' + linea)
    return r.returncode, salida


# --- Que falta y que etapa frena (M-083) ---------------------------------------------------------------------------
# UNA sola lista, sacada de los archivos (nunca escrita a mano): cada pendiente que quede, agrupado por la etapa que
# frena. Lo que quedo "no aplica" (una respuesta explicita al arrancar) no se lista. Es un modo propio
# (--que-falta) porque la lista cambia a medida que se decide: se vuelve a pedir cuando se quiera, sin re-arrancar.
ALERTA = chr(0x26a0)
ETAPAS = ('Antes de la primera Tarea de código', 'Antes de escribir en un tablero', 'Antes de desplegar',
          'Antes de operar servidores', 'Antes de la primera auditoría de seguridad', 'Antes de tocar GitLab',
          'Si se moderniza una aplicación existente', 'No frena (para saber)')
ETAPA_DEC = {'DEC-002': 0, 'DEC-003': 0, 'DEC-005': 7, 'DEC-006': 1, 'DEC-007': 2, 'DEC-008': 3, 'DEC-009': 4,
             'DEC-010': 5, 'DEC-004': 6}


def _corto(texto, n=70):
    t = re.sub(r'[`*<>]|\[\[[^\]|]*\|?|\]\]', '', texto).strip(' .:;-')
    t = t.split(' (')[0].strip()
    return t if len(t) <= n else t[:n - 1].rstrip() + '…'


def _celdas(linea):
    return [c.strip() for c in linea.strip().strip('|').split('|')]


def que_falta(modulo_dir):
    """{indice de etapa: [(fuente, [pendientes])]}, sacado de los archivos del modulo."""
    out = {}
    tablero_gitlab = [False]   # DEC-006 con GitLab Issues: sus fichas frenan tambien el tablero

    def sumar(etapa, fuente, items):
        if items:
            out.setdefault(etapa, []).append((fuente, items))

    def leer_md(*partes):
        p = os.path.join(modulo_dir, *partes)
        if not os.path.isfile(p):
            return None
        with open(p, encoding='utf-8-sig', errors='replace') as h:
            return h.read().replace('\r\n', '\n')

    dec = leer_md('arquitectura', 'decisiones.md') or ''
    for m in re.finditer(r'(?ms)^## (DEC-\d+)[^\n]*\n(.*?)(?=^## |\Z)', dec):
        cod, cuerpo = m.group(1), m.group(2)
        if cod not in ETAPA_DEC:
            continue
        estado = next((l for l in cuerpo.splitlines() if l.startswith('**Estado:**')), '')
        if '**No aplica**' in estado:
            continue
        # una celda "no aplica" de DEC-010 vale solo mientras su Estado diga "No aplica" (si se reabrio, vuelve a faltar)
        salta_no_aplica = cod != 'DEC-010'
        items = []
        if cod == 'DEC-002' and ALERTA in cuerpo:
            items.append('cómo se materializa en el stack (paquete base y subcarpetas)')
        elif cod == 'DEC-004' and ALERTA in estado:
            items.append('estrategia de modernización, sólo si se parte de una aplicación que ya funciona')
        elif cod == 'DEC-005' and 'Sin firmar' in estado:
            items.append('modo desatendido sin firmar: cada paso se pregunta')
        elif cod == 'DEC-006':
            tablero = re.search(r'Confirmado al instanciar \([^)]*\): modo \w+, tablero (\w+)', cuerpo)
            tablero = tablero.group(1) if tablero else ''
            if tablero in ('jira', 'otro'):
                guard = os.path.join(RAIZ, 'tablero', 'conocimiento', 'tablero-autorizado.md')
                indice = os.path.join(RAIZ, 'cerebro-digital', 'configuracion-ia', 'integracion-azure-mcp', '00-index.md')
                if os.path.isfile(guard) and '<completar al asignar el tablero>' in open(guard, encoding='utf-8-sig', errors='replace').read():
                    items.append('el guard de tablero/conocimiento/tablero-autorizado.md (la clave autorizada, sin completar)')
                if os.path.isfile(indice):
                    t_ind = open(indice, encoding='utf-8-sig', errors='replace').read()
                    if (tablero == 'otro' and '`<completar>`' in t_ind) or (tablero == 'jira' and ALERTA + ' verificar los nombres' in t_ind):
                        items.append('la columna del MCP en integracion-azure-mcp/00-index.md (%s)' % (
                            'sin completar' if tablero == 'otro' else 'verificar los nombres'))
            if tablero == 'gitlab':
                tablero_gitlab[0] = True
            if 'tablero sin asignar' in cuerpo:
                items.append('tablero sin asignar (bin/asignar-tablero.py)')
            if '<se fija al instanciar>' in cuerpo:
                items.append('modo y tablero sin fijar (bin/instanciar.py)')
        elif cod in ('DEC-003', 'DEC-007', 'DEC-008', 'DEC-009', 'DEC-010'):
            for linea in cuerpo.splitlines():
                if not linea.startswith('| ') or linea.startswith('| Tema') or linea.startswith('|---'):
                    continue
                c = _celdas(linea)
                if len(c) < 3 or (salta_no_aplica and c[-1].lower().startswith('no aplica')):
                    continue
                if c[-1] == '—' or ALERTA in c[-1] or c[-1].lower().startswith('no aplica'):
                    items.append(_corto(c[0]))
        sumar(ETAPA_DEC[cod], '%s (decisiones.md)' % cod, items)

    esq = leer_md('arquitectura', 'esqueleto-proyectos.md')
    if esq is not None:
        items = []
        cuerpo = esq.split('\n---\n', 1)[-1] if esq.startswith('---') else esq
        for linea in cuerpo.splitlines():
            sin_codigo = re.sub(r'`[^`]*`', '', linea)   # un ⚠ entre backticks explica la marca, no es un pendiente
            if ALERTA not in sin_codigo or 'Ver [[decisiones' in linea:
                continue
            if linea.startswith('| '):
                items.append('repositorio ' + _corto(_celdas(linea)[0]))
                continue
            despues = sin_codigo.split(ALERTA, 1)[1]
            rotulo = (re.search(r'\*\*([^*]+?):?\*\*:?\s*\(?' + ALERTA, sin_codigo)          # **Rotulo:** ⚠ / **Rotulo** (⚠
                      or re.search(ALERTA + r'\s*\*\*([^*]+?):?\*\*', sin_codigo))           # ⚠ **Rotulo:**
            hueco = re.search(r'<([^>]+)>', despues)
            items.append(_corto(rotulo.group(1) if rotulo else (hueco.group(1) if hueco else despues)))
        sumar(0, 'esqueleto-proyectos.md', [i for i in items if i])

    inv = leer_md('operacion', 'inventario.md')
    if inv is not None and '`<alias>`' in inv:
        sumar(3, 'inventario.md (operacion/)', ['sólo la fila de molde: ningún servidor autorizado (GATE de SERVIDOR)'])

    for ficha, que in (('gitlab.md', 'destino autorizado sin cargar'), ('gitlab-config.md', 'configuración declarada sin cargar'),
                       ('gitlab-tablero.md', 'mapeo de etiquetas sin cargar')):
        t = leer_md('arquitectura', ficha)
        if t is None or '> **No aplica** (' in t:
            continue
        if '<https://host-gitlab>' in t or '`<tipo::' in t:
            sumar(5, ficha, [que + ' (fila de molde)'])
            if tablero_gitlab[0] and ficha != 'gitlab-config.md':
                sumar(1, ficha, [que + ' (GitLab Issues lo necesita)'])
    return out


def modulos():
    base = os.path.join(RAIZ, 'cerebro-digital')
    try:
        nombres = sorted(os.listdir(base))
    except OSError:
        return []
    return [n for n in nombres if os.path.isfile(os.path.join(base, n, 'arquitectura', 'decisiones.md'))]


def imprimir_que_falta(modulo):
    mod_dir = os.path.join(RAIZ, 'cerebro-digital', modulo)
    if not os.path.isfile(os.path.join(mod_dir, 'arquitectura', 'decisiones.md')):
        print('SIN DATOS -- no encuentro cerebro-digital/%s/arquitectura/decisiones.md: no hay de donde sacar la lista.' % modulo)
        return SIN_DATOS
    lista = que_falta(mod_dir)
    total = sum(len(items) for fuentes in lista.values() for _, items in fuentes)
    print('QUÉ FALTA Y QUÉ ETAPA FRENA -- cerebro-digital/%s/: %d pendiente(s), sacados de los archivos; lo que quedó '
          '«no aplica» no se lista.' % (modulo, total))
    for i, etapa in enumerate(ETAPAS):
        if i not in lista:
            continue
        print('  %s:' % etapa)
        for fuente, items in lista[i]:
            print('    - %s: %s' % (fuente, '; '.join(items)))
    if not total:
        print('  (nada pendiente en lo que esta lista mira)')
    print('  Lo que esta lista NO mira: contexto.md, fuentes.md, tablero/conocimiento/contexto-proyecto.md, las guias '
          'tdd-stack-*.md de la skill desarrollo, la tabla Stack de back/README.md y front/README.md, las fichas '
          'funcionales y lo que no lleva la marca de pendiente. Para volver a verla:  python -I bin/arrancar-proyecto.py --que-falta')
    return OK


def main():
    if '--que-falta' in sys.argv[1:]:
        qa = argparse.ArgumentParser(description='Que falta y que etapa frena, sacado de los archivos del modulo.')
        qa.add_argument('--que-falta', action='store_true')
        qa.add_argument('--modulo', default='')
        q = qa.parse_args()
        mods = [m for m in modulos() if m != 'modulo' + '-ejemplo'] or modulos()   # por partes: instanciar reemplaza el literal
        modulo = q.modulo or (mods[0] if len(mods) == 1 else '')
        if not modulo:
            print('SIN DATOS -- %s: pasa --modulo <slug>.' % ('hay varios modulos (%s)' % ', '.join(mods) if mods else 'no hay ningun modulo con decisiones.md'))
            return SIN_DATOS
        return imprimir_que_falta(modulo)
    ap = argparse.ArgumentParser(description='Arranca un proyecto con el template en un comando.')
    ap.add_argument('--proyecto', required=True)
    ap.add_argument('--producto', required=True)
    ap.add_argument('--organizacion', required=True)
    ap.add_argument('--modulo', required=True)
    ap.add_argument('--modo', choices=['solo', 'equipo'], required=True)
    ap.add_argument('--tablero', choices=['local', 'azure', 'gitlab', 'jira', 'otro'], default='', help='sin --tablero queda sin asignar (bin/asignar-tablero.py)')
    ap.add_argument('--clave', default='', help='clave del proyecto en jira u otro tablero')
    ap.add_argument('--autor', default='')
    ap.add_argument('--desatendido', action='store_true', help='modo solo: quien arranca firma DEC-005 (modo desatendido)')
    ap.add_argument('--stack-back', default=''); ap.add_argument('--stack-front', default=''); ap.add_argument('--stack-base', default=''); ap.add_argument('--stack-build', default='')
    ap.add_argument('--comando-tests-back', default=''); ap.add_argument('--comando-tests-front', default=''); ap.add_argument('--stack-e2e', default='')
    # M-083: sin la bandera queda a definir (el modo desatendido no pregunta); con ella, lo que no aplica se marca
    ap.add_argument('--forma', choices=['ambos', 'back', 'front', 'monorepo'], default='')
    ap.add_argument('--repos', choices=['github', 'gitlab', 'otro'], default='')
    ap.add_argument('--pipeline', choices=['azure-pipelines', 'github-actions', 'gitlab-ci', 'otro'], default='')
    ap.add_argument('--infra', choices=['si', 'no'], default='')
    ap.add_argument('--azure-org', default='')
    ap.add_argument('--azure-proyecto', default='')
    ap.add_argument('--azure-team', default='')
    ap.add_argument('--existente', default='', help='carpeta con codigo que ya existe, para enchufarla')
    ap.add_argument('--como', choices=['back', 'front', 'infra'], default='back')
    ap.add_argument('--mover', action='store_true')
    ap.add_argument('--importar-reglas', action='store_true')
    ap.add_argument('--sin-informe', action='store_true')
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()
    if not os.path.isdir(os.path.join(RAIZ, 'cerebro-digital')) or not os.path.isfile(os.path.join(RAIZ, 'bin', 'instanciar.py')):
        print('SIN DATOS -- %s no es una copia del template (falta cerebro-digital/ o bin/instanciar.py).' % RAIZ)
        return SIN_DATOS
    py = sys.executable
    tablero = a.tablero or 'sin asignar'   # M-077: sin default; se asigna despues con bin/asignar-tablero.py
    print('ARRANCAR "%s" en %s  (modo %s, tablero %s%s)%s' % (a.proyecto, RAIZ, a.modo, tablero, (', enchufando ' + a.existente) if a.existente else '', '  (dry-run)' if a.dry_run else ''))

    # 1. instanciar (idempotente: si ya esta instanciado, el script lo dice)
    ya = True
    with open(os.path.join(RAIZ, 'AGENTS.md'), 'rb') as h:
        ya = ('{{' + 'PROYECTO' + '}}').encode() not in h.read()   # armado por partes: el instanciador reemplaza el literal
    if ya and os.path.isdir(os.path.join(RAIZ, 'cerebro-digital', a.modulo)):
        print('--- [1/5] instanciar: ya estaba instanciado (modulo %s); se saltea' % a.modulo)
        if a.tablero:
            # M-077: un --tablero distinto al de DEC-006 no se aplica en silencio: se asigna con asignar-tablero.py
            import importlib.util
            spec = importlib.util.spec_from_file_location('instanciar', os.path.join(RAIZ, 'bin', 'instanciar.py'))
            inst = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(inst)
            m = inst.estado_dec006(inst.leer(os.path.join(RAIZ, 'cerebro-digital', a.modulo, 'arquitectura', 'decisiones.md'))[0] or '')
            if m is None:
                print('FRENA -- pediste --tablero %s y no reconozco la linea de Estado de DEC-006 en cerebro-digital/%s/'
                      'arquitectura/decisiones.md: no se puede saber que tablero tiene. Revisala a mano y asignalo con  '
                      'python -I bin/asignar-tablero.py --tablero %s ...' % (a.tablero, a.modulo, a.tablero))
                return FRENA
            if (m.group('tablero') or '').strip() != inst.describir_tablero(a.tablero, a.clave.strip()).strip():
                print('FRENA -- DEC-006 dice tablero %s y pediste --tablero %s: no se cambia aca. Usa  python -I '
                      'bin/asignar-tablero.py --tablero %s ...  (vista previa; escribe con --confirmado).'
                      % (m.group('tablero') or 'sin asignar', a.tablero, a.tablero))
                return FRENA
        dichas = [k for k in ('forma', 'repos', 'pipeline', 'infra') if getattr(a, k)]
        if dichas:
            print('    AVISO -- %s NO se aplico (no se re-instancia). Para escribirlo:  python -I bin/instanciar.py '
                  '<los mismos datos> %s' % (', '.join('--' + k for k in dichas),
                                              ' '.join('--%s %s' % (k, getattr(a, k)) for k in dichas)))
        if a.desatendido:
            print('    AVISO -- --desatendido NO se aplico: DEC-005 sigue como esta en decisiones.md. Para firmarla: '
                  'python -I bin/instanciar.py <los mismos datos> --modo solo --desatendido --autor "<vos>"')
    else:
        args = [py, '-I', os.path.join(RAIZ, 'bin', 'instanciar.py'), '--proyecto', a.proyecto, '--producto', a.producto,
                '--organizacion', a.organizacion, '--modulo', a.modulo, '--modo', a.modo]
        if a.tablero:
            args += ['--tablero', a.tablero]
        if a.clave:
            args += ['--clave', a.clave]
        for k in ('stack_back', 'stack_front', 'stack_base', 'stack_build', 'comando_tests_back', 'comando_tests_front', 'stack_e2e'):
            if getattr(a, k):
                args += ['--' + k.replace('_', '-'), getattr(a, k)]
        for k in ('forma', 'repos', 'pipeline', 'infra'):
            if getattr(a, k):
                args += ['--' + k, getattr(a, k)]
        args.append('--sin-que-sigue')   # la lista es una sola: la de este script, al final
        if a.autor:
            args += ['--autor', a.autor]
        if a.desatendido:
            args.append('--desatendido')
        if tablero == 'azure':
            args += ['--azure-org', a.azure_org, '--azure-proyecto', a.azure_proyecto, '--azure-team', a.azure_team]
        if a.dry_run:
            args.append('--dry-run')
        rc, salida_inst = correr(args, '[1/5] instanciar')
        for linea in salida_inst.splitlines():
            if linea.startswith('[2-ter]') or linea.startswith('[2-quinquies]'):
                print('    ' + linea)   # modo, tablero y DEC-005, tal como quedaron escritos
        if rc == SIN_DATOS:
            # quedo instanciado, pero algo no se pudo hacer (los espejos): el motivo puede no entrar en las ultimas lineas
            for linea in salida_inst.splitlines():
                if 'SIN DATOS' in linea or ('espejo' in linea and ':' in linea):
                    print('    ' + linea.strip())
            print('SIN DATOS -- instanciar no pudo terminar (arriba, que falto). El resto no se ejecuto: regenera los '
                  'espejos (bin/sync-skills.* y bin/sync-agents.*) y volve a correr este comando, que saltea lo ya '
                  'instanciado.')
            return SIN_DATOS
        if rc != 0:
            print('FRENA -- instanciar fallo (codigo %d). Arreglalo y volve a correr: el resto no se ejecuto.' % rc)
            return FRENA

    # 2. git init
    es_repo = subprocess.run(['git', '-C', RAIZ, 'rev-parse', '--is-inside-work-tree'], capture_output=True, text=True).stdout.strip() == 'true'
    if es_repo:
        print('--- [2/5] git: ya es un repositorio; se saltea')
    elif a.dry_run:
        print('--- [2/5] git init (dry-run)')
    else:
        rc, _ = correr(['git', 'init', '-q', '-b', 'develop'], '[2/5] git init (rama develop)')
        if rc != 0:
            rc, _ = correr(['git', 'init', '-q'], '[2/5] git init')
            if rc != 0:
                print('FRENA -- no pude hacer git init. Instala git y segui con: python -I bin/instalar.py')
                return FRENA

    # 3. instalar
    args = [py, '-I', os.path.join(RAIZ, 'bin', 'instalar.py')] + (['--dry-run'] if a.dry_run else [])
    rc, salida = correr(args, '[3/5] instalar')
    if rc == 1:
        print('FRENA -- el instalador marco hallazgos (arriba). Resolvelos y volve a correr.')
        return FRENA

    # 4. adoptar
    nombre_existente = os.path.basename(a.existente.rstrip('\\/')) if a.existente else ''
    if a.existente and os.path.exists(os.path.join(RAIZ, a.como, nombre_existente)):
        print('--- [4/5] adoptar: %s/%s ya existe (ya estaba enchufado); se saltea' % (a.como, nombre_existente))
    elif a.existente:
        args = [py, '-I', os.path.join(RAIZ, 'bin', 'adoptar-proyecto.py'), a.existente, '--como', a.como]
        if a.mover:
            args.append('--mover')
        if a.importar_reglas:
            args.append('--importar-reglas')
        if a.dry_run:
            args.append('--dry-run')
        rc, _ = correr(args, '[4/5] adoptar el proyecto existente')
        if rc != 0:
            print('FRENA -- no se pudo enchufar %s (codigo %d). El nucleo quedo instanciado e instalado; corre adoptar-proyecto.py a mano.' % (a.existente, rc))
            return FRENA
    else:
        print('--- [4/5] sin proyecto existente: se arranca de cero')

    # 5. informe
    if a.sin_informe or a.dry_run:
        print('--- [5/5] informe: %s' % ('salteado' if a.sin_informe else '(dry-run)'))
    else:
        correr([py, '-B', os.path.join(RAIZ, 'bin', 'generar-informe.py'), '--rapido'], '[5/5] informe visual (rapido)')

    print('')
    print('LISTO. Ahora (lo decide una persona):')
    if a.existente and a.como == 'infra':
        n = os.path.basename(a.existente.rstrip('\\/'))
        print('  - auditar el codigo de infraestructura:  python -I bin/auditar-iac.py --repo infra/%s' % n)
        print('  - "revisa la infraestructura de infra/%s" (puerta arquitectura-e-infraestructura; plan y apply los corre el pipeline, nunca la IA)' % n)
    elif a.existente:
        print('  - "absorbe la app de %s/%s en modo documentar": lee borrador/adopcion/, cada item entra al Cerebro con tu si' % (a.como, os.path.basename(a.existente.rstrip('\\/'))))
    print('  - la primera ficha funcional: cerebro-digital/%s/funcional/plantilla-ficha-flujo.md' % a.modulo)
    print('  - abrir Claude Code parado aca (%s) para que vea AGENTS.md, el Cerebro y las skills' % RAIZ)
    print('')
    if a.dry_run:
        print('QUÉ FALTA: (dry-run) no se calcula; despues de arrancar,  python -I bin/arrancar-proyecto.py --que-falta')
        return OK
    imprimir_que_falta(a.modulo)
    return OK


if __name__ == '__main__':
    try:
        if hasattr(sys.stdout, 'reconfigure'):
            sys.stdout.reconfigure(encoding='utf-8', errors='replace')   # la lista trae acentos de los .md
        sys.exit(main())
    except Exception as e:
        print('SIN DATOS -- error del script: %s: %s' % (type(e).__name__, e))
        sys.exit(SIN_DATOS)
