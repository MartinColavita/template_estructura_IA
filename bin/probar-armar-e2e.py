#!/usr/bin/env python3
"""Prueba de bin/armar-e2e.py sobre una Historia de mentira (archivo y tablero local), con las dos trazas del molde (M-108).
Se corre:  python -B bin/probar-armar-e2e.py   -> OK o FALLA, con el detalle de cada caso."""

import os
import re
import shutil
import subprocess
import sys
import tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _prueba  # noqa: E402  -- M-085: el primer caso lanza `python -I`; el resto corre en este proceso

AQUI = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(AQUI, 'armar-e2e.py')
ESPERADOS = []
MEDIO = '·'


def caso(nombre, ok, detalle=''):
    ESPERADOS.append((nombre, ok, detalle))
    print('  %s %s%s' % ('ok  ' if ok else 'FALLA', nombre, ('  -- ' + detalle) if (detalle and not ok) else ''))


def correr(*args):
    rc, o, e = _prueba.lanzar(SCRIPT, args, env=None)
    return rc, o + e


def escribir(p, t):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8', newline='\n') as h:
        h.write(t)


HISTORIA = '''---
id: 7
tipo: Historia
titulo: "Cancelar una reserva"
estado: New
---

# Cancelar una reserva

## Criterios de aceptacion

Escenario: Cancelar una reserva activa
  Dado una reserva activa de la sala 1 de 10 a 12
  Cuando la cancelo
  Entonces su estado es cancelada

Escenario: Cancelar una reserva ya cancelada
  Dado una reserva cancelada
  Cuando la cancelo de nuevo
  Entonces recibo RESERVA_YA_CANCELADA

Escenario: Sin pasos todavia

## Notas para QA
- **Pantalla / ruta:** Reservas de la sala · /salas/1/reservas
- **Rol / usuario de prueba:** operador
- **Datos iniciales:** una reserva activa de <persona> de 10 a 12
- **Identificadores:** `<completar>`
- **Ambiente:** ⚠ a definir
'''


