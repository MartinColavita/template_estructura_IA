#!/usr/bin/env python3
"""Prueba de bin/metricas-dora.py sobre un repositorio git TEMPORAL con fechas fijas y archivos de despliegues e
incidentes plantados.
Se corre:  python -B bin/probar-metricas-dora.py   -> OK o FALLA, con el detalle de cada caso.
Necesita git en el PATH para los casos con repositorio (si no esta, esos casos se saltean y se dice).

El escenario (ambiente Produccion, ventana 2026-10-01 a 2026-10-31, 31 dias):
  commits  c0 09-20 10:00   c1 10-01 10:00   c2 10-02 10:00   c3 10-05 10:00   c4 10-10 10:00   c5 11-20 10:00
  d0 09-21 10:00 c0 exito     (antes de la ventana: la base, no se cuenta)
  d1 10-03 10:00 c2 exito     -> c1 (2 dias), c2 (1 dia)
  d2 10-06 10:00 c3 falla     -> c3 (1 dia)
  d3 10-06 12:00 c2 exito     (vuelta atras: ningun commit nuevo; recupera d2 en 2 horas)
  d4 10-12 10:00 c4 exito     -> c3 (7 dias: d2 fallo, asi que recien llega bien aca), c4 (2 dias)
  d5 10-15 10:00 c4 cancelado (no cuenta)
  Prueba 10-04 c3 exito, Prueba 11-05 c4 exito (otro ambiente: no cuenta; el archivo cubre del 09-21 al 11-05)
Esperado: 4 despliegues (0.9 por semana, medio); mediana de entrega de [2, 1, 7, 2] = 2.0 dias (alto); fallas 1 de
4 = 25% (medio); recuperacion 2 horas desde los despliegues (alto), o con incidentes [3 h, 48 h] mediana 25.5 h
(medio).
"""

import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _prueba  # noqa: E402  -- M-085: el primer caso lanza `python -I`; el resto corre en este proceso

AQUI = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(AQUI, 'metricas-dora.py')
ESPERADOS = []
VENTANA = ['--desde', '2026-10-01', '--hasta', '2026-10-31', '--ambiente', 'Produccion']


def caso(nombre, ok, detalle=''):
    ESPERADOS.append((nombre, bool(ok), detalle))
    print('  %s %s%s' % ('ok  ' if ok else 'FALLA', nombre, ('  -- ' + str(detalle)) if (detalle and not ok) else ''))


def correr(*args):
    rc, o, e = _prueba.lanzar(SCRIPT, args, env=None)
    return rc, o + e


def escribir(ruta, texto):
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    with open(ruta, 'wb') as h:
        h.write(texto.encode('utf-8'))
    return ruta


def sh(cwd, *cmd, env=None):
    r = subprocess.run(list(cmd), cwd=cwd, capture_output=True, text=True, encoding='utf-8', errors='replace', env=env)
    return r.returncode, r.stdout + r.stderr


def commit(repo, nombre, fecha):
    """Un commit con fecha de autor y de commit fijas; devuelve su sha."""
    escribir(os.path.join(repo, 'src', nombre + '.txt'), nombre + '\n')
    env = dict(os.environ, GIT_AUTHOR_DATE=fecha, GIT_COMMITTER_DATE=fecha)
    sh(repo, 'git', 'add', '-A')
    rc, out = sh(repo, 'git', 'commit', '-q', '-m', nombre, env=env)
    assert rc == 0, out
    return sh(repo, 'git', 'rev-parse', 'HEAD')[1].strip()


def linea(out, metrica):
    for l in out.splitlines():
        if l.strip().startswith(metrica):
            return l
    return ''


def csv_despliegues(filas):
    return 'fecha,ambiente,sha,resultado\n' + ''.join('%s,%s,%s,%s\n' % f for f in filas)


