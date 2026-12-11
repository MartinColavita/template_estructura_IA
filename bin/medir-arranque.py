#!/usr/bin/env python3
"""Tokens que el proyecto pone en el ARRANQUE de cada sesion de Claude Code: medidos, no estimados.

    python -I bin/medir-arranque.py [--modelo ID] [--repetir N] [--aislada] [--techo TOKENS]
                                    [--registrar [--nota TEXTO]] [--json] [--raiz DIR]

Tres salidas, nunca dos:  0 = OK   1 = HALLAZGO (lo del proyecto pasa el --techo)   2 = SIN DATOS

POR QUE EXISTE. Lo que el proyecto carga al abrir una sesion (CLAUDE.md y lo que importa, el listado de skills y de
agentes, lo que imprimen los hooks de inicio) se paga en TODAS las sesiones, aunque la tarea no lo use, y compite por
la atencion del modelo con el pedido. Achicarlo sin medirlo es adivinar: el tamano de un archivo no dice cuantos
tokens cuesta, y parte de lo que se carga no esta en ningun archivo del repo (el listado de skills lo arma Claude Code
con su cupo, skillListingBudgetFraction). Metodo aprendido en un proyecto que uso este template (M-111): alla el
arranque propio bajo 51 % con nucleo chico, puertas y el cupo por defecto, medido asi.

COMO MIDE. Lanza
    claude -p "Responde solo: ok" --model <modelo> --output-format json
una vez en la raiz del proyecto y otra en una carpeta VACIA temporal (misma maquina: mismos plugins, conectores y
configuracion de usuario), y lee el campo usage de la respuesta:
    total = input_tokens + cache_creation_input_tokens + cache_read_input_tokens
(lo que el modelo leyo antes de contestar, venga o no de la cache; la salida no cuenta). Lo que pone el proyecto es
proyecto - vacia; lo de la carpeta vacia es Claude Code mismo mas lo de la maquina, y no depende del proyecto. Con
--repetir N se toma la MEDIANA de cada lado (la cache y el servidor varian unos tokens entre corridas). --aislada usa en
los dos lados la sesion aislada de bin/sesion-proyecto.py (sin plugins, sin MCP de la maquina, sin conectores): mide lo
del proyecto sin el ruido de cada maquina. El modelo por defecto es MODELO (el mas barato): el numero del proyecto casi
no cambia con el modelo, pero el CUPO del listado de skills es una fraccion de la ventana de contexto, asi que para
decidir el cupo se mide tambien con el modelo que se usa de verdad.

VEREDICTO. SIN DATOS si no esta el comando claude, si una corrida no devuelve JSON con usage legible, o si la
respuesta no termino bien (is_error): nunca un cero. HALLAZGO si se pasa --techo y lo del proyecto lo supera (sirve de
control: medido una vez, el techo avisa si el arranque vuelve a crecer). OK en otro caso. --registrar agrega una fila a
cerebro-digital/configuracion-ia/puerta-de-skills/arranque.md (fecha, modelo, sesion, corridas, proyecto, vacia, lo del
proyecto, nota): no se edita a mano.

QUE NO HACE. No cambia nada del proyecto (salvo la fila de --registrar). No mide lo que cuesta cada turno despues del
arranque, ni si el modelo cumple las reglas (eso es otra medicion, con su calificador). GASTA CUOTA: dos llamadas
cortas por corrida (con --repetir 3, seis); se corre a mano, nunca en el CI ni en el hook. Cada corrida en la raiz
dispara los hooks del proyecto como una sesion normal (es parte de lo que se mide); la variable CEREBRO_MEDICION=1
le avisa a bin/registrar-sesion.py que no la cuente como sesion de trabajo. Solo biblioteca estandar. ASCII puro.
"""

import datetime
import importlib.util
import json
import os
import shutil
import statistics
import subprocess
import sys
import tempfile

