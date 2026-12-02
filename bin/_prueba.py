#!/usr/bin/env python3
"""Ayuda compartida de las pruebas de bin/ (M-085): correr un script de bin/ DENTRO del proceso de la prueba, como
si fuera `python -I script args...`, sin pagar el arranque de un interprete nuevo por caso.

Lo que imita del proceso real, para que cada caso siga probando lo mismo:
  - ejecuta el archivo entero como `__main__` (runpy), con su bloque `if __name__ == '__main__'` y su try/except;
    se vuelve a ejecutar desde cero en cada llamada: no queda estado del caso anterior en las globales DEL SCRIPT
    (los modulos que el script importa, p.ej. bin/auditoria/*, quedan en cache entre llamadas: sus globales y sus
    lru_cache sobreviven de un caso al otro);
  - sys.argv, el directorio del script primero en sys.path, la carpeta de trabajo (cwd), el entorno (env, que
    REEMPLAZA a os.environ como lo haria subprocess) y la entrada estandar (entrada);
  - stdout y stderr con la codificacion que tendria la tuberia de un proceso hijo en esta maquina, y la salida se
    lee como utf-8 con errors='replace', igual que las pruebas leian la del proceso;
  - el codigo de salida: sys.exit(n) -> n, sys.exit() -> 0, sys.exit(True/False) -> 1/0, sys.exit('texto') ->
    texto a stderr y 1, una excepcion sin atrapar -> traceback a stderr y 1 (KeyboardInterrupt se vuelve a lanzar);
  - os.environ se guarda y se restaura siempre, aunque no se pase env;
  - un caso colgado: a los 300 s faulthandler vuelca el stack a stderr y termina la prueba (el proceso real, timeout).
Lo que NO imita (limites conocidos): el aislamiento de -I frente a variables PYTHON* y paquetes del usuario; la
interfaz de linea de comandos del interprete; las funciones de atexit (corren al final de la prueba, no del caso);
los hilos que el script deja vivos; os._exit (mata la prueba entera); un proceso que muere. Por eso cada prueba
conserva AL MENOS un caso que lanza el script como proceso real (`proceso`).

Uso:  import _prueba                      (con bin/ en sys.path)
      rc, salida, error = _prueba.lanzar(SCRIPT, ['--json', ...], env=..., cwd=..., entrada=...)
"""

import faulthandler
import io
import os
import runpy
import subprocess
import sys
import traceback


TOPE = 300  # segundos por caso, en proceso o en el proceso real
_COD = []


def _codificacion_de_tuberia():
    # La que ve un hijo `python -I` escribiendo a una tuberia: -I ignora PYTHONIOENCODING y PYTHONUTF8, asi que el
    # modo UTF-8 que tenga ESTE proceso no cuenta. Se le pregunta una vez a un `python -I` de verdad.
    if not _COD:
        r = subprocess.run([sys.executable, '-I', '-c', 'import sys; sys.stdout.write(sys.stdout.encoding)'],
                           capture_output=True, timeout=TOPE)
        _COD.append(r.stdout.decode('ascii', 'replace').strip() or 'utf-8')
    return _COD[0]


def correr(script, args=(), env=None, cwd=None, entrada=None, codificacion=None, crudo=False):
    """Corre `script` en este proceso como `python -I script *args`. Devuelve (rc, stdout, stderr) en texto, o en
    bytes con crudo=True. codificacion: la de la tuberia cuando el proceso real la fija (PYTHONIOENCODING sin -I)."""
    script = os.path.abspath(script)
    cod = codificacion or _codificacion_de_tuberia()
    b_out, b_err = io.BytesIO(), io.BytesIO()
    out = io.TextIOWrapper(b_out, encoding=cod, errors='strict', newline='\n', write_through=True)
    err = io.TextIOWrapper(b_err, encoding=cod, errors='backslashreplace', newline='\n', write_through=True)
    if isinstance(entrada, bytes):
        entrada = entrada.decode(cod, 'replace')
    guardado = (sys.argv, list(sys.path), sys.stdin, sys.stdout, sys.stderr, os.getcwd(), dict(os.environ))
    rc = 0
    try:
        sys.argv = [script] + [str(a) for a in args]
        sys.path.insert(0, os.path.dirname(script))
        sys.stdin = io.StringIO(entrada or '')
        sys.stdout, sys.stderr = out, err
        if env is not None:
            os.environ.clear()
            os.environ.update(env)
        faulthandler.dump_traceback_later(TOPE, exit=True, file=sys.__stderr__)
        if cwd:
            os.chdir(cwd)
        try:
            runpy.run_path(script, run_name='__main__')
        except SystemExit as e:
            c = e.code
            if c is None:
                rc = 0
            elif isinstance(c, bool):
                rc = int(c)
            elif isinstance(c, int):
                rc = c
            else:
                sys.stderr.write(str(c) + '\n')
                rc = 1
        except KeyboardInterrupt:
            raise
        except BaseException:  # noqa: B036 -- igual que el interprete: traceback y 1
            traceback.print_exc(file=sys.stderr)
            rc = 1
    finally:
        faulthandler.cancel_dump_traceback_later()
        for s in (sys.stdout, sys.stderr):
            try:
                s.flush()
            except Exception:
                pass
        os.chdir(guardado[5])
        os.environ.clear()
        os.environ.update(guardado[6])
        sys.argv, sys.stdin, sys.stdout, sys.stderr = guardado[0], guardado[2], guardado[3], guardado[4]
        sys.path[:] = guardado[1]
    if crudo:
        return rc, b_out.getvalue(), b_err.getvalue()
    return (rc,
            b_out.getvalue().decode('utf-8', 'replace'),
            b_err.getvalue().decode('utf-8', 'replace'))


_YA_LANZADOS = set()


def lanzar(script, args=(), env=None, cwd=None, entrada=None, real=None):
    """La que usan las pruebas: la PRIMERA llamada por script lanza el proceso real (`proceso`), asi cada prueba
    conserva al menos un caso que prueba la interfaz de linea de comandos, `-I` y el codigo de salida real; las
    siguientes corren en este proceso (`correr`). real=True/False fuerza uno u otro camino."""
    clave = os.path.abspath(script)
    real = (clave not in _YA_LANZADOS) if real is None else bool(real)
    _YA_LANZADOS.add(clave)
    return (proceso if real else correr)(script, args, env=env, cwd=cwd, entrada=entrada)


def proceso(script, args=(), env=None, cwd=None, entrada=None):
    """El mismo contrato que `correr`, pero lanzando de verdad `python -I script`. Es el caso que prueba la interfaz."""
    r = subprocess.run([sys.executable, '-I', script] + [str(a) for a in args], capture_output=True, text=True,
                       encoding='utf-8', errors='replace', env=env, cwd=cwd, input=entrada,
                       timeout=TOPE)
    return r.returncode, r.stdout, r.stderr
