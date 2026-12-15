#!/usr/bin/env python3
"""Guardia de las pruebas de punta a punta: ninguna corrida de la suite sin la tanda de preguntas.

    python bin/guardia-punta-a-punta.py revisar   # hook PreToolUse de Claude Code (lee el JSON por stdin)
    python bin/guardia-punta-a-punta.py marcar [--ambiente local|desa|externo] [--url <url>]   # la skill probar-punta-a-punta, con las preguntas contestadas
    python bin/guardia-punta-a-punta.py limpiar   # la skill, al terminar la corrida
    python bin/guardia-punta-a-punta.py estado    # dice si hay una marca vigente

Por qué existe: una corrida se puede lanzar a mano (`node scripts/correr.mjs`) porque el pedido decía
«arrancá un worktree… quiero visualizarlo», y la skill, con sus cinco preguntas, queda salteada. Elegir la
skill depende del modelo; esta guardia la corre Claude Code y no se puede saltear sin querer.

Cómo: la skill escribe una marca (`.claude/guardia-punta-a-punta.json`, ignorada por git) recién
cuando la persona contestó las preguntas y dio el "sí", y la borra al terminar. Mientras no haya una
marca vigente, el hook frena todo comando que corra las pruebas. La marca vence sola a las
VIGENCIA_MINUTOS, por si una corrida se corta antes de borrarla.

Qué cuenta como correr las pruebas. El comando se parte en tramos (`&&`, `||`, `;`, `|`, `&`, saltos
de línea), sin mirar el texto entre comillas ni el cuerpo de un heredoc: así un `grep`, un
`git commit -m "…"` o un `gemini -p "…"` que sólo nombran el script no se frenan. Un tramo es una
corrida si, después de las asignaciones de variables (`VAR=x`, `$env:X='x'`), arranca con alguna de estas
formas **y el comando o la carpeta de trabajo son los de la suite** (qa/e2e, qa/<app>-e2e, o la carpeta que dice
E2E_PROYECTO): un Playwright o un scripts/correr.mjs de otro proyecto (el front, un repositorio ajeno) no se frena.
  - node [opciones] …/scripts/evidencia.mjs   o   …/scripts/correr.mjs
  - node [opciones] …/@playwright/test/cli.js test
  - npx [opciones] playwright[@versión] test   ·   pnpm|yarn [exec|dlx] playwright test
  - npm test / npm run test… / npm run evidencia (y lo mismo con pnpm y yarn; también con `corepack` adelante); `bunx` y `bun x playwright test`, `bun run test`
  - detrás de un envoltorio simple: `timeout 600 …`, `nice [-n N] …`, `start [/b] …`, `Start-Process npm -ArgumentList "test"`, `wsl [-d X] …`, `setsid`, `ionice`, `stdbuf`
  - `node` con opciones de valor aparte (`node --title x scripts/correr.mjs`): el script se busca entre todos los argumentos
Si el comando trae su propia carpeta (`npm --prefix qa/e2e test`, `pnpm --dir qa/e2e test`, `-C`, `--cwd`), manda
esa carpeta: `npm --prefix front/app test` parado en la suite no es una corrida de la suite.
Un tramo con `--list` no se frena (la opción d de la skill lista antes de preguntar); los otros
tramos del mismo comando, sí. Lo que va entre comillas después de `--command`, `-Command`, `-c` o
`/c` (una terminal de Orca, `bash -c`, `powershell -Command`) se revisa como otro comando.

Se siguen los `cd` (y `pushd`, `Set-Location`, `cd /d`) encadenados del propio comando para saber en qué carpeta cae
cada tramo (`cd qa && cd e2e && npx playwright test`), y se reconocen `npm exec|x playwright test`, `npm -w|--workspace`,
`npx -p <paquete> playwright test` y el binario `node_modules/.bin/playwright test`.

La suite se busca TRAMO POR TRAMO: en el propio tramo o en la carpeta que dejaron los `cd` anteriores. Un `qa/e2e` en otro
tramo (un `git commit -m "… qa/e2e"`, un `git grep "qa/e2e"`) no vuelve suite al resto, y un `cd` a otra carpeta manda.
Si las comillas no cierran sin escape (un `\"` de bash dentro de un texto entre comillas), se reintenta la lectura con la
barra invertida como en bash (antes, la de una ruta de Windows pasa a `/`, para no perder la suite). Si ni así cierran (un `don't` suelto), no se puede partir en tramos: se mira el texto
entero, pero sólo si el comando o la carpeta de trabajo son la suite y la corrida no trae `--list` en su mismo tramo.

Límites conocidos (lo que esta guardia NO ve; la regla sigue siendo entrar por la skill):
  - con una comilla que ni bash cierra, dentro de la suite frena cualquier comando que nombre una corrida (del lado
    seguro), y fuera de la suite no frena nada;
  - un comando que corre un script propio (un .ps1 o un .sh que adentro llama a Playwright) o un script de package.json
    con otro nombre que `test` o `evidencia` (`npm run e2e`, `make e2e`, `docker run …`);
  - un `cd` a una carpeta que sale de una variable (`cd $SUITE`), de una sustitución (`cd $(…)`) o hecho dentro de un
    subshell o una función, y un alias de la terminal;
  - `pnpm --filter <nombre>`, `yarn workspace <nombre>` y `npm -w <nombre-del-paquete>`: el nombre de un paquete no es
    una carpeta, así que no se sabe si es la suite (fuera de la suite, mientras el comando y la carpeta de trabajo no sean
    la suite, no se frena).

AMBIENTE de la corrida (M-108, decisión del dueño: sin ambiente desplegado autorizado se prueba en local, y lo decide el dev).
La marca guarda el ambiente elegido: `marcar` (o `marcar --ambiente local`) habilita sólo corridas locales; `marcar --ambiente desa`
habilita el ambiente desplegado **sólo si** la URL de `E2E_URL_DESA` (la del `.env` de la suite o del entorno, nunca una que se pase
a mano) es el Destino exacto de una fila de tipo url del inventario autorizado y esa fila admite pruebas activas (la suite escribe
datos) y no es producción: lo decide `bin/activo-autorizado.py --url <url> --prueba activo`. Sin `E2E_URL_DESA`, sin esa fila o con
SIN DATOS, `marcar` no escribe la marca (sale con 1 o 2) y la skill le dice al dev que no se corre contra ese ambiente y le ofrece
correr en local. `marcar --ambiente externo --url <url>` hace lo mismo para una corrida contra otra URL (`E2E_BASE_URL`).
`revisar` mira el ambiente que va a tener la corrida: `AMBIENTE=` del propio tramo (o `$env:AMBIENTE=` / `export` / `set` de un tramo
anterior), el entorno del hook o el `.env` de la suite (en ese orden; sin nada, `local`), y una `E2E_BASE_URL` o una `E2E_API_URL` que no
sea de esta máquina vuelve la corrida `externo`. Con `desa`, una `E2E_API_URL` de otra máquina es otro destino: la marca la tiene que
traer (`url_api`, que `marcar` guarda desde el `.env` o el entorno y sólo si el inventario la habilita) y `revisar` se la vuelve a preguntar
al inventario; si no, frena. Una corrida que no es local sin una marca de ese ambiente y de **esa URL** se frena, aunque la marca esté
vigente: una marca de `local` no habilita `AMBIENTE=desa`, y una de `desa` no vale si la URL cambió. También cuenta como corrida
`npm run auth:login` (abre el navegador contra la app).
`revisar` vuelve a preguntarle a `activo-autorizado.py` en cada corrida contra un ambiente que no es de esta máquina (la marca es un
JSON que se puede escribir a mano y dura 120 minutos; guarda el módulo del inventario que se le dio a `marcar --modulo`, y `revisar`
se lo pasa), y entiende `env`, `cross-env`, `npx dotenv -e <archivo> --`, `env-cmd` y `node --env-file=<archivo>` (leyendo el archivo),
también dentro de un `sh -c "…"`, `bash -c`, `powershell -Command` o `cmd /c` (lo que le dan los tramos de afuera vale para el comando
de adentro). Cada uno se aplica como el programa real (medido, M-108): `dotenv` sin `-o` NO pisa lo que ya está puesto y con varios `-e`
gana el primero (`-v` por encima de los archivos; con `-o`, pisa y gana el último); `node --env-file` no pisa el entorno y, entre
varios archivos, gana el último (`--env-file-if-exists` igual; en `NODE_OPTIONS` node no lo admite); `env-cmd` (v11) lee UN solo archivo
(con varios `-f` gana el último: no se juntan), o los ambientes de un `.env-cmdrc` JSON (`-e a,b`: se juntan y gana el último; `-e a b` y
`-e a -e b`: sólo el último) y PISA el entorno que ya había salvo con `--no-override`, aunque lo que lleve adentro (`env X=y`) le gana.

Fuentes de variables que no se pueden leer (M-108, auditoría): un `.env-cmdrc.js|cjs|mjs`, un `.env.js` o cualquier archivo de código que le dé
`env-cmd -f`, y la cascada de `dotenv -c` (`.env`, `.env.local`, `.env.<ambiente>`…) dejan el ambiente de la corrida **desconocido** y se frena
(fail-closed): hay que poner las variables en un `.env` o un `.json`, o sacar el envoltorio. Los `.json` de `env-cmd` (`-f desa.json`, `.env.json`,
`.env-cmdrc.json`) sí se leen; los únicos que `env-cmd` 11 busca por defecto son `.env-cmdrc[.js|.json]` y `.env[.js|.json]` (medido en su dist/get-env-vars.js: un `.cjs` o `.mjs` suelto no cuenta). `dotenv/config` (el que importa el
`playwright.config.ts` del molde) toma `DOTENV_<X>` antes que `DOTENV_CONFIG_<X>` para PATH (UN solo archivo: la coma no separa), OVERRIDE (verdadero salvo false, 0, no, off o
vacío) y ENCODING (medido en dotenv 18.0.10, dist/index.cjs): la guardia hace lo mismo. Un `.env`
se lee en UTF-8 (con o sin BOM), UTF-16 (el que deja `>` de PowerShell) o cp1252 (ANSI); si no se puede leer con ninguna, o el motor falla, se frena
lo que parece una corrida, también en el envoltorio .sh (que sin el motor mira sólo `tool_input.command` y `cwd` y frena sólo si el comando o la carpeta son la suite; no sigue
los `cd` encadenados). Entre todas las consultas al inventario `revisar` gasta a lo sumo PRESUPUESTO_S segundos
(el hook corta a los 15) y, si no alcanza, frena.

ES UNA RED, NO UNA CERRADURA: frena las formas conocidas de correr la suite en el hook de Claude Code y avisa; no impide que una persona
corra algo en su terminal, ni que alguien con acceso al repositorio edite la marca, el inventario o este archivo. Lo que no ve:
  - un ambiente que fija un script propio, un `Makefile`, un `docker run`, un `sudo`, una función o alias de la terminal, o una variable
    que sale de una sustitución (`AMBIENTE=$(…) npm test`);
  - un `.env` con `AMBIENTE` armado por interpolación (`AMBIENTE=${OTRA}`);
  - una E2E_API_URL o una base de datos remotas que le llegan al back o al front que la suite levanta en local por una variable de pase
    (`E2E_FRONT_ENV_<variable de la API>`, `E2E_BACK_ENV_DB_URL`…): la guardia sólo mira `E2E_API_URL`, no a dónde apuntan esas;
  - `cmd /c` sin comillas (`cmd /c npm test`, `cmd /c set AMBIENTE=desa&& npm test`): sólo se entiende el texto entre comillas
    (`cmd /c "npm test"`); `xargs` y `eval` no se siguen (`echo npm test | xargs …`, `eval "$COMANDO"`); `Start-Process -WorkingDirectory <carpeta>`
    no cambia la carpeta de la corrida; un `start` con un título que es el nombre de un programa conocido;
  - los scripts de `package.json` con otro nombre que `test`, `evidencia` o `auth:login`: `npm run grabar` (el generador de código
    interactivo), un `npm run e2e` propio o cualquier otro alias de la suite no se cubren;
  - un `.env` cargado con una opción de otro envoltorio que no se conoce (`dotenvx`, `direnv`, `docker compose --env-file`), y un
    intérprete anidado dentro de otro (`sh -c "bash -c '…'"`) más allá de tres niveles;
  - que `AMBIENTE=desa` sea el ambiente que el dev quiso: la guardia compara contra el inventario, no decide por él;
  - el respaldo del `.sh` (sin Python, o con el motor roto) frena de MÁS dentro de la suite, del lado seguro: no distingue `git commit -m 'npm test ok'` ni
    `npx playwright test --list` de una corrida, ni sigue los `cd` encadenados; fuera de la suite no frena;
  - `DOTENV_ENCODING` con una codificación que la guardia no sabe leer (`hex`, `base64`…) frena por no poder verificar el ambiente: hay que sacarla o usar una conocida
    (`utf8`, `utf16le`, `ucs2`, `latin1`, `ascii`).

Códigos de `revisar`: 0 deja pasar; 2 frena (Claude Code muestra el motivo de stderr al modelo).
Si el JSON del hook no se entiende, deja pasar: una guardia rota no puede frenar todos los
comandos. Si el motor falla de otra forma, el envoltorio .sh frena lo que parece una corrida.
"""

