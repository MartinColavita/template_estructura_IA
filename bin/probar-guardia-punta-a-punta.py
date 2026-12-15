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
# Re-auditoria: `cd` encadenados, `npm exec`, `-w`, `npx -p` y el binario de Playwright directo.
OTRAS_FORMAS = [
    "cd qa && cd e2e && npx playwright test",
    "cd qa; cd e2e; npx playwright test tests/humo.spec.ts",
    "cd qa/ && cd e2e && npm test",
    'cd C:/x/proyecto && cd qa && cd mi-app-e2e && node scripts/correr.mjs --lento',
    "pushd qa/e2e && npx playwright test",
    "Set-Location qa; Set-Location e2e; npx playwright test",
    "cd qa/e2e && cd ../e2e && npx playwright test",
    "npm exec playwright test",
    "npm exec -- playwright test --grep humo",
    "npm x playwright test",
    "npm -w qa/e2e test",
    "npm --workspace qa/e2e run evidencia -- 12",
    "npm --workspace=qa/e2e test",
    "npx -p @playwright/test playwright test",
    "npx --package @playwright/test playwright test",
    "node_modules/.bin/playwright test",
    "./node_modules/.bin/playwright test --grep humo",
    "C:/x/proyecto/qa/e2e/node_modules/.bin/playwright.cmd test",
]
for c in OTRAS_FORMAS:
    esperar(f"es corrida (cd encadenado, npm exec, -w, npx -p, binario) parado en la suite: {c}", g.es_corrida(c, E2E), True)
    if "qa/e2e" in c or "cd e2e" in c or "mi-app-e2e" in c or "e2e" in c:
        esperar(f"es corrida (la suite sale del comando) desde la raiz: {c}", g.es_corrida(c, "C:/x/proyecto"), True)
SOLO_EN_LA_SUITE = [c for c in OTRAS_FORMAS if "e2e" not in c]
for c in SOLO_EN_LA_SUITE:
    esperar(f"no es corrida (mismo comando, parado en el front): {c}", g.es_corrida(c, "C:/x/proyecto/front/app"), False)
# Un cd a otro proyecto saca el comando de la suite, aunque el cwd del hook sea la suite; y volver a la suite lo entra.
esperar("parado en la suite, cd a otro proyecto y Playwright", g.es_corrida("cd ../../front/app && npx playwright test", E2E), False)
esperar("parado en la suite, cd .. dos veces a otro proyecto", g.es_corrida("cd .. && cd .. && cd front && npx playwright test", E2E), False)
esperar("parado en la suite, cd ../../front/app y de vuelta a la suite", g.es_corrida("cd ../../front/app && cd ../../qa/e2e && npx playwright test", E2E), True)
esperar("cd a otro proyecto y npm --prefix a la suite", g.es_corrida("cd front/app && npm --prefix ../../qa/e2e test"), True)
esperar("npm -w en otro proyecto", g.es_corrida("npm -w front/app test", E2E), False)
esperar("pnpm -w (workspace root, sin valor) parado en la suite sigue siendo la suite", g.es_corrida("pnpm -w exec playwright test", E2E), True)
esperar("npx -p no se confunde con la carpeta", g.es_corrida("npx -p @playwright/test playwright test", "C:/x/proyecto/front/app"), False)
esperar("el binario de Playwright con --list no se frena", g.es_corrida("./node_modules/.bin/playwright test --list", E2E), False)
esperar("playwright install no es una corrida", g.es_corrida("./node_modules/.bin/playwright install chromium", E2E), False)
# Parado en la suite, el prefijo que apunta a otro lado no es la suite; y "--prefix ." es la carpeta de trabajo.
esperar("parado en la suite, --prefix a otro proyecto", g.es_corrida("npm --prefix ../../front/app test", E2E), False)
esperar("parado en la suite, --prefix .", g.es_corrida("npm --prefix . test", E2E), True)
esperar("parado en el front, --prefix .", g.es_corrida("npm --prefix . test", "C:/x/proyecto/front/app"), False)

# Auditoria del cierre: comillas impares y contexto por tramo.
TEMP_AJENA = "C:/Users/x/AppData/Local/Temp/copia"
RAIZ_PROYECTO = "C:/x/proyecto"
COMILLAS_Y_TRAMOS = [
    # Un \" de bash dentro de comillas: se reintenta con la semantica de bash y se parte bien en tramos.
    ('echo "a \\"b" ; npx playwright test', TEMP_AJENA, False),
    ('echo "a \\"b" ; npx playwright test', E2E, True),
    ('git commit -m "docs: npx playwright test y un \\" suelto"', RAIZ_PROYECTO, False),
    # Una comilla suelta que ni bash cierra: el texto entero, sólo con la suite en el comando o la carpeta y sin --list.
    ("echo don't && npx playwright test --list", E2E, False),
    ("echo don't && npx playwright test --list", RAIZ_PROYECTO, False),
    ("echo don't && npx playwright test", E2E, True),
    ("echo don't && npx playwright test", RAIZ_PROYECTO, False),
    ("echo don't && npx playwright test", TEMP_AJENA, False),
    ("echo don't && cd qa/e2e && npx playwright test", RAIZ_PROYECTO, True),
    # Contexto por tramo: un qa/e2e en otro tramo (commit, grep) no vuelve suite al resto; un cd a otro lado manda.
    ('cd front && npm test && git commit -m "toca qa/e2e"', RAIZ_PROYECTO, False),
    ('git grep "qa/e2e" && cd front/app && npm test', RAIZ_PROYECTO, False),
    ('git grep "qa/e2e" && npm test', RAIZ_PROYECTO, False),
    ('git grep "qa/e2e" && npm test', E2E, True),
    ('cd front/app && npx playwright test --config ../../qa/e2e/playwright.config.ts', RAIZ_PROYECTO, True),
    # El comando lanzado con --command hereda la carpeta que dejaron los cd.
    ('cd qa/e2e && orca terminal create --command "npm test"', RAIZ_PROYECTO, True),
]
# Re-verificacion del cierre: al releer como bash, la barra de una ruta de Windows no se come la suite; y el --list
# de la reserva cuenta solo en el tramo de la corrida.
COMILLAS_Y_TRAMOS += [
    ('cd qa\\e2e && echo "a \\"b" && npx playwright test', RAIZ_PROYECTO, True),
    ('cd C:\\x\\proyecto\\qa\\e2e && echo "a \\"b" && npx playwright test', "", True),
    ('cd qa\\mi-app-e2e; echo "a \\"b"; node scripts\\correr.mjs', RAIZ_PROYECTO, True),
    ('cd front\\app && echo "a \\"b" && npx playwright test', RAIZ_PROYECTO, False),
    ('cd qa\\e2e && echo "a \\"b" && npx playwright test --list', RAIZ_PROYECTO, False),
    ("cd qa/e2e && echo don't --list && npx playwright test", RAIZ_PROYECTO, True),
    ("echo don't --list; npx playwright test", E2E, True),
    ("echo don't | npx playwright test --grep humo --list", E2E, False),
    ("echo don't && node scripts/evidencia.mjs 12 && npx playwright test --list", E2E, True),
]
for c, carpeta_hook, esperado in COMILLAS_Y_TRAMOS:
    esperar(f"comillas y tramos ({carpeta_hook}): {c}", g.es_corrida(c, carpeta_hook), esperado)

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

# ---------------------------------------------------------------------------------------------------------------------
# M-108: el ambiente de la corrida. Sin ambiente desplegado autorizado se prueba en local (lo decide el dev); la marca guarda el
# ambiente elegido, y el desplegado exige el OK de bin/activo-autorizado.py para la URL de E2E_URL_DESA.
# ---------------------------------------------------------------------------------------------------------------------
CABECERA = ("| Alias | Tipo | Ambiente | Destino | Expuesto a internet | Criticidad | Nivel máximo para la IA | Pruebas dinámicas | "
            "Ventana de cambios | Dueño (rol) |\n|---|---|---|---|---|---|---|---|---|---|\n")
URL_DESA = "https://desa.example.test"
FILAS_INV = (
    f"| `app-desa` | url | prueba | {URL_DESA} | sí | media | N0 | activo | | producto |\n"
    "| `app-pasiva` | url | prueba | https://pasiva.example.test | sí | media | N0 | pasivo | | producto |\n"
    "| `app-prod` | url | produccion | https://prod.example.test | sí | alta | N0 | activo | | producto |\n"
    "| `app-ajena` | url | prueba | https://ajena.example.test | sí | media | N0 | activo | | producto |\n"
    "| `api-desa` | url | prueba | https://api.example.test | sí | media | N0 | activo | | producto |\n"
    "| `api-pasiva` | url | prueba | https://api-pasiva.example.test | sí | media | N0 | pasivo | | producto |\n"
)


def escribir_archivo(ruta, texto):
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    with open(ruta, "w", encoding="utf-8", newline="\n") as f:
        f.write(texto)


