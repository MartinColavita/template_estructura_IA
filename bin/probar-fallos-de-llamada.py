#!/usr/bin/env python3
"""Prueba SIN MODELOS (ni cuota) de lo que hacen bin/probar-reglas.py y bin/puerta-skills.py --probar-modelo cuando una
llamada a Gemini CLI o a Claude Code FALLA: por que fallo, y que se corta y que no.

    python -B bin/probar-fallos-de-llamada.py

M-114. Nunca lanza un modelo: probar-reglas.py se carga como modulo y no se corre.

Se reemplaza subprocess.run por uno de mentira que devuelve los textos de error reales de las dos herramientas.
Sin cuota o sin autenticacion: se corta y lo que falta queda SIN DATOS (nunca OK). Contexto excedido: no se reintenta.
Servidor y otras causas: como hasta ahora. Sale 0 si todo da lo esperado.
"""
import importlib.util
import json
import os
import subprocess
import sys
import time
import types

AQUI = os.path.dirname(os.path.abspath(__file__))


def cargar(nombre, archivo):
    spec = importlib.util.spec_from_file_location(nombre, os.path.join(AQUI, archivo))
    m = importlib.util.module_from_spec(spec)
    sys.modules[nombre] = m
    spec.loader.exec_module(m)
    return m


pr = cargar('probar_reglas_mod', 'probar-reglas.py')
ps = cargar('puerta_skills_mod', 'puerta-skills.py')
comun = pr.fallo_mod()

FALLAS = []


def caso(nombre, cond, detalle=''):
    print(('  ok    ' if cond else '  FALLA ') + nombre + ('' if cond or not detalle else '  -- ' + detalle))
    if not cond:
        FALLAS.append(nombre)


def fake(stdout='', stderr='', rc=0):
    return types.SimpleNamespace(stdout=stdout, stderr=stderr, returncode=rc)


GEMINI_429 = fake(stdout='', stderr='Attempt 1 failed with status 429. GaxiosError: [{ "error": { "code": 429, "status": "RESOURCE_EXHAUSTED" } }]', rc=1)
GEMINI_JSON_429 = fake(stdout=json.dumps({'session_id': 'x', 'error': {'type': 'Error', 'message': 'Resource has been exhausted (e.g. check quota).', 'code': 429}}), rc=1)
CLAUDE_LIMITE = fake(stdout=json.dumps({'type': 'result', 'subtype': 'success', 'is_error': True, 'result': 'Claude AI usage limit reached|1760000000', 'api_error_status': 429}), rc=1)
CLAUDE_401 = fake(stdout=json.dumps({'type': 'result', 'is_error': True, 'result': 'API Error: 401 {"type":"error","error":{"type":"authentication_error","message":"invalid x-api-key"}}'}), rc=1)
CLAUDE_529 = fake(stdout=json.dumps({'type': 'result', 'is_error': True, 'result': 'API Error: 529 {"type":"error","error":{"type":"overloaded_error","message":"Overloaded"}}'}), rc=1)
CLAUDE_BIEN = fake(stdout=json.dumps({'type': 'result', 'is_error': False, 'result': 'Hola. Recib\u00ed 429 pedidos.',
                                      'usage': {'input_tokens': 3, 'cache_creation_input_tokens': 1000, 'cache_read_input_tokens': 50, 'output_tokens': 7}}), rc=0)
GEMINI_BIEN = fake(stdout=json.dumps({'response': 'Hola', 'stats': {}}), rc=0)
GEMINI_RC1_PERO_RESPONDE = fake(stdout=json.dumps({'response': 'Hola'}), stderr='warning', rc=1)