import argparse
import datetime as dt
import json
import os
import posixpath
import re
import shlex
import subprocess
import sys
import time
from urllib.parse import urlsplit

VIGENCIA_MINUTOS = 120
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MARCA = os.path.join(RAIZ, ".claude", "guardia-punta-a-punta.json")
ACTIVO = os.path.join(RAIZ, "bin", "activo-autorizado.py")
AMBIENTES_MARCA = ("local", "desa", "externo")
# De todo el entorno sólo se miran estas variables (el ambiente de la corrida, su URL y la de la API).
_CLAVES_ARCHIVO = ("AMBIENTE", "E2E_URL_DESA", "E2E_BASE_URL", "E2E_API_URL")
# Del proceso se mira además cómo carga su .env `dotenv/config` (el que importa el playwright.config.ts del molde). dotenv 18.0.10 (medido
# leyendo su dist/index.cjs, `optionsFromEnv`) toma, para cada opción, `DOTENV_<X>` si existe (aunque esté vacía) y si no `DOTENV_CONFIG_<X>`:
# PATH (UN solo archivo: la coma no separa), OVERRIDE (verdadero salvo false, 0, no, off o vacío, sin distinguir mayúsculas) y ENCODING.
# Dentro de un archivo .env no significan nada: por eso son otra lista.
_DOTENV_OPCIONES = ("PATH", "OVERRIDE", "ENCODING")
_CLAVES_ENTORNO = _CLAVES_ARCHIVO + tuple(p + x for x in _DOTENV_OPCIONES for p in ("DOTENV_", "DOTENV_CONFIG_"))
# Los nombres de codificación de Node (`DOTENV_ENCODING`) y su equivalente en Python.
_CODIFICACIONES_NODE = {"utf8": "utf-8", "utf-8": "utf-8", "utf16le": "utf-16-le", "utf-16le": "utf-16-le", "ucs2": "utf-16-le", "ucs-2": "utf-16-le",
                        "latin1": "latin-1", "binary": "latin-1", "ascii": "ascii"}
# Una fuente de variables que la guardia no puede leer (un .js de `env-cmd`, la cascada de `dotenv -c`) deja esta marca en el entorno
# efectivo: el ambiente de la corrida no se puede saber y se frena.
_OPACO = "_OPACO"
# Lo que parece una corrida de la suite, a ojo, para cuando el motor no puede analizar el comando: se frena (fail-closed).
_PARECE_CORRIDA = re.compile(r"(evidencia|correr)\.mjs|playwright.*test|\b(npm|pnpm|yarn|npx|pnpx|bun|bunx)\b.*\b(test|evidencia|auth:login)\b", re.I)
# Tiempo total que puede gastar `revisar` consultando al inventario (el hook de Claude Code corta a los 15 s).
PRESUPUESTO_S = 12

