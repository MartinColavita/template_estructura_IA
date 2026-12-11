#!/usr/bin/env python3
"""Por que fallo una llamada al modelo (Claude Code o Gemini CLI), a partir de su salida y su mensaje de error. SOLO LECTURA.

    python -I bin/clasificar-fallo.py --texto "429 RESOURCE_EXHAUSTED" [--explicar]
    python -I bin/clasificar-fallo.py < mensaje.txt          (el stderr, o la salida json/stream-json de la llamada)

Imprime UNA palabra: sin_cuota, autenticacion, contexto_excedido, servidor u otro (con --explicar, ademas la frase en
criollo), o sin_fallo si lo que recibe es una salida con un result de exito (la llamada anduvo). Salida 0 si pudo leer un texto; 2 (SIN DATOS) si no habia texto: sin mensaje no se adivina una causa.

POR QUE EXISTE. Una llamada al modelo puede fallar por causas que piden respuestas distintas: sin cuota, reintentar no
sirve (se corta y se dice); con la autenticacion rota ninguna llamada va a andar (se frena todo); con el contexto
excedido el mismo pedido falla igual (no se repite); un 5xx es del servicio (se puede reintentar mas tarde). Sin esto
cada script tomaba cualquier fallo como "SIN DATOS y sigo": una corrida sin cuota seguia gastando pedidos que fallaban
igual. Metodo aprendido en un proyecto que uso este template (M-114). Lo cargan como modulo bin/puerta-skills.py
(--probar-modelo), bin/medir-arranque.py, bin/medir-invocacion.py y bin/probar-reglas.py; la verificacion con Gemini de
desarrollar-asignadas lo usa por la linea de comandos para decidir si pasa al modelo de respaldo (solo con sin_cuota).

LECCIONES QUE TRAE (cada una con su caso en bin/probar-clasificar-fallo.py):
  - Se clasifica SOLO una llamada que ya se sabe que fallo. Una herramienta que falla DENTRO de una respuesta sana (un
    tool_result con error: archivo que no existe, un 403 de una pagina que se quiso leer) NO es una llamada fallida:
    texto_de_error_de_stream ignora tool_result y tool_use, y resultado_exitoso da por buena una respuesta con un
    result de exito.
  - La palabra "quota" suelta no alcanza: el aviso de credenciales de Google ("... without a quota project") junto a un
    401 es autenticacion, no cuota. Un 401/403 explicito gana a las palabras de cuota; un 429 o RESOURCE_EXHAUSTED
    explicito gana a todo.
  - Un numero suelto ("512 tokens", "503 archivos") no es un codigo HTTP.
  - Sin pistas es OTRO: nunca se adivina una causa. Si las herramientas cambian el texto de sus errores, un fallo cae
    en OTRO (no corta ni reintenta: el lado seguro) y hay que retocar las expresiones.

QUE NO HACE. No llama a ningun modelo ni a la red. Solo biblioteca estandar. ASCII puro.
"""

import argparse
import json
import re
import sys

SIN_CUOTA, AUTENTICACION, CONTEXTO_EXCEDIDO, SERVIDOR, OTRO = "sin_cuota", "autenticacion", "contexto_excedido", "servidor", "otro"
CLASES_DE_FALLO = (SIN_CUOTA, AUTENTICACION, CONTEXTO_EXCEDIDO, SERVIDOR, OTRO)


def _http(*codigos):
    """Un codigo HTTP dicho como lo dicen los errores: "status 429", ""code": 429", "API Error: 429", "HTTP 503", o seguido
    de una frase conocida. Un numero suelto ("512 tokens") no cuenta."""
    n = "|".join(str(x) for x in codigos)
    frases = (r"too many requests|unauthorized|forbidden|service unavailable|internal server|bad gateway|gateway time-?out|"
              r"overloaded|payload too large|request entity|resource has been exhausted")
    return r"(?:(?:status|code|http|error|api error)\W{0,6}(?:%s)(?!\d))|(?:(?<!\d)(?:%s)\W{0,2}(?:%s))" % (n, n, frases)