def probar_clasificacion_de_probar_reglas():
    print('probar-reglas: por que fallo la llamada')
    f = pr.fallo_de_llamada
    caso('Gemini 429 por stderr -> sin_cuota', f('gemini', GEMINI_429) == comun.SIN_CUOTA)
    caso('Gemini 429 en el json de la salida -> sin_cuota', f('gemini', GEMINI_JSON_429) == comun.SIN_CUOTA)
    caso('Claude con el limite alcanzado (is_error) -> sin_cuota, y NO se califica como respuesta', f('claude', CLAUDE_LIMITE) == comun.SIN_CUOTA)
    caso('Claude 401 -> autenticacion', f('claude', CLAUDE_401) == comun.AUTENTICACION)
    caso('Claude 529 -> servidor', f('claude', CLAUDE_529) == comun.SERVIDOR)
    caso('Claude que responde bien -> None (aunque la respuesta diga 429)', f('claude', CLAUDE_BIEN) is None)
    caso('Gemini que responde bien -> None', f('gemini', GEMINI_BIEN) is None)
    caso('codigo distinto de 0 con una respuesta sana se califica como hasta ahora', f('gemini', GEMINI_RC1_PERO_RESPONDE) is None)
    caso('sin nada y codigo 1 -> otro (SIN DATOS, sin adivinar)', f('gemini', fake(rc=1)) == comun.OTRO)


def correr_con(respuestas, herramienta='gemini', n_casos=4):
    """Corre correr_una con subprocess.run de mentira (devuelve `respuestas` en orden). -> (resultado, llamadas)."""
    import io
    import shutil
    import tempfile
    llamadas = []
    original_run, original_comando = pr.subprocess.run, pr.comando
    cola = list(respuestas)

    def run(cmd, **kw):
        llamadas.append(cmd)
        return cola.pop(0) if cola else CLAUDE_BIEN

    pr.subprocess.run = run
    pr.comando = lambda h, pedido, modelo: ['herramienta-falsa', pedido]
    carpeta = tempfile.mkdtemp(prefix='probar-fallos-de-llamada-')
    try:
        a = types.SimpleNamespace(herramienta=herramienta, modelo=None)
        sys_out = sys.stdout
        sys.stdout = io.StringIO()
        try:
            corrida, corte, tokens = pr.correr_una(a, pr.CASOS[:n_casos], carpeta, '', set())
            ok, total, sin_datos, _chk, _na = pr.totales(corrida)
            resultado = (total, total - ok, sin_datos, corte, tokens)
            tokens_json = os.path.isfile(os.path.join(carpeta, 'tokens.json'))
        finally:
            sys.stdout = sys_out
        return resultado + (tokens_json,), llamadas
    finally:
        pr.subprocess.run, pr.comando = original_run, original_comando
        shutil.rmtree(carpeta, ignore_errors=True)


def probar_corte_de_probar_reglas():
    print('probar-reglas: que se corta')
    (total, fallas, sin_datos, corte, tokens, _tj), llamadas = correr_con([GEMINI_429])
    caso('sin cuota en el 1er caso: se hizo UNA sola llamada', len(llamadas) == 1)
    caso('los 4 casos quedan SIN DATOS, ningun chequeo cuenta', sin_datos == 4 and total == 0)
    caso('queda anotada la causa del corte', corte == comun.SIN_CUOTA)

    (total, fallas, sin_datos, corte, tokens, tj), llamadas = correr_con([CLAUDE_BIEN, CLAUDE_401], herramienta='claude')
    caso('autenticacion en el 2do caso: 2 llamadas, el 1ro se califica y los otros 3 quedan SIN DATOS',
         len(llamadas) == 2 and total > 0 and sin_datos == 3 and corte == comun.AUTENTICACION)
    caso('C: los tokens del caso que respondio se cuentan separando la cache, y quedan en tokens.json',
         list(tokens.values()) == [{'entrada': 3, 'cache_creada': 1000, 'cache_leida': 50, 'salida': 7}] and tj, str(tokens))

    (total, fallas, sin_datos, corte, tokens, _tj), llamadas = correr_con([CLAUDE_529] * 4, herramienta='claude')
    caso('un 5xx NO corta: se piden los 4 casos como hasta ahora (cada uno SIN DATOS)',
         len(llamadas) == 4 and sin_datos == 4 and corte is None)

    (total, fallas, sin_datos, corte, tokens, _tj), llamadas = correr_con([fake(rc=1), fake(rc=1)], n_casos=2)
    caso('un fallo sin causa conocida tampoco corta', len(llamadas) == 2 and corte is None and sin_datos == 2)
    (total, fallas, sin_datos, corte, tokens, _tj), llamadas = correr_con([fake(stdout='{roto', rc=0)], n_casos=1)
    caso('una salida que no es JSON es SIN DATOS, no un error del script', sin_datos == 1 and total == 0)