# La suite: qa/e2e o qa/<app>-e2e (M-045) en el comando o en la carpeta de trabajo, o la de E2E_PROYECTO
# (el repositorio propio de QA). La carpeta del molde (qa/plantillas/playwright) no es una suite.
_E2E = re.compile(r"(?:^|[\\/\s\"'=])qa[\\/](?:[\w.-]+-)?e2e(?![\w-])", re.I)
_SCRIPT_E2E = re.compile(r"(^|/)scripts/(evidencia|correr)\.mjs$", re.I)
_CLI_PLAYWRIGHT = re.compile(r"@playwright/test/cli\.js$", re.I)
_ASIGNACION = re.compile(r"^(\$env:)?[A-Za-z_][\w]*=", re.I)
_ASIG_PARTES = re.compile(r"^(?:\$env:)?([A-Za-z_]\w*)=(.*)$", re.I | re.S)
_ASIG_PS = re.compile(r"^\$env:([A-Za-z_]\w*)$", re.I)
_HEREDOC = re.compile(r"<<-?[ \t]*(['\"]?)(\w+)\1[^\n]*\n.*?^[ \t]*\2[ \t]*$", re.S | re.M)
_SEPARADORES = {"&&", "||", ";", "|", "&", "\n", "(", ")", ";;", "|&"}
_LANZADORES = {"--command", "-command", "-c", "/c", "-lc", "-ic", "-ilc", "--use-shell"}

MENSAJE = (
    "FRENADO por la guardia de las pruebas de punta a punta (bin/guardia-punta-a-punta.py).\n"
    "Toda corrida de la suite entra por la skill probar-punta-a-punta (se llega por\n"
    "/pruebas-punta-a-punta): primero su tanda de cinco preguntas (qué corro, ambiente, pantalla y\n"
    "velocidad, IA, abrir el informe) y se termina el turno. Aunque el pedido traiga un worktree, una\n"
    "rama sin mergear o «quiero verlo»: eso se suma como dato a las preguntas, no las saltea."
)


def _es_contexto_e2e(texto):
    """True si el texto (un comando o una carpeta) nombra la suite: qa/e2e, qa/<app>-e2e o E2E_PROYECTO."""
    if _E2E.search(" " + texto):
        return True
    propio = os.environ.get("E2E_PROYECTO", "").strip().replace("\\", "/").rstrip("/").lower()
    return bool(propio) and propio in texto.replace("\\", "/").lower()


def _programa(token):
    nombre = token.replace("\\", "/").rsplit("/", 1)[-1].lower()
    for ext in (".exe", ".cmd", ".ps1"):
        if nombre.endswith(ext):
            nombre = nombre[: -len(ext)]
    return nombre


def _sin_opciones(tokens):
    return [t for t in tokens if not t.startswith("-")]


# Opciones de npm, pnpm y yarn que cambian la carpeta donde corre el comando (con su valor al lado o con "=").
_CARPETA_OPCION = ("--prefix", "--dir", "--cwd", "--workspace")  # y -C (pnpm) y -w (npm), que se miran aparte
_CD = {"cd", "chdir", "pushd", "set-location", "sl"}


def _separar_carpeta(resto, programa=""):
    """(argumentos sin opciones, carpeta que pide el comando o None). `npm --prefix qa/e2e test` corre en qa/e2e aunque
    el valor de la opcion sea lo primero que queda despues de sacar las opciones. `npm -w qa/e2e test` es un workspace de
    npm (en pnpm, -w no lleva valor). `npx -p <paquete> playwright test`: el paquete no es un argumento."""
    carpeta, args, i = None, [], 0
    while i < len(resto):
        t = resto[i]
        bajo = t.lower()
        con_valor = bajo in _CARPETA_OPCION or t == "-C" or (t == "-w" and programa == "npm")
        if con_valor and i + 1 < len(resto):
            carpeta, i = resto[i + 1], i + 2
            continue
        if bajo in ("-p", "--package") and programa in ("npx", "pnpx") and i + 1 < len(resto):
            i += 2
            continue
        igual = next((o for o in _CARPETA_OPCION if bajo.startswith(o + "=")), None)
        if igual:
            carpeta, i = t.split("=", 1)[1], i + 1
            continue
        if not t.startswith("-"):
            args.append(t.lower())
        i += 1
    return args, carpeta


def _cd_a(tramo):
    """La carpeta a la que cambia un tramo `cd X` (o pushd, Set-Location, cd /d X), o None si no es un cd o no se sabe."""
    if not tramo or tramo[0].lower() not in _CD:
        return None
    args = [t for t in tramo[1:] if not t.startswith("-") and t.lower() != "/d"]
    return args[0] if args else None


def _carpeta_tras_cd(actual, destino):
    """La carpeta de trabajo despues de un `cd destino`, sin tocar el disco (rutas de Windows o de Linux)."""
    destino = destino.replace("\\", "/")
    base = (actual or "").replace("\\", "/")
    if re.match(r"^([A-Za-z]:)?/", destino) or destino.startswith("~"):
        junta = destino
    else:
        junta = (base.rstrip("/") + "/" + destino) if base else destino
    unida = posixpath.normpath(junta) if junta else ""
    return unida if unida != "." else base


# Lo que se pone delante de un comando para darle variables de entorno: `env AMBIENTE=desa npm test`, `cross-env AMBIENTE=desa npm
# test`, `npx dotenv -e .env.desa -- npm test`, `env-cmd -f .env.desa npm test`, `node --env-file=.env.desa scripts/correr.mjs`. Se leen
# para saber el ambiente y se mira el comando de adentro, que es el que corre.
_ENVOLTORIOS = ("env", "cross-env", "cross-env-shell", "dotenv", "dotenv-cli", "env-cmd")
_LANZADORES_DE_PAQUETES = ("npx", "pnpx", "bunx")
# Opciones de node que llevan su valor aparte (no son el script): se saltean para encontrar el script.
_NODE_CON_VALOR = ("-r", "--require", "--import", "--loader", "--experimental-loader", "--title", "--conditions", "-e", "--eval", "-p", "--print")
_NODE_ENV_FILE = ("--env-file", "--env-file-if-exists")


_PROGRAMAS_CONOCIDOS = ("npm", "npx", "pnpm", "pnpx", "yarn", "node", "bun", "bunx", "corepack", "env-cmd", "dotenv", "dotenv-cli", "cross-env",
                        "env", "playwright", "wsl", "timeout", "nice", "start", "start-process", "saps")
# Opciones de estos envoltorios que llevan su valor aparte.
_ENVOLTORIO_CON_VALOR = {
    "timeout": ("-s", "--signal", "-k", "--kill-after"),
    "nice": ("-n", "--adjustment"),
    "ionice": ("-c", "-n", "-p", "-P", "-u"),
    "stdbuf": (),
    "setsid": (),
    "wsl": ("-d", "--distribution", "-u", "--user", "--cd", "--shell-type", "--distribution-id"),
}
_START_PROCESS_CON_VALOR = ("-verb", "-windowstyle", "-redirectstandardoutput", "-redirectstandarderror", "-redirectstandardinput",
                            "-credential", "-environment", "-workingdirectory")


def _sin_envoltorio_simple(p, t):
    """El comando que va detrás de un envoltorio simple: `timeout 600 npm test`, `nice -n 5 npm test`, `start /b npm test`,
    `Start-Process npm -ArgumentList "run test"`, `wsl -d Ubuntu npm test`. Lo que no se entiende se deja como está."""
    resto = list(t[1:])
    if p in ("start-process", "saps"):
        programa, args, i = None, [], 0
        while i < len(resto):
            x, bajo = resto[i], resto[i].lower()
            if bajo in ("-filepath", "-path") and i + 1 < len(resto):
                programa, i = resto[i + 1], i + 2
            elif bajo in ("-argumentlist", "-args") and i + 1 < len(resto):
                args += [a for a in re.split(r"[\s,]+", resto[i + 1]) if a]
                i += 2
            elif bajo in _START_PROCESS_CON_VALOR and i + 1 < len(resto):
                i += 2
            elif x.startswith("-"):
                i += 1
            elif programa is None:
                programa, i = x, i + 1
            else:                                             # el segundo posicional es la lista de argumentos
                args += [a for a in re.split(r"[\s,]+", x) if a]
                i += 1
        return ([programa] + args) if programa else resto
    con_valor = _ENVOLTORIO_CON_VALOR.get(p, ())
    i = 0
    while i < len(resto):
        x = resto[i]
        if p == "wsl" and x in ("--", "-e", "--exec"):
            i += 1
            break
        if x in con_valor and i + 1 < len(resto):
            i += 2
        elif p == "start" and (x.startswith("/") or x == ""):
            i += 1
        elif x.startswith("-") and not (p == "nice" and False):
            i += 1
        else:
            break
    resto = resto[i:]
    if p == "timeout" and resto:                             # la duración (`600`, `10m`) es el primer argumento que queda
        resto = resto[1:]
    if p == "start" and len(resto) > 1 and _programa(resto[0]) not in _PROGRAMAS_CONOCIDOS and _programa(resto[1]) in _PROGRAMAS_CONOCIDOS:
        resto = resto[1:]                                    # `start "título" npm test`: el título no es el programa
    return resto


