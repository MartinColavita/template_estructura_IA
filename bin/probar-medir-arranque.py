#!/usr/bin/env python3
"""Prueba SIN RED de bin/medir-arranque.py (M-111): el lector del usage de claude -p, la mediana, la resta contra la
carpeta vacia, el techo, SIN DATOS ante una corrida ilegible y el registro. Nunca lanza claude: el ejecutor es de
mentira (salidas grabadas con la forma observada el 2026-12-11 en claude -p --output-format json), salvo un caso que
corre el script como proceso real sin claude en el PATH.
Se corre:  python -B bin/probar-medir-arranque.py   -> OK o FALLA, con el detalle de cada caso."""

import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(AQUI, 'medir-arranque.py')
CASOS = []


def caso(nombre, ok, detalle=''):
    CASOS.append(ok)
    print('  %s %s%s' % ('ok  ' if ok else 'FALLA', nombre, ('  -- ' + detalle) if (detalle and not ok) else ''))


def cargar():
    spec = importlib.util.spec_from_file_location('medir_arranque', SCRIPT)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def salida(creacion, lectura=0, entrada=2, error=False):
    return json.dumps({'type': 'result', 'subtype': 'success', 'is_error': error, 'result': 'ok',
                       'usage': {'input_tokens': entrada, 'cache_creation_input_tokens': creacion,
                                 'cache_read_input_tokens': lectura, 'output_tokens': 5}})


def ejecutor(raiz, proyecto, vacia):
    """Devuelve las salidas en orden segun el lado (cwd == raiz es el proyecto)."""
    colas = {'p': list(proyecto), 'v': list(vacia)}
    vistos = []

    def correr(cwd):
        vistos.append(cwd)
        lado = 'p' if os.path.abspath(cwd) == os.path.abspath(raiz) else 'v'
        return colas[lado].pop(0) if colas[lado] else ''
    correr.vistos = vistos
    return correr