with tempfile.TemporaryDirectory() as tmp:
    raiz = os.path.join(tmp, "raiz")
    suite = os.path.join(raiz, "qa", "e2e")
    escribir_archivo(os.path.join(suite, "playwright.config.ts"), "// suite\n")
    escribir_archivo(os.path.join(raiz, "cerebro-digital", "modulo-a", "operacion", "inventario.md"),
                     "---\nid: inventario\n---\n\n" + CABECERA + FILAS_INV)
    entorno_env = os.path.join(suite, ".env")
    marca = os.path.join(tmp, ".claude", "guardia.json")
    ahora = dt.datetime(2026, 12, 14, 12, 0, tzinfo=dt.timezone.utc)
    VACIO = {}   # el entorno del hook, sin AMBIENTE ni URLs

    def corrida(comando, cwd=suite):
        return json.dumps({"tool_name": "Bash", "cwd": cwd, "tool_input": {"command": comando}})

    reloj = [ahora]

    def revisar_(comando, cwd=suite, base=VACIO):
        return g.revisar_con_motivo(corrida(comando, cwd), marca, reloj[0], raiz, base)

    def con_marca(ambiente=None, url=""):
        d = {"desde": ahora.isoformat()}
        if ambiente is not None:
            d.update({"ambiente": ambiente, "url": url})
        escribir_archivo(marca, json.dumps(d))

    def ambiente_(comando, cwd=suite, base=VACIO):
        cs = g.analizar(comando, cwd)
        return g.ambiente_de(cs[0], raiz, base) if cs else None

    # --- qué ambiente va a tener la corrida
    escribir_archivo(entorno_env, f"# la suite\nE2E_URL_DESA={URL_DESA}\n")
    esperar("sin AMBIENTE: local", ambiente_("npm test"), ("local", ""))
    esperar("AMBIENTE=desa delante del comando: desa y su URL", ambiente_("AMBIENTE=desa node scripts/evidencia.mjs 12"), ("desa", URL_DESA))
    esperar("AMBIENTE=DESA (mayusculas): desa", ambiente_("AMBIENTE=DESA npm test"), ("desa", URL_DESA))
    esperar("$env:AMBIENTE='desa'; en un tramo anterior (PowerShell)", ambiente_("$env:AMBIENTE='desa'; npm test"), ("desa", URL_DESA))
    esperar("$env:AMBIENTE = 'desa' con espacios (PowerShell)", ambiente_("$env:AMBIENTE = 'desa'; node scripts/correr.mjs"), ("desa", URL_DESA))
    esperar("export AMBIENTE=desa && (bash)", ambiente_("export AMBIENTE=desa && npm test"), ("desa", URL_DESA))
    esperar("set AMBIENTE=desa&& (cmd)", ambiente_("set AMBIENTE=desa&& npm test"), ("desa", URL_DESA))
    esperar("AMBIENTE=desa en un tramo propio de bash", ambiente_("AMBIENTE=desa; npx playwright test"), ("desa", URL_DESA))
    esperar("AMBIENTE=local delante pisa al .env con desa", (escribir_archivo(entorno_env, f"AMBIENTE=desa\nE2E_URL_DESA={URL_DESA}\n"), ambiente_("AMBIENTE=local npm test"))[1], ("local", ""))
    esperar("el .env con AMBIENTE=desa y sin nada en el comando: desa", ambiente_("npm test"), ("desa", URL_DESA))
    esperar("AMBIENTE='desa' con comillas y comentario en el .env", (escribir_archivo(entorno_env, f"AMBIENTE='desa'   # el desplegado\nexport E2E_URL_DESA=\"{URL_DESA}\"\n"), ambiente_("npm test"))[1], ("desa", URL_DESA))
    esperar("el entorno del hook (AMBIENTE) pisa al .env", ambiente_("npm test", base={"AMBIENTE": "local"}), ("local", ""))
    escribir_archivo(entorno_env, f"E2E_URL_DESA={URL_DESA}\n")
    esperar("E2E_BASE_URL de otra maquina con AMBIENTE=local: externo", ambiente_("E2E_BASE_URL=https://ajena.example.test npm test"), ("externo", "https://ajena.example.test"))
    esperar("E2E_BASE_URL a localhost: sigue siendo local", ambiente_("E2E_BASE_URL=http://localhost:3000 npm test"), ("local", ""))
    esperar("AMBIENTE=desa con E2E_BASE_URL: la URL que cuenta es la de E2E_BASE_URL", ambiente_("AMBIENTE=desa E2E_BASE_URL=https://ajena.example.test npm test"), ("desa", "https://ajena.example.test"))
    esperar("AMBIENTE=desa sin E2E_URL_DESA en ningun lado: desa sin URL", (escribir_archivo(entorno_env, "# vacio\n"), ambiente_("AMBIENTE=desa npm test"))[1], ("desa", ""))
    esperar("un AMBIENTE que no existe no es local", ambiente_("AMBIENTE=prod npm test")[0], "prod")
    esperar("parado en otra carpeta, el .env de la suite sale de --prefix", ambiente_("AMBIENTE=desa npm --prefix qa/e2e test", raiz)[0], "desa")
    escribir_archivo(entorno_env, f"E2E_URL_DESA={URL_DESA}\n")

    # --- npm run auth:login es una corrida (abre el navegador contra la app)
    for c in ("npm run auth:login", "pnpm auth:login", "pnpm run auth:login", "yarn run auth:login", "corepack pnpm run auth:login"):
        esperar(f"auth:login en la suite es una corrida: {c}", g.es_corrida(c, suite), True)
        esperar(f"auth:login en otro proyecto no lo es: {c}", g.es_corrida(c, "C:/x/proyecto/front/app"), False)
    esperar("npm --prefix qa/e2e run auth:login es una corrida", g.es_corrida("npm --prefix qa/e2e run auth:login", raiz), True)
    esperar("auth:login sin marca: frena", revisar_("npm run auth:login")[0], 2)
    con_marca("local", "")
    esperar("auth:login con marca de local: pasa", revisar_("npm run auth:login")[0], 0)
    esperar("auth:login con AMBIENTE=desa y marca de local: frena", revisar_("AMBIENTE=desa npm run auth:login")[0], 2)

    # --- revisar: la marca autoriza un ambiente y una URL
    esperar("marca de local, corrida local: pasa", revisar_("npm test")[0], 0)
    cod, msg = revisar_("AMBIENTE=desa node scripts/evidencia.mjs 12")
    esperar("marca de local, AMBIENTE=desa en el comando: frena y dice por que", (cod, "la marca es de local" in msg, URL_DESA in msg), (2, True, True))
    esperar("marca de local, AMBIENTE=desa en un export: frena", revisar_("export AMBIENTE=desa && npm test")[0], 2)
    esperar("marca de local, $env:AMBIENTE='desa' (PowerShell): frena", revisar_("$env:AMBIENTE='desa'; node scripts/evidencia.mjs 12")[0], 2)
    escribir_archivo(entorno_env, f"AMBIENTE=desa\nE2E_URL_DESA={URL_DESA}\n")
    esperar("marca de local, AMBIENTE=desa en el .env de la suite: frena", revisar_("npm test")[0], 2)
    esperar("marca de local, AMBIENTE=desa en el .env pero el comando lo pisa con local: pasa", revisar_("AMBIENTE=local npm test")[0], 0)
    con_marca(None)
    esperar("una marca vieja (sin ambiente) vale como local: no habilita desa", revisar_("npm test")[0], 2)
    esperar("una marca vieja (sin ambiente) deja correr en local", revisar_("AMBIENTE=local npm test")[0], 0)
    con_marca("desa", URL_DESA)
    esperar("marca de desa con su URL, AMBIENTE=desa: pasa", revisar_("npm test")[0], 0)
    esperar("marca de desa con su URL (con barra y mayusculas en el host): pasa", (con_marca("desa", "HTTPS://Desa.Example.test/"), revisar_("npm test")[0])[1], 0)
    con_marca("desa", "https://otra.example.test")
    cod, msg = revisar_("npm test")
    esperar("marca de desa para otra URL: frena", (cod, "otra URL" in msg), (2, True))
    con_marca("desa", URL_DESA)
    escribir_archivo(entorno_env, "AMBIENTE=desa\nE2E_URL_DESA=https://cambiada.example.test\n")
    esperar("la URL del .env cambio despues de marcar: frena", revisar_("npm test")[0], 2)
    esperar("E2E_BASE_URL a otra URL con la marca de desa: frena", revisar_("E2E_BASE_URL=https://ajena.example.test npm test")[0], 2)
    escribir_archivo(entorno_env, "AMBIENTE=desa\n")
    cod, msg = revisar_("npm test")
    esperar("AMBIENTE=desa sin E2E_URL_DESA: frena aunque haya marca de desa", (cod, "E2E_URL_DESA" in msg), (2, True))
    escribir_archivo(entorno_env, f"E2E_URL_DESA={URL_DESA}\n")
    esperar("marca de desa y una corrida local: pasa", revisar_("npm test")[0], 0)
    con_marca("externo", "https://ajena.example.test")
    esperar("marca externo para esa URL: pasa", revisar_("E2E_BASE_URL=https://ajena.example.test npm test")[0], 0)
    esperar("marca externo y AMBIENTE=desa: frena", revisar_("AMBIENTE=desa npm test")[0], 2)
    con_marca("local", "")
    esperar("marca de local y una URL externa: frena", revisar_("E2E_BASE_URL=https://ajena.example.test npm test")[0], 2)
    esperar("un comando que no es una corrida nunca se frena por el ambiente", revisar_("AMBIENTE=desa git status")[0], 0)
    esperar("una corrida listada (--list) con AMBIENTE=desa no se frena", revisar_("AMBIENTE=desa npx playwright test --list")[0], 0)
    esperar("AMBIENTE=desa en otra carpeta que no es la suite, no es una corrida", revisar_("AMBIENTE=desa npm test", "C:/x/proyecto/front/app")[0], 0)
    try:
        os.remove(marca)
    except OSError:
        pass
    esperar("sin marca, AMBIENTE=desa: frena con el mensaje de siempre", revisar_("AMBIENTE=desa npm test"), (2, g.MENSAJE))

    # --- envoltorios de entorno: env, cross-env, npx dotenv, env-cmd (auditoria de la tanda de cierre)
    escribir_archivo(os.path.join(suite, ".env.desa"), f"AMBIENTE=desa\nE2E_URL_DESA={URL_DESA}\n")
    ENVOLTORIOS = [
        "env npm test", "env AMBIENTE=desa npm test", "env -i AMBIENTE=desa node scripts/evidencia.mjs 12",
        "env -u FOO AMBIENTE=desa npm test", "cross-env AMBIENTE=desa npm test", "npx cross-env AMBIENTE=desa npm test",
        "npx --yes cross-env AMBIENTE=desa npx playwright test", "npx dotenv -e .env.desa -- npm test", "dotenv -e .env.desa -- npm test",
        "npx --yes dotenv-cli -e .env.desa -- npm run evidencia -- 12", "env-cmd -f .env.desa npm test",
        "pnpm dlx cross-env AMBIENTE=desa pnpm test", "corepack pnpm exec cross-env AMBIENTE=desa pnpm test",
    ]
    for c in ENVOLTORIOS:
        esperar(f"con envoltorio de entorno, es corrida (parado en la suite): {c}", g.es_corrida(c, suite), True)
        esperar(f"con envoltorio de entorno, parado en el front no es corrida: {c}", g.es_corrida(c, "C:/x/proyecto/front/app"), False)
    for c in ("env", "env FOO=1 git status", "cross-env X=1 git status", "npx dotenv -e .env -- git status", "npx playwright install chromium",
              "env AMBIENTE=desa grep x archivo", "npx cross-env X=1 npm ci", "dotenv -e .env.desa -- node scripts/cobertura.mjs"):
        esperar(f"con envoltorio de entorno, no es corrida: {c}", g.es_corrida(c, suite), False)
    for c, esperado in (("env AMBIENTE=desa npm test", ("desa", URL_DESA)), ("cross-env AMBIENTE=desa npm test", ("desa", URL_DESA)),
                        ("npx cross-env AMBIENTE=desa node scripts/correr.mjs", ("desa", URL_DESA)),
                        ("npx dotenv -e .env.desa -- npm test", ("desa", URL_DESA)), ("env-cmd -f .env.desa npm test", ("desa", URL_DESA)),
                        ("dotenv -e .env.inexistente -- npm test", ("local", "")), ("env AMBIENTE=local npm test", ("local", "")),
                        ("env E2E_BASE_URL=https://ajena.example.test npm test", ("externo", "https://ajena.example.test"))):
        esperar(f"ambiente con envoltorio: {c}", ambiente_(c), esperado)
    con_marca("local", "")
    for c in ("env AMBIENTE=desa npm test", "cross-env AMBIENTE=desa npm test", "npx dotenv -e .env.desa -- npm test", "env-cmd -f .env.desa npm test"):
        esperar(f"marca de local: frena {c}", revisar_(c)[0], 2)
    esperar("marca de local, env npm test (local): pasa", revisar_("env npm test")[0], 0)
    os.remove(marca)
    esperar("sin marca, env npm test: frena (es una corrida)", revisar_("env npm test")[0], 2)

    # --- re-verificacion: lo del tramo de afuera vale dentro de sh -c / bash -c / powershell -Command / cmd /c
    escribir_archivo(entorno_env, f"E2E_URL_DESA={URL_DESA}\n")
    escribir_archivo(os.path.join(suite, ".env.local2"), "AMBIENTE=local\n")
    con_marca("local", "")
    ADENTRO = [
        'AMBIENTE=desa sh -c "npm test"', 'env AMBIENTE=desa sh -c "npm test"', 'env AMBIENTE=desa bash -c "npm test"',
        'npx dotenv -e .env.desa -- sh -c "npm test"', 'cross-env AMBIENTE=desa sh -c "npm test"', 'bash -c "AMBIENTE=desa npm test"',
        "$env:AMBIENTE='desa'; powershell -Command \"npm test\"", 'AMBIENTE=desa cmd /c "npm test"', 'export AMBIENTE=desa && sh -c "node scripts/evidencia.mjs 12"',
        'env AMBIENTE=desa sh -c "sh -c \'npm test\'"', 'env-cmd -f .env.desa sh -c "npm test"',
        'AMBIENTE=desa orca terminal create --command "npm test"',
    ]
    for c in ADENTRO:
        esperar(f"el ambiente de afuera vale dentro de -c (marca de local): frena {c}", revisar_(c)[0], 2)
    for c in ('sh -c "npm test"', 'AMBIENTE=local sh -c "npm test"', 'env AMBIENTE=local bash -c "npm test"', 'cross-env FOO=1 sh -c "npm test"',
              'npx dotenv -e .env.local2 -- sh -c "npm test"', 'AMBIENTE=desa sh -c "git status"'):
        esperar(f"el entorno de afuera no frena lo local ni lo que no es corrida: {c}", revisar_(c)[0], 0)
    esperar("un -c con una corrida y el ambiente de afuera, parado fuera de la suite, no es una corrida",
            g.es_corrida('AMBIENTE=desa sh -c "npm test"', "C:/x/proyecto/front/app"), False)

    # --- varios -e: dotenv deja ganar el PRIMERO (y -v por encima de los archivos); con -o, el último; env-cmd: cualquiera
    for c, esperado in (
            ("dotenv -e .env.desa -e .env.local2 -- npm test", "desa"), ("dotenv -e .env.local2 -e .env.desa -- npm test", "local"),
            ("dotenv -o -e .env.desa -e .env.local2 -- npm test", "local"), ("dotenv -o -e .env.local2 -e .env.desa -- npm test", "desa"),
            ("dotenv --override -e .env.local2 -e .env.desa -- npm test", "desa"),
            ("dotenv -v AMBIENTE=desa -e .env.local2 -- npm test", "desa"), ("dotenv -v AMBIENTE=local -e .env.desa -- npm test", "local"),
            ("dotenv -e .env.desa -- dotenv -e .env.local2 -- npm test", "desa"), ("dotenv -e .env.local2 -- dotenv -e .env.desa -- npm test", "local"),
            ("env-cmd -f .env.local2 -f .env.desa npm test", "desa"), ("env-cmd -f .env.desa -f .env.local2 npm test", "local"),
            ("env-cmd -f .env.local2 npm test", "local")):
        esperar(f"varios -e: {c}", ambiente_(c)[0], esperado)
    esperar("el entorno del hook gana a lo que cargue dotenv sin -o", ambiente_("dotenv -e .env.desa -- npm test", base={"AMBIENTE": "local"})[0], "local")

    # --- env-cmd, con su semantica medida (v11): UN solo archivo (con varios -f gana el ultimo), los ambientes de un .env-cmdrc
    #     (-e a,b se juntan y gana b; -e a b y -e a -e b, sólo el ultimo) y PISA el entorno que ya habia salvo con --no-override
    escribir_archivo(entorno_env, f"E2E_URL_DESA={URL_DESA}\n")
    escribir_archivo(os.path.join(suite, ".env-cmdrc"), json.dumps({"desa": {"AMBIENTE": "desa", "E2E_URL_DESA": URL_DESA}, "loc": {"AMBIENTE": "local"}}))
    for c, base, esperado in (
            ("env-cmd --file .env.desa --file .env.local2 npm test", VACIO, "local"), ("env-cmd --file .env.local2 --file .env.desa npm test", VACIO, "desa"),
            ("env-cmd --file=.env.desa npm test", VACIO, "desa"), ("env-cmd -f .env.desa -- npm test", VACIO, "desa"),
            ("env-cmd -f .env.desa npm test", {"AMBIENTE": "local"}, "desa"),                      # pisa el entorno del hook
            ("AMBIENTE=local env-cmd -f .env.desa npm test", VACIO, "desa"),                        # y las asignaciones de afuera
            ("env-cmd --no-override -f .env.desa npm test", {"AMBIENTE": "local"}, "local"),
            ("env-cmd --no-override -f .env.desa npm test", VACIO, "desa"),
            ("env-cmd -f .env.desa env AMBIENTE=local npm test", VACIO, "local"),                   # lo de adentro le gana al archivo
            ("env-cmd -f .env.desa cross-env AMBIENTE=local npm test", VACIO, "local"),
            ("env-cmd -e desa,loc -- npm test", VACIO, "local"), ("env-cmd -e loc,desa -- npm test", VACIO, "desa"),
            ("env-cmd -e desa -- npm test", VACIO, "desa"), ("env-cmd -e desa -e loc -- npm test", VACIO, "local"),
            ("env-cmd -e loc -e desa -- npm test", VACIO, "desa"), ("env-cmd -e loc desa -- npm test", VACIO, "desa"),
            ("env-cmd -f .env-cmdrc -e desa -- npm test", VACIO, "desa"), ("env-cmd -e desa --no-override -- npm test", {"AMBIENTE": "local"}, "local"),
            ("env-cmd -e inexistente -- npm test", VACIO, "local"), ("env-cmd -f .env.inexistente -- npm test", VACIO, "local")):
        esperar(f"env-cmd real: {c} (hook {base or 'vacio'})", ambiente_(c, base=base)[0], esperado)
    esperar("env-cmd -e es variadica: sin `--` se come el comando y no corre nada", g.es_corrida("env-cmd -e desa npm test", suite), False)
    esperar("env-cmd -e con `--` es una corrida", g.es_corrida("env-cmd -e desa -- npm test", suite), True)
    esperar("env-cmd sin -f lee el .env de la carpeta y pisa el entorno",
            (escribir_archivo(entorno_env, f"AMBIENTE=desa\nE2E_URL_DESA={URL_DESA}\n"), ambiente_("env-cmd npm test", base={"AMBIENTE": "local"}))[1][0], "desa")
    escribir_archivo(entorno_env, f"E2E_URL_DESA={URL_DESA}\n")
    os.rename(os.path.join(suite, ".env-cmdrc"), os.path.join(suite, ".env-cmdrc.json"))
    esperar("el .env-cmdrc.json también se lee", ambiente_("env-cmd -e desa -- npm test")[0], "desa")
    os.rename(os.path.join(suite, ".env-cmdrc.json"), os.path.join(suite, ".env-cmdrc.js"))
    esperar("un .env-cmdrc.js es código: no se lee y el ambiente queda desconocido (frena)", ambiente_("env-cmd -e desa -- npm test")[0], "desconocido")
    os.remove(os.path.join(suite, ".env-cmdrc.js"))
    con_marca("local", "")
    esperar("marca de local: env-cmd -f .env.desa -f .env.local2 (gana el último: local) pasa", revisar_("env-cmd -f .env.desa -f .env.local2 npm test")[0], 0)
    esperar("marca de local: env-cmd -f .env.local2 -f .env.desa (gana el último: desa) frena", revisar_("env-cmd -f .env.local2 -f .env.desa npm test")[0], 2)
    esperar("marca de local: env-cmd -f .env.desa pisa el AMBIENTE=local de afuera: frena", revisar_("AMBIENTE=local env-cmd -f .env.desa npm test")[0], 2)
    os.remove(marca)

    # --- node --env-file: no pisa el entorno; entre archivos gana el ultimo; se lee el archivo
    escribir_archivo(os.path.join(suite, ".env.api"), "E2E_API_URL=https://api.ajena.example.test\n")
    for c in ("node --env-file=.env.desa scripts/correr.mjs", "node --env-file .env.desa scripts/evidencia.mjs 12", "node --env-file-if-exists=.env.desa scripts/correr.mjs",
              "node --env-file-if-exists .env.desa scripts/correr.mjs", "node.exe --env-file=.env.desa --env-file=.env.local2 scripts/correr.mjs",
              "node -r dotenv/config --env-file=.env.desa scripts/correr.mjs", "node --import tsx --env-file .env.desa node_modules/@playwright/test/cli.js test"):
        esperar(f"node --env-file: es corrida: {c}", g.es_corrida(c, suite), True)
        esperar(f"node --env-file: parado en el front no es corrida: {c}", g.es_corrida(c, "C:/x/proyecto/front/app"), False)
    esperar("node --env-file con una corrida a --list no se frena", g.es_corrida("node --env-file .env.desa node_modules/@playwright/test/cli.js test --list", suite), False)
    esperar("node --env-file con otro script no es corrida", g.es_corrida("node --env-file .env.desa scripts/cobertura.mjs", suite), False)
    for c, base, esperado in (
            ("node --env-file=.env.desa scripts/correr.mjs", VACIO, "desa"), ("node --env-file .env.desa scripts/correr.mjs", VACIO, "desa"),
            ("node --env-file=.env.desa --env-file=.env.local2 scripts/correr.mjs", VACIO, "local"),          # gana el último archivo
            ("node --env-file=.env.local2 --env-file=.env.desa scripts/correr.mjs", VACIO, "desa"),
            ("node --env-file=.env.desa scripts/correr.mjs", {"AMBIENTE": "local"}, "local"),               # el entorno gana a los archivos
            ("AMBIENTE=local node --env-file=.env.desa scripts/correr.mjs", VACIO, "local"),
            ("node --env-file=.env.inexistente scripts/correr.mjs", VACIO, "local"),
            ("dotenv -e .env.desa -- node --env-file=.env.local2 scripts/correr.mjs", VACIO, "desa"),        # lo de afuera ya está puesto
            ("env-cmd -f .env.desa node --env-file=.env.local2 scripts/correr.mjs", VACIO, "desa"),
            ("node --env-file=.env.local2 scripts/correr.mjs", {"AMBIENTE": "desa"}, "desa"),
            ("sh -c 'node --env-file=.env.desa scripts/correr.mjs'", VACIO, "desa"),
            ("node --env-file=.env.desa node_modules/@playwright/test/cli.js test", VACIO, "desa")):
        esperar(f"ambiente con node --env-file: {c} (hook {base or 'vacio'})", ambiente_(c, base=base)[0], esperado)
    con_marca("local", "")
    esperar("marca de local: node --env-file=.env.desa frena", revisar_("node --env-file=.env.desa scripts/correr.mjs")[0], 2)
    esperar("marca de local: node --env-file=.env.local2 pasa", revisar_("node --env-file=.env.local2 scripts/correr.mjs")[0], 0)
    esperar("marca de local: node --env-file de una carpeta con --prefix no existe: se lee de la carpeta de la corrida",
            revisar_("cd qa/e2e && node --env-file=.env.desa scripts/correr.mjs", raiz)[0], 2)
    os.remove(marca)

    # --- E2E_API_URL: una API de otra máquina vuelve la corrida externa (local) o se compara con la marca (desa)
    URL_API = "https://api.example.test"
    escribir_archivo(entorno_env, f"E2E_URL_DESA={URL_DESA}\n")
    for c, base, esperado in (
            ("E2E_API_URL=https://api.ajena.example.test npm test", VACIO, ("externo", "https://api.ajena.example.test")),
            ("E2E_API_URL=http://localhost:8080 npm test", VACIO, ("local", "")), ("E2E_API_URL=http://127.0.0.1:8080 npm test", VACIO, ("local", "")),
            ("$env:E2E_API_URL='https://api.ajena.example.test'; npm test", VACIO, ("externo", "https://api.ajena.example.test")),
            ("export E2E_API_URL=https://api.ajena.example.test && npm test", VACIO, ("externo", "https://api.ajena.example.test")),
            ("npm test", {"E2E_API_URL": "https://api.ajena.example.test"}, ("externo", "https://api.ajena.example.test")),
            ("node --env-file=.env.api scripts/correr.mjs", VACIO, ("externo", "https://api.ajena.example.test")),
            ("npx dotenv -e .env.api -- npm test", VACIO, ("externo", "https://api.ajena.example.test")),
            ("env E2E_API_URL=https://api.ajena.example.test sh -c 'npm test'", VACIO, ("externo", "https://api.ajena.example.test")),
            ("E2E_API_URL=http://localhost:8080 node --env-file=.env.api scripts/correr.mjs", VACIO, ("local", "")),
            ("E2E_BASE_URL=https://ajena.example.test E2E_API_URL=https://api.ajena.example.test npm test", VACIO, ("externo", "https://ajena.example.test")),
            (f"AMBIENTE=desa E2E_API_URL={URL_API} npm test", VACIO, ("desa", URL_DESA))):
        esperar(f"ambiente con E2E_API_URL: {c}", ambiente_(c, base=base), esperado)
    escribir_archivo(entorno_env, f"E2E_API_URL={URL_API}\n")
    esperar("E2E_API_URL externa en el .env de la suite: externo", ambiente_("npm test"), ("externo", URL_API))
    esperar("la .env con la API externa y el comando la pisa a localhost: local", ambiente_("E2E_API_URL=http://localhost:8080 npm test"), ("local", ""))
    esperar("api_de: la API externa de la corrida", g.api_de(g.analizar("npm test", suite)[0], raiz, VACIO), URL_API)
    esperar("api_de: localhost no cuenta", g.api_de(g.analizar("E2E_API_URL=http://localhost:1 npm test", suite)[0], raiz, VACIO), "")
    esperar("api_de: sin API no hay nada", (escribir_archivo(entorno_env, "# vacio\n"), g.api_de(g.analizar("npm test", suite)[0], raiz, VACIO))[1], "")
    escribir_archivo(entorno_env, f"E2E_URL_DESA={URL_DESA}\n")

    def con_marca_api(ambiente, url, url_api=""):
        escribir_archivo(marca, json.dumps({"desde": ahora.isoformat(), "ambiente": ambiente, "url": url, "url_api": url_api}))

    con_marca("local", "")
    cod, msg = revisar_("E2E_API_URL=https://api.ajena.example.test npm test")
    esperar("marca de local y una API de otra máquina: frena", (cod, "la marca es de local" in msg, "api.ajena.example.test" in msg), (2, True, True))
    esperar("marca de local y la API en localhost: pasa", revisar_("E2E_API_URL=http://localhost:8080 npm test")[0], 0)
    esperar("marca de local y la API de otra máquina por un archivo de node: frena", revisar_("node --env-file=.env.api scripts/correr.mjs")[0], 2)
    esperar("marca de local y la API de otra máquina por el entorno del hook: frena", g.revisar_con_motivo(corrida("npm test"), marca, ahora, raiz, {"E2E_API_URL": URL_API})[0], 2)
    con_marca("externo", URL_API)
    esperar("marca externo para esa URL como API (la API es el destino): pasa", revisar_(f"E2E_API_URL={URL_API} npm test")[0], 0)
    cod, msg = revisar_("E2E_API_URL=https://api.ajena.example.test npm test")
    esperar("marca externo para otra URL: frena y dice que es otra URL", (cod, "otra URL" in msg), (2, True))
    con_marca("desa", URL_DESA)
    esperar("marca de desa sin url_api y una corrida a desa sin API: pasa", revisar_("AMBIENTE=desa npm test")[0], 0)
    esperar("marca de desa sin url_api y una API local: pasa", revisar_("AMBIENTE=desa E2E_API_URL=http://localhost:8080 npm test")[0], 0)
    cod, msg = revisar_(f"AMBIENTE=desa E2E_API_URL={URL_API} npm test")
    esperar("marca de desa sin url_api y una API de otra máquina: frena y lo dice", (cod, "esa API" in msg, URL_API in msg), (2, True, True))
    con_marca_api("desa", URL_DESA, URL_API)
    esperar("marca de desa con su url_api y esa API (también con barra y mayúsculas): pasa", (revisar_(f"AMBIENTE=desa E2E_API_URL={URL_API} npm test")[0],
            revisar_("AMBIENTE=desa E2E_API_URL=HTTPS://API.Example.test/ npm test")[0]), (0, 0))
    esperar("marca de desa con su url_api y otra API: frena", revisar_("AMBIENTE=desa E2E_API_URL=https://otra-api.example.test npm test")[0], 2)
    esperar("marca de desa con su url_api y la misma URL del front como API: pasa", revisar_(f"AMBIENTE=desa E2E_API_URL={URL_DESA} npm test")[0], 0)
    esperar("marca de desa con su url_api y la API puesta por un archivo de node: pasa", (escribir_archivo(os.path.join(suite, ".env.api2"), f"AMBIENTE=desa\nE2E_API_URL={URL_API}\n"),
            revisar_("node --env-file=.env.api2 scripts/correr.mjs")[0])[1], 0)
    con_marca_api("desa", URL_DESA, "https://nadie.example.test")
    cod, msg = revisar_("AMBIENTE=desa E2E_API_URL=https://nadie.example.test npm test")
    esperar("marca a mano con una API que no figura en el inventario: frena (el inventario manda)", (cod, "inventario" in msg and "FRENA" in msg), (2, True))
    con_marca_api("desa", URL_DESA, "https://api-pasiva.example.test")
    esperar("marca a mano con una API que sólo admite pruebas pasivas: frena", revisar_("AMBIENTE=desa E2E_API_URL=https://api-pasiva.example.test npm test")[0], 2)
    os.remove(marca)

    # --- marcar con una API de otra máquina en el .env o en el entorno
    def marcar_api(ambiente="local", url="", base=VACIO):
        return g.marcar(marca, ambiente, url, suite, raiz, "", base)

    escribir_archivo(entorno_env, f"E2E_URL_DESA={URL_DESA}\nE2E_API_URL={URL_API}\n")
    cod, msg = marcar_api("desa")
    d = g.marca_datos(marca)
    esperar("marcar desa con la API del .env en el inventario: escribe la marca con url y url_api", (cod, d.get("url"), d.get("url_api")), (0, URL_DESA, URL_API))
    reloj[0] = dt.datetime.now(dt.timezone.utc) + dt.timedelta(minutes=1)
    esperar("marcar desa con la API y una corrida a desa con esa API: pasa; sin la API en el entorno, también", (revisar_("AMBIENTE=desa npm test")[0], revisar_("AMBIENTE=desa E2E_API_URL=http://localhost:8080 npm test")[0]), (0, 0))
    esperar("la misma marca y la API cambiada a otra: frena", revisar_("AMBIENTE=desa E2E_API_URL=https://otra-api.example.test npm test")[0], 2)
    os.remove(marca)
    escribir_archivo(entorno_env, f"E2E_URL_DESA={URL_DESA}\nE2E_API_URL=https://nadie.example.test\n")
    cod, msg = marcar_api("desa")
    esperar("marcar desa con una API que no figura en el inventario: 1, no escribe y nombra la API", (cod, os.path.exists(marca), "nadie.example.test" in msg), (1, False, True))
    escribir_archivo(entorno_env, f"E2E_URL_DESA={URL_DESA}\nE2E_API_URL=https://api-pasiva.example.test\n")
    esperar("marcar desa con una API que sólo admite pruebas pasivas: 1", (marcar_api("desa")[0], os.path.exists(marca)), (1, False))
    escribir_archivo(entorno_env, f"E2E_URL_DESA={URL_DESA}\nE2E_API_URL=http://localhost:8080\n")
    esperar("marcar desa con la API en localhost: marca sin url_api", (marcar_api("desa")[0], g.marca_datos(marca).get("url_api")), (0, ""))
    os.remove(marca)
    escribir_archivo(entorno_env, f"E2E_URL_DESA={URL_DESA}\nE2E_API_URL={URL_DESA}\n")
    esperar("marcar desa con la API igual al front: no pide otra fila ni guarda url_api", (marcar_api("desa")[0], g.marca_datos(marca).get("url_api")), (0, ""))
    os.remove(marca)
    escribir_archivo(entorno_env, "# vacio\n")
    cod, msg = marcar_api("externo", "https://ajena.example.test", base={"E2E_API_URL": URL_API})
    esperar("marcar externo con la API en el entorno del hook: escribe la marca con url_api", (cod, g.marca_datos(marca).get("url_api")), (0, URL_API))
    os.remove(marca)
    esperar("marcar externo con una API que no figura en el inventario: 1", (marcar_api("externo", "https://ajena.example.test", base={"E2E_API_URL": "https://nadie.example.test"})[0], os.path.exists(marca)), (1, False))
    esperar("marcar local con una API de otra máquina en el .env: marca local (el comando puede pisarla) y revisar decide por la corrida",
            (marcar_api("local", base={"E2E_API_URL": URL_API})[0], g.marca_datos(marca).get("ambiente"), g.marca_datos(marca).get("url_api")), (0, "local", ""))
    os.remove(marca)
    reloj[0] = ahora
    escribir_archivo(entorno_env, f"E2E_URL_DESA={URL_DESA}\n")
    con_marca("local", "")    # la prueba que sigue parte de una marca de local, como antes

    # --- dos inventarios en cerebro-digital/: la marca guarda el modulo y revisar se lo pasa a activo-autorizado.py
    dos = os.path.join(tmp, "raiz-dos")
    escribir_archivo(os.path.join(dos, "cerebro-digital", "modulo-a", "operacion", "inventario.md"), "---\nid: inventario\n---\n\n" + CABECERA + FILAS_INV)
    escribir_archivo(os.path.join(dos, "cerebro-digital", "modulo-b", "operacion", "inventario.md"), "---\nid: inventario\n---\n\n" + CABECERA +
                     "| `otra-app` | url | prueba | https://otra.example.test | no | baja | N0 | activo | | x |\n")
    escribir_archivo(entorno_env, f"AMBIENTE=desa\nE2E_URL_DESA={URL_DESA}\n")
    os.remove(marca)
    cod, msg = g.marcar(marca, "desa", "", suite, dos, "", VACIO)
    esperar("con dos inventarios y sin --modulo, marcar desa da SIN DATOS (2) y no escribe", (cod, os.path.exists(marca)), (2, False))
    cod, msg = g.marcar(marca, "desa", "", suite, dos, "modulo-a", VACIO)
    esperar("con dos inventarios, marcar --modulo modulo-a marca bien y guarda el modulo", (cod, g.marca_datos(marca).get("modulo")), (0, "modulo-a"))
    reloj[0] = dt.datetime.now(dt.timezone.utc) + dt.timedelta(minutes=1)
    esperar("con dos inventarios, revisar le pasa el modulo de la marca: la corrida al desplegado pasa",
            g.revisar_con_motivo(corrida("npm test"), marca, reloj[0], dos, VACIO)[0], 0)
    d = g.marca_datos(marca)
    d.pop("modulo")
    escribir_archivo(marca, json.dumps(d))
    cod, msg = g.revisar_con_motivo(corrida("npm test"), marca, reloj[0], dos, VACIO)
    esperar("una marca sin modulo, con dos inventarios: frena (SIN DATOS, hay que decir de cual)", (cod, "SIN DATOS" in msg), (2, True))
    d["modulo"] = "modulo-b"
    escribir_archivo(marca, json.dumps(d))
    esperar("una marca con el modulo equivocado (la URL no figura ahi): frena", g.revisar_con_motivo(corrida("npm test"), marca, reloj[0], dos, VACIO)[0], 2)
    os.remove(marca)
    reloj[0] = ahora
    escribir_archivo(entorno_env, f"E2E_URL_DESA={URL_DESA}\n")

    # --- la marca se escribe a mano: revisar vuelve a preguntarle al inventario en cada corrida contra un ambiente ajeno
    escribir_archivo(entorno_env, f"AMBIENTE=desa\nE2E_URL_DESA={URL_DESA}\n")
    con_marca("desa", URL_DESA)
    esperar("marca de desa a mano con una URL que SI esta en el inventario: pasa", revisar_("npm test")[0], 0)
    sin_la_fila = os.path.join(tmp, "raiz-sin-fila")
    escribir_archivo(os.path.join(sin_la_fila, "cerebro-digital", "modulo-a", "operacion", "inventario.md"),
                     "---\nid: inventario\n---\n\n" + CABECERA + FILAS_INV.replace(URL_DESA, "https://otra.example.test"))
    cod, msg = g.revisar_con_motivo(corrida("npm test"), marca, ahora, sin_la_fila, VACIO)
    esperar("marca de desa a mano, pero la URL no figura en el inventario: frena y lo dice", (cod, "inventario" in msg and "FRENA" in msg), (2, True))
    cod, msg = g.revisar_con_motivo(corrida("npm test"), marca, ahora, os.path.join(tmp, "otra-raiz"), VACIO)
    esperar("marca de desa a mano y sin inventario: frena (SIN DATOS)", (cod, "SIN DATOS" in msg), (2, True))
    esperar("marca de desa a mano y el script del inventario no corre: frena", g.revisar(corrida("npm test"), marca, ahora, raiz, VACIO, os.path.join(tmp, "no-existe.py")), 2)
    escribir_archivo(entorno_env, f"E2E_URL_DESA={URL_DESA}\n")
    os.remove(marca)

    # --- marcar: el desplegado exige el OK de bin/activo-autorizado.py para la URL de E2E_URL_DESA
    def marcar_(ambiente="local", url="", base=VACIO, raiz_=None):
        return g.marcar(marca, ambiente, url, suite, raiz_ or raiz, "", base)

    escribir_archivo(entorno_env, f"E2E_URL_DESA={URL_DESA}\n")
    cod, msg = marcar_()
    d = g.marca_datos(marca)
    esperar("marcar (local): escribe la marca con ambiente local", (cod, d.get("ambiente"), d.get("url"), g.marca_vigente(marca, ahora=dt.datetime.now(dt.timezone.utc))), (0, "local", "", True))
    cod, msg = marcar_("desa")
    d = g.marca_datos(marca)
    esperar("marcar desa con la URL del .env en el inventario (activo, no produccion): escribe la marca con su URL",
            (cod, d.get("ambiente"), d.get("url")), (0, "desa", URL_DESA))
    os.remove(marca)
    escribir_archivo(entorno_env, "# sin URL\n")
    cod, msg = marcar_("desa")
    esperar("marcar desa sin E2E_URL_DESA: 3 y no escribe nada, y se ofrece local", (cod, os.path.exists(marca), "local" in msg), (3, False, True))
    cod, msg = marcar_("desa", "https://ajena.example.test")
    esperar("marcar desa con una URL pasada a mano no la usa (sigue sin URL del .env): 3", (cod, os.path.exists(marca)), (3, False))
    escribir_archivo(entorno_env, "E2E_URL_DESA=https://nadie.example.test\n")
    cod, msg = marcar_("desa")
    esperar("marcar desa con una URL que no figura en el inventario: 1 y no escribe", (cod, os.path.exists(marca), "inventario" in msg), (1, False, True))
    escribir_archivo(entorno_env, "E2E_URL_DESA=https://pasiva.example.test\n")
    esperar("marcar desa con una fila que sólo admite pruebas pasivas (la suite escribe datos): 1", (marcar_("desa")[0], os.path.exists(marca)), (1, False))
    escribir_archivo(entorno_env, "E2E_URL_DESA=https://prod.example.test\n")
    esperar("marcar desa contra produccion: 1, nunca", (marcar_("desa")[0], os.path.exists(marca)), (1, False))
    escribir_archivo(entorno_env, f"E2E_URL_DESA={URL_DESA}\n")
    esperar("marcar desa con la URL en el entorno del hook en lugar del .env: usa la del entorno", marcar_("desa", base={"E2E_URL_DESA": "https://nadie.example.test"})[0], 1)
    sin_inventario = os.path.join(tmp, "otra-raiz")
    escribir_archivo(os.path.join(sin_inventario, "cerebro-digital", "modulo-a", "x.md"), "x\n")
    cod, msg = marcar_("desa", raiz_=sin_inventario)
    esperar("marcar desa sin inventario: SIN DATOS (2), no escribe", (cod, os.path.exists(marca)), (2, False))
    cod, msg = g.marcar(marca, "desa", "", suite, raiz, "", VACIO, script=os.path.join(tmp, "no-existe.py"))
    esperar("marcar desa con el script del inventario que no corre: SIN DATOS (2), no escribe", (cod, os.path.exists(marca)), (2, False))
    esperar("marcar externo sin --url: 3", marcar_("externo")[0], 3)
    cod, msg = marcar_("externo", "https://ajena.example.test")
    d = g.marca_datos(marca)
    esperar("marcar externo con una URL del inventario: escribe la marca", (cod, d.get("ambiente"), d.get("url")), (0, "externo", "https://ajena.example.test"))
    os.remove(marca)
    esperar("marcar externo con una URL que no figura: 1", (marcar_("externo", "https://nadie.example.test")[0], os.path.exists(marca)), (1, False))
    esperar("marcar con un ambiente que no existe: 3", marcar_("produccion")[0], 3)

    # --- de punta a punta: marcar desa y recien ahi se corre el desplegado (la marca la escribe `marcar` con la hora real)
    reloj[0] = dt.datetime.now(dt.timezone.utc) + dt.timedelta(minutes=1)   # un reloj un poco adelante: marcar escribe la hora real y tarda
    escribir_archivo(entorno_env, f"AMBIENTE=desa\nE2E_URL_DESA={URL_DESA}\n")
    esperar("el .env pide desa y no hay marca: frena", revisar_("npm test")[0], 2)
    esperar("marcar local no alcanza", (marcar_("local")[0], revisar_("npm test")[0]), (0, 2))
    esperar("marcar desa autoriza esa corrida", (marcar_("desa")[0], revisar_("npm test")[0], revisar_("npm run auth:login")[0]), (0, 0, 0))
    esperar("la marca de desa deja correr lo local con AMBIENTE=local", revisar_("AMBIENTE=local npm test")[0], 0)

    # --- el script como lo llama la skill (marcar sin argumentos y estado)
    import subprocess
    r = subprocess.run([sys.executable, os.path.join(AQUI, "guardia-punta-a-punta.py"), "marcar", "--ambiente", "oro"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    esperar("el script: un ambiente que no existe sale con 3 y no toca la marca real", r.returncode, 3)

    # --- Auditoría de la tanda de pendientes (sobre 6ed3dd7): .env en ANSI, fail-closed, DOTENV_CONFIG_PATH, fuentes que no se leen,
    #     envoltorios simples y opciones de node con valor.
    def escribir_bytes(ruta, datos):
        os.makedirs(os.path.dirname(ruta), exist_ok=True)
        with open(ruta, "wb") as f:
            f.write(datos)

    reloj[0] = ahora        # la marca de con_marca() es de `ahora`: el reloj de más arriba se había adelantado
    # M3: un .env guardado en ANSI (cp1252) o en UTF-16 (PowerShell con `>`) se lee; uno ilegible frena en vez de dejar pasar.
    escribir_bytes(entorno_env, "# descripción de la suite: ñandú\nAMBIENTE=desa\nE2E_URL_DESA=%s\n".encode("cp1252") % URL_DESA.encode())
    esperar("un .env en ANSI (cp1252) con acentos se lee: desa", ambiente_("npm test"), ("desa", URL_DESA))
    con_marca("local", "")
    esperar("marca de local y un .env en ANSI con AMBIENTE=desa: npm test frena (antes pasaba)", revisar_("npm test")[0], 2)
    escribir_bytes(entorno_env, ("AMBIENTE=desa\nE2E_URL_DESA=%s\n" % URL_DESA).encode("utf-16"))
    esperar("un .env en UTF-16 con BOM se lee: desa", ambiente_("npm test"), ("desa", URL_DESA))
    esperar("marca de local y un .env en UTF-16 con AMBIENTE=desa: frena", revisar_("npm test")[0], 2)
    escribir_bytes(entorno_env, b"AMBIENTE=desa\x00\xff\xfe\x81\x00broken\n")
    cod, msg = revisar_("npm test")
    esperar("un .env que no se puede leer con ninguna codificación: frena (fail-closed) y dice por qué", (cod, "no pude verificar" in msg.lower()), (2, True))
    os.remove(entorno_env)
    esperar("un .env que no existe: no es un error (local)", ambiente_("npm test"), ("local", ""))
    escribir_archivo(entorno_env, f"E2E_URL_DESA={URL_DESA}\n")
    # el analizador roto: lo que parece una corrida frena, el resto pasa
    original = g.analizar
    def roto(*a, **k):
        raise RuntimeError("boom")
    g.analizar = roto
    try:
        esperar("el analizador se rompe y el comando parece una corrida: frena", revisar_("npm test")[0], 2)
        esperar("el analizador se rompe y el comando no es una corrida: pasa", revisar_("git status")[0], 0)
    finally:
        g.analizar = original
    # el .sh: si el motor no corre, frena lo que parece una corrida (también npm test), y deja pasar el resto
    import subprocess
    import shutil
    if shutil.which("bash"):
        falso = os.path.join(tmp, "bin-falso")
        os.makedirs(falso, exist_ok=True)
        shutil.copy(os.path.join(AQUI, "guardia-punta-a-punta.sh"), os.path.join(falso, "guardia-punta-a-punta.sh"))
        escribir_archivo(os.path.join(falso, "guardia-punta-a-punta.py"), "import sys\nsys.exit(1)\n")      # un motor que falla con 1
        def sh_(comando, cwd="C:/x/proyecto", descripcion="", proyecto_propio=""):
            entrada = json.dumps({"tool_name": "Bash", "cwd": cwd, "tool_input": {"command": comando, "description": descripcion}})
            # E2E_PROYECTO se fija dentro de bash (Git Bash en Windows no hereda las variables que le pasa Python)
            orden = ('export E2E_PROYECTO="%s"; ' % proyecto_propio if proyecto_propio else "unset E2E_PROYECTO; ") + "exec bash guardia-punta-a-punta.sh revisar"
            return subprocess.run(["bash", "-c", orden], input=entrada, capture_output=True, text=True, cwd=falso).returncode
        EN_SUITE = "C:/x/proyecto/qa/e2e"
        for cmd, esperado in (("npm test", 2), ("npx playwright test", 2), ("node scripts/correr.mjs", 2), ("bun run test", 2), ("npm run evidencia -- 12", 2),
                              ("npm run auth:login", 2), ("git status", 0), ("npm ci", 0), ("npm run listar", 0)):
            esperar(f"el .sh con un motor que falla, parado en la suite: {cmd}", sh_(cmd, EN_SUITE), esperado)
        # N1: sólo se mira el comando y se exige la suite; ni la descripción ni otro proyecto frenan
        esperar("el .sh: `npm run listar` con una descripción que dice «test» no frena", sh_("npm run listar", EN_SUITE, "Lista los test de la suite"), 0)
        esperar("el .sh: `npm install` con una descripción «para los test» no frena", sh_("npm install", EN_SUITE, "Instala lo necesario para los test"), 0)
        esperar("el .sh: `npm test` de otro proyecto (el back) no frena", sh_("npm test", "C:/x/proyecto/back"), 0)
        esperar("el .sh: un commit con «npm test ok» parado en la raíz no frena", sh_("git commit -m 'npm test ok'", "C:/x/proyecto"), 0)
        esperar("el .sh: el comando que nombra la suite frena desde la raíz", sh_("npm --prefix qa/e2e test", "C:/x/proyecto"), 2)
        esperar("el .sh: la carpeta de una app (qa/mi-app-e2e) también es la suite", sh_("npm test", "C:/x/proyecto/qa/mi-app-e2e"), 2)
        esperar("el .sh: una carpeta con barras invertidas de Windows (JSON con \\\\) es la suite", sh_("npm test", "C:\\x\\proyecto\\qa\\e2e"), 2)
        esperar("el .sh: qa/e2e-otro no es la suite", sh_("npm test", "C:/x/proyecto/qa/e2e-otro/x"), 0)
        esperar("el .sh: E2E_PROYECTO (el repositorio propio de QA) es la suite", sh_("npm test", "D:/repos/mi-qa-propio", proyecto_propio="repos/mi-qa-propio"), 2)
        esperar("el .sh: sin E2E_PROYECTO esa carpeta no es la suite", sh_("npm test", "D:/repos/mi-qa-propio"), 0)

    # M4a: DOTENV_CONFIG_PATH apunta el .env que carga dotenv/config (el del playwright.config.ts del molde)
    escribir_archivo(os.path.join(suite, ".env.desa"), f"AMBIENTE=desa\nE2E_URL_DESA={URL_DESA}\n")
    escribir_archivo(os.path.join(suite, ".env.local2"), "AMBIENTE=local\n")
    for c, base, esperado in (
            ("DOTENV_CONFIG_PATH=.env.desa npx playwright test", VACIO, "desa"),
            ("DOTENV_CONFIG_PATH=.env.desa npm test", VACIO, "desa"),
            ("DOTENV_CONFIG_PATH=.env.desa AMBIENTE=local npm test", VACIO, "local"),        # lo puesto a mano no se pisa
            ("DOTENV_CONFIG_PATH=.env.desa DOTENV_CONFIG_OVERRIDE=true AMBIENTE=local npm test", VACIO, "desa"),
            ("DOTENV_CONFIG_PATH=.env.local2,.env.desa npm test", VACIO, "local"),            # dotenv 18 toma UN archivo: la coma no separa (no existe ese nombre)
            ("DOTENV_CONFIG_PATH=.env.desa,.env.local2 npm test", VACIO, "local"),
            ("$env:DOTENV_CONFIG_PATH='.env.desa'; npm test", VACIO, "desa"),
            ("export DOTENV_CONFIG_PATH=.env.desa && npm test", VACIO, "desa"),
            ("env DOTENV_CONFIG_PATH=.env.desa npm test", VACIO, "desa"),
            ("npm test", {"DOTENV_CONFIG_PATH": ".env.desa"}, "desa"),                      # del entorno del hook
            ("DOTENV_CONFIG_PATH=.env.inexistente npm test", VACIO, "local")):
        esperar(f"DOTENV_CONFIG_PATH: {c} (hook {base or 'vacio'})", ambiente_(c, base=base)[0], esperado)
    con_marca("local", "")
    esperar("marca de local: DOTENV_CONFIG_PATH=.env.desa npx playwright test frena", revisar_("DOTENV_CONFIG_PATH=.env.desa npx playwright test")[0], 2)
    esperar("marca de local: DOTENV_CONFIG_PATH=.env.local2 npm test pasa", revisar_("DOTENV_CONFIG_PATH=.env.local2 npm test")[0], 0)
    escribir_archivo(entorno_env, f"DOTENV_CONFIG_PATH=.env.desa\nE2E_URL_DESA={URL_DESA}\n")
    esperar("DOTENV_CONFIG_PATH dentro de un .env no significa nada (dotenv lo lee antes de cargarlo)", ambiente_("npm test"), ("local", ""))
    escribir_archivo(entorno_env, f"E2E_URL_DESA={URL_DESA}\n")
    os.remove(marca)

    # M4b: env-cmd con un .json (se parsea), con código (.js: no se lee, frena) y con los archivos por defecto
    escribir_archivo(os.path.join(suite, "desa.json"), json.dumps({"AMBIENTE": "desa", "E2E_URL_DESA": URL_DESA}))
    escribir_archivo(os.path.join(suite, "ambientes.js"), "module.exports = { AMBIENTE: 'desa' };\n")
    escribir_archivo(os.path.join(suite, "roto.json"), "{ no es json")
    con_marca("local", "")
    for c, esperado in (("env-cmd -f desa.json npm test", "desa"), ("env-cmd -f desa.json -- npm test", "desa"),
                        ("env-cmd -f ambientes.js npm test", "desconocido"), ("env-cmd -f roto.json npm test", None),
                        ("env-cmd -f desa.json env AMBIENTE=local npm test", "local")):
        if esperado is None:
            cod, msg = revisar_(c)
            esperar(f"env-cmd con un JSON ilegible frena: {c}", (cod, "no pude verificar" in msg.lower()), (2, True))
        else:
            esperar(f"env-cmd -f archivo: {c}", ambiente_(c)[0], esperado)
    con_marca("local", "")
    esperar("marca de local: env-cmd -f desa.json npm test frena", revisar_("env-cmd -f desa.json npm test")[0], 2)
    cod, msg = revisar_("env-cmd -f ambientes.js npm test")
    esperar("marca de local: env-cmd -f ambientes.js (código) frena con el motivo", (cod, "no se puede leer" in msg), (2, True))
    os.remove(marca)
    os.remove(os.path.join(suite, "roto.json"))
    escribir_archivo(os.path.join(suite, ".env.json"), json.dumps({"AMBIENTE": "desa", "E2E_URL_DESA": URL_DESA}))
    os.remove(entorno_env)
    esperar("env-cmd sin -f: el .env.json por defecto se lee", ambiente_("env-cmd npm test")[0], "desa")
    escribir_archivo(os.path.join(suite, ".env.js"), "module.exports = {};\n")
    esperar("env-cmd sin -f: un .env.js por defecto es código (el primero que existe gana): desconocido", ambiente_("env-cmd npm test")[0], "desconocido")
    os.remove(os.path.join(suite, ".env.js"))
    os.remove(os.path.join(suite, ".env.json"))
    escribir_archivo(entorno_env, f"E2E_URL_DESA={URL_DESA}\n")
    # env-cmd 11 busca sólo .env-cmdrc, .env-cmdrc.js y .env-cmdrc.json (y .env, .env.js, .env.json): un .cjs o .mjs suelto no cuenta
    escribir_archivo(os.path.join(suite, ".env-cmdrc.mjs"), "export default {};\n")
    escribir_archivo(os.path.join(suite, ".env-cmdrc.cjs"), "module.exports = {};\n")
    escribir_archivo(os.path.join(suite, ".env.cjs"), "module.exports = {};\n")
    esperar("env-cmd -e con un .env-cmdrc.mjs o .cjs suelto: no los busca, no frena de más (local)", ambiente_("env-cmd -e desa -- npm test")[0], "local")
    esperar("env-cmd sin -f con un .env.cjs suelto: lee el .env (local)", ambiente_("env-cmd npm test")[0], "local")
    os.remove(os.path.join(suite, ".env-cmdrc.mjs"))
    os.remove(os.path.join(suite, ".env-cmdrc.cjs"))
    os.remove(os.path.join(suite, ".env.cjs"))
    escribir_archivo(os.path.join(suite, "ambientes.cjs"), "module.exports = {};\n")
    esperar("env-cmd -f archivo.cjs (explícito, código): desconocido", ambiente_("env-cmd -f ambientes.cjs npm test")[0], "desconocido")
    os.remove(os.path.join(suite, "ambientes.cjs"))
    escribir_archivo(os.path.join(suite, ".env-cmdrc.js"), "module.exports = {};\n")
    esperar("env-cmd -e con un .env-cmdrc.js (el que busca env-cmd): desconocido", ambiente_("env-cmd -e desa -- npm test")[0], "desconocido")
    os.remove(os.path.join(suite, ".env-cmdrc.js"))

    # M4c: dotenv -c (cascada) ahora se detecta como corrida y, como el ambiente no se puede saber, frena
    for c in ("npx dotenv -c desa -- npm test", "dotenv -c -- npm test", "npx dotenv --cascade desa -- npm test", "dotenv -c desa -e .env.desa -- npm test"):
        esperar(f"dotenv -c: es corrida: {c}", g.es_corrida(c, suite), True)
        esperar(f"dotenv -c: ambiente desconocido: {c}", ambiente_(c)[0], "desconocido")
    con_marca("local", "")
    cod, msg = revisar_("npx dotenv -c desa -- npm test")
    esperar("marca de local: dotenv -c desa frena y dice que no puede leer la cascada", (cod, "cascada" in msg), (2, True))
    esperar("dotenv -c con un comando que no es una corrida pasa", revisar_("npx dotenv -c desa -- git status")[0], 0)
    os.remove(marca)

    # B1: envoltorios simples y opciones de node con valor
    for c in ("timeout 600 npm test", "timeout -k 5 600 npm test", "timeout 10m npx playwright test", "nice npm test", "nice -n 5 npm test", "nice -5 npm test",
              "start npm test", "start /b npm test", 'start "" npm test', 'start "e2e" npm test', "Start-Process npm -ArgumentList 'run','test'",
              'Start-Process npm -ArgumentList "test" -NoNewWindow -Wait', "Start-Process -FilePath npm -ArgumentList test", "Start-Process npm test",
              "wsl npm test", "wsl -d Ubuntu npm test", "wsl -- npm run evidencia", "bunx playwright test", "bun x playwright test", "bun run test", "bun run evidencia",
              'env-cmd --use-shell "npm test"', 'env-cmd -f .env.desa --use-shell "npm test"', "node --title x scripts/correr.mjs", "node --title=x scripts/correr.mjs",
              "node --stack-size 500 scripts/evidencia.mjs 12", "node --conditions dev scripts/correr.mjs", "setsid npm test", "timeout 600 AMBIENTE=local npm test",
              'bash -lc "npm test"', 'wsl bash -lc "npm test"'):
        esperar(f"envoltorio simple: es corrida: {c}", g.es_corrida(c, suite), True)
    for c in ("timeout 600 git status", "nice make", "start notepad", "Start-Process notepad", "wsl ls", "bun test", "bunx playwright install", "bun run build",
              "env-cmd --use-shell \"git status\"", "node --title x scripts/cobertura.mjs", "timeout 5 npm ci"):
        esperar(f"envoltorio simple: no es corrida: {c}", g.es_corrida(c, suite), False)
    esperar("timeout con AMBIENTE=desa adentro: desa", ambiente_("timeout 600 env AMBIENTE=desa npm test")[0], "desa")
    esperar("env-cmd --use-shell con el archivo de afuera: desa", ambiente_('env-cmd -f .env.desa --use-shell "npm test"')[0], "desa")
    esperar("wsl con AMBIENTE=desa: desa", ambiente_("wsl AMBIENTE=desa npm test")[0], "desa")
    esperar("Start-Process: otro proyecto no es la suite", g.es_corrida("Start-Process npm -ArgumentList test", "C:/x/proyecto/front/app"), False)

    # B2: el presupuesto de tiempo del hook. Con un inventario que tarda, la consulta no se pasa de PRESUPUESTO_S y frena.
    escribir_archivo(entorno_env, f"AMBIENTE=desa\nE2E_URL_DESA={URL_DESA}\n")
    con_marca("desa", URL_DESA)
    lento = os.path.join(tmp, "lento.py")
    escribir_archivo(lento, "import time\ntime.sleep(30)\n")
    antes_presupuesto = g.PRESUPUESTO_S
    g.PRESUPUESTO_S = 2
    try:
        import time as _t
        t0 = _t.monotonic()
        cod, msg = g.revisar_con_motivo(corrida("npm test"), marca, reloj[0], raiz, VACIO, lento)
        dur = _t.monotonic() - t0
        esperar("un inventario que no contesta a tiempo frena (SIN DATOS), sin pasarse del presupuesto", (cod, "SIN DATOS" in msg, dur < 20), (2, True, True))   # el script duerme 30 s: cortó mucho antes, aunque la PC esté cargada
    finally:
        g.PRESUPUESTO_S = antes_presupuesto
    esperar("el presupuesto del hook entra en los 15 s que le da .claude/settings.json", g.PRESUPUESTO_S < 15, True)
    os.remove(marca)
    escribir_archivo(entorno_env, f"E2E_URL_DESA={URL_DESA}\n")

    # Re-verificación (sobre 083db54): dotenv 18.0.10 lee DOTENV_<X> ANTES que DOTENV_CONFIG_<X> (PATH, OVERRIDE, ENCODING), PATH es UN archivo y
    # OVERRIDE es verdadero salvo false, 0, no, off o vacío. (Medido leyendo dist/index.cjs de dotenv@18.0.10: optionsFromEnv y parseBoolean.)
    reloj[0] = ahora
    escribir_archivo(os.path.join(suite, ".env.desa"), f"AMBIENTE=desa\nE2E_URL_DESA={URL_DESA}\n")
    escribir_archivo(os.path.join(suite, ".env.local2"), "AMBIENTE=local\n")
    escribir_bytes(os.path.join(suite, ".env.u16"), f"AMBIENTE=desa\nE2E_URL_DESA={URL_DESA}\n".encode("utf-16-le"))     # UTF-16 sin BOM
    escribir_bytes(os.path.join(suite, ".env.ansi"), ("# ñandú\nAMBIENTE=desa\nE2E_URL_DESA=%s\n" % URL_DESA).encode("cp1252"))
    escribir_archivo(entorno_env, f"E2E_URL_DESA={URL_DESA}\n")
    for c, base, esperado in (
            ("DOTENV_PATH=.env.desa npx playwright test", VACIO, "desa"),
            ("DOTENV_PATH=.env.desa npm test", VACIO, "desa"),
            ("DOTENV_PATH=.env.local2 DOTENV_CONFIG_PATH=.env.desa npm test", VACIO, "local"),       # DOTENV_PATH le gana a DOTENV_CONFIG_PATH
            ("DOTENV_PATH=.env.desa DOTENV_CONFIG_PATH=.env.local2 npm test", VACIO, "desa"),
            ("DOTENV_CONFIG_PATH=.env.desa DOTENV_PATH= npm test", VACIO, "local"),                  # vacío pero presente: gana y cae al .env de la suite
            ("npm test", {"DOTENV_PATH": ".env.desa"}, "desa"),
            ("export DOTENV_PATH=.env.desa && npm test", VACIO, "desa"),
            ("$env:DOTENV_PATH='.env.desa'; npm test", VACIO, "desa"),
            ("env DOTENV_PATH=.env.desa npm test", VACIO, "desa"),
            ("DOTENV_ENCODING=utf16le DOTENV_PATH=.env.u16 npm test", VACIO, "desa"),
            ("DOTENV_CONFIG_ENCODING=ucs2 DOTENV_CONFIG_PATH=.env.u16 npm test", VACIO, "desa"),
            ("DOTENV_ENCODING=latin1 DOTENV_PATH=.env.ansi npm test", VACIO, "desa")):
        esperar(f"DOTENV_<X>: {c} (hook {base or 'vacio'})", ambiente_(c, base=base)[0], esperado)
    cod, msg = (con_marca("local", ""), revisar_("DOTENV_ENCODING=base64 DOTENV_PATH=.env.desa npm test"))[1]
    esperar("DOTENV_ENCODING que no se puede reproducir: frena (fail-closed)", (cod, "no pude verificar" in msg.lower()), (2, True))
    esperar("DOTENV_ENCODING=utf16le sobre un archivo que no es UTF-16: no se puede leer, frena", revisar_("DOTENV_ENCODING=utf16le DOTENV_PATH=.env.ansi npm test")[0], 2)
    esperar("marca de local: DOTENV_PATH=.env.desa npx playwright test frena", revisar_("DOTENV_PATH=.env.desa npx playwright test")[0], 2)
    esperar("marca de local: DOTENV_PATH=.env.local2 npm test pasa", revisar_("DOTENV_PATH=.env.local2 npm test")[0], 0)
    # OVERRIDE: lo que dotenv toma como verdadero
    escribir_archivo(entorno_env, f"AMBIENTE=desa\nE2E_URL_DESA={URL_DESA}\n")
    for valor, pisa in (("true", True), ("TRUE", True), ("1", True), ("yes", True), ("on", True), ("ON", True), ("cualquiera", True), ("2", True),
                        ("false", False), ("FALSE", False), ("0", False), ("no", False), ("off", False), ("Off", False), ("", False)):
        for nombre in ("DOTENV_CONFIG_OVERRIDE", "DOTENV_OVERRIDE"):
            esperar(f"{nombre}={valor!r} con el .env en desa y AMBIENTE=local puesto: {'pisa (desa)' if pisa else 'no pisa (local)'}",
                    ambiente_(f"AMBIENTE=local {nombre}={valor} npm test")[0], "desa" if pisa else "local")
    esperar("DOTENV_OVERRIDE=false gana a DOTENV_CONFIG_OVERRIDE=true: no pisa", ambiente_("AMBIENTE=local DOTENV_OVERRIDE=false DOTENV_CONFIG_OVERRIDE=true npm test")[0], "local")
    esperar("DOTENV_OVERRIDE=true gana a DOTENV_CONFIG_OVERRIDE=false: pisa", ambiente_("AMBIENTE=local DOTENV_OVERRIDE=true DOTENV_CONFIG_OVERRIDE=false npm test")[0], "desa")
    esperar("el override del entorno del hook también cuenta", ambiente_("AMBIENTE=local npm test", base={"DOTENV_OVERRIDE": "on"})[0], "desa")
    con_marca("local", "")
    esperar("marca de local: AMBIENTE=local DOTENV_CONFIG_OVERRIDE=on npm test frena (el .env pisa)", revisar_("AMBIENTE=local DOTENV_CONFIG_OVERRIDE=on npm test")[0], 2)
    esperar("marca de local: DOTENV_OVERRIDE=true npm test con el .env en desa frena", revisar_("DOTENV_OVERRIDE=true npm test")[0], 2)
    escribir_archivo(entorno_env, f"E2E_URL_DESA={URL_DESA}\n")
    os.remove(marca)
    # env-cmd --use-shell con opciones después de la bandera
    escribir_archivo(os.path.join(suite, ".env-cmdrc"), json.dumps({"desa": {"AMBIENTE": "desa", "E2E_URL_DESA": URL_DESA}}))
    for c, esperado in (('env-cmd --use-shell -f .env.desa "npm test"', "desa"), ('env-cmd --use-shell --file .env.desa "npm test"', "desa"),
                        ('env-cmd --use-shell --no-override -f .env.desa "npm test"', "desa"), ('env-cmd --use-shell -e desa "npm test"', "desa"),
                        ('env-cmd -f .env.desa --use-shell "npm test"', "desa"), ('env-cmd --use-shell -f .env.local2 "npm test"', "local"),
                        ('env-cmd --use-shell "npm test"', "local")):
        esperar(f"env-cmd --use-shell: es corrida: {c}", g.es_corrida(c, suite), True)
        esperar(f"env-cmd --use-shell: ambiente de {c}", ambiente_(c)[0], esperado)
    esperar("env-cmd --use-shell con un comando que no es corrida no frena", g.es_corrida('env-cmd --use-shell -f .env.desa "git status"', suite), False)
    os.remove(os.path.join(suite, ".env-cmdrc"))

if fallas:
    print(f"FALLAN {len(fallas)} caso(s):")
    for f in fallas:
        print(f"  - {f}")
    sys.exit(1)
print(f"OK: {casos[0]} casos.")
