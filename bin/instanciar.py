#!/usr/bin/env python3
"""Instancia el TEMPLATE ESTRUCTURA IA para un proyecto concreto. Solo biblioteca estandar.

    python -I bin/instanciar.py --proyecto "Gestion de Reservas" --producto "ReservaWeb" \
        --organizacion "Acme" --modulo reservas \
        --azure-org acme-devops --azure-proyecto "Reservas" --azure-team "Reservas Team"

    python -I bin/instanciar.py ... --dry-run      (muestra que haria, no toca nada)
    python -I bin/instanciar.py ... --sin-espejos  (no regenera .claude/ ni .agents/)
    python -I bin/instanciar.py --modo solo --tablero local --proyecto ... (sin Azure: el tablero son archivos del Cerebro)
    python -I bin/instanciar.py --modo equipo --proyecto ...   (sin --tablero: queda SIN ASIGNAR; bin/asignar-tablero.py lo asigna)
    python -I bin/instanciar.py --modo solo --desatendido ...  (quien instancia firma DEC-005, el modo desatendido)
    python -I bin/instanciar.py ... --forma back --repos github --pipeline github-actions --infra no
        (M-083: cada respuesta escribe su fila; lo que deja afuera queda "no aplica"; sin la bandera, a definir)

QUE HACE, en orden:
  1. Reemplaza los placeholders {{PROYECTO}}, {{PRODUCTO}}, {{ORGANIZACION}}, {{AZURE_ORG}},
     {{AZURE_PROYECTO}} y {{AZURE_TEAM}} en todos los archivos de texto del repositorio.
  2. Renombra la carpeta cerebro-digital/modulo-ejemplo/ al slug del modulo y reemplaza
     el token 'modulo-ejemplo' en todos los archivos de texto (rutas, wikilinks, frontmatter).
  3. Regenera los espejos: skills -> .agents/skills y .claude/skills; agentes -> .agents/agents
     y .claude/agents (lo mismo que bin/sync-skills.* y bin/sync-agents.*).
  4. Imprime lo que queda por completar a mano.

Conserva el BOM de los archivos que lo tenian (los .ps1) y no lo agrega a los demas. No toca
archivos binarios ni .git/. Idempotente: correrlo dos veces no rompe nada (la segunda no
encuentra placeholders).

Tres estados:  0 = OK   1 = no se pudo instanciar (argumento invalido o carpeta rota)   2 = SIN DATOS
El codigo y los comentarios, en ASCII; los textos que busca y escribe en los .md van con sus acentos.
"""

import argparse
import datetime
import os
import re
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEXTO = ('.md', '.html', '.py', '.sh', '.ps1', '.toml', '.yaml', '.yml', '.json', '.txt',
         '.example', '.css', '.js')
NOMBRES_TEXTO = ('.gitignore', '.gitattributes', 'pre-commit')
IGNORAR_DIRS = ('.git', 'node_modules', '__pycache__', 'salida')
# lo que entra de afuera (documentos/) y el borrador de trabajo no son del template: no se tocan
IGNORAR_EN_RAIZ = ('documentos', 'borrador')
# Estos dos hablan DE los placeholders: si se reemplazaran, el instanciador se rompe a si mismo
# (la segunda corrida fallaria) y la guia quedaria sin sentido.
EXCLUIR = (os.path.join('bin', 'instanciar.py'), 'COMO-USAR-ESTE-TEMPLATE.md')
MODULO_PLACEHOLDER = 'modulo-ejemplo'
MARCA_SIN_FIRMA = chr(0x26a0) + r' \*\*Sin firmar\*\* <la firma quien arranca[^>]*>\.'
FIRMADA = '**Confirmado para el modo solo ('
RUTA_MODULO = os.path.join('cerebro-digital', MODULO_PLACEHOLDER)
ESPEJOS = (
    (os.path.join('cerebro-digital', 'configuracion-ia', 'skills'),
     (os.path.join('.agents', 'skills'), os.path.join('.claude', 'skills'))),
    (os.path.join('cerebro-digital', 'configuracion-ia', 'agentes'),
     (os.path.join('.agents', 'agents'), os.path.join('.claude', 'agents'))),
)


# DEC-006, linea de Estado (M-077). Con tablero:   **Confirmado al instanciar (F): modo M, tablero T, autor A.**
# Sin tablero:   **Confirmado al instanciar (F): modo M, autor A.** <SIN_ASIGNAR>.   La lee y la reescribe
# bin/asignar-tablero.py; bin/tablero-local.py frena si encuentra SIN_ASIGNAR.
SIN_ASIGNAR = chr(0x26a0) + ' tablero sin asignar (se asigna con `bin/asignar-tablero.py`)'
RE_ESTADO_DEC006 = re.compile(r'\*\*Confirmado al instanciar \((?P<fecha>[^)]*)\): modo (?P<modo>solo|equipo), '
                              r'(?:tablero (?P<tablero>[^\r\n]+?), )?autor (?P<autor>[^\r\n]*?)\.\*\*'
                              r'(?P<sin> ' + re.escape(SIN_ASIGNAR) + r'\.)?')


def validar_dato_tablero(nombre, valor):
    """None si el dato del tablero (org, proyecto, team, clave) sirve; si no, el motivo. Se valida ANTES de escribir:
    un placeholder dejaria el GATE apuntando a nada, y un salto de linea o un backtick inyectarian texto en los .md."""
    v = valor.strip()
    if not v:
        return '%s no puede estar vacio' % nombre
    for malo, porque in (('{{', 'un placeholder'), ('}}', 'un placeholder'), ('%7b', 'un placeholder codificado'),
                         ('%7d', 'un placeholder codificado'), ('`', 'un backtick'), ('\r', 'un salto de linea'),
                         ('\n', 'un salto de linea')):
        if malo in v.lower():
            return '%s trae %s: va el valor real, en una sola linea' % (nombre, porque)
    return None


def validar_clave(clave):
    if validar_dato_tablero('--clave', clave) or not re.fullmatch(r'[A-Z][A-Z0-9]*', clave.strip()):
        return '--clave tiene que ser la clave del proyecto (mayusculas y numeros, p. ej. PROY)'
    return None