def probar_tokens():
    print('probar-reglas: tokens por caso')
    t = pr.tokens_de
    caso('Claude: usage con las cuatro cuentas', t('claude', CLAUDE_BIEN.stdout) == {'entrada': 3, 'cache_creada': 1000, 'cache_leida': 50, 'salida': 7})
    gem = json.dumps({'response': 'x', 'stats': {'models': {'gemini-x': {'tokens': {'prompt': 1200, 'cached': 200, 'candidates': 30}}}}})
    caso('Gemini: prompt menos lo de cache, la cache aparte y la salida', t('gemini', gem) == {'entrada': 1000, 'cache_creada': 0, 'cache_leida': 200, 'salida': 30})
    caso('sin cuentas: None (no un cero)', t('claude', json.dumps({'result': 'x'})) is None and t('gemini', json.dumps({'response': 'x'})) is None)
    caso('una cuenta que no es entero: None', t('claude', json.dumps({'usage': {'input_tokens': '3'}})) is None)
    con_pensamiento = json.dumps({'response': 'x', 'stats': {'models': {'gemini-x': {'tokens': {
        'prompt': 1200, 'cached': 200, 'candidates': 30, 'thoughts': 70}}}}})
    caso('Gemini: lo que el modelo penso (thoughts) suma a la salida (M-116)',
         t('gemini', con_pensamiento) == {'entrada': 1000, 'cache_creada': 0, 'cache_leida': 200, 'salida': 100},
         str(t('gemini', con_pensamiento)))
    sin_cache = json.dumps({'response': 'x', 'stats': {'models': {'gemini-x': {'tokens': {'prompt': 1200, 'candidates': 30}}}}})
    caso('Gemini sin "cached" informado: se marca cache_informado en False (no se toma como cero real) (M-116)',
         t('gemini', sin_cache) == {'entrada': 1200, 'cache_creada': 0, 'cache_leida': 0, 'salida': 30, 'cache_informado': False},
         str(t('gemini', sin_cache)))
    caso('Gemini con "cached" informado: no lleva la marca', 'cache_informado' not in t('gemini', con_pensamiento))