# Cada clase es una lista de expresiones (sin distinguir mayusculas). Se prueban en el orden de CLASES_EN_ORDEN.
_PATRONES = {
    SIN_CUOTA: [
        _http(429), r"RESOURCE_EXHAUSTED", r"quota exceeded", r"exceeded\b.{0,60}\bquota", r"\bquota\b.{0,40}\b(?:exhausted|reset)\b",
        r"exhausted your (?:capacity|daily|quota)", r"rate[ _-]?limit",
        r"usage limit", r"hit your limit", r"\blimit reached\b", r"too many requests", r"credit balance is too low",
        r"TerminalQuotaError", r"RetryableQuotaError", r"capacity on this model",
    ],
    CONTEXTO_EXCEDIDO: [
        r"prompt is too long", r"context[ _-](?:window|length)", r"maximum context", r"context_length_exceeded",
        r"token count .{0,60}exceeds", r"exceeds? the maximum number of tokens", r"exceeds? (?:the )?(?:model'?s )?(?:context|token) limit",
        r"input (?:is )?too long", r"request payload size exceeds", r"too many tokens", r"request too large",
        r"payload too large", _http(413),
    ],
    AUTENTICACION: [
        _http(401, 403), r"UNAUTHENTICATED", r"PERMISSION_DENIED", r"\bunauthorized\b", r"authentication_error",
        r"permission_error", r"invalid x-api-key", r"invalid api key", r"api key not valid", r"please run /login",
        r"oauth token (?:has )?(?:expired|revoked)", r"not logged in", r"failed to login", r"please set an auth method",
        r"credentials? (?:are |is )?(?:missing|invalid|expired)", r"\bforbidden\b",
        r"error authenticating", r"you must specify the GEMINI_API_KEY", r"GEMINI_API_KEY environment variable",
    ],
    SERVIDOR: [
        _http(500, 502, 503, 504, 529), r"\boverloaded", r"\bUNAVAILABLE\b", r"service unavailable", r"internal server error",
        r"bad gateway", r"gateway time-?out", r"DEADLINE_EXCEEDED", r"overloaded_error", r"\bECONNRESET\b", r"\bETIMEDOUT\b",
        r"api_error", r"\"status\"\s*:\s*\"INTERNAL\"", r"try again later",
    ],
}
CLASES_EN_ORDEN = (SIN_CUOTA, CONTEXTO_EXCEDIDO, AUTENTICACION, SERVIDOR)
_COMPILADOS = {k: [re.compile(p, re.I) for p in v] for k, v in _PATRONES.items()}
_EXPLICITO_AUTH = re.compile(_http(401, 403) + r"|UNAUTHENTICATED", re.I)
_EXPLICITO_CUOTA = re.compile(_http(429) + r"|RESOURCE_EXHAUSTED", re.I)
_POR_CODIGO_HTTP = {429: SIN_CUOTA, 401: AUTENTICACION, 403: AUTENTICACION, 413: CONTEXTO_EXCEDIDO}


def clasificar_fallo(*textos, codigo_http=None):
    """Por que fallo una llamada: SIN_CUOTA, AUTENTICACION, CONTEXTO_EXCEDIDO, SERVIDOR u OTRO.

    `textos` son los de la llamada que fallo (stderr, stdout, el mensaje del evento de error...). Sirve
    para Gemini CLI y para Claude Code. Con `codigo_http` (si la herramienta lo trae, p. ej. Claude
    `api_error_status`) manda el codigo; si no, el texto. Sin pistas es OTRO: nunca se adivina una causa.
    Se llama SOLO sobre una llamada que ya se sabe que fallo: una respuesta sana que hable de "429" no es un fallo.
    """
    if isinstance(codigo_http, int) and not isinstance(codigo_http, bool):
        if codigo_http in _POR_CODIGO_HTTP:
            return _POR_CODIGO_HTTP[codigo_http]
        if 500 <= codigo_http <= 599:
            return SERVIDOR
    texto = "\n".join(str(t)[:8000] for t in textos if t)
    if not texto.strip():
        return OTRO
    # Un 401/403 dicho explicitamente gana sobre las palabras sueltas de cuota (p. ej. el aviso de Google ADC "...without a quota
    # project" junto a un 401): sin credencial no hay cuota que mirar. Un 429 o RESOURCE_EXHAUSTED explicito sigue ganando.
    if _EXPLICITO_AUTH.search(texto) and not _EXPLICITO_CUOTA.search(texto):
        return AUTENTICACION
    for clase in CLASES_EN_ORDEN:
        if any(p.search(texto) for p in _COMPILADOS[clase]):
            return clase
    return OTRO


# Que hace cada script con cada clase. "Cortar" = no pedir mas; "frenar" = no hay forma de seguir.
CORTA_LA_CORRIDA = (SIN_CUOTA, AUTENTICACION)
NO_SE_REINTENTA = (SIN_CUOTA, AUTENTICACION, CONTEXTO_EXCEDIDO)

_EN_CRIOLLO = {
    SIN_CUOTA: "se acab\u00f3 la cuota (o el l\u00edmite de pedidos) del modelo: reintentar ahora no sirve, hay que esperar a que se renueve o usar otro modelo",
    AUTENTICACION: "falla la autenticaci\u00f3n (credencial vencida, mal puesta o sin permiso): ning\u00fan pedido va a andar hasta arreglarla",
    CONTEXTO_EXCEDIDO: "el pedido es m\u00e1s grande de lo que el modelo acepta: repetirlo igual falla igual, hay que achicarlo",
    SERVIDOR: "el servicio del modelo fall\u00f3 o est\u00e1 saturado (5xx): suele pasar solo, se puede reintentar m\u00e1s tarde",
    OTRO: "fall\u00f3 por una causa que no se reconoce",
}


def explicar_fallo(clase):
    """La causa de un fallo en una frase en criollo, para decirle a la persona por que se cort\u00f3 o se salte\u00f3 algo."""
    return _EN_CRIOLLO.get(clase, _EN_CRIOLLO[OTRO])