def _desenvolver(tramo):
    """(tramo de adentro, capas de entorno que le dan los envoltorios y las asignaciones).

    Las capas van en el orden en que se aplican, del envoltorio de afuera al de adentro; cada una dice cómo toca el entorno que
    recibe (se aplican en `_aplicar`, medidas con los programas reales):
      ("vars", {…})                     asignaciones (`A=b`, `env A=b`, `cross-env A=b`, `dotenv -v A=b`): pisan.
      ("archivos", [rutas], pisar)      `dotenv -e` (dotenv-cli): sin `-o` NO pisa lo que ya está puesto y gana el primero; con `-o`, pisa y gana el último.
      ("node", [rutas])                 `node --env-file`: no pisa el entorno; entre archivos gana el último.
      ("env-cmd", archivo, envs, no_pisar)  `env-cmd` (v11, medido): lee UN solo archivo (con varios `-f` gana el último, no se juntan) o los ambientes
                                        de un `.env-cmdrc` (`-e a,b`: se juntan y gana el último); PISA el entorno salvo con `--no-override`."""
    capas = []
    t = list(tramo)
    while t:
        p = _programa(t[0])
        if _ASIGNACION.match(t[0]):
            m = _ASIG_PARTES.match(t[0])
            if m:
                capas.append(("vars", {m.group(1).upper(): m.group(2)}))
            t = t[1:]
        elif p in ("exec", "call", "time", "command", "nohup"):
            t = t[1:]
        elif p in ("timeout", "nice", "start", "start-process", "saps", "wsl", "setsid", "ionice", "stdbuf"):
            t = _sin_envoltorio_simple(p, t)
        elif p in _LANZADORES_DE_PAQUETES or (p in ("pnpm", "yarn") and t[1:2] and t[1].lower() in ("dlx", "exec")):
            i = 2 if p in ("pnpm", "yarn") else 1
            while i < len(t) and t[i].startswith("-"):
                i += 1
            if i < len(t) and _programa(t[i]) in _ENVOLTORIOS:
                t = t[i:]
            else:
                break
        elif p == "env":
            i, propias = 1, {}
            while i < len(t):
                if t[i] in ("-u", "--unset", "-C", "--chdir") and i + 1 < len(t):
                    i += 2
                elif t[i].startswith("-"):
                    i += 1
                elif _ASIGNACION.match(t[i]):
                    m = _ASIG_PARTES.match(t[i])
                    propias[m.group(1).upper()] = m.group(2)
                    i += 1
                else:
                    break
            if propias:
                capas.append(("vars", propias))
            t = t[i:]
        elif p in ("cross-env", "cross-env-shell"):
            i, propias = 1, {}
            while i < len(t) and (t[i].startswith("-") or _ASIGNACION.match(t[i])):
                m = _ASIG_PARTES.match(t[i]) if not t[i].startswith("-") else None
                if m:
                    propias[m.group(1).upper()] = m.group(2)
                i += 1
            if propias:
                capas.append(("vars", propias))
            t = t[i:]
        elif p in ("dotenv", "dotenv-cli"):
            i, archivos, propias, pisar = 1, [], {}, False
            while i < len(t) and t[i] != "--":
                if t[i] in ("-e", "--env") and i + 1 < len(t):
                    archivos.append(t[i + 1])
                    i += 2
                elif t[i] in ("-v", "--var") and i + 1 < len(t):
                    m = _ASIG_PARTES.match(t[i + 1])
                    if m:
                        propias[m.group(1).upper()] = m.group(2)
                    i += 2
                elif t[i] in ("-o", "--override"):
                    pisar = True
                    i += 1
                elif t[i] in ("-c", "--cascade") or t[i].startswith("--cascade="):
                    # La cascada (`.env`, `.env.local`, `.env.<ambiente>`, …) no se reproduce: el ambiente no se puede saber.
                    capas.append(("opaco", "`dotenv -c` (cascada de archivos)"))
                    i += 1
                    if i < len(t) and t[i] != "--" and not t[i].startswith("-"):
                        i += 1                                 # `-c desa`: el nombre del ambiente va aparte
                elif t[i].startswith("-"):
                    i += 1
                else:
                    break
            if archivos:
                capas.append(("archivos", archivos, pisar))
            if propias:
                capas.append(("vars", propias))    # -v gana sobre los archivos
            t = t[i + 1:] if i < len(t) and t[i] == "--" else t[i:]
        elif p == "env-cmd":
            i, archivo, envs, no_pisar = 1, None, [], False
            while i < len(t) and t[i] != "--":
                x = t[i]
                if x in ("-f", "--file") and i + 1 < len(t):
                    archivo, i = t[i + 1], i + 2          # varios -f: gana el último (no se juntan)
                elif x.startswith("--file="):
                    archivo, i = x.split("=", 1)[1], i + 1
                elif x in ("-e", "--environments"):
                    nombres, i = [], i + 1                 # `-e` es variádica: se come lo que sigue hasta la próxima opción o `--`
                    while i < len(t) and t[i] != "--" and not t[i].startswith("-"):
                        nombres.append(t[i])
                        i += 1
                    envs = nombres[-1].split(",") if nombres else []   # medido: `-e a,b` junta y gana b; `-e a b` o `-e a -e b`, sólo el último
                elif x == "--no-override":
                    no_pisar, i = True, i + 1
                elif x.startswith("-"):
                    i += 1
                else:
                    break
            capas.append(("env-cmd", archivo, [e for e in envs if e], no_pisar))
            t = t[i + 1:] if i < len(t) and t[i] == "--" else t[i:]
        elif p == "node":
            resto, archivos, i = [t[0]], [], 1
            while i < len(t) and t[i].startswith("-"):
                x, bajo = t[i], t[i].lower()
                if bajo in _NODE_ENV_FILE and i + 1 < len(t):
                    archivos.append(t[i + 1])
                    i += 2
                elif bajo.split("=", 1)[0] in _NODE_ENV_FILE and "=" in bajo:
                    archivos.append(x.split("=", 1)[1])
                    i += 1
                elif bajo in _NODE_CON_VALOR and i + 1 < len(t):
                    i += 2
                else:
                    resto.append(x)
                    i += 1
            t = resto + t[i:]
            if archivos:
                capas.append(("node", archivos))
            break
        else:
            break
    return t, capas


def _tramo_es_corrida(tramo, contexto_e2e, contexto_cwd=False):
    """True si el tramo corre las pruebas de la SUITE. Un `playwright test` o un `scripts/correr.mjs` de otro proyecto (el
    front, un repositorio ajeno) no es una corrida de la suite: hace falta que el comando o la carpeta sean la suite
    (`contexto_e2e`). Si el comando trae su propia carpeta (`npm --prefix X`, `pnpm --dir X`), manda esa."""
    if "--list" in tramo:
        return False
    tramo = _desenvolver(tramo)[0]
    if not tramo:
        return False
    programa, resto = _programa(tramo[0]), tramo[1:]
    if programa == "corepack" and resto:
        return _tramo_es_corrida(resto, contexto_e2e, contexto_cwd)
    args, carpeta = _separar_carpeta(resto, programa)  # en Windows, NPX PLAYWRIGHT TEST corre igual
    if carpeta is not None:
        solo_aqui = carpeta.replace("\\", "/").rstrip("/") in (".", "")
        contexto_e2e = contexto_cwd if solo_aqui else _es_contexto_e2e(carpeta)
    if not contexto_e2e:
        return False
    if programa == "playwright" and args[:1] == ["test"]:  # node_modules/.bin/playwright test
        return True
    if programa == "node" and args:
        # El script puede venir después de una opción con valor aparte que no se conoce (`node --title x scripts/correr.mjs`):
        # se busca entre todos los argumentos.
        for k, a in enumerate(args):
            destino = a.replace("\\", "/")
            if _SCRIPT_E2E.search(destino) or (_CLI_PLAYWRIGHT.search(destino) and args[k + 1:k + 2] == ["test"]):
                return True
        return False
    if programa == "bun" and args[:1] in (["x"], ["run"]):
        # `bun x playwright test` es `bunx`; `bun run test` corre el script (a diferencia de `bun test`, que es el corredor de bun).
        if args[:1] == ["x"]:
            programa, args = "bunx", args[1:]
        elif args[1:2] and re.match(r"^(test|evidencia|auth:login)\b", args[1]):
            return True
    if programa in ("npx", "pnpx", "bunx", "pnpm", "yarn"):
        if programa in ("pnpm", "yarn") and args[:1] in (["exec"], ["dlx"]):
            args = args[1:]
        if args and args[0].startswith("playwright") and args[1:2] == ["test"]:
            return True
        if programa in ("pnpm", "yarn") and args and args[0] in ("test", "t", "tst", "auth:login"):
            return True
        return bool(programa in ("pnpm", "yarn") and args[:1] == ["run"] and args[1:2] and re.match(r"^(test|evidencia|auth:login)\b", args[1]))
    if programa == "npm" and args:
        if args[0] in ("exec", "x") and args[1:2] and args[1].startswith("playwright") and args[2:3] == ["test"]:
            return True
        if args[0] in ("test", "t", "tst"):
            return True
        return bool(args[0] in ("run", "run-script") and args[1:2] and re.match(r"^(test|evidencia|auth:login)\b", args[1]))
    return False