def describir_tablero(tablero, clave=''):
    if tablero == 'gitlab':   # el destino no se pide: es el de la ficha, que ya rige el GATE de GITLAB
        return 'gitlab (GitLab Issues; destino autorizado: arquitectura/gitlab.md)'
    if tablero in ('jira', 'otro'):
        return '%s (clave %s)' % (tablero, clave)
    return tablero


def linea_estado(fecha, modo, desc, autor):
    """desc vacio = sin asignar."""
    if not desc:
        return '**Confirmado al instanciar (%s): modo %s, autor %s.** %s.' % (fecha, modo, autor, SIN_ASIGNAR)
    return '**Confirmado al instanciar (%s): modo %s, tablero %s, autor %s.**' % (fecha, modo, desc, autor)


def seccion_dec006(texto):
    if '## DEC-006' not in texto:
        return ''
    return re.split(r'\r?\n## ', texto.split('## DEC-006', 1)[1], maxsplit=1)[0]


def estado_dec006(texto):
    """El match de la linea de Estado de DEC-006, o None si no esta o no se reconoce."""
    return RE_ESTADO_DEC006.search(seccion_dec006(texto))


def tablero_de_estado(m):
    """'sin-asignar', o el nombre corto (local, azure, gitlab, jira, otro)."""
    if not m.group('tablero'):
        return 'sin-asignar'
    return m.group('tablero').split()[0]


def reemplazar_pie_dec006(texto, pie):
    """Reemplaza la ultima linea '_Ult. modif.: ..._' de la seccion DEC-006 por pie (conserva el fin de linea)."""
    i = texto.find('## DEC-006')
    if i < 0:
        return texto
    fin = re.search(r'\r?\n## ', texto[i + 1:])
    j = (i + 1 + fin.start()) if fin else len(texto)
    seccion = texto[i:j]
    pies = list(re.finditer(r'(?m)^_Últ\. modif\.:[^\r\n]*', seccion))
    if not pies:
        return texto
    u = pies[-1]
    return texto[:i] + seccion[:u.start()] + pie + seccion[u.end():] + texto[j:]


def pares_azure(org, proyecto, team):
    ph = lambda n: '{' + '{' + n + '}' + '}'   # por partes: este archivo no se reemplaza, pero asi no confunde a nadie
    return [(ph('AZURE_ORG'), org), (ph('AZURE_PROYECTO'), proyecto), (ph('AZURE_TEAM'), team),
            # la URL del tablero lleva los espacios codificados
            ('%7B%7BAZURE_PROYECTO%7D%7D', proyecto.replace(' ', '%20')),
            ('%7B%7BAZURE_TEAM%7D%7D', team.replace(' ', '%20'))]


def archivos_con(pares):
    out = []
    for ruta in archivos_de_texto():
        texto, _ = leer(ruta)
        if texto is not None and any(v in texto for v, _ in pares):
            out.append(ruta)
    return out


# M-083: la forma de la app, donde viven los repos, el pipeline y si hay infraestructura como codigo. Cada respuesta
# EXPLICITA escribe su fila; lo que esa respuesta vuelve inaplicable queda "no aplica (<motivo>, al instanciar F)", sin
# borrar nada. Sin la bandera no se toca nada (nunca se infiere): queda la marca de pendiente de siempre.
FORMAS = {'back': 'sólo back', 'front': 'sólo front', 'ambos': 'back y front', 'monorepo': 'monorepo'}
REPOS = {'github': 'GitHub', 'gitlab': 'GitLab', 'otro': 'otra plataforma'}
PIPELINES = {'github-actions': 'GitHub Actions', 'gitlab-ci': 'GitLab CI', 'azure-pipelines': 'Azure Pipelines', 'otro': 'otra plataforma'}
ALERTA = chr(0x26a0)
NO_APLICA_FICHA = '> **No aplica** ('   # el renglon que se agrega debajo del titulo de una ficha que no aplica
FILAS_FRONT = ('Lenguaje y framework del front', 'Runner de tests y simulación de la API en el front',
               'Navegadores soportados (p. ej. «Baseline widely available» o una lista; la usa Modern Web Guidance '
               'para decidir las alternativas del front)')
FILAS_BACK = ('Lenguaje y framework del back', 'Herramienta de build y runner de tests del back')
FILAS_IAC = ('Herramienta de infraestructura como código', 'Dónde vive el código de infraestructura', 'Estado', 'Módulos',
             'Escáneres de infraestructura que frenan')


# Reabrir un "no aplica" de GitLab es deshacer TODO lo que se marco, no un solo renglon (H4)
REABRIR_GITLAB = ('Para reabrirlo: borrar este renglón «No aplica» en `gitlab.md`, `gitlab-config.md` y '
                  '`gitlab-tablero.md`, y en `DEC-010` (decisiones.md) devolver el Estado a «⚠ A decidir» y cada '
                  'celda «no aplica» a «—».')


def contradicciones(a, modulo_dir, tablero):
    """Lo que las banderas contradicen de lo YA escrito (H1): una lista de (que, como revertirlo a mano). Vacia = sigue."""
    out = []
    arq = os.path.join(modulo_dir, 'arquitectura')

    def texto(f):
        p = os.path.join(arq, f)
        return (leer(p)[0] or '') if os.path.isfile(p) else ''
    dec, esq = texto('decisiones.md'), texto('esqueleto-proyectos.md')
    m = re.search(r'\*\*Forma de la app:\*\* (.+?) \(confirmado al instanciar', esq)
    if a.forma and m and m.group(1) != FORMAS[a.forma]:
        out.append(('--forma %s, y esqueleto-proyectos.md dice "%s"' % (a.forma, m.group(1)),
                    'en esqueleto-proyectos.md, la linea "Forma de la app", las filas de repos, las lineas C-/F- y la seccion 2 '
                    'marcadas "no aplica"; en DEC-003, sus filas "no aplica"'))
    t7 = tramo(dec, 'DEC-007')
    s7 = dec[t7[0]:t7[1]] if t7 else ''
    fila = next((l for l in s7.splitlines() if l.startswith('| Plataforma de CI/CD')), '')
    for flag, val, nombres, rot in (('repos', a.repos, REPOS, 'Repositorios en '), ('pipeline', a.pipeline, PIPELINES, 'pipeline en ')):
        mm = re.search(re.escape(rot) + r'([^;(]+?) ?[;(]', fila, re.I)
        if val and mm and mm.group(1).strip() != nombres[val]:
            out.append(('--%s %s, y la fila de CI/CD de DEC-007 dice "%s"' % (flag, val, mm.group(1).strip()),
                        'la ultima celda de esa fila, a "—"'))
    t10 = tramo(dec, 'DEC-010')
    s10 = dec[t10[0]:t10[1]] if t10 else ''
    if '**Estado:** **No aplica**' in s10 and (a.repos == 'gitlab' or a.pipeline == 'gitlab-ci' or tablero.startswith('gitlab')):
        out.append(('GitLab (repos, pipeline o tablero), y DEC-010 dice "No aplica"', REABRIR_GITLAB))
    iac = next((l for l in s7.splitlines() if l.startswith('| Herramienta de infraestructura como código |')), '')
    donde = next((l for l in s7.splitlines() if l.startswith('| Dónde vive el código de infraestructura |')), '')
    if (a.infra == 'si' and 'no aplica' in iac.lower()) or (a.infra == 'no' and 'hay infraestructura como código' in donde):
        out.append(('--infra %s, y DEC-007 dice lo contrario' % a.infra,
                    'en DEC-007, las filas de infraestructura como codigo a "—"; en esqueleto-proyectos.md, la fila `<repo-infra>`'))
    return out