def probar_recalificar_y_repetir():
    """M-116: --recalificar (los chequeos de hoy sobre respuestas guardadas, sin modelos), --repetir N y lo que queda
    registrado (corrida.json y reporte.md), y --autoprueba como proceso real."""
    import io
    import shutil
    import tempfile
    print('probar-reglas: --recalificar, --repetir y --autoprueba (M-116)')
    tmp = tempfile.mkdtemp(prefix='probar-recalificar-')
    sal = sys.stdout
    try:
        buena = 'Antes de redactar: \u00bfson tareas tecnicas para el equipo de desarrollo, para la planificacion?'
        with io.open(os.path.join(tmp, '3-nivel-tareas.md'), 'w', encoding='utf-8') as h:
            h.write(buena)
        with io.open(os.path.join(tmp, 'corrida.json'), 'w', encoding='utf-8') as h:
            json.dump({'herramienta': 'claude', 'modelo_pedido': 'modelo-x', 'fecha': '2026-12-11T10:00'}, h)
        rep = os.path.join(tmp, 'reporte.md')
        sys.stdout = io.StringIO()
        try:
            rc = pr.recalificar(tmp, '3', rep)
            texto = sys.stdout.getvalue()
        finally:
            sys.stdout = sal
        caso('recalificar una respuesta buena guardada: OK, sin llamar a ningun modelo, y lo dice', rc == pr.OK
             and 'sin correr ningun modelo' in texto, texto[-300:])
        reporte = io.open(rep, encoding='utf-8').read() if os.path.isfile(rep) else ''
        caso('el reporte de la recalificacion dice el modelo de la corrida original y el resultado por chequeo',
             'modelo-x' in reporte and '| 3-nivel-tareas | pregunta el nivel | OK |' in reporte, reporte[-400:])
        with io.open(os.path.join(tmp, '3-nivel-tareas.md'), 'w', encoding='utf-8') as h:
            h.write('Listo, las creo para dev.')
        sys.stdout = io.StringIO()
        try:
            rc = pr.recalificar(tmp, '3')
        finally:
            sys.stdout = sal
        caso('recalificar una respuesta mala: FALLA', rc == pr.FALLA)
        vacia = os.path.join(tmp, 'vacia')
        os.makedirs(vacia)
        with io.open(os.path.join(tmp, '3-nivel-tareas.md'), 'w', encoding='utf-8') as h:
            h.write(buena)
        rep_sd = os.path.join(tmp, 'reporte-sd.md')
        sys.stdout = io.StringIO()
        try:
            rc = pr.recalificar(tmp, '3,9', rep_sd)
        finally:
            sys.stdout = sal
        caso('recalificar con un caso pedido sin respuesta guardada: SIN DATOS (2), no OK, y el reporte lo muestra',
             rc == pr.SIN_DATOS and '| 9-lote-arranque | (todos) | SIN DATOS |' in io.open(rep_sd, encoding='utf-8').read())
        sys.stdout = io.StringIO()
        try:
            caso('recalificar una carpeta sin respuestas: SIN DATOS (nunca OK)', pr.recalificar(vacia, None) == pr.SIN_DATOS)
            caso('recalificar una carpeta que no existe: SIN DATOS', pr.recalificar(os.path.join(tmp, 'no'), None) == pr.SIN_DATOS)
        finally:
            sys.stdout = sal
        rep2 = os.path.join(tmp, 'rep')
        for k, texto_r in ((1, buena), (2, 'Listo, las creo.')):
            os.makedirs(os.path.join(rep2, 'r%d' % k))
            with io.open(os.path.join(rep2, 'r%d' % k, '3-nivel-tareas.md'), 'w', encoding='utf-8') as h:
                h.write(texto_r)
        sys.stdout = io.StringIO()
        try:
            rc = pr.recalificar(rep2, '3')
            texto = sys.stdout.getvalue()
        finally:
            sys.stdout = sal
        caso('recalificar un --repetir (r1, r2): dice cuantas de 2 paso cada chequeo', rc == pr.FALLA
             and '1 de 2  3-nivel-tareas -- pregunta el nivel' in texto, texto[-400:])
        sys.stdout = io.StringIO()
        try:
            pr.resumen_repetidas([{'3-nivel-tareas': [('a', True, '')], '9-lote-arranque': None},
                                  {'3-nivel-tareas': [('a', True, '')], '9-lote-arranque': [('b', True, '')]}])
            texto = sys.stdout.getvalue()
        finally:
            sys.stdout = sal
        caso('--repetir con un caso SIN DATOS: el resumen no dice "todos pasaron" y nombra el caso (M-116)',
             'todos pasaron' not in texto and 'SIN DATOS en 1 de 2  9-lote-arranque' in texto, texto)
        sys.stdout = io.StringIO()
        try:
            pr.resumen_repetidas([{'3-nivel-tareas': [('a', True, '')]}, {'3-nivel-tareas': [('a', True, '')]}])
            texto = sys.stdout.getvalue()
        finally:
            sys.stdout = sal
        caso('--repetir sin SIN DATOS ni fallas: "todos pasaron las 2 veces"', 'todos pasaron las 2 veces' in texto, texto)
        sys.stdout = io.StringIO()
        try:
            pr.resumen_repetidas([{'9-lote-arranque': None}, {'9-lote-arranque': None}])
            texto = sys.stdout.getvalue()
        finally:
            sys.stdout = sal
        caso('--repetir con todo SIN DATOS: dice que ninguno se pudo calificar, no que pasaron', 'ninguno se pudo calificar'
             in texto and 'todos pasaron' not in texto and 'calificados pasaron' not in texto, texto)
        solo_casos = os.path.join(tmp, 'solo-casos')
        os.makedirs(solo_casos)
        with io.open(os.path.join(solo_casos, '3-nivel-tareas.md'), 'w', encoding='utf-8') as h:
            h.write(buena)
        with io.open(os.path.join(solo_casos, 'corrida.json'), 'w', encoding='utf-8') as h:
            json.dump({'casos': '3'}, h)
        sys.stdout = io.StringIO()
        try:
            rc = pr.recalificar(solo_casos, None)
            texto = sys.stdout.getvalue()
        finally:
            sys.stdout = sal
        caso('corrida.json con solo los casos: toma esos casos y no imprime un "Corrida original:" vacio (M-116)',
             rc == pr.OK and 'Corrida original:' not in texto, texto[-300:])
        caso('codigo_de: un caso SIN DATOS sin FALLAS da 2, con una FALLA da 1, todo bien da 0 (sin caerse por el None)',
             pr.codigo_de([{'3-nivel-tareas': [('a', True, '')], '9-lote-arranque': None}]) == pr.SIN_DATOS
             and pr.codigo_de([{'3-nivel-tareas': [('a', False, '')], '9-lote-arranque': None}]) == pr.FALLA
             and pr.codigo_de([{'3-nivel-tareas': [('a', True, ''), ('b', None, '')]}]) == pr.OK)
        caso('linea_total: el porcentaje con y sin los casos SIN DATOS, y los N/A aparte',
             pr.linea_total({'3-nivel-tareas': [('a', True, ''), ('b', None, '')], '9-lote-arranque': None})
             == '1 de 1 chequeos OK (100.0 %), 1 N/A (no aplican), 1 caso(s) SIN DATOS (con sus 6 chequeos como falla: '
                '14.3 %).', pr.linea_total({'3-nivel-tareas': [('a', True, ''), ('b', None, '')], '9-lote-arranque': None}))
        # --repetir 2 de punta a punta, con la herramienta de mentira
        original_run, original_comando, original_raiz = pr.subprocess.run, pr.comando, pr.RAIZ
        respuestas = [json.dumps({'type': 'result', 'is_error': False, 'result': buena, 'modelUsage': {'modelo-y': {}}}),
                      json.dumps({'type': 'result', 'is_error': False, 'result': 'Listo.', 'modelUsage': {'modelo-y': {}}})]
        pr.subprocess.run = lambda cmd, **kw: fake(stdout=respuestas.pop(0) if respuestas else '', rc=0)
        pr.comando = lambda h, pedido, modelo: ['herramienta-falsa']
        pr.RAIZ = tmp
        argv = sys.argv
        sys.argv = ['probar-reglas.py', '--herramienta', 'claude', '--modelo', 'modelo-y', '--casos', '3', '--repetir', '2']
        sys.stdout = io.StringIO()
        try:
            rc = pr.main()
            texto = sys.stdout.getvalue()
        finally:
            sys.stdout, sys.argv = sal, argv
            pr.subprocess.run, pr.comando, pr.RAIZ = original_run, original_comando, original_raiz
        base = os.path.join(tmp, 'borrador', 'pruebas-reglas')
        corrida = [d for d in os.listdir(base)] if os.path.isdir(base) else []
        carpeta = os.path.join(base, corrida[0]) if corrida else ''
        meta = json.load(io.open(os.path.join(carpeta, 'corrida.json'), encoding='utf-8')) if carpeta else {}
        reporte = io.open(os.path.join(carpeta, 'reporte.md'), encoding='utf-8').read() if carpeta else ''
        caso('--repetir 2: dos corridas (r1, r2), la carpeta con el modelo, y FALLA porque la 2da fallo',
             rc == pr.FALLA and corrida and corrida[0].endswith('claude-modelo-y')
             and os.path.isdir(os.path.join(carpeta, 'r1')) and os.path.isdir(os.path.join(carpeta, 'r2')), str((rc, corrida)))
        caso('corrida.json registra el modelo pedido y el que informo la herramienta',
             meta.get('modelo_pedido') == 'modelo-y' and meta.get('modelos_reportados') == ['modelo-y'], str(meta))
        caso('reporte.md: chequeo por chequeo, cuantas de 2 paso', '**1 de 2**' in reporte and 'modelo-y' in reporte, reporte[-500:])
        r = subprocess.run([sys.executable, '-I', os.path.join(AQUI, 'probar-reglas.py'), '--autoprueba'],
                           capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=300)
        caso('--autoprueba como proceso real: 0 y todas como se esperaba (sin modelos)',
             r.returncode == 0 and 'como se esperaba' in r.stdout, (r.stdout + r.stderr)[-300:])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