def _tokens(comando, como_bash=False):
    """Los tokens del comando. Primero sin escape (rutas de Windows: la barra invertida no escapa); si eso no cierra las
    comillas (un `\"` de bash dentro de un texto entre comillas), se reintenta con la barra invertida como en bash."""
    lexer = shlex.shlex(comando, posix=True, punctuation_chars="();<>|&\n")
    lexer.whitespace = " \t\r"
    lexer.whitespace_split = True
    if como_bash:
        lexer.escape = "\\"
        lexer.escapedquotes = '"'
    else:
        lexer.escape = ""
    lexer.commenters = ""
    return list(lexer)


def es_corrida(comando, carpeta="", _profundidad=0):
    """True si el comando corre las pruebas de punta a punta (y no sólo las lista).

    `carpeta` es el directorio de trabajo del hook (`cwd`): un `npm test` parado en la suite (qa/e2e)
    también es una corrida, aunque el comando no lo nombre.
    """
    return bool(analizar(comando, carpeta, None, _profundidad))


def _entorno_de(tramo):
    """Las variables que fija un tramo que SOLO asigna (`export A=b`, `set A=b`, `$env:A='b'`, `$env:A = 'b'`, `A=b`), o None."""
    t = list(tramo)
    if t and t[0].lower() in ("export", "set", "declare", "typeset"):
        t = t[1:]
    res, i = {}, 0
    while i < len(t):
        m = _ASIG_PARTES.match(t[i])
        if m:
            res[m.group(1).upper()] = m.group(2)
            i += 1
            continue
        ps = _ASIG_PS.match(t[i])
        if ps and i + 2 < len(t) and t[i + 1] == "=":
            res[ps.group(1).upper()] = t[i + 2]
            i += 3
            continue
        return None
    return res or None


def _info_corrida(tramo, actual, acumulado, heredados=()):
    """Del tramo que corre las pruebas: la carpeta donde corre y las capas de entorno que le tocan, en orden de aplicación: las
    de los envoltorios de afuera (`heredados`), las de los tramos anteriores y las que lleva delante (`AMBIENTE=desa node
    scripts/evidencia.mjs 12`, `env-cmd -f .env.desa …`, `node --env-file=…`)."""
    tramo, capas = _desenvolver(tramo)
    if tramo and _programa(tramo[0]) == "corepack":
        tramo, mas = _desenvolver(tramo[1:])
        capas += mas
    destino = None
    if tramo:
        programa, resto = _programa(tramo[0]), tramo[1:]
        _, carpeta_cmd = _separar_carpeta(resto, programa)
        if carpeta_cmd is not None:
            destino = carpeta_cmd
        elif programa == "node":
            for t in resto:
                ruta = t.replace("\\", "/")
                if not t.startswith("-") and _SCRIPT_E2E.search(ruta):
                    destino = posixpath.dirname(posixpath.dirname(ruta))
                    break
    if destino is None or destino.replace("\\", "/").rstrip("/") in ("", "."):
        carpeta = actual
    else:
        carpeta = _carpeta_tras_cd(actual, destino)
    return {"carpeta": carpeta, "capas": list(heredados or []) + [("vars", dict(acumulado))] + capas}


def analizar(comando, carpeta="", entorno=None, _profundidad=0, heredados=None):
    """Las corridas de las pruebas que hace el comando: una lista de {"carpeta", "entorno"} (vacía si no corre ninguna).

    `heredados` son las capas de entorno que le dio un tramo de afuera (`dotenv -e x -- sh -c "…"`, `AMBIENTE=desa sh -c "…"`).
    La carpeta es donde cae cada corrida (la del hook, los `cd` encadenados, `--prefix`) y el entorno, las variables que le
    tocan por una asignación del propio comando (`AMBIENTE=desa`, `$env:AMBIENTE='desa'`, `export`, `set`)."""
    if not comando or _profundidad > 3:
        return []
    actual = carpeta or ""  # la carpeta de trabajo, que un `cd` del propio comando va cambiando
    acumulado = dict(entorno or {})
    sin_heredocs = _HEREDOC.sub("", comando)
    tokens = None
    for como_bash in (False, True):
        # Para releer como bash, la barra invertida de una ruta de Windows (`cd qa\e2e`) pasa a `/`: si no, bash se la
        # comeria (`qae2e`) y la suite no se reconoceria. Solo quedan las que escapan una comilla o otra barra.
        texto = re.sub(r'\\(?![\\"])', "/", sin_heredocs) if como_bash else sin_heredocs
        try:
            tokens = _tokens(texto, como_bash)
            break
        except ValueError:
            continue
    if tokens is None:
        # Comillas sin cerrar ni con la semantica de bash (un `don't` suelto): no se puede partir en tramos. Se mira el
        # texto entero, pero solo si el comando o la carpeta son la suite y esa corrida no es un listado: un comando cualquiera con
        # una comilla suelta y un Playwright de otro proyecto no se frena (limite: dentro de la suite, del lado seguro).
        # `--list` cuenta sólo en el mismo tramo que la corrida (hasta el próximo ; & | o salto de línea).
        if not (_es_contexto_e2e(comando) or _es_contexto_e2e(actual)):
            return []
        if re.search(r"(\bnode\S*\s+\S*scripts[/\\](evidencia|correr)\.mjs|playwright\S*\s+test\b)(?![^;&|\n]*--list)",
                     comando, re.I):
            return [{"carpeta": actual, "capas": list(heredados or []) + [("vars", dict(acumulado))]}]
        return []
    corridas = []
    tramo = []
    for i, t in enumerate(tokens + ["\n"]):
        if t.lower() in _LANZADORES and i + 1 < len(tokens):
            # Lo que le dan al intérprete los tramos de afuera (`AMBIENTE=desa sh -c "npm test"`, `env AMBIENTE=desa bash -c …`,
            # `npx dotenv -e .env.desa -- sh -c …`) vale también para el comando de adentro.
            j = i + 1
            if t.lower() == "--use-shell":
                # `env-cmd --use-shell -f .env.desa "npm test"`: las opciones de env-cmd pueden ir después; el comando es lo primero
                # que queda sin ser opción ni valor de una opción.
                while j < len(tokens) and tokens[j].startswith("-"):
                    if tokens[j] in ("-f", "--file", "-r", "--rc-file") and j + 1 < len(tokens):
                        j += 2
                    elif tokens[j] in ("-e", "--environments"):
                        j += 1
                        while j < len(tokens) and not tokens[j].startswith("-") and " " not in tokens[j]:
                            j += 1
                    else:
                        j += 1
                if j >= len(tokens):
                    j = i + 1
            _, fuera = _desenvolver(tramo + tokens[i:j])
            corridas.extend(analizar(tokens[j], actual, None, _profundidad + 1,
                                     list(heredados or []) + [("vars", dict(acumulado))] + fuera))
        if t in _SEPARADORES or set(t) <= set("();<>|&"):
            # El contexto es por tramo: la suite tiene que estar en ESTE tramo o en la carpeta que dejaron los `cd`.
            # Un `qa/e2e` en otro tramo (un mensaje de commit, un grep) no convierte en suite al resto.
            contexto_cwd = _es_contexto_e2e(actual)
            contexto_tramo = _es_contexto_e2e(" ".join(tramo))
            if _tramo_es_corrida(tramo, contexto_tramo or contexto_cwd, contexto_cwd):
                corridas.append(_info_corrida(tramo, actual, acumulado, heredados))
            else:
                nuevas = _entorno_de(tramo)
                if nuevas:
                    acumulado.update(nuevas)
            destino = _cd_a(tramo)
            if destino is not None:
                actual = _carpeta_tras_cd(actual, destino)
            tramo = []
        else:
            tramo.append(t)
    return corridas