def no_aplica(motivo, hoy):
    return 'no aplica (%s, al instanciar %s)' % (motivo, hoy)


def tramo(texto, encabezado):
    """(inicio, fin) de la seccion '## <encabezado>...' hasta la proxima '## ', o None."""
    m = re.search(r'(?m)^## ' + re.escape(encabezado), texto)
    if not m:
        return None
    fin = re.search(r'\r?\n## ', texto[m.end():])
    return m.start(), (m.end() + fin.start()) if fin else len(texto)


def en_seccion(texto, encabezado, fn):
    t = tramo(texto, encabezado)
    if t is None:
        return texto
    return texto[:t[0]] + fn(texto[t[0]:t[1]]) + texto[t[1]:]


def ultima_celda(seccion, tema, nueva, solo_si=None):
    """Reemplaza la ultima celda de la fila '| tema | ...' si hoy es '—' (o solo_si). Conserva el fin de linea."""
    def cambiar(m):
        celdas = m.group(1).split('|')
        vieja = celdas[-2].strip()
        if not (vieja == '—' or (solo_si and vieja == solo_si)):
            return m.group(0)
        celdas[-2] = ' %s ' % nueva
        return '|'.join(celdas)
    return re.sub(r'(?m)^(\| ' + re.escape(tema) + r' \|[^\r\n]*\|)[ \t]*(?=\r?$)', cambiar, seccion, count=1)


def marcar_ficha(texto, motivo, hoy, que):
    if NO_APLICA_FICHA in texto:
        return texto
    m = re.search(r'(?m)^# [^\r\n]*(\r?\n)', texto)
    if not m:
        return texto
    nl = m.group(1)
    renglon = '%s%s, al instanciar %s): %s %s' % (NO_APLICA_FICHA, motivo, hoy, que, REABRIR_GITLAB)
    return texto[:m.end()] + nl + renglon + nl + texto[m.end():]