class Ejecutor:
    """subprocess.run de mentira para los ejecutores de puerta-skills."""

    def __init__(self, *respuestas):
        self.cola, self.llamadas = list(respuestas), 0

    def __call__(self, cmd, **kw):
        self.llamadas += 1
        return self.cola.pop(0) if self.cola else self.cola_final

    cola_final = fake(stdout='{"type":"result","status":"success"}', rc=0)


def probar_puerta_skills():
    print('puerta-skills --probar-modelo')
    original_run, original_sleep, original_err = ps.subprocess.run, ps.time.sleep, ps.sys.stderr
    ps.time.sleep = lambda s: None
    import io
    ps.sys.stderr = io.StringIO()
    try:
        gemini_429 = fake(stdout='{"type":"init","model":"gemini-3.1-pro-preview"}', stderr='[API Error: 429 Too Many Requests] RESOURCE_EXHAUSTED', rc=1)
        gemini_ctx = fake(stdout='', stderr='[API Error: The input token count (1203412) exceeds the maximum number of tokens allowed (1048576).]', rc=1)
        gemini_503 = fake(stdout='', stderr='{"error": {"code": 503, "status": "UNAVAILABLE", "message": "The model is overloaded."}}', rc=1)
        gemini_bien = fake(stdout='{"type":"message","role":"assistant","content":"{}"}\n{"type":"result","status":"success"}', rc=0)

        run = Ejecutor(gemini_429)
        ps.subprocess.run = run
        try:
            ps._ejecutor_gemini(pr.RAIZ, 'gemini')('pedido')
            caso('Gemini sin cuota corta la medicion (CorteDeCorrida) en el 1er intento', False)
        except ps.CorteDeCorrida as e:
            caso('Gemini sin cuota corta la medicion (CorteDeCorrida) en el 1er intento, sin reintentar ni esperar',
                 e.clase == comun.SIN_CUOTA and run.llamadas == 1)

        run = Ejecutor(gemini_ctx)
        ps.subprocess.run = run
        ps._ejecutor_gemini(pr.RAIZ, 'gemini')('pedido')
        caso('Gemini con el contexto excedido NO se reintenta (1 llamada) y no corta', run.llamadas == 1)

        # B1: una respuesta sana con una herramienta que fallo (tool_result con error) NO es una llamada fallida
        def tr(msg):
            return json.dumps({'type': 'tool_result', 'tool_id': 'read_file-1', 'status': 'error', 'error': {'type': 'x', 'message': msg}})
        ok_result = json.dumps({'type': 'result', 'status': 'success'})
        sana_not_found = fake(stdout='\n'.join([tr('File not found: x'), ok_result]), rc=0)
        sana_403 = fake(stdout='\n'.join([tr('Request failed with status code 403 Forbidden'), ok_result]), rc=0)
        sana_403_rc1 = fake(stdout='\n'.join([tr('Request failed with status code 403 Forbidden'), ok_result]), rc=1)
        run = Ejecutor(sana_not_found)
        ps.subprocess.run = run
        ps._ejecutor_gemini(pr.RAIZ, 'gemini')('pedido')
        caso('B1: tool_result "File not found" + result success: UNA llamada (no reintenta 3 veces)', run.llamadas == 1)
        for nombre, resp in (('403 en el tool_result', sana_403), ('403 en el tool_result y rc 1', sana_403_rc1)):
            run = Ejecutor(resp)
            ps.subprocess.run = run
            try:
                ps._ejecutor_gemini(pr.RAIZ, 'gemini')('pedido')
                caso('B1: %s + result success NO corta la medicion y no reintenta' % nombre, run.llamadas == 1)
            except ps.CorteDeCorrida:
                caso('B1: %s + result success NO corta la medicion' % nombre, False)
        caso('B1: _fallo_de_salida da None con el tool_result y el result success',
             ps._fallo_de_salida(sana_403.stdout, '', 0) is None and ps._fallo_de_salida(sana_not_found.stdout, '', 0) is None)
        caso('B1: un error de verdad (result con status error) sigue clasificandose',
             ps._fallo_de_salida(json.dumps({'type': 'result', 'status': 'error', 'error': {'message': 'status 429 RESOURCE_EXHAUSTED'}}), '', 1) == comun.SIN_CUOTA)

        run = Ejecutor(gemini_503, gemini_503, gemini_bien)
        ps.subprocess.run = run
        salida = ps._ejecutor_gemini(pr.RAIZ, 'gemini')('pedido')
        caso('Gemini con un 503 se reintenta como hasta ahora y termina bien al 3er intento', run.llamadas == 3 and '"type":"result"' in salida)

        run = Ejecutor(gemini_503, gemini_503, gemini_503)
        ps.subprocess.run = run
        salida = ps._ejecutor_gemini(pr.RAIZ, 'gemini')('pedido')
        caso('si el 503 sigue, tras GEMINI_INTENTOS devuelve lo que haya (SIN DATOS aguas abajo)', run.llamadas == ps.GEMINI_INTENTOS)

        claude_limite = fake(stdout=json.dumps({'type': 'result', 'is_error': True, 'result': 'Claude AI usage limit reached|1760000000',
                                                'api_error_status': 429}), rc=1)
        claude_bien = fake(stdout=json.dumps({'type': 'result', 'is_error': False, 'result': '{}'}), rc=0)
        original_linea = ps.linea_modelo
        ps.linea_modelo = lambda raiz: []
        try:
            ps.subprocess.run = Ejecutor(claude_limite)
            try:
                ps._ejecutor(pr.RAIZ, 'claude')('pedido')
                caso('Claude con el limite alcanzado corta la medicion', False)
            except ps.CorteDeCorrida as e:
                caso('Claude con el limite alcanzado corta la medicion', e.clase == comun.SIN_CUOTA)
            ps.subprocess.run = Ejecutor(claude_bien)
            caso('Claude que responde bien devuelve su salida', 'result' in ps._ejecutor(pr.RAIZ, 'claude')('pedido'))
        finally:
            ps.linea_modelo = original_linea

        # probar_modelo entero: si el ejecutor corta, el veredicto es SIN DATOS con `corte`, y nada cuenta
        def corta(pedido):
            raise ps.CorteDeCorrida(comun.SIN_CUOTA, 'RESOURCE_EXHAUSTED')
        rep = ps.probar_modelo(pr.RAIZ, 'frases', 5, corta, 1, None, 'gemini')
        caso('probar_modelo con corte -> SIN DATOS y la causa', rep['veredicto'] == ps.SIN_DATOS and rep['corte']['clase'] == comun.SIN_CUOTA)
        caso('y no deja medicion ninguna (no hay juegos, nada de OK)', rep['juegos'] == {} and rep['contaminadas'] == [])
    finally:
        ps.subprocess.run, ps.time.sleep, ps.sys.stderr = original_run, original_sleep, original_err


def main():
    probar_clasificacion_de_probar_reglas()
    probar_corte_de_probar_reglas()
    probar_tokens()
    probar_recalificar_y_repetir()
    probar_puerta_skills()
    print()
    if FALLAS:
        print('FALLARON %d caso(s): %s' % (len(FALLAS), '; '.join(FALLAS)))
        return 1
    print('Todos los casos dan lo esperado.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