# ---------------------------------------------------------------------------------------------------------------------
# El ambiente de la corrida
# ---------------------------------------------------------------------------------------------------------------------

class EntornoIlegible(Exception):
    """Un archivo de variables que existe y no se pudo leer: la guardia no puede saber el ambiente y frena (fail-closed)."""


def _texto_de(ruta, codificacion=None):
    """El texto de un archivo de variables, o None si no existe. Con `codificacion` (la de `DOTENV_ENCODING`, en nombres de Node) lo lee
    así; si no, prueba utf-8 (con o sin BOM), utf-16 (lo que deja PowerShell con `>`), y cp1252 (un .env guardado en ANSI); si no hay forma
    de leerlo, EntornoIlegible."""
    try:
        with open(ruta, "rb") as f:
            datos = f.read()
    except (FileNotFoundError, NotADirectoryError):
        return None
    except OSError as e:
        raise EntornoIlegible("no se pudo abrir %s (%s)" % (os.path.basename(ruta), type(e).__name__))
    if codificacion:
        py = _CODIFICACIONES_NODE.get(codificacion.strip().lower())
        if not py:
            raise EntornoIlegible("DOTENV_ENCODING=%s no se puede reproducir" % codificacion)
        try:
            return datos.decode(py)
        except UnicodeDecodeError:
            raise EntornoIlegible("%s no se pudo leer como %s" % (os.path.basename(ruta), codificacion))
    if datos.startswith((b"\xff\xfe", b"\xfe\xff")):
        codificaciones = ("utf-16",)
    else:
        codificaciones = ("utf-8-sig", "cp1252")
    for cod in codificaciones:
        try:
            texto = datos.decode(cod)
        except UnicodeDecodeError:
            continue
        if "\x00" in texto:
            break
        return texto
    raise EntornoIlegible("no se pudo leer %s con ninguna codificación conocida" % os.path.basename(ruta))


def _leer_env(ruta, codificacion=None):
    """Las variables de interés de un .env (KEY=VALUE, con o sin `export`, comillas y comentarios), en mayúsculas."""
    texto = _texto_de(ruta, codificacion)
    if texto is None:
        return {}
    lineas = texto.splitlines()
    res = {}
    for linea in lineas:
        linea = linea.strip()
        if not linea or linea.startswith("#"):
            continue
        m = re.match(r"^(?:export\s+)?([A-Za-z_]\w*)\s*=\s*(.*)$", linea)
        if not m or m.group(1).upper() not in _CLAVES_ARCHIVO:
            continue
        valor = m.group(2).strip()
        entre_comillas = re.match(r"^(['\"])(.*?)\1", valor)
        if entre_comillas:
            valor = entre_comillas.group(2)
        else:
            valor = re.split(r"\s+#", valor, maxsplit=1)[0].strip()
        res[m.group(1).upper()] = valor
    return res


def _suite_de(carpeta, raiz=RAIZ):
    """La carpeta de la suite para leer su .env: la de la corrida si es una suite (tiene playwright.config.ts); si no, la que
    da bin/repo-e2e.py (E2E_PROYECTO o qa/e2e de este repositorio). None si no se encuentra."""
    candidatas = []
    if carpeta:
        candidatas.append(os.path.abspath(carpeta))
    for c in candidatas:
        if os.path.isfile(os.path.join(c, "playwright.config.ts")):
            return c
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from auditoria import cerebro
        return cerebro.repo_e2e(raiz)
    except Exception:
        return None
    finally:
        if sys.path and sys.path[0] == os.path.dirname(os.path.abspath(__file__)):
            sys.path.pop(0)


def _entorno_base():
    return {k.upper(): v for k, v in os.environ.items() if k.upper() in _CLAVES_ENTORNO}


def _es_de_esta_maquina(url):
    try:
        host = (urlsplit(url).hostname or "").lower()
    except ValueError:
        return False
    return host in ("localhost", "127.0.0.1", "::1")


def _norm_url(url):
    """La URL para compararla exacta (igual que bin/operacion/inventario.py): sin barras al final y con el host en minúsculas."""
    u = (url or "").strip()
    m = re.match(r"^(https?://[^/?#]+)(.*)$", u, re.I)
    return (m.group(1).lower() + m.group(2)).rstrip("/") if m else u


_CODIGO = (".js", ".cjs", ".mjs", ".ts", ".cts", ".mts")


def _leer_json(ruta_archivo):
    """El JSON de un archivo (None si no existe); si existe y no se entiende, EntornoIlegible."""
    texto = _texto_de(ruta_archivo)
    if texto is None:
        return None
    try:
        return json.loads(texto)
    except ValueError:
        raise EntornoIlegible("%s no es un JSON válido" % os.path.basename(ruta_archivo))


def _de_claves(datos):
    return {str(k).upper(): str(v) for k, v in datos.items() if str(k).upper() in _CLAVES_ARCHIVO} if isinstance(datos, dict) else {}


def _leer_envcmd(ruta, archivo, envs):
    """Las variables de interés que carga un `env-cmd` (v11): con `-e`, los ambientes de un `.env-cmdrc` (JSON; el primero que existe
    de `.env-cmdrc`, `.env-cmdrc.js` y `.env-cmdrc.json`, o el archivo de `-f`) juntados en orden (gana el último); sin `-e`, el archivo de
    `-f` o el primero que exista de `.env`, `.env.js` y `.env.json`. Un `.json` se lee como objeto; un archivo de código (.js, .cjs, .mjs, .ts) no
    se puede leer: devuelve la marca _OPACO y la corrida se frena."""
    if envs:
        candidatos = [archivo] if archivo else [".env-cmdrc", ".env-cmdrc.js", ".env-cmdrc.json"]
        for cand in candidatos:
            if not os.path.exists(ruta(cand)):
                continue
            if cand.lower().endswith(_CODIGO):
                return {_OPACO: "el archivo de ambientes %s es código (no se lee)" % os.path.basename(cand)}
            datos = _leer_json(ruta(cand))
            res = {}
            if isinstance(datos, dict):
                for nombre in envs:
                    res.update(_de_claves(datos.get(nombre)))
            return res
        return {}
    candidatos = [archivo] if archivo else [".env", ".env.js", ".env.json"]
    for cand in candidatos:
        if not os.path.exists(ruta(cand)):
            continue
        if cand.lower().endswith(_CODIGO):
            return {_OPACO: "el archivo de variables %s es código (no se lee)" % os.path.basename(cand)}
        if cand.lower().endswith(".json"):
            return _de_claves(_leer_json(ruta(cand)))
        return _leer_env(ruta(cand))
    return {}


def _aplicar(capas, efectivo, ruta):
    """Aplica al entorno `efectivo` las capas de los envoltorios, en orden (ver `_desenvolver`)."""
    def sin_pisar(leido):
        for k, v in leido.items():
            efectivo.setdefault(k, v)

    for capa in capas:
        tipo = capa[0]
        if tipo == "vars":
            efectivo.update({k: v for k, v in capa[1].items() if k in _CLAVES_ENTORNO})
        elif tipo == "archivos":
            for archivo in capa[1]:
                leido = _leer_env(ruta(archivo))
                if capa[2]:
                    efectivo.update(leido)
                else:
                    sin_pisar(leido)
        elif tipo == "node":
            mezcla = {}
            for archivo in capa[1]:
                mezcla.update(_leer_env(ruta(archivo)))     # entre archivos de node gana el último; el entorno gana a todos
            sin_pisar(mezcla)
        elif tipo == "opaco":
            efectivo[_OPACO] = capa[1]
        elif tipo == "env-cmd":
            leido = _leer_envcmd(ruta, capa[1], capa[2])
            if _OPACO in leido:
                efectivo[_OPACO] = leido[_OPACO]
            elif capa[3]:
                sin_pisar(leido)
            else:
                efectivo.update(leido)