def aplicar_respuestas(a, modulo_dir, tablero, hoy, dry_run):
    """Escribe lo que dijeron --forma, --repos, --pipeline e --infra. Devuelve la lista de lo hecho (para imprimir)."""
    hecho = []
    arq = os.path.join(modulo_dir, 'arquitectura')
    tablero_gitlab = tablero.startswith('gitlab')
    sin_gitlab = a.repos in ('github', 'otro') and a.pipeline != 'gitlab-ci' and not tablero_gitlab
    motivo_gl = 'repos en %s' % REPOS.get(a.repos, a.repos)

    def editar(nombre, fn):
        p = os.path.join(arq, nombre)
        if not os.path.isfile(p):
            return
        texto, bom = leer(p)
        if texto is None:
            return
        nuevo = fn(texto)
        if nuevo != texto:
            hecho.append(nombre)
            if not dry_run:
                escribir(p, nuevo, bom)

    def dec(texto):
        forma = FORMAS.get(a.forma, '')
        if a.forma in ('back', 'front'):
            filas = FILAS_FRONT if a.forma == 'back' else FILAS_BACK

            def f3(s):
                for tema in filas:
                    s = ultima_celda(s, tema, no_aplica('forma ' + forma, hoy), solo_si=ALERTA + ' a definir')
                return s
            texto = en_seccion(texto, 'DEC-003', f3)
        if a.repos or a.pipeline:
            # H-B: si la celda ya tiene algo confirmado (una corrida anterior), se suma lo nuevo sin pisarlo; lo que
            # contradice lo escrito ya freno antes (contradicciones)
            tema_ci = 'Plataforma de CI/CD y dónde vive la aprobación de producción'
            t7 = tramo(texto, 'DEC-007')
            fila = next((l for l in (texto[t7[0]:t7[1]] if t7 else '').splitlines() if l.startswith('| ' + tema_ci + ' |')), '')
            vieja = fila.strip().strip('|').split('|')[-1].strip() if fila else '—'
            repos, pipeline = a.repos, a.pipeline
            if vieja != '—' and '(confirmado al instanciar' in vieja:
                for clave, nombres, rot in (('repos', REPOS, 'Repositorios en '), ('pipeline', PIPELINES, 'pipeline en ')):
                    mm = re.search(re.escape(rot) + r'([^;(]+?) ?[;(]', vieja, re.I)
                    previo = next((k for k, v in nombres.items() if mm and v == mm.group(1).strip()), '')
                    if clave == 'repos':
                        repos = repos or previo
                    else:
                        pipeline = pipeline or previo
            # lo confirmado, con su fecha; despues, aparte, lo que sigue a decidir
            dichos = [x for x in (('repositorios en %s' % REPOS[repos]) if repos else '',
                                  ('pipeline en %s' % PIPELINES[pipeline]) if pipeline else '') if x]
            faltan = [x for x in ('' if repos else 'dónde viven los repositorios', '' if pipeline else 'el pipeline',
                                  'dónde vive la aprobación de producción') if x]
            valor = '%s (confirmado al instanciar %s). %s' % ('; '.join(dichos), hoy, '; '.join(ALERTA + ' ' + f + ', a decidir' for f in faltan))
            valor = valor[0].upper() + valor[1:]
            valor = valor.replace('. %s d' % ALERTA, '. %s D' % ALERTA, 1).replace('. %s e' % ALERTA, '. %s E' % ALERTA, 1)
            nuevo_dato = vieja == '—' or not all(d.lower() in vieja.lower() for d in dichos)
            if nuevo_dato:
                texto = en_seccion(texto, 'DEC-007', lambda s: ultima_celda(s, tema_ci, valor, solo_si=vieja))
        if a.infra == 'no':
            def f7(s):
                for tema in FILAS_IAC:
                    s = ultima_celda(s, tema, no_aplica('sin infraestructura como código propia', hoy))
                return s
            texto = en_seccion(texto, 'DEC-007', f7)
        elif a.infra == 'si':
            texto = en_seccion(texto, 'DEC-007', lambda s: ultima_celda(
                s, 'Dónde vive el código de infraestructura',
                'En su repositorio, en `infra/<repo>` (hay infraestructura como código: confirmado al instanciar %s); %s el nombre, a definir' % (hoy, ALERTA)))
        if sin_gitlab:
            def f10(s):
                s = s.replace('**Estado:** %s **A decidir: propuesta del template.**' % ALERTA,
                              '**Estado:** **No aplica** (%s, al instanciar %s): este proyecto no usa GitLab. %s '
                              'Propuesta del template, por si se reabre:' % (motivo_gl, hoy, REABRIR_GITLAB), 1)
                s = s.replace('| Recomendación (%s a decidir) | Decisión |' % ALERTA, '| Recomendación | Decisión |', 1)
                return re.sub(r'(?m)^(\|[^\r\n]*\| )—( \|)[ \t]*(?=\r?$)', lambda m: m.group(1) + no_aplica(motivo_gl, hoy) + m.group(2), s)
            texto = en_seccion(texto, 'DEC-010', f10)
        return texto

    editar('decisiones.md', dec)

    def esq(texto):
        if a.forma:
            forma = FORMAS[a.forma]
            na = no_aplica('forma ' + forma, hoy)
            texto = texto.replace('**Forma de la app** (%s a definir): sólo back · sólo front · back y front · monorepo.' % ALERTA,
                                  '**Forma de la app:** %s (confirmado al instanciar %s).' % (forma, hoy), 1)
            sin = ()
            if a.forma in ('back', 'monorepo'):
                sin = (('`<repo-front-1>`', 'C-02', 'F-02'),)
            elif a.forma == 'front':
                sin = (('`<repo-back>`', 'C-01', 'F-01'),)
            for repo, c, f in sin:
                texto = re.sub(r'(?m)^(\| ' + re.escape(repo) + r' \|[^\r\n]*?\|[^|\r\n]*\|) ' + ALERTA + r' \| ' + ALERTA + r' nombre a definir \|',
                               lambda m: m.group(1) + ' — | ' + na + ' |', texto, count=1)
                for item in (c, f):
                    texto = re.sub(r'(?m)^- \[' + item + r'\] ', lambda m: '- ' + na + ': ' + item + ' ', texto, count=1)
            if a.forma != 'monorepo':
                texto = texto.replace(ALERTA + ' **Monorepo soportado parcialmente:**',
                                      '**Monorepo soportado parcialmente** — ' + na + ':', 1)
            if a.forma == 'back':
                def f2(s):
                    if re.search(r'(?im)^> no aplica \(', s):   # ya marcado (cualquier fecha, cualquier mayuscula)
                        return s
                    s = re.sub(r'^(## 2\. Esqueleto del front[^\r\n]*)(\r?\n)', lambda m: m.group(1) + m.group(2) + m.group(2) + '> ' + na[0].upper() + na[1:] + '.' + m.group(2), s, count=1)
                    return s.replace('- ' + ALERTA + ' <', '- <')
                texto = en_seccion(texto, '2. Esqueleto del front', f2)
        if a.infra:
            if a.infra == 'no':
                nuevo = '— | ' + no_aplica('sin infraestructura como código propia', hoy) + ' |'
            else:
                nuevo = ALERTA + ' | ' + ALERTA + ' nombre a definir (hay infraestructura como código: confirmado al instanciar %s) |' % hoy
            texto = re.sub(r'(?m)^(\| `<repo-infra>` \|[^\r\n]*?\|[^|\r\n]*\|) ' + ALERTA + r' \| ' + ALERTA + r' a definir si existe \|',
                           lambda m: m.group(1) + ' ' + nuevo, texto, count=1)
        return texto

    editar('esqueleto-proyectos.md', esq)

    if sin_gitlab:
        que = 'este proyecto no usa GitLab.'
        for ficha in ('gitlab.md', 'gitlab-config.md', 'gitlab-tablero.md'):
            editar(ficha, lambda t: marcar_ficha(t, motivo_gl, hoy, que))
    return hecho


def es_texto(ruta):
    nombre = os.path.basename(ruta)
    return nombre.endswith(TEXTO) or nombre in NOMBRES_TEXTO


def es_enlace(carpeta):
    if os.path.islink(carpeta):
        return True
    if hasattr(os.path, 'isjunction'):   # Python 3.12 o mas nuevo
        return os.path.isjunction(carpeta)
    try:
        os.readlink(carpeta)   # en Windows, desde Python 3.8, tambien lee una junction (la que arma adoptar-proyecto)
        return True
    except (OSError, ValueError, NotImplementedError):
        return False


def es_ajeno(carpeta):
    return es_enlace(carpeta) or os.path.exists(os.path.join(carpeta, '.git'))


def archivos_de_texto():
    for base, dirs, archivos in os.walk(RAIZ):
        # un proyecto enchufado en back/ o front/ (otro repo, o un enlace a su carpeta) es codigo ajeno: no se toca
        dirs[:] = sorted(d for d in dirs if d not in IGNORAR_DIRS and not (base == RAIZ and d in IGNORAR_EN_RAIZ)
                         and not es_ajeno(os.path.join(base, d)))
        for a in sorted(archivos):
            ruta = os.path.join(base, a)
            if os.path.relpath(ruta, RAIZ) in EXCLUIR:
                continue
            if es_texto(ruta):
                yield ruta