OK, HALLAZGO, SIN_DATOS = 0, 1, 2
NOMBRES = {OK: 'OK', HALLAZGO: 'HALLAZGO', SIN_DATOS: 'SIN DATOS'}
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODELO = 'claude-haiku-5-5'
PEDIDO = 'Respond\u00e9 s\u00f3lo: ok'
CAMPOS = ('input_tokens', 'cache_creation_input_tokens', 'cache_read_input_tokens')
REGISTRO = os.path.join('cerebro-digital', 'configuracion-ia', 'puerta-de-skills', 'arranque.md')
ENCABEZADO = ('| Fecha | Modelo | Sesi\u00f3n | Corridas | Proyecto | Carpeta vac\u00eda | Lo del proyecto | Nota |\n'
              '|---|---|---|---|---|---|---|---|\n')
TOPE = 600


def leer_uso(texto):
    """{'total', 'input_tokens', ...} de la salida JSON de claude -p; None si no se puede leer o si termino con error."""
    texto = (texto or '').strip()
    i = texto.find('{')
    if i < 0:
        return None
    try:
        d = json.loads(texto[i:])
    except ValueError:
        return None
    if not isinstance(d, dict) or d.get('is_error') or not isinstance(d.get('usage'), dict):
        return None
    uso = d['usage']
    out = {}
    for k in CAMPOS:
        v = uso.get(k, 0)
        if isinstance(v, bool) or not isinstance(v, int) or v < 0:
            return None
        out[k] = v
    out['total'] = sum(out[k] for k in CAMPOS)
    if out['total'] <= 0:
        return None
    return out


def mediana(valores):
    return int(round(statistics.median(valores)))


def medir(raiz, ejecutar, repetir=1):
    """ejecutar(cwd) -> texto de la salida de claude. Devuelve el reporte; 'veredicto' SIN_DATOS si alguna corrida no
    se pudo leer (nunca se promedia sobre las que si)."""
    vacia = tempfile.mkdtemp(prefix='arranque-vacia-')
    lados = {'proyecto': [], 'vacia': []}
    ilegibles = []
    try:
        for i in range(repetir):
            for lado, cwd in (('proyecto', raiz), ('vacia', vacia)):
                uso = leer_uso(ejecutar(cwd))
                if uso is None:
                    ilegibles.append('%s #%d' % (lado, i + 1))
                else:
                    lados[lado].append(uso)
    finally:
        shutil.rmtree(vacia, ignore_errors=True)
    rep = {'corridas': repetir, 'ilegibles': ilegibles,
           'proyecto': [u['total'] for u in lados['proyecto']], 'vacia': [u['total'] for u in lados['vacia']],
           'detalle': lados}
    if ilegibles or not lados['proyecto'] or not lados['vacia']:
        rep['veredicto'] = SIN_DATOS
        return rep
    rep['mediana_proyecto'] = mediana(rep['proyecto'])
    rep['mediana_vacia'] = mediana(rep['vacia'])
    rep['del_proyecto'] = rep['mediana_proyecto'] - rep['mediana_vacia']
    rep['veredicto'] = OK
    return rep


def _sesion_proyecto():
    spec = importlib.util.spec_from_file_location('sesion_proyecto', os.path.join(RAIZ, 'bin', 'sesion-proyecto.py'))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def comando(exe, modelo, extra):
    return [exe, '-p', PEDIDO, '--model', modelo, '--output-format', 'json'] + list(extra)


def _ejecutor(exe, modelo, aislada):
    def correr(cwd):
        extra = _sesion_proyecto().comando(cwd, []) if aislada else []
        env = dict(os.environ, CEREBRO_MEDICION='1')
        try:
            r = subprocess.run(comando(exe, modelo, extra), cwd=cwd, capture_output=True, text=True, encoding='utf-8',
                               errors='replace', stdin=subprocess.DEVNULL, timeout=TOPE, env=env)
        except (OSError, subprocess.TimeoutExpired):
            return ''
        sys.stderr.write('.')
        sys.stderr.flush()
        return r.stdout or ''
    return correr


def _celda(x):
    return str(x).replace('|', '/').replace('\n', ' ').strip()


def fila(rep, fecha, modelo, aislada, nota):
    return '| %s | %s | %s | %d | %d | %d | %d | %s |\n' % (
        fecha, _celda(modelo), 'aislada' if aislada else 'normal', rep['corridas'], rep['mediana_proyecto'],
        rep['mediana_vacia'], rep['del_proyecto'], _celda(nota) or '-')