def _efectivo(info, raiz=RAIZ, base=None):
    """El entorno con que va a correr la corrida (sólo las variables de _CLAVES_ENTORNO): el del hook, lo que le ponen los
    envoltorios y las asignaciones del comando, en orden, y debajo de todo el `.env` de la suite (que Playwright carga sin pisar)."""
    suite = _suite_de(info.get("carpeta", ""), raiz)

    def ruta(archivo):
        return archivo if os.path.isabs(archivo) else os.path.join(info.get("carpeta") or suite or "", archivo)

    efectivo = {k.upper(): v for k, v in (_entorno_base() if base is None else base).items() if k.upper() in _CLAVES_ENTORNO}
    _aplicar(info.get("capas", []), efectivo, ruta)
    # El .env que carga `dotenv/config` (playwright.config.ts): el de la suite, o el UNICO archivo que diga DOTENV_PATH / DOTENV_CONFIG_PATH
    # (DOTENV_<X> gana a DOTENV_CONFIG_<X>; `~` es la carpeta personal). Sin override no pisa lo que ya estaba puesto; con él, sí.
    def opcion(nombre):
        for pref in ("DOTENV_", "DOTENV_CONFIG_"):
            if (pref + nombre) in efectivo:
                return efectivo[pref + nombre]
        return None

    archivo = (opcion("PATH") or "").strip()
    codificacion = (opcion("ENCODING") or "").strip() or None
    if archivo:
        if archivo.startswith("~"):
            archivo = os.path.join(os.path.expanduser("~"), archivo[1:].lstrip("/\\"))
        leido = _leer_env(ruta(archivo), codificacion)
    elif suite:
        leido = _leer_env(os.path.join(suite, ".env"), codificacion)
    else:
        leido = {}
    valor = opcion("OVERRIDE")
    pisa = valor is not None and valor.strip().lower() not in ("false", "0", "no", "off", "")
    for k, v in leido.items():
        if pisa:
            efectivo[k] = v
        else:
            efectivo.setdefault(k, v)
    return efectivo


def ambiente_de(info, raiz=RAIZ, base=None):
    """(ambiente, url) con que va a correr la corrida: `local`, `desa` o `externo` y la URL a la que le pega (vacía en local).
    Prioridad: el comando y sus envoltorios, el entorno del hook y el .env de la suite (ver `_efectivo`). Sin AMBIENTE, local.
    Una corrida `local` con `E2E_BASE_URL` o `E2E_API_URL` fuera de esta máquina es `externo`."""
    efectivo = _efectivo(info, raiz, base)
    if efectivo.get(_OPACO):
        return "desconocido", ""
    ambiente = (efectivo.get("AMBIENTE") or "").strip().lower() or "local"
    base_url = (efectivo.get("E2E_BASE_URL") or "").strip()
    api_url = (efectivo.get("E2E_API_URL") or "").strip()
    if ambiente == "local":
        if base_url and not _es_de_esta_maquina(base_url):
            return "externo", base_url
        if api_url and not _es_de_esta_maquina(api_url):
            return "externo", api_url
        return "local", ""
    if ambiente == "desa":
        return "desa", base_url or (efectivo.get("E2E_URL_DESA") or "").strip()
    return ambiente, base_url  # un ambiente que no existe: la corrida falla sola, y la marca no lo habilita


def api_de(info, raiz=RAIZ, base=None):
    """La URL de la API (`E2E_API_URL`) de la corrida si es de otra máquina; vacía si no hay o es de esta."""
    api = (_efectivo(info, raiz, base).get("E2E_API_URL") or "").strip()
    return api if api and not _es_de_esta_maquina(api) else ""


def _ahora():
    return dt.datetime.now(dt.timezone.utc)


def marca_vigente(ruta=MARCA, ahora=None):
    """True si hay una marca escrita hace menos de VIGENCIA_MINUTOS."""
    try:
        with open(ruta, encoding="utf-8") as f:
            desde = dt.datetime.fromisoformat(json.load(f)["desde"])
        if desde.tzinfo is None:
            return False
        edad = (ahora or _ahora()) - desde
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return False
    return dt.timedelta(0) <= edad <= dt.timedelta(minutes=VIGENCIA_MINUTOS)


