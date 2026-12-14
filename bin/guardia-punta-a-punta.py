#!/usr/bin/env python3
"""Guardia de las pruebas de punta a punta: ninguna corrida de la suite sin la tanda de preguntas.

    python bin/guardia-punta-a-punta.py revisar   # hook PreToolUse de Claude Code (lee el JSON por stdin)
    python bin/guardia-punta-a-punta.py marcar    # la skill probar-punta-a-punta, con las preguntas contestadas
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
  - npm test / npm run test… / npm run evidencia (y lo mismo con pnpm y yarn; también con `corepack` adelante)
Si el comando trae su propia carpeta (`npm --prefix qa/e2e test`, `pnpm --dir qa/e2e test`, `-C`, `--cwd`), manda
esa carpeta: `npm --prefix front/app test` parado en la suite no es una corrida de la suite.
Un tramo con `--list` no se frena (la opción d de la skill lista antes de preguntar); los otros
tramos del mismo comando, sí. Lo que va entre comillas después de `--command`, `-Command`, `-c` o
`/c` (una terminal de Orca, `bash -c`, `powershell -Command`) se revisa como otro comando.

Límite conocido: un comando que corre un script propio (un .ps1 o un .sh que adentro llama a
Playwright) no se ve. La skill no hace eso, y la regla es entrar por la skill.

Códigos de `revisar`: 0 deja pasar; 2 frena (Claude Code muestra el motivo de stderr al modelo).
Si el JSON del hook no se entiende, deja pasar: una guardia rota no puede frenar todos los
comandos. Si el motor falla de otra forma, el envoltorio .sh frena lo que parece una corrida.
"""

import datetime as dt
import json
import os
import re
import shlex
import sys

VIGENCIA_MINUTOS = 120
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MARCA = os.path.join(RAIZ, ".claude", "guardia-punta-a-punta.json")

# La suite: qa/e2e o qa/<app>-e2e (M-045) en el comando o en la carpeta de trabajo, o la de E2E_PROYECTO
# (el repositorio propio de QA). La carpeta del molde (qa/plantillas/playwright) no es una suite.
_E2E = re.compile(r"(?:^|[\\/\s\"'=])qa[\\/](?:[\w.-]+-)?e2e(?![\w-])", re.I)
_SCRIPT_E2E = re.compile(r"(^|/)scripts/(evidencia|correr)\.mjs$", re.I)
_CLI_PLAYWRIGHT = re.compile(r"@playwright/test/cli\.js$", re.I)
_ASIGNACION = re.compile(r"^(\$env:)?[A-Za-z_][\w]*=", re.I)
_HEREDOC = re.compile(r"<<-?[ \t]*(['\"]?)(\w+)\1[^\n]*\n.*?^[ \t]*\2[ \t]*$", re.S | re.M)
_SEPARADORES = {"&&", "||", ";", "|", "&", "\n", "(", ")", ";;", "|&"}
_LANZADORES = {"--command", "-command", "-c", "/c"}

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
_CARPETA_OPCION = ("--prefix", "--dir", "--cwd")  # y -C (pnpm), que distingue mayusculas de -c


def _separar_carpeta(resto):
    """(argumentos sin opciones, carpeta que pide el comando o None). `npm --prefix qa/e2e test` corre en qa/e2e aunque
    el valor de la opcion sea lo primero que queda despues de sacar las opciones."""
    carpeta, args, i = None, [], 0
    while i < len(resto):
        t = resto[i]
        bajo = t.lower()
        if (bajo in _CARPETA_OPCION or t == "-C") and i + 1 < len(resto):
            carpeta, i = resto[i + 1], i + 2
            continue
        igual = next((o for o in _CARPETA_OPCION if bajo.startswith(o + "=")), None)
        if igual:
            carpeta, i = t.split("=", 1)[1], i + 1
            continue
        if not t.startswith("-"):
            args.append(t.lower())
        i += 1
    return args, carpeta