def registrar(raiz, linea):
    ruta = os.path.join(raiz, REGISTRO)
    if not os.path.isfile(ruta):
        return False
    with open(ruta, 'rb') as h:
        raw = h.read()
    texto = raw.decode('utf-8')
    if ENCABEZADO.split('\n')[0] not in texto.replace('\r\n', '\n'):
        return False
    salto = '\r\n' if b'\r\n' in raw else '\n'
    if not texto.endswith(('\n',)):
        texto += salto
    texto += linea.replace('\n', salto)
    with open(ruta, 'wb') as h:
        h.write(texto.encode('utf-8'))
    return True


def _valor(args, bandera):
    if bandera not in args:
        return None
    i = args.index(bandera) + 1
    return args[i] if i < len(args) and not args[i].startswith('--') else ''


def _entero(args, bandera, defecto):
    v = _valor(args, bandera)
    if v is None:
        return defecto
    try:
        n = int(v)
    except ValueError:
        return None
    return n if n > 0 else None


def main(args, ejecutar=None):
    try:
        sys.stdout.reconfigure(errors='backslashreplace')
    except (AttributeError, ValueError):
        pass
    raiz = os.path.abspath(_valor(args, '--raiz') or RAIZ)
    modelo = _valor(args, '--modelo')
    if modelo == '':
        print('SIN DATOS -- --modelo espera el id exacto del modelo')
        return SIN_DATOS
    modelo = modelo or MODELO
    repetir = _entero(args, '--repetir', 1)
    techo = _entero(args, '--techo', 0)
    if repetir is None or techo is None:
        print('SIN DATOS -- --repetir y --techo esperan un entero positivo')
        return SIN_DATOS
    aislada = '--aislada' in args
    if ejecutar is None:
        exe = shutil.which('claude')
        if not exe:
            print('SIN DATOS -- no se encontro el comando claude en el PATH')
            return SIN_DATOS
        ejecutar = _ejecutor(exe, modelo, aislada)
    rep = medir(raiz, ejecutar, repetir)
    if rep['veredicto'] == OK and techo and rep['del_proyecto'] > techo:
        rep['veredicto'] = HALLAZGO
    rep.update({'modelo': modelo, 'sesion': 'aislada' if aislada else 'normal', 'techo': techo or None})
    rc = rep['veredicto']
    registrado = None
    if '--registrar' in args and rc != SIN_DATOS:
        fecha = datetime.date.today().isoformat()
        registrado = registrar(raiz, fila(rep, fecha, modelo, aislada, _valor(args, '--nota') or ''))
    if '--json' in args:
        salida = dict((k, v) for k, v in rep.items() if k != 'detalle')
        salida['veredicto'] = NOMBRES[rc]
        salida['registrado'] = registrado
        print(json.dumps(salida, ensure_ascii=True, indent=1))
    else:
        if rc == SIN_DATOS:
            print('SIN DATOS -- %d corrida(s) sin respuesta legible (%s): no se informa un numero'
                  % (len(rep['ilegibles']), ', '.join(rep['ilegibles']) or 'ninguna corrida'))
        else:
            print('%s -- arranque de Claude Code con %s (sesion %s, %d corrida(s), mediana): proyecto %d tokens, '
                  'carpeta vacia %d, lo del proyecto %d%s'
                  % (NOMBRES[rc], modelo, rep['sesion'], rep['corridas'], rep['mediana_proyecto'], rep['mediana_vacia'],
                     rep['del_proyecto'], (' (techo %d)' % techo) if techo else ''))
            if registrado is False:
                print('  AVISO: no pude registrar: falta %s o su tabla' % REGISTRO.replace(os.sep, '/'))
        print('  Lo que este script NO mira: lo que cuesta cada turno despues del arranque, ni si el modelo cumple las '
              'reglas; gasta cuota (dos llamadas cortas por corrida).')
    return rc


if __name__ == '__main__':
    try:
        sys.exit(main(sys.argv[1:]))
    except Exception as e:  # noqa: BLE001
        print('SIN DATOS -- error del script: %s: %s' % (type(e).__name__, e))
        sys.exit(SIN_DATOS)
