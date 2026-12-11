#!/usr/bin/env python3
"""Prueba de bin/instalar.py sobre un repositorio del Cerebro de mentira, en una carpeta temporal.
Se corre:  python -B bin/probar-instalar.py   -> OK o FALLA, con el detalle de cada caso.
Necesita git en el PATH (si no hay, los casos que lo usan se marcan SIN DATOS y la prueba falla)."""

import importlib.util
import os
import shutil
import subprocess
import sys
import tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
ESPERADOS = []


def caso(nombre, ok, detalle=''):
    ESPERADOS.append((nombre, ok, detalle))
    print('  %s %s%s' % ('ok  ' if ok else 'FALLA', nombre, ('  -- ' + detalle) if (detalle and not ok) else ''))


def escribir(raiz, rel, texto):
    p = os.path.join(raiz, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8', newline='\n') as h:
        h.write(texto)


def git(raiz, *args):
    r = subprocess.run(['git', '-C', raiz] + list(args), capture_output=True, text=True, encoding='utf-8', errors='replace')
    return r.returncode, (r.stdout or '').strip()


def instalar(raiz, *args):
    r = subprocess.run([sys.executable, '-I', os.path.join(raiz, 'bin', 'instalar.py')] + list(args),
                       capture_output=True, text=True, encoding='utf-8', errors='replace')
    return r.returncode, r.stdout + r.stderr


def armar(raiz):
    skill = '---\nname: una-skill\ndescription: Hace algo. Usar cuando se pida.\n---\n\n# Una skill\n'
    for base in ('cerebro-digital/configuracion-ia/skills', '.agents/skills', '.claude/skills'):
        escribir(raiz, base + '/una-skill/SKILL.md', skill)
    escribir(raiz, 'cerebro-digital/configuracion-ia/agentes/un-agente.md', '---\nname: un-agente\n---\nAgente.\n')
    escribir(raiz, '.githooks/pre-commit', '#!/usr/bin/env bash\nexit 0\n')
    escribir(raiz, 'AGENTS.md', '# Proyecto\n\n**1 habilidades**\n')   # el conteo lo cuenta verificar-skills
    os.makedirs(os.path.join(raiz, 'bin'))
    # verificar-skills carga puerta-skills (la Puerta) y verificar-reglas-divididas (el nucleo, M-111) de su misma carpeta:
    # sin ellos, esa parte es SIN DATOS
    for f in ('instalar.py', 'verificar-skills.py', 'puerta-skills.py', 'verificar-reglas-divididas.py', 'sync-espejos.py'):
        shutil.copy(os.path.join(AQUI, f), os.path.join(raiz, 'bin', f))
    # instalar.py arma el entorno del npx de terceros con bin/auditoria/secretos.py (M-114)
    shutil.copytree(os.path.join(AQUI, 'auditoria'), os.path.join(raiz, 'bin', 'auditoria'),
                    ignore=shutil.ignore_patterns('__pycache__'))


def main():
    print('== instalar')
    tmp = tempfile.mkdtemp(prefix='probar-instalar-')
    armar(tmp)
    rc, out = git(tmp, 'init', '-q')
    if rc != 0:
        caso('git disponible', False, 'sin git no se puede probar el instalador')
    else:
        rc, out = instalar(tmp)
        caso('repo sano: OK (0)', rc == 0 and 'OK --' in out, out[-400:])
        rc2, hooks = git(tmp, 'config', '--get', 'core.hooksPath')
        caso('deja el hook activo', hooks == '.githooks', hooks)
        caso('materializa los espejos de agentes', os.path.isfile(os.path.join(tmp, '.claude', 'agents', 'un-agente.md')) and os.path.isfile(os.path.join(tmp, '.agents', 'agents', 'un-agente.md')))
        caso('avisa que no esta instanciado solo si hay placeholders', 'todavia tiene placeholders' not in out)

        escribir(tmp, '.claude/skills/una-skill/SKILL.md', '---\nname: una-skill\ndescription: Otra cosa.\n---\n')
        rc, out = instalar(tmp)
        caso('espejo desincronizado: HALLAZGO (1) y pide sync-skills', rc == 1 and 'sync-skills' in out, out[-400:])

        escribir(tmp, '.claude/skills/una-skill/SKILL.md', '---\nname: una-skill\ndescription: Hace algo. Usar cuando se pida.\n---\n\n# Una skill\n')
        escribir(tmp, 'cerebro-digital/configuracion-ia/skills/una-skill/SKILL.md', '---\nname: una-skill\ndescription: Hace algo. Usar cuando se pida.\n---\n\n# Una skill\n')
        escribir(tmp, 'AGENTS.md', '# {{PROYECTO}}\n\n**1 habilidades**\n')
        rc, out = instalar(tmp)
        caso('placeholders sin instanciar: aviso, no frena', rc == 0 and 'placeholders' in out, out[-400:])

        shutil.rmtree(os.path.join(tmp, '.claude', 'agents'))
        rc, out = instalar(tmp, '--dry-run')
        caso('dry-run no materializa los agentes', rc == 0 and not os.path.isdir(os.path.join(tmp, '.claude', 'agents')), out[-300:])

        # M-084: Archify no viaja en el template; --con-archify la instala global con npx (en dry-run, solo lo anuncia)
        rc, out = instalar(tmp, '--dry-run', '--con-archify')
        caso('--con-archify en dry-run: anuncia la instalacion global con npx (o pide Node si no hay npx)',
             ('npx -y skills@1.10.0 add tt-a1i/archify -g -a claude-code -y --copy' in out and rc == 0) or ('no encuentro npx' in out and rc == 1), out[-300:])
        caso('--con-archify no deja una copia de Archify en el repo', not os.path.isdir(os.path.join(tmp, 'cerebro-digital', 'configuracion-ia', 'skills', 'archify')))
        rc, out = instalar(tmp, '--help')
        caso('el help de --con-archify dice que no viaja en el template', 'no viaja en el template' in out, out[-300:])

        # M-095: Modern Web Guidance, a pedido y por maquina, con la version FIJADA (nunca @latest) y Node 22+
        caso('el help de --con-modern-web dice que no viaja en el template', '--con-modern-web' in out and ' '.join(out.split()).count('no viaja en el template') >= 2, out[-400:])
        rc, out = instalar(tmp, '--dry-run', '--con-modern-web')
        fijado = ('npx -y skills@1.10.0 add https://github.com/GoogleChrome/modern-web-guidance/tree/v1.0.3/skills/modern-web-guidance '
                  '-g -a claude-code -y --copy')
        caso('--con-modern-web en dry-run: anuncia el comando con la version fijada (o pide Node 22+)',
             (fijado in out and rc == 0) or ('Node 22' in out and rc == 1), out[-400:])
        caso('--con-modern-web nunca usa @latest', '@latest' not in out, out[-400:])
        caso('--con-modern-web no deja una copia en el repo', not os.path.isdir(os.path.join(tmp, 'cerebro-digital', 'configuracion-ia', 'skills', 'modern-web-guidance')))
        spec = importlib.util.spec_from_file_location('instalar_mod', os.path.join(tmp, 'bin', 'instalar.py'))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        # Auditoria M-095: solo Claude Code (-a claude-code), CLI skills fijado, npx resuelto con which (Windows: npx.cmd)
        # y telemetria apagada en el entorno del proceso
        for nombre, cmd in (('modern-web', mod.comando_modern_web()), ('archify', mod.comando_archify())):
            caso('%s: skills@1.10.0 fijado y -a claude-code' % nombre,
                 cmd[:3] == ['npx', '-y', 'skills@1.10.0'] and cmd[cmd.index('-a') + 1] == 'claude-code', str(cmd))
        visto = {}

        class R(object):
            returncode, stdout = 0, 'ok'

        def run_falso(args, **kw):
            visto['args'], visto['env'] = args, kw.get('env') or {}
            return R()
        which_real, run_real = mod.shutil.which, mod.subprocess.run
        mod.shutil.which = lambda n: r'C:\nodejs\npx.cmd' if n == 'npx' else None
        mod.subprocess.run = run_falso
        guardado_env = dict(os.environ)
        os.environ['GITLAB_TOKEN'] = 'glpat-de-mentira-1234567890'
        os.environ['NPM_TOKEN'] = 'npm-de-mentira-1234567890'
        try:
            mod.sh(*mod.comando_modern_web(), terceros=True)
        finally:
            os.environ.clear()
            os.environ.update(guardado_env)
            mod.shutil.which, mod.subprocess.run = which_real, run_real
        caso('sh resuelve npx con shutil.which (npx.cmd en Windows)', visto.get('args', [''])[0] == r'C:\nodejs\npx.cmd', str(visto.get('args')))
        caso('sh apaga la telemetria (DISABLE_TELEMETRY y DO_NOT_TRACK en 1)',
             visto.get('env', {}).get('DISABLE_TELEMETRY') == '1' and visto.get('env', {}).get('DO_NOT_TRACK') == '1')
        caso('si el npx falla, el arreglo dice que la credencial de npm va en el .npmrc del usuario (M-114)',
             '.npmrc' in mod.NOTA_NPX and 'secreto' in mod.NOTA_NPX)
        caso('el npx de terceros no recibe los tokens de quien instala, y si el PATH (M-114)',
             'GITLAB_TOKEN' not in visto.get('env', {}) and 'NPM_TOKEN' not in visto.get('env', {})
             and any(k.upper() == 'PATH' for k in visto.get('env', {})), sorted(visto.get('env', {}))[:20])
        caso('Node 22 o mas: alcanza; Node 20 o ilegible: no', mod.node_alcanza('v22.0.0') and mod.node_alcanza('v24.19.0\n')
             and not mod.node_alcanza('v20.11.1') and not mod.node_alcanza(''))

        verificador = os.path.join(tmp, 'bin', 'verificar-skills.py')
        shutil.copy(verificador, verificador + '.bak')
        escribir(tmp, 'bin/verificar-skills.py', 'import sys\nprint("SIN DATOS -- error del script: algo exploto")\nsys.exit(2)\n')
        rc, out = instalar(tmp, '--dry-run')
        caso('verificar-skills en SIN DATOS (exploto): HALLAZGO, no un aviso que deja decir OK', rc == 1 and 'SIN DATOS' in out, out[-300:])
        shutil.move(verificador + '.bak', verificador)

    vacio = tempfile.mkdtemp(prefix='probar-instalar-vacio-')
    os.makedirs(os.path.join(vacio, 'bin'))
    shutil.copy(os.path.join(AQUI, 'instalar.py'), os.path.join(vacio, 'bin', 'instalar.py'))
    rc, out = instalar(vacio)
    caso('sin cerebro-digital: SIN DATOS (2)', rc == 2)

    for d in (tmp, vacio):
        shutil.rmtree(d, ignore_errors=True)
    fallas = [n for n, ok, _ in ESPERADOS if not ok]
    print()
    print('%s -- %d de %d casos dieron lo esperado.' % ('OK' if not fallas else 'FALLA', len(ESPERADOS) - len(fallas), len(ESPERADOS)))
    return 1 if fallas else 0


if __name__ == '__main__':
    sys.exit(main())