def _eventos_de_salida(salida):
    """Los objetos json de una salida: una salida de UN solo objeto (--output-format json) o un evento por linea (stream-json).
    Devuelve (eventos, es_objeto_unico)."""
    texto = str(salida or "").strip()
    if texto.startswith("{"):
        try:
            e = json.loads(texto)
        except ValueError:
            e = None
        if isinstance(e, dict):
            return [e], True
    eventos = []
    for linea in texto.splitlines():
        linea = linea.strip()
        if not linea.startswith("{"):
            continue
        try:
            e = json.loads(linea)
        except ValueError:
            continue
        if isinstance(e, dict):
            eventos.append(e)
    return eventos, False


def texto_de_error_de_stream(salida):
    """Los mensajes de error que trae una salida stream-json/json de Gemini o Claude. Mira SOLO:
      - los eventos `type: error`;
      - los eventos `type: result` con `is_error` o `status: error` (o un `subtype` de error);
      - la clave `error` de una salida json de un solo objeto.
    Ignora `tool_result` y `tool_use` (y cualquier otro evento): una herramienta que falla (archivo que no existe, un 403 de
    una pagina que se quiso leer, un comando que la politica niega) no es una llamada fallida del modelo. Sirve para clasificar
    cuando stderr no dice nada."""
    partes = []
    eventos, unico = _eventos_de_salida(salida)
    for e in eventos:
        tipo = e.get("type")
        if not (tipo in ("error", "result") or (unico and tipo is None)):
            continue
        malo = (tipo == "error" or e.get("is_error") is True or e.get("status") == "error"
                or e.get("subtype") in ("error_during_execution", "error"))
        err = e.get("error")
        if isinstance(err, dict) and (malo or unico):
            partes.append(json.dumps(err, ensure_ascii=False)[:800])
        elif isinstance(err, str) and (malo or unico):
            partes.append(err[:800])
        if malo:
            for k in ("message", "result", "content"):
                if isinstance(e.get(k), str):
                    partes.append(e[k][:800])
            if e.get("api_error_status") is not None:
                partes.append("API Error: %s" % e["api_error_status"])
    return "\n".join(partes)


def resultado_exitoso(salida):
    """True si la salida stream-json trae un evento `result` que dice que la llamada anduvo (`status: success`, o `is_error`
    falso sin error). Una herramienta que fallo antes dentro de la misma respuesta no la vuelve fallida."""
    eventos, _ = _eventos_de_salida(salida)
    for e in eventos:
        if e.get("type") != "result":
            continue
        if e.get("status") == "success" or (e.get("status") is None and e.get("is_error") is False and not e.get("error")):
            return True
    return False


SIN_FALLO = "sin_fallo"


def _sin_herramientas(texto):
    """El texto sin las lineas que son eventos de herramientas (tool_use, tool_result): lo que hizo una herramienta adentro
    de la respuesta no es el error de la llamada."""
    out = []
    for linea in str(texto or "").splitlines():
        s = linea.strip()
        if s.startswith("{"):
            try:
                e = json.loads(s)
            except ValueError:
                e = None
            if isinstance(e, dict) and e.get("type") in ("tool_use", "tool_result"):
                continue
        out.append(linea)
    return "\n".join(out)


def clase_de_texto(texto):
    """La clase para la linea de comandos, que recibe cualquier cosa (stderr, una salida json o stream-json): SIN_FALLO si
    la salida trae un result de exito (la llamada anduvo); si no, la clase del evento de error o, sin evento, del texto
    sin los eventos de herramientas."""
    if resultado_exitoso(texto):
        return SIN_FALLO
    return clasificar_fallo(texto_de_error_de_stream(texto) or _sin_herramientas(texto))


def main(argv=None):
    ap = argparse.ArgumentParser(description='Clasifica por que fallo una llamada al modelo.')
    ap.add_argument('--texto', help='el mensaje de error o la salida (si no, se lee de la entrada estandar)')
    ap.add_argument('--explicar', action='store_true', help='ademas de la clase, la frase en criollo')
    a = ap.parse_args(argv)
    texto = a.texto if a.texto is not None else (sys.stdin.read() if not sys.stdin.isatty() else '')
    if not (texto or '').strip():
        print('SIN DATOS -- no hay mensaje de error para clasificar', file=sys.stderr)
        return 2
    clase = clase_de_texto(texto)
    print(clase)
    if a.explicar:
        print('la llamada anduvo: trae un result de exito (una herramienta que fallo adentro no la vuelve fallida)'
              if clase == SIN_FALLO else explicar_fallo(clase))
    return 0


if __name__ == '__main__':
    try:
        sys.stdout.reconfigure(errors='backslashreplace')
    except (AttributeError, ValueError):
        pass
    try:
        sys.exit(main())
    except Exception as e:  # noqa: BLE001
        print('SIN DATOS -- error del script: %s' % type(e).__name__)
        sys.exit(2)