def main():
    print('== armar-e2e')
    tmp = tempfile.mkdtemp(prefix='probar-e2e-')
    h = os.path.join(tmp, 'historia.md'); escribir(h, HISTORIA)
    salida = os.path.join(tmp, 'qa', 'tests')
    rc, out = correr(h, '--motor', 'playwright', '--salida', salida, '--url', 'http://127.0.0.1:5173')
    caso('playwright: arma el esqueleto (0) y avisa el Escenario sin pasos', rc == 0 and 'sin pasos' in out, out[:300])
    spec = os.path.join(salida, 'historia-7-cancelar-una-reserva.spec.ts')
    t = open(spec, encoding='utf-8').read()
    caso('un test por Escenario con el titulo textual y la traza', t.count("test('Escenario: ") == 3 and ('Historia #7 %s Escenario: Cancelar una reserva activa' % MEDIO) in t)
    caso('los pasos del Gherkin viajan como comentarios y cada test nace fixme', '// Dado una reserva activa de la sala 1 de 10 a 12' in t and t.count('test.fixme') == 3)
    caso('M-108: playwright no fija la URL base en el esqueleto (la pone el ambiente de la suite); --url sigue valiendo para http y proceso', "5173" not in t)
    cob = subprocess.run([sys.executable, '-I', os.path.join(AQUI, 'cobertura-e2e.py'), salida, '--historias', h],
                         capture_output=True, text=True, encoding='utf-8', errors='replace')
    caso('M-108: cobertura-e2e lee la traza del esqueleto: 3 Escenarios solo esqueleto, ninguno automatizado (1)',
         cob.returncode == 1 and '0 automatizado(s), 3 solo esqueleto' in cob.stdout, (cob.stdout + cob.stderr)[:300])
    caso('M-108: el esqueleto importa test y expect de ../src/soporte/fixtures (no de @playwright/test)', "from '../src/soporte/fixtures'" in t and "from '@playwright/test'" not in t)
    # M-108 (molde fiel): dos trazas que conviven. La Historia va en un comentario; la Tarea (#id) en el describe.
    titulos = re.findall(r"\btest(?:\.describe)?\(\s*(['\"`])((?:(?!\1).)*)\1", t)
    tareas_en_titulos = sorted({m for _, tit in titulos for m in re.findall(r'#(\d{1,7})\b', tit)})
    caso('M-108: ningun titulo lleva el numero de la Historia (cobertura.mjs lo contaria como una Tarea)', tareas_en_titulos == [] and "test.describe('Historia #" not in t and "Historia #7 %s Escenario: Cancelar una reserva activa" % MEDIO in t, str(tareas_en_titulos))
    caso('M-108: el describe sin --tarea no inventa un numero y un comentario avisa', "test.describe('Cancelar una reserva'" in t and 'completar: este esqueleto no la conoce' in t and '[RN-<MOD>-<nnn>]' in t)
    sal_t = os.path.join(tmp, 'qa-tarea', 'tests')
    rc, out = correr(h, '--motor', 'playwright', '--salida', sal_t, '--tarea', '#12')
    tt = open(os.path.join(sal_t, 'historia-7-cancelar-una-reserva.spec.ts'), encoding='utf-8').read()
    titulos_t = re.findall(r"\btest(?:\.describe)?\(\s*(['\"`])((?:(?!\1).)*)\1", tt)
    caso('M-108: con --tarea 12 el describe empieza con #12 y es la unica Tarea de los titulos (la Historia 7 no cuenta)',
         rc == 0 and "test.describe('#12 Cancelar una reserva'" in tt and sorted({m for _, tit in titulos_t for m in re.findall(r'#(\d{1,7})\b', tit)}) == ['12'], out[:300])
    rc, out = correr(h, '--motor', 'playwright', '--salida', os.path.join(tmp, 'qa-mala', 'tests'), '--tarea', 'abc')
    caso('M-108: una --tarea que no es un numero: SIN DATOS (2)', rc == 2 and 'SIN DATOS' in out, out[:200])
    suite = os.path.join(tmp, 'suite')
    escribir(os.path.join(suite, 'playwright.config.ts'), '// molde\n')
    rc, out = correr(h, '--motor', 'playwright', '--salida', os.path.join(suite, 'tests', 'flujo'))
    tp = open(os.path.join(suite, 'tests', 'flujo', 'historia-7-cancelar-una-reserva.spec.ts'), encoding='utf-8').read()
    caso('M-108: la ruta de fixtures se calcula hasta la carpeta con playwright.config.ts (dos niveles: ../../src/soporte/fixtures)', rc == 0 and "from '../../src/soporte/fixtures'" in tp, out[:300])
    cob2 = subprocess.run([sys.executable, '-I', os.path.join(AQUI, 'cobertura-e2e.py'), os.path.join(suite, 'tests'), '--historias', h],
                          capture_output=True, text=True, encoding='utf-8', errors='replace')
    caso('M-108: cobertura-e2e sigue leyendo la traza del comentario con el describe de la Tarea y en una subcarpeta', cob2.returncode == 1 and '0 automatizado(s), 3 solo esqueleto' in cob2.stdout, cob2.stdout[:300])
    caso('M-108: cada Escenario recibe paso() y los pasos van con su nombre (la traza no cambia)', t.count("async ({ page, paso })") == 3 and t.count("await paso('") == 6 and t.count('page.goto(RUTA)') == 3 and 'BASE' not in t and 'E2E_BASE_URL' not in t)
    caso('las Notas para QA entran: la ruta va al goto y las lineas con valor como comentarios', "const RUTA = '/salas/1/reservas'" in t and 'page.goto(RUTA)' in t and 'BASE + RUTA' not in t and '// Rol / usuario de prueba: operador' in t and 'Datos iniciales: una reserva activa' in t)
    caso('lo que falta en las Notas para QA (completar / a definir) se avisa como pregunta a la Historia', 'AVISO la Historia no trae' in out and 'identificadores estables' in out and 'ambiente' in out and 'rol' not in out.split('no trae en sus Notas para QA:')[1].split('.')[0])
    # M-108 cierre: el goto va con la ruta sola (la URL es la del ambiente de la suite) aunque se pase --url, y la linea de
    # Identificadores sale sin las comillas invertidas de Markdown (antes quedaban sobrantes en el medio).
    h2 = os.path.join(tmp, 'historia-ids.md')
    escribir(h2, HISTORIA.replace('`<completar>`', '`btn-guardar`, `btn-cancelar` y `input-sala`'))
    salida2 = os.path.join(tmp, 'qa-ids', 'tests')
    rc, out = correr(h2, '--motor', 'playwright', '--salida', salida2, '--url', 'http://127.0.0.1:5173')
    t2 = open(os.path.join(salida2, 'historia-7-cancelar-una-reserva.spec.ts'), encoding='utf-8').read()
    caso('M-108: con --url, el esqueleto de Playwright no fija la URL (usa el ambiente de la suite) y el goto va con la ruta sola',
         rc == 0 and '127.0.0.1' not in t2 and 'baseURL' in t2 and 'page.goto(RUTA)' in t2 and 'E2E_AMBIENTE' not in t2 and 'AMBIENTE)' in t2, out[:200])
    caso('M-108: la linea Identificadores sale sin comillas invertidas, ni al borde ni en el medio',
         '// Identificadores: btn-guardar, btn-cancelar y input-sala' in t2 and '`' not in t2.split('test.describe')[0], t2[:600])
    rc, out = correr(h, '--motor', 'playwright', '--salida', salida)
    caso('si ya existe con todos los Escenarios: OK (0) y no se toca', rc == 0 and 'no se toca' in out)
    escribir(spec, t.replace('// Historia #7 %s Escenario: Cancelar una reserva ya cancelada' % MEDIO, '// (borrado)'))
    rc, out = correr(h, '--motor', 'playwright', '--salida', salida)
    caso('si ya existe y le falta un Escenario: HALLAZGO (1) y lo nombra, sin pisar', rc == 1 and 'ya cancelada' in out and '(borrado)' in open(spec, encoding='utf-8').read())
    rc, out = correr(h, '--motor', 'proceso', '--salida', salida)
    py = os.path.join(salida, 'historia-7-cancelar-una-reserva.test.py')
    caso('proceso: unittest con skip por Escenario y el Gherkin en el docstring', rc == 0 and os.path.isfile(py) and open(py, encoding='utf-8').read().count("@unittest.skip") == 3 and 'Cuando la cancelo' in open(py, encoding='utf-8').read())
    r = subprocess.run([sys.executable, '-m', 'py_compile', py], capture_output=True)
    caso('proceso: el archivo compila', r.returncode == 0)
    rc, out = correr(h, '--motor', 'http', '--salida', os.path.join(tmp, 'qa2'))
    py2 = os.path.join(tmp, 'qa2', 'historia-7-cancelar-una-reserva.test.py')
    caso('http: usa E2E_BASE_URL y urllib', rc == 0 and 'E2E_BASE_URL' in open(py2, encoding='utf-8').read())
    # tablero local por #id
    nucleo = os.path.join(tmp, 'nucleo')
    escribir(os.path.join(nucleo, 'cerebro-digital', 'reservas', 'backlog', '7-cancelar.md'), HISTORIA)
    rc, out = correr('#7', '--motor', 'playwright', '--nucleo', nucleo)
    caso('por #id del tablero local: lo encuentra y escribe en qa/e2e/tests del nucleo', rc == 0 and os.path.isfile(os.path.join(nucleo, 'qa', 'e2e', 'tests', 'historia-7-cancelar-una-reserva.spec.ts')), out[:300])
    rc, out = correr('#99', '--motor', 'playwright', '--nucleo', nucleo)
    caso('#id inexistente: SIN DATOS (2)', rc == 2)
    escribir(os.path.join(tmp, 'sin.md'), '---\nid: 8\ntipo: Historia\ntitulo: "Sin gherkin"\n---\n\n# Sin gherkin\n\nTexto libre.\n')
    rc, out = correr(os.path.join(tmp, 'sin.md'), '--motor', 'playwright', '--salida', salida)
    caso('Historia sin Gherkin: SIN DATOS (2) y manda a redactar', rc == 2 and 'redactar' in out)
    shutil.rmtree(tmp, ignore_errors=True)
    fallas = [n for n, ok, _ in ESPERADOS if not ok]
    print()
    print('%s -- %d de %d casos dieron lo esperado.' % ('OK' if not fallas else 'FALLA', len(ESPERADOS) - len(fallas), len(ESPERADOS)))
    return 1 if fallas else 0


if __name__ == '__main__':
    sys.exit(main())
