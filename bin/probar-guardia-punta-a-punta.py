#!/usr/bin/env python3
"""Prueba de bin/guardia-punta-a-punta.py, sin red y sin tocar la marca real.

    python bin/probar-guardia-punta-a-punta.py

Sale 0 si todos los casos dan lo esperado, 1 si alguno no.

Los comandos copian los de la skill probar-punta-a-punta (paso 4 y la tabla de la suite) y el que se
cuela cuando una corrida se lanza a mano sin la skill (`node scripts/correr.mjs --lento …`).
"""

import datetime as dt
import importlib.util
import json
import os
import sys
import tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("guardia", os.path.join(AQUI, "guardia-punta-a-punta.py"))
g = importlib.util.module_from_spec(spec)
spec.loader.exec_module(g)

E2E = "C:/x/proyecto/qa/e2e"
CORRIDAS = [
    f'cd "{E2E}" && node scripts/evidencia.mjs 1234 --lento',
    f"Set-Location '{E2E}'; $env:AMBIENTE='local'; node scripts/evidencia.mjs 1235 --rapido",
    "node scripts/correr.mjs --lento tests/reservas/cancelar.spec.ts",
    f'cd "{E2E}" && node scripts\\correr.mjs --sin-pantalla --grep-invert "#[0-9]"',
    "node node_modules/@playwright/test/cli.js test --grep reservas",
    "npx playwright test tests/humo.spec.ts",
    f'cd "{E2E}" && npm run test:lento',
    f'cd "{E2E}" && npm test',
    f'cd "{E2E}" && npm run evidencia -- 1236',
    'orca terminal create --command "node scripts/correr.mjs --lento"',
    "powershell -Command \"Set-Location x; node scripts/evidencia.mjs 1234\"",
    "AMBIENTE=local E2E_IA=claude node scripts/evidencia.mjs 1234 --lento",
    "node --env-file=.env scripts/correr.mjs",
    'node "C:/Mis Documentos/proyecto/qa/e2e/scripts/correr.mjs" --lento',
    "npx --yes playwright test",
    f'cd "C:/x/proyecto/qa/mi-app-e2e" && npm run test:lento',
    "npx playwright@1.64.1 test",
    "pnpm exec playwright test",
    "node scripts/evidencia.mjs 1 && node node_modules/@playwright/test/cli.js test --list",
    "git status; node scripts/correr.mjs",
    "NPX PLAYWRIGHT TEST",
    "NODE scripts/Correr.mjs",
]
# Parado en la suite, estas dos si son corridas (el resto de NO_CORRIDAS no lo es nunca).
LAS_QUE_SI_PARADO_EN_LA_SUITE = {"corepack pnpm test", "npm test"}
NO_CORRIDAS = [
    "",
    "git status",
    "node node_modules/@playwright/test/cli.js test --list --reporter=json --grep \"#1234\"",
    "grep -n correr.mjs scripts/*.mjs",
    "cat scripts/evidencia.mjs",
    "node scripts/entorno-local.mjs levantar",
    "node scripts/evidencia-resumen.mjs 1234 --desde 2026-12-14T12:00:00Z",
    "corepack pnpm test",
    "npm test",
    "python bin/guardia-punta-a-punta.py marcar",
    'git commit -m "docs: la skill corre node scripts/correr.mjs --lento"',
    "grep -rn 'node scripts/evidencia.mjs' cerebro-digital",
    'gemini -p "corré node scripts/evidencia.mjs 1234 y decime qué pasa"',
    "git commit -F - <<'EOF'\nfix: guardia\n\nnode scripts/correr.mjs ya no se cuela\nEOF",
    "npx playwright install ffmpeg",
    "npm ci",
    "node scripts/cobertura.mjs --json --tareas 1234",
    'cd "C:/x/proyecto/qa/plantillas/playwright" && npm test',
    'cd "C:/x/proyecto/back" && npm test',
]

fallas = []
casos = [0]


def esperar(nombre, obtenido, esperado):
    casos[0] += 1
    if obtenido != esperado:
        fallas.append(f"{nombre}: dio {obtenido!r}, se esperaba {esperado!r}")


def hook(comando, ruta, ahora=None, herramienta="Bash"):
    entrada = json.dumps({"tool_name": herramienta, "tool_input": {"command": comando}})
    return g.revisar(entrada, ruta, ahora)


# Las corridas sin la suite en el comando se frenan con la carpeta de trabajo en la suite (el hook manda su cwd); con la
# carpeta de otro proyecto, o sin carpeta, es un Playwright ajeno y no se frena. Las que ya nombran la suite, siempre.
for c in CORRIDAS:
    esperar(f"es corrida (parado en la suite): {c}", g.es_corrida(c, E2E), True)
    if g._es_contexto_e2e(c):
        esperar(f"es corrida (comando con la suite, sin carpeta): {c}", g.es_corrida(c), True)
        esperar(f"es corrida (comando con la suite, desde otra carpeta): {c}", g.es_corrida(c, "C:/x/proyecto/front/app"), True)
    else:
        esperar(f"no es corrida (otro proyecto, sin carpeta): {c}", g.es_corrida(c), False)
        esperar(f"no es corrida (otro proyecto, parado en el front): {c}", g.es_corrida(c, "C:/x/proyecto/front/app"), False)
for c in NO_CORRIDAS:
    esperar(f"no es corrida: {c}", g.es_corrida(c), False)
    if not c.startswith("cd "):  # un cd propio cambia la carpeta de trabajo y la guardia no la sigue (del lado seguro)
        esperar(f"no es corrida (parado en la suite): {c}", g.es_corrida(c, E2E), c in LAS_QUE_SI_PARADO_EN_LA_SUITE)