def main():
    print('== metricas-dora')
    tmp = tempfile.mkdtemp(prefix='probar-dora-')

    # ---- la clasificacion en bandas, como funcion (las cotas documentadas)
    try:
        spec = importlib.util.spec_from_file_location('metricas_dora_prueba', SCRIPT)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        banda = mod.banda
    except Exception as e:  # noqa: BLE001 -- sin el script, los casos fallan y no explotan
        mod, banda = None, None
        caso('el script carga como modulo', False, e)
    if banda:
        caso('frecuencia: mas de 1 por semana es alto; 1 por semana justo, medio', banda('frecuencia', 1.01) == 'alto'
             and banda('frecuencia', 1.0) == 'medio', (banda('frecuencia', 1.01), banda('frecuencia', 1.0)))
        caso('frecuencia: menos de 1 por mes (7/30 por semana) es bajo', banda('frecuencia', 7.0 / 30) == 'medio'
             and banda('frecuencia', 0.2) == 'bajo', (banda('frecuencia', 7.0 / 30), banda('frecuencia', 0.2)))
        caso('entrega: menos de 7 dias alto, de 7 a 30 medio, mas bajo (en horas)',
             [banda('entrega', h) for h in (167, 168, 720, 721)] == ['alto', 'medio', 'medio', 'bajo'],
             [banda('entrega', h) for h in (167, 168, 720, 721)])
        caso('fallas: hasta 15% alto, hasta 30% medio, mas bajo',
             [banda('fallas', p) for p in (0.15, 0.16, 0.30, 0.31)] == ['alto', 'medio', 'medio', 'bajo'],
             [banda('fallas', p) for p in (0.15, 0.16, 0.30, 0.31)])
        caso('recuperacion: menos de 1 dia alto, hasta 7 dias medio, mas bajo (en horas)',
             [banda('recuperacion', h) for h in (23.9, 24, 168, 169)] == ['alto', 'medio', 'medio', 'bajo'],
             [banda('recuperacion', h) for h in (23.9, 24, 168, 169)])

    # ---- lo que falta para empezar
    rc, out = correr('--desde', '2026-10-01', '--hasta', '2026-10-31')
    caso('sin --ambiente: SIN DATOS (2)', rc == 2 and 'SIN DATOS' in out and '--ambiente' in out, out[:300])
    rc, out = correr('--ambiente', 'Produccion', '--desde', '2026-10-31', '--hasta', '2026-10-01')
    caso('--desde despues de --hasta: SIN DATOS (2), no mide una ventana al reves', rc == 2 and 'SIN DATOS' in out, out[:300])
    rc, out = correr(*VENTANA)
    caso('sin --despliegues ni --incidentes: SIN DATOS (2), nunca OK', rc == 2 and out.startswith('METRICAS DORA -- SIN DATOS'),
         out[:400])
    caso('sin --despliegues: la frecuencia es SIN DATOS y dice que no se infiere de tags',
         'SIN DATOS' in linea(out, 'Frecuencia') and 'tags' in out, out[:600])
    caso('el reporte termina con lo que no mira', 'Lo que este script NO mira:' in (out.strip().splitlines() or [''])[-1],
         out[-300:])
    rc, out = correr('--despliegues', os.path.join(tmp, 'no-existe.csv'), *VENTANA)
    caso('un archivo de despliegues que no existe: SIN DATOS (2)', rc == 2 and 'SIN DATOS' in linea(out, 'Frecuencia'), out[:400])
    falta_col = escribir(os.path.join(tmp, 'falta-col.csv'), 'fecha,ambiente,resultado\n2026-10-03T10:00:00Z,Produccion,exito\n')
    rc, out = correr('--despliegues', falta_col, *VENTANA)
    caso('al archivo le falta la columna sha: SIN DATOS (2) y la nombra', rc == 2 and 'sha' in out, out[:400])

    if shutil.which('git') is None:
        print('  (sin git en el PATH: se saltean los casos con repositorio)')
    else:
        repo = os.path.join(tmp, 'app')
        os.makedirs(repo)
        sh(repo, 'git', 'init', '-q', '-b', 'develop')
        sh(repo, 'git', 'config', 'user.name', 'Prueba')
        sh(repo, 'git', 'config', 'user.email', 'prueba@example.com')
        c0 = commit(repo, 'c0', '2026-09-20T10:00:00+00:00')
        c1 = commit(repo, 'c1', '2026-10-01T10:00:00+00:00')
        c2 = commit(repo, 'c2', '2026-10-02T10:00:00+00:00')
        c3 = commit(repo, 'c3', '2026-10-05T10:00:00+00:00')
        c4 = commit(repo, 'c4', '2026-10-10T10:00:00+00:00')
        c5 = commit(repo, 'c5', '2026-11-20T10:00:00+00:00')
        assert c1 and c5
        filas = [('2026-09-21T10:00:00Z', 'Produccion', c0, 'exito'),
                 ('2026-10-03T10:00:00Z', 'Produccion', c2, 'exito'),
                 ('2026-10-04T10:00:00Z', 'Prueba', c3, 'exito'),
                 ('2026-10-06T10:00:00Z', 'Produccion', c3, 'falla'),
                 ('2026-10-06T12:00:00Z', 'Produccion', c2, 'exito'),
                 ('2026-10-12T10:00:00Z', 'Produccion', c4[:10], 'exito'),
                 ('2026-10-15T10:00:00Z', 'Produccion', c4, 'cancelado'),
                 ('2026-11-05T10:00:00Z', 'Prueba', c4, 'exito')]
        desp = escribir(os.path.join(tmp, 'despliegues.csv'), csv_despliegues(filas))
        inc = escribir(os.path.join(tmp, 'incidentes.csv'),
                       'inicio,fin,ambiente,sha\n2026-10-06T10:30:00Z,2026-10-06T13:30:00Z,Produccion,\n'
                       '2026-10-20T00:00:00Z,2026-10-22T00:00:00Z,,\n'
                       '2026-10-25T00:00:00Z,2026-10-25T01:00:00Z,Prueba,\n')

        # ---- camino feliz
        rc, out = correr('--repo', repo, '--despliegues', desp, *VENTANA)
        caso('camino feliz (despliegues + repo): sale 0 (OK)', rc == 0 and out.startswith('METRICAS DORA -- OK'), out[:900])
        caso('frecuencia: 4 despliegues (no cuenta el cancelado, el de Prueba ni el de antes de la ventana), medio',
             ' 4 despliegues' in linea(out, 'Frecuencia') and 'medio' in linea(out, 'Frecuencia'), linea(out, 'Frecuencia'))
        caso('frecuencia por semana: 0.9', '0.9 por semana' in linea(out, 'Frecuencia'), linea(out, 'Frecuencia'))
        caso('entrega: mediana 2.0 dias sobre 4 commits (cada uno una vez, en su primer despliegue exito), alto',
             '2.0 dias' in linea(out, 'Tiempo de entrega') and '4 commits' in linea(out, 'Tiempo de entrega')
             and 'alto' in linea(out, 'Tiempo de entrega'), linea(out, 'Tiempo de entrega'))
        caso('tasa de fallas: 1 de 4 = 25%, medio', '25%' in linea(out, 'Tasa de fallas') and '1 de 4' in linea(out, 'Tasa de fallas')
             and 'medio' in linea(out, 'Tasa de fallas'), linea(out, 'Tasa de fallas'))
        caso('recuperacion sin incidentes: de la falla a la vuelta atras, 2 horas, alto, y dice la fuente',
             '2.0 horas' in linea(out, 'Tiempo de recuperacion') and 'alto' in linea(out, 'Tiempo de recuperacion')
             and 'despliegues' in linea(out, 'Tiempo de recuperacion'), linea(out, 'Tiempo de recuperacion'))
        caso('el reporte nombra de donde salen las cotas de las bandas', 'DORA' in out and '2022' in out, out[-900:])

        rc, out = correr('--repo', repo, '--despliegues', desp, '--incidentes', inc, *VENTANA)
        caso('con incidentes: la recuperacion sale de ellos (mediana de 3 h y 48 h = 25.5 h), medio; el de Prueba no cuenta',
             rc == 0 and '25.5 horas' in linea(out, 'Tiempo de recuperacion') and 'medio' in linea(out, 'Tiempo de recuperacion')
             and 'incidentes' in linea(out, 'Tiempo de recuperacion'), linea(out, 'Tiempo de recuperacion') or out[:600])

        inc_sha = escribir(os.path.join(tmp, 'incidentes-sha.csv'),
                           'inicio,fin,ambiente,sha\n2026-10-13T00:00:00Z,2026-10-13T02:00:00Z,Produccion,%s\n' % c4)
        rc, out = correr('--repo', repo, '--despliegues', desp, '--incidentes', inc_sha, *VENTANA)
        caso('un incidente que nombra el sha de un despliegue lo cuenta como falla de cambio: 2 de 4 = 50%, bajo',
             '50%' in linea(out, 'Tasa de fallas') and 'bajo' in linea(out, 'Tasa de fallas'), linea(out, 'Tasa de fallas'))

        rc, out = correr('--repo', repo, '--despliegues', desp, '--json', *VENTANA)
        try:
            j = json.loads(out)
        except ValueError:
            j = {}
        metricas = dict((m.get('metrica'), m) for m in j.get('metricas', []))
        caso('--json: estado, ventana, las cuatro metricas con su banda, y lo que no mira',
             rc == 0 and j.get('estado') == 'OK' and set(metricas) == {'frecuencia', 'entrega', 'fallas', 'recuperacion'}
             and metricas.get('fallas', {}).get('banda') == 'medio' and j.get('ventana', {}).get('dias') == 31
             and j.get('no_mira'), out[:500])
        caso('--json: sale en ASCII puro', bool(j) and all(ord(ch) < 128 for ch in out))

        desp_json = escribir(os.path.join(tmp, 'despliegues.json'), json.dumps(
            {'despliegues': [dict(zip(('fecha', 'ambiente', 'sha', 'resultado'), f)) for f in filas]}))
        rc, out = correr('--repo', repo, '--despliegues', desp_json, *VENTANA)
        caso('el mismo archivo en JSON da los mismos numeros', rc == 0 and '2.0 dias' in linea(out, 'Tiempo de entrega')
             and '25%' in linea(out, 'Tasa de fallas'), out[:600])

        # ---- sin repositorio: lo que necesita git es SIN DATOS
        rc, out = correr('--despliegues', desp, *VENTANA)
        caso('sin --repo: el tiempo de entrega es SIN DATOS y el total sale 2, nunca 0',
             rc == 2 and 'SIN DATOS' in linea(out, 'Tiempo de entrega') and 'MEDIDA' in linea(out, 'Frecuencia'), out[:700])

        # ---- el ambiente se compara exacto
        rc, out = correr('--repo', repo, '--despliegues', desp, '--desde', '2026-10-01', '--hasta', '2026-10-31',
                         '--ambiente', 'produccion')
        caso('un ambiente con otra mayuscula no es el mismo: SIN DATOS (2) y dice como figura',
             rc == 2 and '"Produccion"' in out, out[:600])

        # ---- ventana sin despliegues: cero es una medida SOLO si el archivo cubre la ventana
        rc, out = correr('--repo', repo, '--despliegues', desp, '--desde', '2026-12-01', '--hasta', '2026-12-31',
                         '--ambiente', 'Produccion')
        caso('una ventana posterior a todo el archivo: SIN DATOS (2), no "0 despliegues"; dice que cubre',
             rc == 2 and 'cubre del' in out and ' 0 despliegues' not in out, out[:700])
        rc, out = correr('--repo', repo, '--despliegues', desp, '--desde', '2026-10-16', '--hasta', '2026-10-31',
                         '--ambiente', 'Produccion')
        caso('una ventana sin despliegues que el archivo cubre: 0 despliegues (bajo), el resto NO APLICA, sale 0 y avisa',
             rc == 0 and ' 0 despliegues' in linea(out, 'Frecuencia') and 'bajo' in linea(out, 'Frecuencia')
             and 'NO APLICA' in linea(out, 'Tasa de fallas') and 'aviso' in out and 'cubre' in out, out[:900])

        # ---- datos incoherentes: HALLAZGO
        ajeno = escribir(os.path.join(tmp, 'ajeno.csv'), csv_despliegues(
            filas + [('2026-10-20T10:00:00Z', 'Produccion', 'deadbeef' * 5, 'exito')]))
        rc, out = correr('--repo', repo, '--despliegues', ajeno, *VENTANA)
        caso('un despliegue de un sha que no esta en el historial: HALLAZGO (1) y lo nombra',
             rc == 1 and out.startswith('METRICAS DORA -- HALLAZGO') and 'deadbeef' in out, out[:700])
        antes = escribir(os.path.join(tmp, 'antes.csv'), csv_despliegues(
            filas + [('2026-10-04T10:00:00Z', 'Produccion', c4, 'exito')]))
        rc, out = correr('--repo', repo, '--despliegues', antes, *VENTANA)
        caso('un despliegue anterior a la fecha de su commit: HALLAZGO (1)', rc == 1 and 'HALLAZGO' in out, out[:700])
        reves = escribir(os.path.join(tmp, 'reves.csv'), 'inicio,fin\n2026-10-10T10:00:00Z,2026-10-09T10:00:00Z\n')
        rc, out = correr('--repo', repo, '--despliegues', desp, '--incidentes', reves, *VENTANA)
        caso('un incidente que termina antes de empezar: HALLAZGO (1)', rc == 1 and 'HALLAZGO' in out, out[:700])
        raro = escribir(os.path.join(tmp, 'raro.csv'), csv_despliegues(
            filas + [('2026-10-20T10:00:00Z', 'Produccion', c4, 'quizas')]))
        rc, out = correr('--repo', repo, '--despliegues', raro, *VENTANA)
        caso('un resultado que no se entiende: HALLAZGO (1), no se adivina', rc == 1 and 'quizas' in out, out[:700])
        mala = escribir(os.path.join(tmp, 'mala.csv'), csv_despliegues(filas + [('ayer', 'Produccion', c4, 'exito')]))
        rc, out = correr('--repo', repo, '--despliegues', mala, *VENTANA)
        caso('una fecha que no se entiende: HALLAZGO (1)', rc == 1 and 'ayer' in out, out[:700])

        # ---- la base: el primer despliegue del archivo no tiene contra que comparar
        sin_base = escribir(os.path.join(tmp, 'sin-base.csv'), csv_despliegues(filas[1:]))
        rc, out = correr('--repo', repo, '--despliegues', sin_base, *VENTANA)
        caso('sin un despliegue anterior a la ventana: el primero es la base, sus commits no se cuentan y se avisa',
             rc == 0 and '2 commits' in linea(out, 'Tiempo de entrega') and 'base' in out, out[:900])

        # ---- fechas sin zona
        sin_zona = escribir(os.path.join(tmp, 'sin-zona.csv'), csv_despliegues(
            [(f[0].replace('T', ' ').replace(':00Z', ''),) + f[1:] for f in filas]))
        rc, out = correr('--repo', repo, '--despliegues', sin_zona, *VENTANA)
        caso('fechas sin zona horaria: se toman como UTC y se avisa', rc == 0 and 'UTC' in out
             and '2.0 dias' in linea(out, 'Tiempo de entrega'), out[:900])

        # ---- fechas sin hora y hora local sin zona (el commit c4 es del 10-10 10:00 UTC)
        sin_hora = escribir(os.path.join(tmp, 'sin-hora.csv'), csv_despliegues(
            filas[:5] + [('2026-10-10', 'Produccion', c4, 'exito')]))
        rc, out = correr('--repo', repo, '--despliegues', sin_hora, *VENTANA)
        caso('una fecha sin hora el mismo dia del commit: aviso, no HALLAZGO', rc == 0 and 'sin hora' in out, out[:900])
        local = escribir(os.path.join(tmp, 'local.csv'), csv_despliegues(
            filas[:5] + [('2026-10-10 08:00', 'Produccion', c4, 'exito')]))
        rc, out = correr('--repo', repo, '--despliegues', local, *VENTANA)
        caso('hora local sin zona y sin --zona: tolera el desfase contra el commit (no HALLAZGO) y avisa',
             rc == 0 and '--zona' in out, out[:900])
        rc, out = correr('--repo', repo, '--despliegues', local, '--zona', '-03:00', *VENTANA)
        caso('con --zona -03:00, 08:00 local es 11:00 UTC: despues del commit, OK', rc == 0, out[:900])
        rc, out = correr('--repo', repo, '--despliegues', local, '--zona', '+05:00', *VENTANA)
        caso('con --zona +05:00, 08:00 local es 03:00 UTC: antes del commit, HALLAZGO (la zona dicha no se tolera)',
             rc == 1 and 'HALLAZGO' in out, out[:900])

        # ---- archivos sin filas, y una ventana que el archivo no cubre
        vacio_json = escribir(os.path.join(tmp, 'vacio.json'), '[]')
        rc, out = correr('--repo', repo, '--despliegues', vacio_json, *VENTANA)
        caso('un JSON [] no es "cero despliegues": SIN DATOS (2), el archivo no trae despliegues',
             rc == 2 and 'no trae despliegues' in out, out[:600])
        vacio_csv = escribir(os.path.join(tmp, 'vacio.csv'), csv_despliegues([]))
        rc, out = correr('--repo', repo, '--despliegues', vacio_csv, *VENTANA)
        caso('un CSV con solo el encabezado: SIN DATOS (2)', rc == 2 and 'no trae despliegues' in out, out[:600])
        rc, out = correr('--repo', repo, '--despliegues', desp, '--desde', '2026-01-01', '--hasta', '2026-01-31',
                         '--ambiente', 'Produccion')
        caso('una ventana anterior a todo el archivo: SIN DATOS (2), dice que cubre del 2026-09-21 al 2026-11-05',
             rc == 2 and 'cubre del 2026-09-21 al 2026-11-05' in out, out[:600])

        # ---- el sha de un incidente se valida
        inc_mal = escribir(os.path.join(tmp, 'incidentes-mal.csv'),
                           'inicio,fin,ambiente,sha\n2026-10-13T00:00:00Z,2026-10-13T02:00:00Z,Produccion,zzz\n')
        rc, out = correr('--repo', repo, '--despliegues', desp, '--incidentes', inc_mal, *VENTANA)
        caso('un sha de incidente que no es un commit: aviso y no se usa (la tasa queda en 25%)',
             rc == 0 and 'zzz' in out and '25%' in linea(out, 'Tasa de fallas'), out[:900])

        # ---- formatos reales de las plataformas
        gitlab = [{'created_at': f[0], 'finished_at': f[0], 'environment': {'name': f[1], 'id': 7}, 'sha': f[2],
                   'status': {'exito': 'success', 'falla': 'failed', 'cancelado': 'canceled'}[f[3]]} for f in filas]
        gitlab.append({'created_at': '2026-10-20T10:00:00Z', 'environment': {'name': 'Produccion'}, 'sha': c4,
                       'status': 'running'})
        gl = escribir(os.path.join(tmp, 'gitlab.json'), json.dumps(gitlab))
        rc, out = correr('--repo', repo, '--despliegues', gl, *VENTANA)
        caso('GitLab (environment.name anidado, finished_at, status): mismos numeros; running se ignora con aviso',
             rc == 0 and '25%' in linea(out, 'Tasa de fallas') and ' 4 despliegues' in linea(out, 'Frecuencia')
             and 'running' in out, out[:900])
        github = [{'created_at': f[0], 'environment': f[1], 'sha': f[2],
                   'state': {'exito': 'inactive', 'falla': 'failure', 'cancelado': 'cancelled'}[f[3]]} for f in filas]
        gh = escribir(os.path.join(tmp, 'github.json'), json.dumps(github))
        rc, out = correr('--repo', repo, '--despliegues', gh, *VENTANA)
        caso('GitHub (created_at, state inactive = exito): mismos numeros', rc == 0 and '25%' in linea(out, 'Tasa de fallas')
             and '2.0 dias' in linea(out, 'Tiempo de entrega'), out[:900])
        azure = escribir(os.path.join(tmp, 'azure.csv'), 'finishTime,environment,sha,result\n' + ''.join(
            '%s,%s,%s,%s\n' % (f[0], f[1], f[2], {'exito': 'succeeded', 'falla': 'failed', 'cancelado': 'canceled'}[f[3]])
            for f in filas))
        rc, out = correr('--repo', repo, '--despliegues', azure, *VENTANA)
        caso('Azure (finishTime, result succeeded): mismos numeros', rc == 0 and '25%' in linea(out, 'Tasa de fallas'), out[:900])

        # ---- la mediana, no el promedio; y la banda de entrega en dias
        asim = escribir(os.path.join(tmp, 'asimetrico.csv'), csv_despliegues([
            ('2026-09-21T10:00:00Z', 'Produccion', c0, 'exito'), ('2026-10-02T10:00:00Z', 'Produccion', c1, 'exito'),
            ('2026-10-03T10:00:00Z', 'Produccion', c2, 'exito'), ('2026-10-15T10:00:00Z', 'Produccion', c3, 'exito'),
            ('2026-11-05T10:00:00Z', 'Prueba', c4, 'exito')]))
        rc, out = correr('--repo', repo, '--despliegues', asim, *VENTANA)
        caso('entregas de 1, 1 y 10 dias: la mediana es 1.0 (el promedio daria 4.0)',
             rc == 0 and '1.0 dias' in linea(out, 'Tiempo de entrega'), linea(out, 'Tiempo de entrega') or out[:600])
        diez = escribir(os.path.join(tmp, 'diez.csv'), csv_despliegues([
            ('2026-10-06T10:00:00Z', 'Produccion', c3, 'exito'), ('2026-10-20T10:00:00Z', 'Produccion', c4, 'exito'),
            ('2026-11-05T10:00:00Z', 'Prueba', c4, 'exito')]))
        rc, out = correr('--repo', repo, '--despliegues', diez, *VENTANA)
        caso('una entrega de 10 dias es medio (la banda se mide en dias, no en horas)',
             '10.0 dias' in linea(out, 'Tiempo de entrega') and 'medio' in linea(out, 'Tiempo de entrega'),
             linea(out, 'Tiempo de entrega') or out[:600])

        # ---- duplicados, frecuencia alta y tags sin ninguno
        dup = escribir(os.path.join(tmp, 'duplicado.csv'), csv_despliegues(filas + [filas[1]]))
        rc, out = correr('--repo', repo, '--despliegues', dup, *VENTANA)
        caso('una fila duplicada (mismo sha, fecha y ambiente) se cuenta una vez y se avisa',
             ' 4 despliegues' in linea(out, 'Frecuencia') and 'duplicad' in out, out[:900])
        rc, out = correr('--repo', repo, '--despliegues', desp, '--desde', '2026-10-01', '--hasta', '2026-10-07',
                         '--ambiente', 'Produccion')
        caso('3 despliegues en 7 dias es alto, y el reporte dice que ese tramo de la banda lo cierra el script',
             'alto' in linea(out, 'Frecuencia') and 'propio' in linea(out, 'Frecuencia'), linea(out, 'Frecuencia'))
        rc, out = correr('--repo', repo, '--aproximar-con-tags', '--patron-tags', 'nada*', *VENTANA)
        caso('--aproximar-con-tags sin ningun tag que coincida: SIN DATOS en la frecuencia',
             rc == 2 and 'SIN DATOS' in linea(out, 'Frecuencia') and 'tag' in linea(out, 'Frecuencia'), out[:600])

        # ---- aproximar con tags: opcional, y nunca OK
        sh(repo, 'git', 'tag', 'v1.0', c2)
        sh(repo, 'git', 'tag', 'v1.1', c4)
        rc, out = correr('--repo', repo, '--aproximar-con-tags', *VENTANA)
        caso('--aproximar-con-tags: la frecuencia sale APROXIMADA, el reporte lo dice y el total no es OK (2)',
             rc == 2 and 'APROXIMADA' in linea(out, 'Frecuencia') and 'tag' in linea(out, 'Frecuencia').lower(), out[:900])
        caso('--aproximar-con-tags: la tasa de fallas es SIN DATOS (un tag no dice si fallo)',
             'SIN DATOS' in linea(out, 'Tasa de fallas'), linea(out, 'Tasa de fallas'))
        rc, out = correr('--aproximar-con-tags', *VENTANA)
        caso('--aproximar-con-tags sin --repo: SIN DATOS (2)', rc == 2 and 'SIN DATOS' in out, out[:400])

        # ---- clon superficial: el historial esta cortado
        clon = os.path.join(tmp, 'clon')
        sh(tmp, 'git', 'clone', '-q', '--depth', '1', 'file://' + repo.replace('\\', '/'), clon)
        if os.path.isdir(clon):
            rc, out = correr('--repo', clon, '--despliegues', desp, *VENTANA)
            caso('un clon superficial: el tiempo de entrega es SIN DATOS (no HALLAZGO por los sha que faltan)',
                 rc == 2 and 'SIN DATOS' in linea(out, 'Tiempo de entrega') and 'superficial' in out, out[:700])

    try:
        with open(SCRIPT, 'rb') as h:
            datos = h.read()
        caso('metricas-dora.py es ASCII puro', bool(datos) and all(b < 128 for b in datos))
    except OSError as e:
        caso('metricas-dora.py es ASCII puro', False, e)

    shutil.rmtree(tmp, ignore_errors=True)
    fallas = [n for n, ok, _ in ESPERADOS if not ok]
    print()
    print('%s -- %d casos, %d fallas' % ('FALLA' if fallas else 'OK', len(ESPERADOS), len(fallas)))
    return 1 if fallas else 0


if __name__ == '__main__':
    sys.exit(main())