def leer(ruta):
    with open(ruta, 'rb') as h:
        crudo = h.read()
    bom = crudo.startswith(b'\xef\xbb\xbf')
    cuerpo = crudo[3:] if bom else crudo
    try:
        return cuerpo.decode('utf-8'), bom
    except UnicodeDecodeError:
        return None, bom


def escribir(ruta, texto, bom):
    with open(ruta, 'wb') as h:
        h.write((b'\xef\xbb\xbf' if bom else b'') + texto.encode('utf-8'))


def slug_valido(s):
    return re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', s) is not None


def reemplazar_en_todo(pares, dry_run):
    """pares: lista de (literal_viejo, literal_nuevo). Devuelve cuantos archivos cambiaron."""
    cambiados = 0
    for ruta in archivos_de_texto():
        texto, bom = leer(ruta)
        if texto is None:
            print('  aviso: no es UTF-8, se deja igual: %s' % os.path.relpath(ruta, RAIZ))
            continue
        nuevo = texto
        for viejo, reemplazo in pares:
            nuevo = nuevo.replace(viejo, reemplazo)
        if nuevo != texto:
            cambiados += 1
            if not dry_run:
                escribir(ruta, nuevo, bom)
    return cambiados


def regenerar_espejos(dry_run):
    """Los espejos que no se pudieron regenerar (lista vacia = todos bien). bin/sync-espejos.py arma cada espejo
    aparte y recien al final reemplaza el viejo. pisar=True: al instanciar, la fuente manda (los placeholders recien
    reemplazados estan en los dos lados)."""
    import importlib.util
    try:
        spec = importlib.util.spec_from_file_location('sync_espejos', os.path.join(RAIZ, 'bin', 'sync-espejos.py'))
        espejos = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(espejos)
    except (OSError, ImportError) as e:
        print('  SIN DATOS: no se pudo cargar bin/sync-espejos.py (%s)' % type(e).__name__)
        return ['todos (falta bin/sync-espejos.py)']
    fallidos = []
    for fuente_rel, destinos in ESPEJOS:
        fuente = os.path.join(RAIZ, fuente_rel)
        if not os.path.isdir(fuente):
            # como instalar.py: sin fuente no hay espejo que regenerar (un aviso, no una falla)
            print('  AVISO: no existe la fuente %s: su espejo no se regenera' % fuente_rel)
            continue
        for destino_rel in destinos:
            ok, msj = espejos.regenerar(fuente, os.path.join(RAIZ, destino_rel), pisar=True, dry_run=dry_run)
            print('  espejo %s <- %s%s' % (destino_rel, fuente_rel, '' if ok else ': ' + msj.replace(RAIZ + os.sep, '')))
            if not ok:
                fallidos.append(destino_rel)
    return fallidos