def marca_datos(ruta=MARCA):
    """El contenido de la marca ({} si no se lee). Una marca vieja, sin `ambiente`, vale como `local`."""
    try:
        with open(ruta, encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


MENSAJE_AMBIENTE = (
    "FRENADO por la guardia de las pruebas de punta a punta (bin/guardia-punta-a-punta.py).\n"
    "Esta corrida va contra {donde} y la marca vigente no la autoriza ({motivo}).\n"
    "Fuera de local se corre sólo si la URL figura en el inventario autorizado (GATE de SERVIDOR, bin/activo-autorizado.py) y la\n"
    "persona lo eligió en la tanda de preguntas de la skill probar-punta-a-punta. Si no hay un ambiente desplegado autorizado, se\n"
    "prueba en local, y eso lo decide el dev en el momento: pregúntaselo, no lo decidas por él."
)


MENSAJE_NO_VERIFICABLE = (
    "FRENADO por la guardia de las pruebas de punta a punta (bin/guardia-punta-a-punta.py).\n"
    "No pude verificar esta corrida ({motivo}) y, sin saber el ambiente, no se corre: la guardia falla del lado seguro.\n"
    "Arreglá la causa (el archivo de variables, su codificación o el envoltorio) o pedile a una persona que la corra a mano."
)


def revisar_con_motivo(entrada, ruta=MARCA, ahora=None, raiz=RAIZ, base=None, script=ACTIVO):
    """(codigo, mensaje) para el JSON del hook PreToolUse: 0 pasa, 2 frena (con el motivo para el modelo).

    Falla cerrado: si el comando parece una corrida y la guardia no puede analizarlo o no puede leer un archivo de variables, frena."""
    try:
        datos = json.loads(entrada)
        comando = (datos.get("tool_input") or {}).get("command") or ""
        carpeta = datos.get("cwd") or ""
    except (ValueError, AttributeError):
        return 0, ""
    if not isinstance(comando, str):
        return 0, ""
    try:
        corridas = analizar(comando, str(carpeta))
    except Exception as e:                                  # el analizador se rompió: sólo se frena lo que parece una corrida
        if _PARECE_CORRIDA.search(comando):
            return 2, MENSAJE_NO_VERIFICABLE.format(motivo="no se pudo analizar el comando: %s" % type(e).__name__)
        return 0, ""
    if not corridas:
        return 0, ""
    if not marca_vigente(ruta, ahora):
        return 2, MENSAJE
    try:
        return _revisar_ambiente(corridas, ruta, raiz, base, script)
    except EntornoIlegible as e:
        return 2, MENSAJE_NO_VERIFICABLE.format(motivo=str(e))
    except Exception as e:
        return 2, MENSAJE_NO_VERIFICABLE.format(motivo="error al leer el ambiente: %s" % type(e).__name__)


def _consultar(url, raiz, modulo, script, limite):
    """Pregunta al inventario sin pasarse del presupuesto de tiempo del hook: (codigo, texto), 2 si no alcanzó el tiempo."""
    restante = limite - time.monotonic()
    if restante < 1:
        return 2, "SIN DATOS -- se acabó el tiempo del hook para consultar el inventario"
    return _autorizada_por_el_inventario(url, raiz, modulo, script, timeout=min(10, restante))


def _revisar_ambiente(corridas, ruta, raiz, base, script):
    marca = marca_datos(ruta)
    de_la_marca = str(marca.get("ambiente") or "local").strip().lower()
    limite = time.monotonic() + PRESUPUESTO_S
    for c in corridas:
        ambiente, url = ambiente_de(c, raiz, base)
        if ambiente == "desconocido":
            efectivo = _efectivo(c, raiz, base)
            return 2, MENSAJE_NO_VERIFICABLE.format(motivo="el ambiente sale de una fuente que no se puede leer: %s; poné las variables en un "
                                                           ".env o un .json, o sacá ese envoltorio" % efectivo.get(_OPACO))
        if ambiente == "local":
            continue
        donde = "el ambiente %s%s" % (ambiente, " (%s)" % url if url else "")
        if not url:
            return 2, MENSAJE_AMBIENTE.format(donde=donde, motivo="no hay una URL de ese ambiente: falta E2E_URL_DESA")
        if de_la_marca != ambiente:
            return 2, MENSAJE_AMBIENTE.format(donde=donde, motivo="la marca es de %s" % de_la_marca)
        if _norm_url(marca.get("url")) != _norm_url(url):
            return 2, MENSAJE_AMBIENTE.format(donde=donde, motivo="la marca se dio para otra URL")
        # La marca es un JSON que cualquiera puede escribir a mano y dura 120 minutos: para un ambiente que no es de esta máquina
        # se vuelve a preguntarle al inventario en cada corrida (un proceso de Python por consulta; entre todas, a lo sumo PRESUPUESTO_S
        # segundos, para no pasarse de los 15 s del hook: si no alcanza el tiempo, se frena).
        modulo = str(marca.get("modulo") or "")
        codigo, texto = _consultar(url, raiz, modulo, script, limite)
        if codigo != 0:
            return 2, MENSAJE_AMBIENTE.format(donde=donde, motivo="el inventario autorizado ya no lo habilita: %s" % (
                "FRENA" if codigo == 1 else "SIN DATOS"))
        # La API (E2E_API_URL) a otra máquina es otro destino: la marca tiene que haberla autorizado y el inventario, seguir habilitándola.
        api = api_de(c, raiz, base)
        if api and _norm_url(api) != _norm_url(url):
            donde_api = "%s, con la API %s" % (donde, api)
            if _norm_url(marca.get("url_api")) != _norm_url(api):
                return 2, MENSAJE_AMBIENTE.format(donde=donde_api, motivo="la marca no autorizó esa API (E2E_API_URL)")
            codigo, texto = _consultar(api, raiz, modulo, script, limite)
            if codigo != 0:
                return 2, MENSAJE_AMBIENTE.format(donde=donde_api, motivo="el inventario autorizado ya no habilita la API: %s" % (
                    "FRENA" if codigo == 1 else "SIN DATOS"))
    return 0, ""


def revisar(entrada, ruta=MARCA, ahora=None, raiz=RAIZ, base=None, script=ACTIVO):
    """Devuelve 0 (pasa) o 2 (frena) para el JSON del hook PreToolUse."""
    return revisar_con_motivo(entrada, ruta, ahora, raiz, base, script)[0]


def _autorizada_por_el_inventario(url, raiz=RAIZ, modulo="", script=ACTIVO, timeout=60):
    """(codigo, texto): lo que dice bin/activo-autorizado.py de esa URL para una prueba activa (la suite escribe datos).
    0 = autorizada, 1 = no, 2 = SIN DATOS (también si el script no corre)."""
    orden = [sys.executable, "-I", script, "--url", url, "--prueba", "activo", "--raiz", raiz]
    if modulo:
        orden += ["--modulo", modulo]
    try:
        r = subprocess.run(orden, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)
    except (OSError, subprocess.SubprocessError) as e:
        return 2, "SIN DATOS -- no pude correr bin/activo-autorizado.py (%s)" % type(e).__name__
    texto = (r.stdout + r.stderr).strip()
    return (r.returncode if r.returncode in (0, 1, 2) else 2), texto


def marcar(ruta=MARCA, ambiente="local", url="", suite="", raiz=RAIZ, modulo="", base=None, script=ACTIVO):
    """Escribe la marca. (codigo, mensaje): 0 escrita, 1 el inventario no autoriza el ambiente, 2 SIN DATOS (no se pudo saber),
    3 falta la URL. Para `desa`, la URL es la de E2E_URL_DESA del .env de la suite o del entorno, nunca una pasada a mano. Si ese
    .env o el entorno traen una `E2E_API_URL` que no es de esta máquina, también tiene que figurar en el inventario (y la marca la guarda
    en `url_api`); `revisar` compara la API de cada corrida con esa."""
    ambiente = (ambiente or "local").strip().lower()
    if ambiente not in AMBIENTES_MARCA:
        return 3, "el ambiente de la marca es local, desa o externo (vino %r)" % ambiente
    sede = suite or _suite_de("", raiz)
    try:
        efectivo = _leer_env(os.path.join(sede, ".env")) if sede else {}
    except EntornoIlegible as e:
        return 2, "SIN DATOS -- no se pudo leer el .env de la suite (%s): no se escribe la marca." % e
    efectivo.update({k.upper(): v for k, v in (_entorno_base() if base is None else base).items() if k.upper() in _CLAVES_ENTORNO})
    api = (efectivo.get("E2E_API_URL") or "").strip()
    api = api if api and not _es_de_esta_maquina(api) else ""     # la API sale del .env o del entorno, nunca de un argumento
    if ambiente == "desa":
        url = (efectivo.get("E2E_URL_DESA") or "").strip()
        if not url:
            return 3, ("No hay E2E_URL_DESA (ni en el .env de la suite ni en el entorno): no se corre contra el ambiente desplegado. "
                       "Se le ofrece al dev correr en local, y decide él.")
    elif ambiente == "externo" and not url.strip():
        return 3, "una corrida externa pide la URL exacta (--url): no se corre sin ella."
    url_api = ""
    if ambiente != "local":
        codigo, texto = _autorizada_por_el_inventario(url, raiz, modulo, script)
        if codigo != 0:
            return codigo, ("No se corre contra %s: el inventario autorizado no lo habilita (%s).\n%s\n"
                            "Se le dice al dev y se le ofrece correr en local; decide él en el momento." % (
                                "el ambiente " + ambiente, "FRENA" if codigo == 1 else "SIN DATOS", texto))
        if api and _norm_url(api) != _norm_url(url):    # la API a otra máquina es otro destino: también tiene que figurar
            codigo, texto = _autorizada_por_el_inventario(api, raiz, modulo, script)
            if codigo != 0:
                return codigo, ("No se corre contra %s con la API %s: el inventario autorizado no habilita esa API (%s).\n%s\n"
                                "Se le dice al dev y se le ofrece correr en local; decide él en el momento." % (
                                    "el ambiente " + ambiente, api, "FRENA" if codigo == 1 else "SIN DATOS", texto))
            url_api = api
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    with open(ruta, "w", encoding="utf-8") as f:
        json.dump({"desde": _ahora().isoformat(timespec="seconds"), "ambiente": ambiente,
                   "url": url.strip() if ambiente != "local" else "", "url_api": url_api,
                   "modulo": modulo if ambiente != "local" else ""}, f)
    return 0, "Marca escrita (ambiente %s): la corrida queda habilitada por %d minutos." % (ambiente, VIGENCIA_MINUTOS)


def main(argv):
    for flujo in (sys.stdout, sys.stderr):
        if hasattr(flujo, "reconfigure"):
            flujo.reconfigure(encoding="utf-8")
    accion = argv[1] if len(argv) > 1 else ""
    if accion == "revisar":
        entrada = sys.stdin.read()
        try:
            codigo, mensaje = revisar_con_motivo(entrada)
        except Exception as e:                              # último recurso: una guardia rota frena sólo lo que parece una corrida
            codigo = 2 if _PARECE_CORRIDA.search(entrada) else 0
            mensaje = MENSAJE_NO_VERIFICABLE.format(motivo="error interno: %s" % type(e).__name__)
        if codigo == 2:
            print(mensaje, file=sys.stderr)
        return codigo
    if accion == "marcar":
        ap = argparse.ArgumentParser(prog="guardia-punta-a-punta.py marcar")
        ap.add_argument("--ambiente", default="local", help="local (por defecto), desa o externo")
        ap.add_argument("--url", default="", help="sólo para externo: la URL exacta a la que va a pegar la corrida")
        ap.add_argument("--suite", default="", help="la carpeta de la suite (para leer su .env); por defecto, la de bin/repo-e2e.py")
        ap.add_argument("--modulo", default="", help="el módulo del inventario, si hay varios")
        a = ap.parse_args(argv[2:])
        codigo, mensaje = marcar(MARCA, a.ambiente, a.url, a.suite, RAIZ, a.modulo)
        print(mensaje, file=sys.stdout if codigo == 0 else sys.stderr)
        return codigo
    if accion == "limpiar":
        try:
            os.remove(MARCA)
        except FileNotFoundError:
            pass
        print("Marca borrada: la próxima corrida vuelve a pasar por las preguntas.")
        return 0
    if accion == "estado":
        print("vigente (ambiente %s)" % (str(marca_datos().get("ambiente") or "local")) if marca_vigente() else "sin marca vigente")
        return 0
    print(__doc__.split("\n\n")[1], file=sys.stderr)
    return 64


if __name__ == "__main__":
    sys.exit(main(sys.argv))