# El hallazgo de la auditoria: Playwright de otro proyecto no se frena, y --prefix / --dir no esquivan la guardia.
PREFIJO = [
    "npm --prefix qa/e2e test",
    "npm run --prefix qa/e2e evidencia -- 12",
    "npm --prefix=qa/e2e run test:lento",
    "pnpm --dir qa/e2e test",
    "pnpm -C qa/mi-app-e2e exec playwright test",
    "yarn --cwd qa/e2e test",
    "npx --prefix qa/e2e playwright test",
    "corepack pnpm --dir qa/e2e test",
    "cd qa/e2e && npx playwright test",
    "cd qa/e2e && node scripts/correr.mjs --lento",
]
for c in PREFIJO:
    esperar(f"es corrida (prefijo o carpeta de la suite): {c}", g.es_corrida(c), True)
    esperar(f"es corrida (prefijo o carpeta de la suite, parado en el front): {c}", g.es_corrida(c, "C:/x/proyecto/front/app"), True)
OTRO_PROYECTO = [
    "cd front/app && npx playwright test",
    "cd front/app && node scripts/correr.mjs",
    "npm --prefix front/app test",
    "npm run --prefix back/api evidencia",
    "pnpm --dir front/app exec playwright test",
    "pnpm -C front/app test",
    "yarn --cwd front/app playwright test",
    "node node_modules/@playwright/test/cli.js test --grep humo",
]
for c in OTRO_PROYECTO:
    esperar(f"no es corrida (otro proyecto, sin carpeta): {c}", g.es_corrida(c), False)
    esperar(f"no es corrida (otro proyecto, parado en el front): {c}", g.es_corrida(c, "C:/x/proyecto/front/app"), False)
# Parado en la suite, el prefijo que apunta a otro lado no es la suite; y "--prefix ." es la carpeta de trabajo.
esperar("parado en la suite, --prefix a otro proyecto", g.es_corrida("npm --prefix ../../front/app test", E2E), False)
esperar("parado en la suite, --prefix .", g.es_corrida("npm --prefix . test", E2E), True)
esperar("parado en el front, --prefix .", g.es_corrida("npm --prefix . test", "C:/x/proyecto/front/app"), False)

with tempfile.TemporaryDirectory() as tmp:
    marca = os.path.join(tmp, "guardia.json")
    ahora = dt.datetime(2026, 11, 13, 12, 0, tzinfo=dt.timezone.utc)

    # Sin marca: frena las corridas y deja pasar lo demás.
    esperar("sin marca, corrida", hook(CORRIDAS[0], marca, ahora), 2)
    esperar("sin marca, corrida en PowerShell", hook(CORRIDAS[1], marca, ahora, "PowerShell"), 2)
    esperar("sin marca, otro comando", hook("git status", marca, ahora), 0)
    parado = json.dumps({"tool_name": "Bash", "cwd": E2E, "tool_input": {"command": "npm test"}})
    esperar("sin marca, npm test parado en qa/e2e", g.revisar(parado, marca, ahora), 2)
    afuera = json.dumps({"tool_name": "Bash", "cwd": "C:/x/proyecto/front", "tool_input": {"command": "npm test"}})
    esperar("sin marca, npm test en otra carpeta", g.revisar(afuera, marca, ahora), 0)

    def escribir(desde):
        with open(marca, "w", encoding="utf-8") as f:
            json.dump({"desde": desde}, f)

    escribir((ahora - dt.timedelta(minutes=10)).isoformat())
    esperar("marca de hace 10 min", hook(CORRIDAS[0], marca, ahora), 0)

    escribir((ahora - dt.timedelta(minutes=g.VIGENCIA_MINUTOS + 1)).isoformat())
    esperar("marca vencida", hook(CORRIDAS[0], marca, ahora), 2)

    escribir((ahora + dt.timedelta(minutes=5)).isoformat())
    esperar("marca del futuro", hook(CORRIDAS[0], marca, ahora), 2)

    escribir("no es una fecha")
    esperar("marca rota", hook(CORRIDAS[0], marca, ahora), 2)

    escribir("2026-12-14T11:50:00")
    esperar("marca sin zona horaria", hook(CORRIDAS[0], marca, ahora), 2)

    # El repositorio propio de QA (E2E_PROYECTO): un npm test parado ahi tambien es una corrida.
    propio = json.dumps({"tool_name": "Bash", "cwd": "D:/otro/repo-de-qa", "tool_input": {"command": "npm test"}})
    esperar("sin E2E_PROYECTO, npm test en otro repo", g.revisar(propio, marca, ahora), 0)
    anterior = os.environ.get("E2E_PROYECTO")
    os.environ["E2E_PROYECTO"] = "D:/otro/repo-de-qa"
    try:
        esperar("con E2E_PROYECTO, npm test en ese repo", g.revisar(propio, marca, ahora), 2)
        esperar("con E2E_PROYECTO, npm test en la suite", g.revisar(parado, marca, ahora), 2)
        esperar("con E2E_PROYECTO, otra carpeta", g.revisar(afuera, marca, ahora), 0)
    finally:
        if anterior is None:
            os.environ.pop("E2E_PROYECTO", None)
        else:
            os.environ["E2E_PROYECTO"] = anterior

    # JSON del hook que no se entiende: deja pasar (una guardia rota no frena la terminal).
    esperar("entrada rota", g.revisar("{no es json", marca, ahora), 0)
    esperar("sin tool_input", g.revisar(json.dumps({"tool_name": "Bash"}), marca, ahora), 0)

if fallas:
    print(f"FALLAN {len(fallas)} caso(s):")
    for f in fallas:
        print(f"  - {f}")
    sys.exit(1)
print(f"OK: {casos[0]} casos.")