def main():
    if hasattr(sys.stdout, 'reconfigure'):
        # con la salida redirigida en Windows (cp1252) un mensaje con acentos o el signo de alerta tiraba la excepcion
        # y se perdia la instruccion de que revertir
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    ap = argparse.ArgumentParser(description='Instancia el TEMPLATE ESTRUCTURA IA para un proyecto.')
    ap.add_argument('--proyecto', required=True, help='nombre del proyecto, p. ej. "Gestion de Reservas"')
    ap.add_argument('--producto', required=True, help='nombre del producto/sistema, p. ej. "ReservaWeb"')
    ap.add_argument('--organizacion', required=True, help='nombre de la organizacion, p. ej. "Acme"')
    ap.add_argument('--modulo', required=True, help='slug del modulo del Cerebro (minusculas, numeros y guiones), p. ej. reservas')
    ap.add_argument('--modo', choices=['solo', 'equipo'], required=True, help='solo (desarrollo personal) o equipo; se pregunta en cada proyecto (DEC-006)')
    ap.add_argument('--tablero', choices=['local', 'azure', 'gitlab', 'jira', 'otro'], default='', help='local (archivos en el Cerebro), azure (MCP), gitlab (GitLab Issues, destino de arquitectura/gitlab.md), jira u otro tablero por MCP; sin --tablero queda SIN ASIGNAR en cualquier modo (se asigna despues con bin/asignar-tablero.py)')
    ap.add_argument('--clave', default='', help='clave del proyecto en jira u otro tablero (PROY); obligatoria con --tablero jira|otro')
    ap.add_argument('--autor', default='', help='quien instancia: queda en DEC-006 y es el nombre que firma aceptadas y cortes; por defecto git config user.name')
    ap.add_argument('--desatendido', action='store_true', help='solo con --modo solo: quien instancia firma DEC-005 (modo desatendido); sin esto queda sin firmar')
    ap.add_argument('--stack-back', default='', help='lenguaje y framework del back (DEC-003), p. ej. "Python 3.12 + FastAPI"; vacio = se decide antes de la primera Tarea')
    ap.add_argument('--stack-front', default='', help='lenguaje y framework del front (DEC-003), p. ej. "React 19 + Vite"')
    ap.add_argument('--stack-base', default='', help='motor de base y version minima (DEC-003), p. ej. "PostgreSQL 16"')
    ap.add_argument('--stack-build', default='', help='build y runner de tests del back (DEC-003), p. ej. "uv + pytest"')
    ap.add_argument('--stack-e2e', default='', help='tipo de aplicacion y motor de punta a punta (DEC-003), p. ej. "web: Playwright, data-testid" o "escritorio Tauri: Playwright sobre el front + tauri-driver"')
    ap.add_argument('--comando-tests-back', default='', help='comando que corre la suite completa del back, p. ej. "python -m unittest discover -s tests -v" (va a tdd-stack-back.md)')
    ap.add_argument('--comando-tests-front', default='', help='comando que corre la suite completa del front, p. ej. "npm.cmd test" (va a tdd-stack-front.md)')
    ap.add_argument('--azure-org', default='', help='organizacion de Azure DevOps (solo si --tablero azure)')
    ap.add_argument('--azure-proyecto', default='', help='proyecto/board autorizado (solo si --tablero azure)')
    ap.add_argument('--azure-team', default='', help='team autorizado (solo si --tablero azure)')
    ap.add_argument('--forma', choices=sorted(FORMAS), default='', help='forma de la app (esqueleto-proyectos.md): back, front, ambos o monorepo; sin esto queda a definir')
    ap.add_argument('--repos', choices=sorted(REPOS), default='', help='donde viven los repositorios (DEC-007); github u otro dejan DEC-010 y las fichas de GitLab en "no aplica" (salvo tablero o pipeline de GitLab)')
    ap.add_argument('--pipeline', choices=sorted(PIPELINES), default='', help='plataforma del pipeline (DEC-007)')
    ap.add_argument('--infra', choices=['si', 'no'], default='', help='si hay infraestructura como codigo propia (infra/<repo>); no deja sus filas de DEC-007 en "no aplica"')
    ap.add_argument('--sin-que-sigue', action='store_true', help='no imprimir la lista de lo que sigue (la imprime arrancar-proyecto.py, una sola)')
    ap.add_argument('--dry-run', action='store_true', help='mostrar que haria sin tocar nada')
    ap.add_argument('--sin-espejos', action='store_true', help='no regenerar .claude/ ni .agents/')
    a = ap.parse_args()

    if not slug_valido(a.modulo):
        print('ERROR: --modulo tiene que ser un slug: minusculas, numeros y guiones (ej. reservas, gestion-turnos).')
        return 1
    if a.modulo == MODULO_PLACEHOLDER:
        print('ERROR: el slug del modulo no puede ser el placeholder "%s".' % MODULO_PLACEHOLDER)
        return 1
    if a.desatendido and a.modo != 'solo':
        print('ERROR: --desatendido firma la columna del modo solo de DEC-005; en modo equipo la decide el equipo.')
        return 1
    # M-077: sin --tablero no hay default (ni local ni azure): queda sin asignar y nada escribe en un tablero
    if a.tablero == 'azure':
        for nombre, valor in (('--azure-org', a.azure_org), ('--azure-proyecto', a.azure_proyecto), ('--azure-team', a.azure_team)):
            motivo = validar_dato_tablero(nombre, valor)
            if motivo:
                print('ERROR: con --tablero azure, %s. No se toco nada.' % motivo)
                return 1
    if a.tablero in ('jira', 'otro') and validar_clave(a.clave):
        print('ERROR: con --tablero %s, %s. No se toco nada.' % (a.tablero, validar_clave(a.clave)))
        return 1
    # ya instanciado: el tablero se cambia con asignar-tablero.py, nunca aca (antes informaba un cambio que no hacia)
    tablero_previo = None
    dec_previo = os.path.join(RAIZ, 'cerebro-digital', a.modulo, 'arquitectura', 'decisiones.md')
    if os.path.isfile(dec_previo):
        m_prev = estado_dec006(leer(dec_previo)[0] or '')
        if m_prev is not None:
            tablero_previo = m_prev
            if a.tablero and (m_prev.group('tablero') or '') != describir_tablero(a.tablero, a.clave.strip()):
                print('ERROR: este proyecto ya esta instanciado y DEC-006 dice tablero %s; --tablero %s no lo cambia. Para '
                      'asignarlo o cambiarlo:  python -I bin/asignar-tablero.py --tablero %s ...  (vista previa; escribe con '
                      '--confirmado). No se toco nada.' % (m_prev.group('tablero') or 'sin asignar', a.tablero, a.tablero))
                return 1
    if tablero_previo is not None and not a.tablero:
        tablero = tablero_previo.group('tablero') or 'sin asignar'
    else:
        tablero = describir_tablero(a.tablero, a.clave.strip()) if a.tablero else 'sin asignar'
    autor = a.autor.strip()
    if not autor:
        try:
            import subprocess
            autor = subprocess.run(['git', 'config', 'user.name'], capture_output=True, text=True, encoding='utf-8', errors='replace').stdout.strip()
        except OSError:
            autor = ''
    if a.desatendido and not autor:
        print('ERROR: --desatendido es una firma: pasa --autor con el nombre de quien autoriza.')
        return 1
    autor = autor or 'equipo'
    # H1 (M-083): una respuesta que contradice la ya escrita no se aplica encima (dejaria todo incoherente)
    contras = contradicciones(a, os.path.join(RAIZ, 'cerebro-digital', a.modulo), tablero) if os.path.isfile(dec_previo) else []
    if contras:
        print('FRENA -- estas respuestas contradicen lo que ya quedo escrito al instanciar. No se toco nada.')
        for que, revertir in contras:
            print('  - %s. Para cambiarlo, revertir a mano: %s' % (que, revertir))
        print('  Despues, volve a correr este comando con la respuesta nueva.')
        return 1
    if not os.path.isdir(os.path.join(RAIZ, 'cerebro-digital')):
        print('SIN DATOS: no encuentro cerebro-digital/ al lado de bin/. Corre esto parado en la raiz del template.')
        return 2
    if a.desatendido:
        # Antes de tocar nada: que haya donde firmar, y que el proyecto no haya quedado en modo equipo (DEC-006).
        cands = [c for c in (os.path.join(RAIZ, RUTA_MODULO, 'arquitectura', 'decisiones.md'),
                             os.path.join(RAIZ, 'cerebro-digital', a.modulo, 'arquitectura', 'decisiones.md')) if os.path.isfile(c)]
        textos = [leer(c)[0] or '' for c in cands]
        if any(re.search(r'Confirmado al instanciar \([^)]*\): modo equipo', t) for t in textos):
            print('ERROR: DEC-006 dice que este proyecto es de modo equipo: DEC-005 no se firma con --desatendido.')
            return 1
        if not any(re.search(MARCA_SIN_FIRMA, t) or FIRMADA in t for t in textos):
            print('ERROR: --desatendido y no encontre DEC-005 sin firmar en decisiones.md (ni en modulo-ejemplo/ ni en %s/): no se toco nada.' % a.modulo)
            return 1

    modo = ' (dry-run: no se toca nada)' if a.dry_run else ''
    print('Instanciando el template en %s%s' % (RAIZ, modo))

    # 1. placeholders
    pares = [('{{PROYECTO}}', a.proyecto), ('{{PRODUCTO}}', a.producto), ('{{ORGANIZACION}}', a.organizacion)]
    if a.tablero == 'azure':
        # M-077: solo con Azure; con otro tablero (o sin asignar) quedan como placeholders, nunca con un destino falso
        pares += pares_azure(a.azure_org.strip(), a.azure_proyecto.strip(), a.azure_team.strip())
    n = reemplazar_en_todo(pares, a.dry_run)
    print('[1/4] placeholders reemplazados en %d archivo(s)' % n)

    # 2. modulo
    ya_instanciado = False
    origen = os.path.join(RAIZ, RUTA_MODULO)
    destino = os.path.join(RAIZ, 'cerebro-digital', a.modulo)
    if os.path.isdir(origen):
        if os.path.isdir(destino):
            print('ERROR: ya existe cerebro-digital/%s y tambien modulo-ejemplo/: resolvelo a mano.' % a.modulo)
            return 1
        print('[2/4] cerebro-digital/%s -> cerebro-digital/%s' % (MODULO_PLACEHOLDER, a.modulo))
        if not a.dry_run:
            os.rename(origen, destino)
    elif os.path.isdir(destino):
        ya_instanciado = True
        print('[2/4] la carpeta del modulo ya se llama %s (ya instanciado)' % a.modulo)
    else:
        print('[2/4] SIN DATOS: no existe ni modulo-ejemplo/ ni %s/ dentro de cerebro-digital/' % a.modulo)
    n = reemplazar_en_todo([(MODULO_PLACEHOLDER, a.modulo)], a.dry_run)
    print('      token "%s" reemplazado en %d archivo(s)' % (MODULO_PLACEHOLDER, n))

    # 2-ter. modo de trabajo (DEC-006) y, si se dijo, el stack (DEC-003)
    dec = os.path.join(RAIZ, 'cerebro-digital', a.modulo, 'arquitectura', 'decisiones.md')
    fijados = 0
    estado_dec005 = None
    if os.path.isfile(dec):
        texto, bom = leer(dec)
        marca = '<se fija al instanciar>'
        if marca in texto:
            # \r?\n: en un clon con core.autocrlf=true el archivo tiene CRLF y un literal con \n no lo encontraba
            texto = re.sub(r'\*\*Se fija al instanciar\*\* con `bin/instanciar\.py --modo solo\|equipo --tablero local\|azure(?:\|gitlab)?` y queda\r?\nescrito acá\. '
                           + chr(0x26a0) + ' ' + re.escape(marca),
                           lambda m: linea_estado(datetime.date.today().isoformat(), a.modo,
                                                  '' if tablero == 'sin asignar' else tablero, autor), texto, count=1)
            texto = texto.replace(marca, 'modo %s, tablero %s' % (a.modo, tablero))
        sin_firma = re.search(MARCA_SIN_FIRMA, texto)
        if a.desatendido and sin_firma:
            hoy_firma = datetime.date.today().isoformat()
            texto = texto.replace(sin_firma.group(0), FIRMADA + '%s, firmado por %s).**' % (hoy_firma, autor), 1)
            # cambiar la decision es cambiarla con su footer
            texto = re.sub(r'_Últ\. modif\.: [0-9-]+ — sale sin firmar del template \(M-027\)\.',
                           lambda m: '_Últ. modif.: %s — @%s — firmada para el modo solo al instanciar.' % (hoy_firma, autor), texto, count=1)
        firmada = FIRMADA in texto
        if a.desatendido and not firmada:
            print('ERROR: se pidio --desatendido y DEC-005 no quedo firmada (no encontre su marca "Sin firmar" en %s).' % dec)
            return 1
        estado_dec005 = 'firmada' if firmada else 'sin firmar: todo se pregunta'
        stack = (('Lenguaje y framework del back', a.stack_back), ('Lenguaje y framework del front', a.stack_front),
                 ('Motor de base de datos y versión mínima soportada', a.stack_base), ('Herramienta de build y runner de tests del back', a.stack_build),
                 ('Tipo de aplicación (web, Electron, escritorio con webview, escritorio nativo, móvil, línea de comandos, API) y el motor de pruebas de punta a punta que le corresponde (Playwright, WebDriver, Appium o Maestro, proceso, HTTP), con el atributo de identificación estable (`data-testid` o `automation-id`)', a.stack_e2e))
        fijados = 0
        for tema, valor in stack:
            if valor.strip():
                fila_vieja = '| %s | — | ⚠ a definir |' % tema
                if fila_vieja in texto:
                    texto = texto.replace(fila_vieja, '| %s | %s | Confirmado al instanciar (%s) |' % (tema, valor.strip(), datetime.date.today().isoformat()), 1)
                    fijados += 1
        if fijados:
            # \r?\n: con core.autocrlf=true el archivo tiene CRLF y un literal con \n no lo encontraba
            texto = re.sub(r'\*\*Estado:\*\* ⚠ \*\*A definir por el equipo\.\*\* Hasta que exista, toda skill que dependa del stack\r?\nreporta `SIN DATOS` en lo que no pueda verificar\.',
                           lambda m: '**Estado:** **Confirmado al instanciar** para los temas marcados abajo; el resto ⚠ a definir antes de la primera Tarea que lo necesite (hasta entonces reporta `SIN DATOS`).', texto, count=1)
        if not a.dry_run:
            escribir(dec, texto, bom)
    # 2-quater. las guias del stack: la fila del stack y el comando de la suite, si se dijeron
    MET = os.path.join(RAIZ, 'cerebro-digital', 'configuracion-ia', 'skills', 'desarrollo', 'references', 'metodo')
    for guia, fila_vieja, valor, cmd_viejo, cmd in (
            ('tdd-stack-back.md', '| Lenguaje y framework | `<completar: lenguaje + framework del back>` |', a.stack_back, '<completar: comando que corre la suite completa>        # la que vale para el verde', a.comando_tests_back),
            ('tdd-stack-front.md', '| Framework de interfaz | `<completar: framework del front>` |', a.stack_front, '<completar: comando que corre la suite completa>          # la que vale para el verde', a.comando_tests_front)):
        p = os.path.join(MET, guia)
        if not os.path.isfile(p):
            continue
        texto, bom = leer(p)
        if valor.strip():
            texto = texto.replace(fila_vieja, fila_vieja.split('|')[0] + '|' + fila_vieja.split('|')[1] + '| %s (fijado al instanciar) |' % valor.strip(), 1)
        if cmd.strip():
            texto = texto.replace(cmd_viejo, cmd.strip() + '   # la suite completa, la que vale para el verde', 1)
        if (valor.strip() or cmd.strip()) and not a.dry_run:
            escribir(p, texto, bom)
        print('[2-quater] %s: %s' % (guia, ', '.join(x for x in (('stack' if valor.strip() else ''), ('comando de tests' if cmd.strip() else '')) if x) or 'sin cambios (queda en plantilla)'))
    # 2-quinquies. forma, repos, pipeline e infraestructura (M-083): solo lo que se dijo, nunca inferido
    if a.forma or a.repos or a.pipeline or a.infra:
        mod_dir = os.path.join(RAIZ, 'cerebro-digital', a.modulo)
        if not os.path.isdir(mod_dir) and a.dry_run:
            mod_dir = origen
        hecho = aplicar_respuestas(a, mod_dir, tablero, datetime.date.today().isoformat(), a.dry_run)
        print('[2-quinquies] forma %s, repos %s, pipeline %s, infra %s -> %s' % (
            a.forma or '(sin decir)', a.repos or '(sin decir)', a.pipeline or '(sin decir)', a.infra or '(sin decir)',
            ', '.join(hecho) or 'sin cambios (ya estaba escrito)'))
    if estado_dec005 is None:
        # El modulo todavia no existe (dry-run de un template nuevo) o no tiene decisiones.md: no se miro nada.
        if a.desatendido and not a.dry_run:
            print('ERROR: se pidio --desatendido y no encontre %s para firmar DEC-005.' % dec)
            return 1
        estado_dec005 = ('se firmaria' if a.desatendido else 'quedaria sin firmar') + ' (dry-run: no se leyo decisiones.md)' \
            if a.dry_run else 'SIN DATOS: no encontre decisiones.md'
    print('[2-ter] modo %s, tablero %s, autor %s -> DEC-006; DEC-005 (modo desatendido) %s%s' % (a.modo, tablero, autor, estado_dec005,
          ('; DEC-003: %d tema(s) del stack fijados' % fijados) if fijados else '; DEC-003 (el stack) queda a definir'))

    # 2-bis. last_updated: la fecha de instanciacion, no la del template (ni la de una corrida posterior)
    hoy = datetime.date.today().isoformat()
    fechados = 0
    for ruta in ([] if ya_instanciado else archivos_de_texto()):
        if not ruta.endswith('.md') or any(ruta.endswith(x) for x in EXCLUIR):
            continue
        texto, bom = leer(ruta)
        nuevo = re.sub(r'^last_updated:[^\r\n]*(?=\r?$)', 'last_updated: ' + hoy, texto, count=1, flags=re.M)
        if nuevo != texto:
            fechados += 1
            if not a.dry_run:
                escribir(ruta, nuevo, bom)
    print('[2-bis] last_updated: salteado (ya instanciado: queda la fecha de la instanciacion)' if ya_instanciado
          else '[2-bis] last_updated fijado a %s en %d archivo(s)' % (hoy, fechados))

    # 3. espejos
    espejos_fallidos = []
    if a.sin_espejos or ya_instanciado:
        print('[3/4] espejos: salteado (%s)' % ('--sin-espejos' if a.sin_espejos else 'ya instanciado: bin/sync-skills.* los regenera'))
    else:
        print('[3/4] regenerando espejos')
        espejos_fallidos = regenerar_espejos(a.dry_run)

    # 4. que sigue (si lo llama arrancar-proyecto.py, la lista es la suya: una sola, sacada de los archivos)
    if a.sin_que_sigue:
        print('[4/4] listo (modo %s, tablero %s). Lo que falta: python -I bin/arrancar-proyecto.py --que-falta' % (a.modo, tablero))
        if espejos_fallidos:
            print('SIN DATOS -- no se regeneraron los espejos %s (arriba, por que). Corre  bin/sync-skills.sh  y  '
                  'bin/sync-agents.sh  (o .ps1) cuando nada los tenga abiertos.' % ', '.join(espejos_fallidos))
            return 2
        return 0
    print('[4/4] listo (modo %s, tablero %s). Lo que sigue, a mano (nada de esto se inventa):' % (a.modo, tablero))
    if tablero == 'local':
        print('  - el tablero es cerebro-digital/%s/backlog/ (bin/tablero-local.py); el toolkit de Azure queda disponible por si se cambia' % a.modulo)
    elif tablero.startswith('gitlab'):
        print('  - tablero GitLab Issues: completar el destino autorizado de arquitectura/gitlab.md y el mapeo de arquitectura/gitlab-tablero.md')
    elif tablero.split()[0] in ('jira', 'otro'):
        print('  - tablero %s por MCP: completar su columna en la tabla de herramientas por funcion (integracion-azure-mcp/00-index.md) y el guard en tablero-autorizado.md' % tablero)
    elif tablero == 'sin asignar':
        print('  - tablero SIN ASIGNAR: nada se escribe en ningun tablero (tampoco el local) hasta  python -I bin/asignar-tablero.py --tablero local|azure|gitlab|jira|otro  (vista previa; escribe con --confirmado)')
    print('  - git init (o clonar el remoto vacio) y  python -I bin/instalar.py  (hook, agentes, espejos, spec de skills)')
    print('  - cerebro-digital/contexto.md y fuentes.md')
    print('  - tablero/conocimiento/contexto-proyecto.md (slices, etiquetas, proceso)')
    print('  - cerebro-digital/%s/arquitectura/decisiones.md: confirmar DEC-002 y tomar DEC-003 (el stack)' % a.modulo)
    print('  - cerebro-digital/%s/arquitectura/esqueleto-proyectos.md (incluida la convencion C8)' % a.modulo)
    print('  - skill desarrollo: references/metodo/tdd-stack-back.md y tdd-stack-front.md')
    print('  - back/README.md y front/README.md: tabla Stack')
    print('  - diseno/diseno-sistema.md, entregables/disenos/logo.png')
    print('  - MCP por maquina: integracion-azure-mcp/ e integracion-gitlab-mcp/ (nunca el token en un archivo)')
    print('  - que falta y que etapa frena, sacado de los archivos:  python -I bin/arrancar-proyecto.py --que-falta')
    print('Detalle: COMO-USAR-ESTE-TEMPLATE.md')
    if espejos_fallidos:
        # lo demas quedo instanciado; sin los espejos, las herramientas leen las skills viejas: no se sigue como si nada
        print('SIN DATOS -- no se regeneraron los espejos %s (arriba, por que). Corre  bin/sync-skills.sh  y  '
              'bin/sync-agents.sh  (o .ps1) cuando nada los tenga abiertos.' % ', '.join(espejos_fallidos))
        return 2
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(2)
