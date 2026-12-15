#!/usr/bin/env python3
"""Prueba de bin/cobertura-e2e.py sobre Historias y pruebas de mentira.
Se corre:  python -B bin/probar-cobertura-e2e.py   -> OK o FALLA, con el detalle de cada caso."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _prueba  # noqa: E402  -- M-085: el primer caso lanza `python -I`; el resto corre en este proceso

AQUI = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(AQUI, 'cobertura-e2e.py')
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


def main():
    print('== cobertura-e2e')
    tmp = tempfile.mkdtemp(prefix='probar-cob-')
    bl = os.path.join(tmp, 'backlog')
    escribir(os.path.join(bl, '3-cancelar.md'), '---\nid: 3\ntipo: Historia\ntitulo: "Cancelar una reserva"\n---\n\nEscenario: Cancelar una reserva activa\n  Dado x\n  Cuando y\n  Entonces z\n\nEscenario: Cancelar una ya cancelada\n  Dado x\n  Cuando y\n  Entonces z\n')
    escribir(os.path.join(bl, '4-ver.md'), '---\nid: 4\ntipo: Historia\ntitulo: "Ver las reservas"\n---\n\nEscenario: Sala sin reservas\n  Dado x\n  Cuando y\n  Entonces z\n')
    escribir(os.path.join(bl, '5-tarea.md'), '---\nid: 5\ntipo: Tarea\ntitulo: "Una Tarea"\n---\n\nEscenario: No cuenta (es Tarea)\n  Dado x\n')
    qa = os.path.join(tmp, 'qa')
    escribir(os.path.join(qa, 'tests', 'h3.spec.ts'), "import { test } from '@playwright/test';\n// Historia #3 %s Escenario: Cancelar una reserva activa\ntest('Escenario: Cancelar una reserva activa', async ({ page }) => {\n  await page.goto('/');\n});\n\n// Historia #3 %s Escenario: Cancelar una ya cancelada\ntest('Escenario: Cancelar una ya cancelada', async ({ page }) => {\n  test.fixme(true, 'sin automatizar');\n});\n" % (MEDIO, MEDIO))
    escribir(os.path.join(qa, 'node_modules', 'x', 'h.spec.ts'), '// Historia #4 %s Escenario: Sala sin reservas\n' % MEDIO)
    rc, out = correr(qa, '--historias', bl)
    caso('HALLAZGO (1): 1 automatizado, 1 esqueleto, 1 sin prueba; la Tarea no cuenta; node_modules se ignora', rc == 1 and '1 automatizado(s), 1 solo esqueleto, 1 sin prueba' in out and '3 Escenario(s)' in out, out[:400])
    rc, out = correr(qa, '--historias', bl, '--json')
    d = json.loads(out)
    caso('--json: filas con estado por Escenario', d['veredicto'] == 'HALLAZGO' and {f['escenario']: f['estado'] for f in d['filas']}['Cancelar una ya cancelada'] == 'esqueleto')
    escribir(os.path.join(qa, 'tests', 'h3.spec.ts'), "// Historia #3 %s Escenario: Cancelar una reserva activa\ntest('a', async () => {});\n// Historia #3 %s Escenario: Cancelar una ya cancelada\ntest('b', async () => {});\n" % (MEDIO, MEDIO))
    escribir(os.path.join(qa, 'tests', 'h4.test.py'), "# Historia #4 - Escenario: Sala sin reservas\ndef test_sala(): pass\n")
    rc, out = correr(qa, '--historias', bl, '--mermaid')
    caso('todo automatizado (traza con guion tambien vale): OK (0) y el mermaid', rc == 0 and 'pie title' in out, out[:300])
    rc, out = correr(qa, '--historias', os.path.join(bl, '4-ver.md'))
    caso('con un archivo de Historia suelto: OK (0)', rc == 0)
    rc, out = correr(os.path.join(tmp, 'no'), '--historias', bl)
    caso('carpeta de pruebas inexistente: SIN DATOS (2)', rc == 2)
    rc, out = correr(qa, '--historias', os.path.join(bl, '5-tarea.md'))
    caso('sin Historias con Gherkin: SIN DATOS (2)', rc == 2)
    # M-108 (molde fiel): el describe lleva el #<id> de la Tarea y la regla va al final del titulo; la traza de la Historia va
    # en el comentario de arriba. Las dos conviven y la cobertura de Escenarios sigue contando solo la traza.
    escribir(os.path.join(qa, 'tests', 'h3.spec.ts'), "import { test } from '../src/soporte/fixtures';\ntest.describe('#12 Cancelar reservas', () => {\n  // Historia #3 %s Escenario: Cancelar una reserva activa\n  test('1. se cancela [RN-RES-001]', async ({ paso }) => {\n    await paso('x', async () => {});\n  });\n\n  // Historia #3 %s Escenario: Cancelar una ya cancelada\n  test('2. no se cancela dos veces [RN-RES-002]', async ({ paso }) => {\n    test.fixme(true, 'sin automatizar');\n  });\n});\n" % (MEDIO, MEDIO))
    rc, out = correr(qa, '--historias', bl, '--json')
    d = json.loads(out)
    estados = {f['escenario']: f['estado'] for f in d['filas']}
    caso('M-108: con el describe de la Tarea (#12) y la regla en el titulo, la traza del comentario se sigue leyendo (1 automatizado, 1 esqueleto)',
         estados.get('Cancelar una reserva activa') == 'automatizada' and estados.get('Cancelar una ya cancelada') == 'esqueleto', str(estados))
    escribir(os.path.join(qa, 'tests', 'h3.spec.ts'), "test.describe('Historia #3 %s Cancelar reservas', () => {\n  test('Escenario: Cancelar una reserva activa', async () => {});\n});\n" % MEDIO)
    rc, out = correr(qa, '--historias', bl, '--json')
    estados = {f['escenario']: f['estado'] for f in json.loads(out)['filas']}
    caso('M-108: un describe con el numero de la Historia pero sin la traza "· Escenario:" no cuenta como prueba del Escenario', estados.get('Cancelar una reserva activa') == 'sin prueba', str(estados))
    # M-108 cierre: la ventana del Escenario termina en la proxima traza o la proxima declaracion de test, no en 12 lineas
    # fijas: el test.fixme(true, ...) de un esqueleto de 11 pasos (lo que genera bin/armar-e2e.py) queda a mas de 12 lineas de su traza.
    pasos = ''.join('    // Dado el paso %d\n' % k for k in range(1, 12))
    largo_ok = ''.join("    await paso('paso %d', async () => {});\n" % k for k in range(1, 16))
    escribir(os.path.join(qa, 'tests', 'h3.spec.ts'),
             "import { test } from '../src/soporte/fixtures';\ntest.describe('#12 Cancelar reservas', () => {\n"
             "  // Historia #3 %s Escenario: Cancelar una reserva activa\n  test('Escenario: Cancelar una reserva activa', async ({ page, paso }) => {\n%s"
             "    test.fixme(true, 'sin automatizar todavia: escribir los pasos de arriba');\n    await paso('x', async () => {});\n  });\n\n"
             "  // Historia #3 %s Escenario: Cancelar una ya cancelada\n  test('Escenario: Cancelar una ya cancelada', async ({ page, paso }) => {\n%s    await paso('ok', async () => {});\n  });\n});\n"
             % (MEDIO, pasos, MEDIO, largo_ok))
    rc, out = correr(qa, '--historias', bl, '--json')
    estados = {f['escenario']: f['estado'] for f in json.loads(out)['filas']}
    caso('M-108: un Escenario de 11 pasos con test.fixme(true, ...) a mas de 12 lineas de la traza cuenta como esqueleto, y el test automatizado de 15 lineas que sigue, no',
         estados.get('Cancelar una reserva activa') == 'esqueleto' and estados.get('Cancelar una ya cancelada') == 'automatizada', str(estados))
    # el fixme del cuerpo de un test NO se pasa al Escenario anterior ni al siguiente (cada uno mira solo el suyo)
    escribir(os.path.join(qa, 'tests', 'h3.spec.ts'),
             "// Historia #3 %s Escenario: Cancelar una reserva activa\ntest('Escenario: Cancelar una reserva activa', async () => {\n%s});\n"
             "// Historia #3 %s Escenario: Cancelar una ya cancelada\ntest('Escenario: Cancelar una ya cancelada', async () => {\n  test.fixme(true, 'x');\n});\n"
             "test('un test sin traza', async () => {\n  test.fixme(true, 'no es de nadie');\n});\n" % (MEDIO, largo_ok, MEDIO))
    rc, out = correr(qa, '--historias', bl, '--json')
    estados = {f['escenario']: f['estado'] for f in json.loads(out)['filas']}
    caso('M-108: dos tests seguidos, el primero largo y sin fixme: el fixme del segundo y el de un test sin traza no le cuentan al primero',
         estados.get('Cancelar una reserva activa') == 'automatizada' and estados.get('Cancelar una ya cancelada') == 'esqueleto', str(estados))
    # unittest: el decorador va antes del def y el cuerpo puede ser largo
    escribir(os.path.join(qa, 'tests', 'h3.spec.ts'), "// nada\n")
    escribir(os.path.join(qa, 'tests', 'test_h3.py'),
             "import unittest\nclass T(unittest.TestCase):\n    # Historia #3 %s Escenario: Cancelar una reserva activa\n    def test_a(self):\n%s        self.assertTrue(True)\n\n"
             "    # Historia #3 %s Escenario: Cancelar una ya cancelada\n    @unittest.skip('sin automatizar')\n    def test_b(self):\n        pass\n" % (MEDIO, ''.join('        x = %d\n' % k for k in range(20)), MEDIO))
    rc, out = correr(qa, '--historias', bl, '--json')
    estados = {f['escenario']: f['estado'] for f in json.loads(out)['filas']}
    caso('M-108: en unittest, el skip del segundo test no se le pasa al primero (de 20 lineas)',
         estados.get('Cancelar una reserva activa') == 'automatizada' and estados.get('Cancelar una ya cancelada') == 'esqueleto', str(estados))
    shutil.rmtree(tmp, ignore_errors=True)
    fallas = [n for n, ok, _ in ESPERADOS if not ok]
    print()
    print('%s -- %d de %d casos dieron lo esperado.' % ('OK' if not fallas else 'FALLA', len(ESPERADOS) - len(fallas), len(ESPERADOS)))
    return 1 if fallas else 0


if __name__ == '__main__':
    sys.exit(main())