def main():
    m = cargar()
    print('== medir-arranque')
    caso('lee el usage: total = input + cache_creation + cache_read (sin la salida)',
         m.leer_uso(salida(1000, 50, 2))['total'] == 1052)
    caso('acepta texto antes del JSON (un aviso en la misma salida)',
         (m.leer_uso('aviso\n' + salida(10)) or {}).get('total') == 12)
    caso('respuesta con error (is_error): ilegible, nunca un numero', m.leer_uso(salida(10, error=True)) is None)
    caso('sin usage, vacia o no JSON: ilegible',
         m.leer_uso('{"type":"result"}') is None and m.leer_uso('') is None and m.leer_uso('no es json') is None)
    caso('un campo que no es entero (o es negativo, o booleano): ilegible',
         m.leer_uso('{"usage":{"input_tokens":"2"}}') is None
         and m.leer_uso('{"usage":{"input_tokens":-1}}') is None
         and m.leer_uso('{"usage":{"input_tokens":true}}') is None)
    caso('total cero: ilegible (un arranque sin tokens no existe)', m.leer_uso(salida(0, 0, 0)) is None)

    raiz = tempfile.mkdtemp(prefix='probar-arranque-')
    try:
        ej = ejecutor(raiz, [salida(80000), salida(80010), salida(79990)], [salida(58000), salida(58020), salida(57980)])
        rep = m.medir(raiz, ej, 3)
        caso('tres corridas: mediana de cada lado y la resta',
             rep['veredicto'] == m.OK and rep['mediana_proyecto'] == 80002 and rep['mediana_vacia'] == 58002
             and rep['del_proyecto'] == 22000, str({k: rep.get(k) for k in ('mediana_proyecto', 'mediana_vacia')}))
        vacias = [c for c in ej.vistos if os.path.abspath(c) != os.path.abspath(raiz)]
        caso('la carpeta vacia es otra, temporal, y se borra al terminar',
             len(vacias) == 3 and len(set(vacias)) == 1 and not os.path.exists(vacias[0]))

        ej = ejecutor(raiz, [salida(80000), ''], [salida(58000), salida(58000)])
        rep = m.medir(raiz, ej, 2)
        caso('una corrida ilegible: SIN DATOS, nunca se informa con las que si', rep['veredicto'] == m.SIN_DATOS
             and rep['ilegibles'] == ['proyecto #2'] and 'del_proyecto' not in rep)

        ej = ejecutor(raiz, [salida(90000)], [salida(58000)])
        rc = m.main(['--raiz', raiz, '--techo', '40000'], ejecutar=ej)
        caso('lo del proyecto bajo el techo: OK (0)', rc == m.OK)
        ej = ejecutor(raiz, [salida(90000)], [salida(58000)])
        rc = m.main(['--raiz', raiz, '--techo', '20000'], ejecutar=ej)
        caso('lo del proyecto sobre el techo: HALLAZGO (1)', rc == m.HALLAZGO)
        caso('argumentos invalidos: SIN DATOS (2)',
             m.main(['--raiz', raiz, '--repetir', '0'], ejecutar=ej) == m.SIN_DATOS
             and m.main(['--raiz', raiz, '--techo', 'mucho'], ejecutar=ej) == m.SIN_DATOS
             and m.main(['--raiz', raiz, '--modelo'], ejecutar=ej) == m.SIN_DATOS)

        reg = os.path.join(raiz, m.REGISTRO)
        os.makedirs(os.path.dirname(reg))
        with open(reg, 'wb') as h:
            h.write(('# Arranque\r\n\r\n' + m.ENCABEZADO).replace('\n', '\r\n').encode('utf-8'))
        ej = ejecutor(raiz, [salida(80000)], [salida(58000)])
        rc = m.main(['--raiz', raiz, '--registrar', '--nota', 'antes | del cambio', '--modelo', 'modelo-x'], ejecutar=ej)
        texto = open(reg, 'rb').read().decode('utf-8')
        ultima = texto.rstrip('\r\n').split('\r\n')[-1]
        caso('--registrar agrega una fila con el salto de linea del archivo y la nota sin romper la tabla',
             rc == m.OK and '| modelo-x | normal | 1 | 80002 | 58002 | 22000 | antes / del cambio |' in ultima
             and '\n' not in texto.replace('\r\n', ''), ultima)
        ej = ejecutor(raiz, [''], [salida(58000)])
        antes = open(reg, 'rb').read()
        rc = m.main(['--raiz', raiz, '--registrar'], ejecutar=ej)
        caso('SIN DATOS no se registra', rc == m.SIN_DATOS and open(reg, 'rb').read() == antes)

        vistos = []

        class R(object):
            stdout = salida(1000)
            stderr = ''

        def falso(cmd, **kw):
            vistos.append((cmd, kw))
            return R()
        real = m.subprocess.run
        m.subprocess.run = falso
        try:
            m._ejecutor('claude-falso', 'modelo-y', False)(raiz)
            m._ejecutor('claude-falso', 'modelo-y', True)(raiz)
        finally:
            m.subprocess.run = real
        normal, aislada = vistos[0], vistos[1]
        caso('el proceso que lanza lleva CEREBRO_MEDICION=1 (registrar-sesion no lo cuenta) y corre en la carpeta pedida',
             all(v[1]['env'].get('CEREBRO_MEDICION') == '1' and v[1]['cwd'] == raiz for v in vistos), str([v[1].get('cwd') for v in vistos]))
        caso('el comando es claude -p con el modelo y --output-format json',
             normal[0][:2] == ['claude-falso', '-p'] and normal[0][normal[0].index('--model') + 1] == 'modelo-y'
             and normal[0][normal[0].index('--output-format') + 1] == 'json', str(normal[0]))
        caso('--aislada agrega la linea de la sesion aislada (sin configuracion de usuario ni MCP de la maquina)',
             '--strict-mcp-config' not in normal[0] and '--strict-mcp-config' in aislada[0]
             and aislada[0][aislada[0].index('--setting-sources') + 1] == 'project,local', str(aislada[0]))

        print('== medir-arranque: fallos de la llamada (M-114)')
        limite = json.dumps({'type': 'result', 'subtype': 'success', 'is_error': True,
                             'result': 'Claude AI usage limit reached|1760000000', 'api_error_status': 429})
        ej = ejecutor(raiz, [salida(80000), limite, salida(80000)], [salida(58000), salida(58000), salida(58000)])
        rep = m.medir(raiz, ej, 3)
        caso('sin cuota en la 2da corrida: corta (no pide las que faltan), SIN DATOS y la causa',
             rep['veredicto'] == m.SIN_DATOS and rep['corte'] == 'sin_cuota' and len(ej.vistos) == 3
             and rep['causas'] == {'proyecto #2': 'sin_cuota'}, str((rep.get('causas'), len(ej.vistos))))
        ej = ejecutor(raiz, [('', 'Invalid API key \u00b7 Please run /login')], [salida(58000)])
        rep = m.medir(raiz, ej, 2)
        caso('autenticacion por stderr (el ejecutor devuelve stdout y stderr): corta en la primera',
             rep['corte'] == 'autenticacion' and len(ej.vistos) == 1, str(rep.get('causas')))
        ej = ejecutor(raiz, [salida(80000, error=True), salida(80000)], [salida(58000), salida(58000)])
        rep = m.medir(raiz, ej, 2)
        caso('un error sin causa conocida no corta: sigue y queda SIN DATOS',
             rep['veredicto'] == m.SIN_DATOS and rep['corte'] is None and len(ej.vistos) == 4, str(rep.get('causas')))

        print('== medir-arranque: la base versionada (M-114)')
        rb = tempfile.mkdtemp(prefix='probar-arranque-base-')
        os.makedirs(os.path.dirname(os.path.join(rb, m.BASE)))

        def con_base(base, proyecto, args=()):
            if base is not None:
                with open(os.path.join(rb, m.BASE), 'w', encoding='utf-8') as h:
                    h.write(base if isinstance(base, str) else json.dumps(base))
            elif os.path.isfile(os.path.join(rb, m.BASE)):
                os.remove(os.path.join(rb, m.BASE))
            e = ejecutor(rb, [salida(proyecto)], [salida(58000)])
            return m.main(['--raiz', rb, '--json'] + list(args), ejecutar=e)

        b = {'modelo': m.MODELO, 'sesion': 'normal', 'del_proyecto': 20000, 'fecha': '2026-12-11'}
        caso('crece 5 % justo: OK', con_base(b, 58000 + 21000 - 2) == m.OK)
        caso('crece mas de 5 %: HALLAZGO', con_base(b, 58000 + 21200 - 2) == m.HALLAZGO)
        caso('baja: OK', con_base(b, 58000 + 15000) == m.OK)
        otra = dict(b, sesion='aislada')
        caso('base de otra sesion: no se compara (OK), y con --contra-base es SIN DATOS',
             con_base(otra, 58000 + 40000) == m.OK and con_base(otra, 58000 + 40000, ['--contra-base']) == m.SIN_DATOS)
        caso('sin base: OK; con --contra-base, SIN DATOS',
             con_base(None, 80000) == m.OK and con_base(None, 80000, ['--contra-base']) == m.SIN_DATOS)
        caso('base rota (no es JSON, o sin del_proyecto, o en cero): SIN DATOS antes de medir',
             con_base('{roto', 80000) == m.SIN_DATOS and con_base({'modelo': 'x', 'sesion': 'normal'}, 80000) == m.SIN_DATOS
             and con_base(dict(b, del_proyecto=0), 80000) == m.SIN_DATOS)
        rc = con_base(dict(b, del_proyecto=1000), 58000 + 30002, ['--actualizar-base', '--nota', 'cambio aceptado'])
        nueva = json.load(open(os.path.join(rb, m.BASE), encoding='utf-8'))
        caso('--actualizar-base escribe la medicion como base nueva (sin compararla contra la vieja)',
             rc == m.OK and nueva['del_proyecto'] == 30002 and nueva['nota'] == 'cambio aceptado' and nueva['modelo'] == m.MODELO,
             str(nueva))
        e = ejecutor(rb, [salida(0, 0, 0)], [salida(58000)])
        antes = open(os.path.join(rb, m.BASE), 'rb').read()
        rc = m.main(['--raiz', rb, '--actualizar-base'], ejecutar=e)
        caso('usage en cero: SIN DATOS y la base no se toca', rc == m.SIN_DATOS and open(os.path.join(rb, m.BASE), 'rb').read() == antes)
        shutil.rmtree(rb, ignore_errors=True)

        vacio = tempfile.mkdtemp(prefix='probar-arranque-path-')
        env = dict(os.environ, PATH=vacio)
        r = subprocess.run([sys.executable, '-I', SCRIPT, '--raiz', raiz], capture_output=True, text=True,
                           encoding='utf-8', errors='replace', env=env, timeout=120)
        caso('proceso real sin claude en el PATH: SIN DATOS (2)', r.returncode == 2 and 'SIN DATOS' in r.stdout,
             r.stdout + r.stderr)
        shutil.rmtree(vacio, ignore_errors=True)
    finally:
        shutil.rmtree(raiz, ignore_errors=True)

    fallas = CASOS.count(False)
    print()
    print('%s -- %d de %d casos dieron lo esperado.' % ('OK' if not fallas else 'FALLA', len(CASOS) - fallas, len(CASOS)))
    return 1 if fallas else 0


if __name__ == '__main__':
    sys.exit(main())
