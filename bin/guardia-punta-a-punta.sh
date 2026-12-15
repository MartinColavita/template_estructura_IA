#!/usr/bin/env bash
# Guardia de las pruebas de punta a punta. La llama el hook PreToolUse de .claude/settings.json:
#
#   bash bin/guardia-punta-a-punta.sh revisar   (con el JSON del hook por stdin)
#   bash bin/guardia-punta-a-punta.sh marcar | limpiar | estado
#
# Es FINO a proposito: toda la logica vive en bin/guardia-punta-a-punta.py (mismo patron que
# verificar-sello). El porque, en el encabezado de ese archivo.
#
# Corre antes de CADA comando de Bash o PowerShell, asi que tiene que ser barato:
#   - Prefiltro sin procesos nuevos: si el comando no nombra node, npx, pnpm, npm, yarn ni
#     playwright, no puede ser una corrida y sale con 0 sin arrancar Python.
#   - Python no se "detecta" aparte: se corre el motor con python3, python y py, en ese orden, y
#     gana el primero que contesta 0 o 2.
#
# Para Claude Code solo el codigo 2 frena: cualquier otro deja pasar. Por eso, si ningun Python
# corre el motor (no hay Python, el alias de la Store de Windows devuelve 9009, una excepcion),
# este envoltorio falla CERRADO para lo que parece una corrida y deja pasar el resto.
set -u

AQUI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
MOTOR="$AQUI/guardia-punta-a-punta.py"

# Lo que se hace cuando el motor no corre: se mira SÓLO el comando (tool_input.command) y la carpeta de trabajo (cwd) del JSON del hook, no
# la descripción ni lo demás, y se frena lo que parece una corrida SI el comando o la carpeta son de la suite (qa/e2e, qa/<app>-e2e o
# E2E_PROYECTO). Sin Python no se puede leer el JSON de verdad: se sacan los dos campos con sed (si no se encuentra el comando, se mira todo el
# JSON). No sigue los `cd` encadenados (`cd qa && cd e2e && npm test` desde la raíz pasa): para eso hace falta el motor.
campo() {
  printf '%s' "$1" | sed -n "s/.*\"$2\"[[:space:]]*:[[:space:]]*\"\(\([^\"\\\\]\|\\\\.\)*\)\".*/\1/p" | head -n1
}

respaldo() {
  shopt -s nocasematch
  local comando cwd propio=""
  comando="$(campo "$1" command)"
  [ -n "$comando" ] || comando="$1"
  cwd="$(campo "$1" cwd)"
  [ -z "${E2E_PROYECTO:-}" ] || propio="${E2E_PROYECTO//\\//}"
  local ctx="$comando $cwd"
  local en_suite=0
  if [[ "$ctx" =~ qa[\\/]+([[:alnum:]_.-]+-)?e2e([^[:alnum:]_-]|$) ]]; then en_suite=1; fi
  if [ -n "$propio" ] && [[ "${ctx//\\//}" == *"$propio"* ]]; then en_suite=1; fi
  if [ "$en_suite" = 1 ] && [[ "$comando" =~ (evidencia|correr)\.mjs|playwright.*test|(npm|pnpm|yarn|npx|pnpx|bun|bunx)[[:space:]].*(test|evidencia|auth:login) ]]; then
    echo "FRENADO: parece una corrida de las pruebas de punta a punta y la guardia no pudo verificarla" >&2
    echo "($2). Entrá por /pruebas-punta-a-punta, que carga probar-punta-a-punta." >&2
    exit 2
  fi
  exit 0
}

if [ "${1:-}" = "revisar" ]; then
  ENTRADA="$(cat)"
  shopt -s nocasematch
  if ! [[ "$ENTRADA" =~ (node|npx|pnpx|pnpm|npm|yarn|bun|playwright) ]]; then
    exit 0
  fi
  shopt -u nocasematch
  [ -f "$MOTOR" ] || respaldo "$ENTRADA" "no encuentro bin/guardia-punta-a-punta.py"
  CODIGO=127
  for c in python3 python py; do
    command -v "$c" >/dev/null 2>&1 || continue
    printf '%s' "$ENTRADA" | PYTHONIOENCODING=utf-8 "$c" "$MOTOR" revisar
    CODIGO=$?
    case "$CODIGO" in 0|2) exit "$CODIGO" ;; esac
  done
  respaldo "$ENTRADA" "ningún Python corrió el motor (último código: $CODIGO)"
fi

for c in python3 python py; do
  if command -v "$c" >/dev/null 2>&1 && "$c" -c 'import sys; sys.exit(0 if sys.version_info[0] == 3 else 1)' >/dev/null 2>&1; then
    PYTHONIOENCODING=utf-8 "$c" "$MOTOR" "$@"
    exit $?
  fi
done
echo "guardia-punta-a-punta: hace falta Python 3 en el PATH (probé python3, python y py)." >&2
exit 1