def _tramo_es_corrida(tramo, contexto_e2e, contexto_cwd=False):
    """True si el tramo corre las pruebas de la SUITE. Un `playwright test` o un `scripts/correr.mjs` de otro proyecto (el
    front, un repositorio ajeno) no es una corrida de la suite: hace falta que el comando o la carpeta sean la suite
    (`contexto_e2e`). Si el comando trae su propia carpeta (`npm --prefix X`, `pnpm --dir X`), manda esa."""
    if "--list" in tramo:
        return False
    while tramo and (_ASIGNACION.match(tramo[0]) or tramo[0].lower() in ("exec", "call", "time")):
        tramo = tramo[1:]
    if not tramo:
        return False
    programa, resto = _programa(tramo[0]), tramo[1:]
    if programa == "corepack" and resto:
        return _tramo_es_corrida(resto, contexto_e2e, contexto_cwd)
    args, carpeta = _separar_carpeta(resto)  # en Windows, NPX PLAYWRIGHT TEST corre igual
    if carpeta is not None:
        solo_aqui = carpeta.replace("\\", "/").rstrip("/") in (".", "")
        contexto_e2e = contexto_cwd if solo_aqui else _es_contexto_e2e(carpeta)
    if not contexto_e2e:
        return False
    if programa == "node" and args:
        destino = args[0].replace("\\", "/")
        if _SCRIPT_E2E.search(destino):
            return True
        return bool(_CLI_PLAYWRIGHT.search(destino) and args[1:2] == ["test"])
    if programa in ("npx", "pnpx", "pnpm", "yarn"):
        if programa in ("pnpm", "yarn") and args[:1] in (["exec"], ["dlx"]):
            args = args[1:]
        if args and args[0].startswith("playwright") and args[1:2] == ["test"]:
            return True
        if programa in ("pnpm", "yarn") and args and args[0] in ("test", "t", "tst"):
            return True
        return bool(programa in ("pnpm", "yarn") and args[:1] == ["run"] and args[1:2] and re.match(r"^(test|evidencia)\b", args[1]))
    if programa == "npm" and args:
        if args[0] in ("test", "t", "tst"):
            return True
        return bool(args[0] in ("run", "run-script") and args[1:2] and re.match(r"^(test|evidencia)\b", args[1]))
    return False


def _tokens(comando):
    lexer = shlex.shlex(comando, posix=True, punctuation_chars="();<>|&\n")
    lexer.whitespace = " \t\r"
    lexer.whitespace_split = True
    lexer.escape = ""  # rutas de Windows: la barra invertida no escapa
    lexer.commenters = ""
    return list(lexer)


def es_corrida(comando, carpeta="", _profundidad=0):
    """True si el comando corre las pruebas de punta a punta (y no sólo las lista).

    `carpeta` es el directorio de trabajo del hook (`cwd`): un `npm test` parado en la suite (qa/e2e)
    también es una corrida, aunque el comando no lo nombre.
    """
    if not comando or _profundidad > 3:
        return False
    contexto_cwd = _es_contexto_e2e(carpeta or "")
    contexto_e2e = _es_contexto_e2e(comando) or contexto_cwd
    sin_heredocs = _HEREDOC.sub("", comando)
    try:
        tokens = _tokens(sin_heredocs)
    except ValueError:
        # Comillas sin cerrar: no se puede partir. Se mira el texto entero, del lado seguro.
        return bool(re.search(r"\bnode\S*\s+\S*scripts[/\\](evidencia|correr)\.mjs|playwright\S*\s+test\b", comando, re.I))
    tramo = []
    for i, t in enumerate(tokens + ["\n"]):
        if t.lower() in _LANZADORES and i + 1 < len(tokens):
            if es_corrida(tokens[i + 1], carpeta, _profundidad + 1):
                return True
        if t in _SEPARADORES or set(t) <= set("();<>|&"):
            if _tramo_es_corrida(tramo, contexto_e2e, contexto_cwd):
                return True
            tramo = []
        else:
            tramo.append(t)
    return False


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


def revisar(entrada, ruta=MARCA, ahora=None):
    """Devuelve 0 (pasa) o 2 (frena) para el JSON del hook PreToolUse."""
    try:
        datos = json.loads(entrada)
        comando = (datos.get("tool_input") or {}).get("command") or ""
        carpeta = datos.get("cwd") or ""
    except (ValueError, AttributeError):
        return 0
    if not isinstance(comando, str) or not es_corrida(comando, str(carpeta)) or marca_vigente(ruta, ahora):
        return 0
    return 2


def main(argv):
    for flujo in (sys.stdout, sys.stderr):
        if hasattr(flujo, "reconfigure"):
            flujo.reconfigure(encoding="utf-8")
    accion = argv[1] if len(argv) > 1 else ""
    if accion == "revisar":
        codigo = revisar(sys.stdin.read())
        if codigo == 2:
            print(MENSAJE, file=sys.stderr)
        return codigo
    if accion == "marcar":
        os.makedirs(os.path.dirname(MARCA), exist_ok=True)
        with open(MARCA, "w", encoding="utf-8") as f:
            json.dump({"desde": _ahora().isoformat(timespec="seconds")}, f)
        print(f"Marca escrita: la corrida queda habilitada por {VIGENCIA_MINUTOS} minutos.")
        return 0
    if accion == "limpiar":
        try:
            os.remove(MARCA)
        except FileNotFoundError:
            pass
        print("Marca borrada: la próxima corrida vuelve a pasar por las preguntas.")
        return 0
    if accion == "estado":
        print("vigente" if marca_vigente() else "sin marca vigente")
        return 0
    print(__doc__.split("\n\n")[1], file=sys.stderr)
    return 64


if __name__ == "__main__":
    sys.exit(main(sys.argv))
