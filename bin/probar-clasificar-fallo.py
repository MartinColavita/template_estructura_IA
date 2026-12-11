#!/usr/bin/env python3
"""Pruebas de bin/clasificar-fallo.py (M-114): por que fallo una llamada a Gemini CLI o a Claude Code.

    python -B bin/probar-clasificar-fallo.py

Los textos son los que de verdad imprimen las dos herramientas (copiados de sus errores), no inventados. Sin red y sin
gastar cuota de ningun modelo. Sale 0 si todo da lo esperado, 1 si algo no.
"""
import importlib.util
import json
import pathlib
import subprocess
import sys

AQUI = pathlib.Path(__file__).resolve().parent
SCRIPT = AQUI / "clasificar-fallo.py"
spec = importlib.util.spec_from_file_location("clasificar_fallo", SCRIPT)
c = importlib.util.module_from_spec(spec)
spec.loader.exec_module(c)

fallas = 0
casos = 0


def verifica(nombre, ok):
    global fallas, casos
    casos += 1
    if not ok:
        fallas += 1
    print(("ok     " if ok else "FALLA  ") + nombre)


def clase(nombre, esperada, *textos, codigo_http=None):
    obtenida = c.clasificar_fallo(*textos, codigo_http=codigo_http)
    verifica("%s -> %s%s" % (nombre, esperada, "" if obtenida == esperada else " (dio %s)" % obtenida), obtenida == esperada)


# --------------------------------------------------------------------------- Gemini CLI
GEMINI_429_JSON = json.dumps({"error": {"message": json.dumps({"error": {"code": 429, "message": "Resource has been exhausted (e.g. check quota).", "status": "RESOURCE_EXHAUSTED"}}), "code": 429}})
GEMINI_CAPACIDAD = ('Attempt 1 failed with status 429. Retrying with backoff... GaxiosError: [{ "error": { "code": 429, "message": '
                    '"No capacity available for model gemini-3.1-pro-preview on the server", "status": "RESOURCE_EXHAUSTED", '
                    '"details": [{ "@type": "type.googleapis.com/google.rpc.ErrorInfo", "reason": "MODEL_CAPACITY_EXHAUSTED" }] } }]')
GEMINI_DIARIA = "TerminalQuotaError: You have exhausted your daily quota on this model."
GEMINI_RESET = "You have exhausted your capacity on this model. Your quota will reset after 2h31m5s."
GEMINI_PORMIN = "Quota exceeded for quota metric 'Generate Content API requests per minute' and limit 'GenerateContent request limit per minute for a region'"

clase("Gemini 429 RESOURCE_EXHAUSTED (json de la salida)", c.SIN_CUOTA, GEMINI_429_JSON)
clase("Gemini 429 sin capacidad en el modelo", c.SIN_CUOTA, GEMINI_CAPACIDAD)
clase("Gemini cuota diaria (TerminalQuotaError)", c.SIN_CUOTA, GEMINI_DIARIA)
clase("Gemini \u00abexhausted your capacity... quota will reset\u00bb", c.SIN_CUOTA, GEMINI_RESET)
clase("Gemini cuota por minuto", c.SIN_CUOTA, GEMINI_PORMIN)
clase("Gemini 429 'Too Many Requests'", c.SIN_CUOTA, "[API Error: 429 Too Many Requests]")

GEMINI_SIN_AUTH = ("Please set an Auth method in your /home/u/.gemini/settings.json or specify one of the following environment "
                   "variables before running: GEMINI_API_KEY, GOOGLE_GENAI_USE_VERTEXAI, GOOGLE_GENAI_USE_GCA")
GEMINI_CLAVE = '[API Error: {"error":{"code":400,"message":"API key not valid. Please pass a valid API key.","status":"INVALID_ARGUMENT"}}]'
GEMINI_403 = '{"error": {"code": 403, "message": "Permission denied on resource project 123.", "status": "PERMISSION_DENIED"}}'
GEMINI_401 = '{"error": {"code": 401, "message": "Request had invalid authentication credentials.", "status": "UNAUTHENTICATED"}}'
clase("Gemini sin m\u00e9todo de autenticaci\u00f3n", c.AUTENTICACION, GEMINI_SIN_AUTH)
clase("Gemini API key no v\u00e1lida (400 INVALID_ARGUMENT)", c.AUTENTICACION, GEMINI_CLAVE)
clase("Gemini 403 PERMISSION_DENIED", c.AUTENTICACION, GEMINI_403)
clase("Gemini 401 UNAUTHENTICATED", c.AUTENTICACION, GEMINI_401)
clase("Gemini 'Failed to login'", c.AUTENTICACION, "Failed to login. Message: Request failed with status code 401")

GEMINI_TOKENS = ('[API Error: {"error":{"code":400,"message":"The input token count (1203412) exceeds the maximum number of tokens '
                 'allowed (1048576).","status":"INVALID_ARGUMENT"}}]')
clase("Gemini: la cuenta de tokens de entrada pasa el m\u00e1ximo", c.CONTEXTO_EXCEDIDO, GEMINI_TOKENS)
clase("Gemini: payload demasiado grande", c.CONTEXTO_EXCEDIDO, "Request payload size exceeds the limit: 10485760 bytes.")

GEMINI_503 = '{"error": {"code": 503, "message": "The model is overloaded. Please try again later.", "status": "UNAVAILABLE"}}'
GEMINI_500 = '{"error": {"code": 500, "message": "An internal error has occurred. Please retry or report in https://developers.generativeai.google/guide/troubleshooting", "status": "INTERNAL"}}'
clase("Gemini 503 modelo sobrecargado", c.SERVIDOR, GEMINI_503)
clase("Gemini 500 INTERNAL", c.SERVIDOR, GEMINI_500)
clase("Gemini 'fetch failed' + ECONNRESET", c.SERVIDOR, "TypeError: fetch failed\n  cause: Error: read ECONNRESET")

# --------------------------------------------------------------------------- Claude Code
clase("Claude 'usage limit reached'", c.SIN_CUOTA, "Claude AI usage limit reached|1760000000")
clase("Claude 'You've hit your limit'", c.SIN_CUOTA, "You've hit your limit \u00b7 resets 3pm (America/Argentina/Buenos_Aires)")
clase("Claude 429 rate_limit_error", c.SIN_CUOTA,
      'API Error: 429 {"type":"error","error":{"type":"rate_limit_error","message":"This request would exceed your account\'s rate limit. Please try again later."}}')
clase("Claude cr\u00e9dito agotado", c.SIN_CUOTA,
      'API Error: 400 {"type":"error","error":{"type":"invalid_request_error","message":"Your credit balance is too low to access the Anthropic API."}}')
clase("Claude 401 authentication_error", c.AUTENTICACION,
      'API Error: 401 {"type":"error","error":{"type":"authentication_error","message":"invalid x-api-key"}}')
clase("Claude 'Invalid API key \u00b7 Please run /login'", c.AUTENTICACION, "Invalid API key \u00b7 Please run /login")
clase("Claude token OAuth vencido", c.AUTENTICACION, "OAuth token has expired. Please run /login")
clase("Claude 403 permission_error", c.AUTENTICACION,
      'API Error: 403 {"type":"error","error":{"type":"permission_error","message":"Request not allowed"}}')
clase("Claude 'Prompt is too long'", c.CONTEXTO_EXCEDIDO, "Prompt is too long")
clase("Claude 400 prompt is too long con cifras", c.CONTEXTO_EXCEDIDO,
      'API Error: 400 {"type":"error","error":{"type":"invalid_request_error","message":"prompt is too long: 213456 tokens > 200000 maximum"}}')
clase("Claude 529 overloaded_error", c.SERVIDOR, 'API Error: 529 {"type":"error","error":{"type":"overloaded_error","message":"Overloaded"}}')
clase("Claude 500 api_error", c.SERVIDOR, 'API Error: 500 {"type":"error","error":{"type":"api_error","message":"Internal server error"}}')
clase("Claude 503 con la frase", c.SERVIDOR, "API Error: 503 Service Unavailable")

# --------------------------------------------------------------------------- lo que NO se adivina
clase("Policy file error de Gemini sigue siendo OTRO (SIN DATOS)", c.OTRO, "Policy file error: unexpected token at line 3 of gemini-verificador-solo-lectura.toml")
clase("spawn claude ENOENT es OTRO", c.OTRO, "Error: spawn claude ENOENT")
clase("texto vac\u00edo es OTRO", c.OTRO, "")
clase("sin argumentos es OTRO", c.OTRO)
clase("None es OTRO", c.OTRO, None, "")
clase("un n\u00famero suelto no es un c\u00f3digo HTTP", c.OTRO, "Se leyeron 512 tokens y 4290 l\u00edneas en 503 archivos del proyecto")
clase("la cuenta de tokens sin 'exceeds' no es contexto", c.OTRO, "us\u00f3 1048576 tokens en total")
clase("un 'timeout' sin m\u00e1s es OTRO", c.OTRO, "API Error: Request timed out")

# --------------------------------------------------------------------------- precedencia y c\u00f3digo HTTP
clase("429 con 'try again later' gana el sin cuota", c.SIN_CUOTA, "429 Too Many Requests. Please try again later.")
clase("cuota + 503 en el mismo texto -> sin cuota", c.SIN_CUOTA, "503 ... RESOURCE_EXHAUSTED")
clase("varios textos: la pista est\u00e1 en el segundo", c.SIN_CUOTA, "", "algo", "RESOURCE_EXHAUSTED")
clase("c\u00f3digo 429 manda sobre un texto que no dice nada", c.SIN_CUOTA, "fall\u00f3", codigo_http=429)
clase("c\u00f3digo 401", c.AUTENTICACION, "", codigo_http=401)
clase("c\u00f3digo 403", c.AUTENTICACION, "", codigo_http=403)
clase("c\u00f3digo 413", c.CONTEXTO_EXCEDIDO, "", codigo_http=413)
clase("c\u00f3digo 502", c.SERVIDOR, "", codigo_http=502)
clase("c\u00f3digo 400 sin pistas -> OTRO", c.OTRO, "bad request", codigo_http=400)
clase("c\u00f3digo 400 con el texto de contexto -> contexto", c.CONTEXTO_EXCEDIDO, "prompt is too long", codigo_http=400)
clase("c\u00f3digo HTTP booleano no cuenta", c.OTRO, "", codigo_http=True)

# --------------------------------------------------------------------------- pol\u00edtica de cada clase
verifica("sin cuota y autenticaci\u00f3n cortan la corrida", set(c.CORTA_LA_CORRIDA) == {c.SIN_CUOTA, c.AUTENTICACION})
verifica("el contexto excedido no se reintenta, y el servidor s\u00ed",
         c.CONTEXTO_EXCEDIDO in c.NO_SE_REINTENTA and c.SERVIDOR not in c.NO_SE_REINTENTA and c.OTRO not in c.NO_SE_REINTENTA)
verifica("todas las clases tienen su frase en criollo", all(c.explicar_fallo(k) for k in c.CLASES_DE_FALLO))

# --------------------------------------------------------------------------- texto de error dentro de un stream/json
STREAM_GEMINI = "\n".join([
    json.dumps({"type": "init", "model": "gemini-3.1-pro-preview"}),
    json.dumps({"type": "error", "message": "[API Error: 429 Too Many Requests]"}),
    json.dumps({"type": "result", "status": "error", "error": {"type": "Error", "message": "Resource has been exhausted (e.g. check quota).", "code": 429}}),
])
STREAM_CLAUDE = "\n".join([
    json.dumps({"type": "system", "subtype": "init", "model": "claude-sonnet-5-5"}),
    json.dumps({"type": "result", "subtype": "success", "is_error": True, "result": "Claude AI usage limit reached|1760000000", "api_error_status": 429}),
])
STREAM_SANO = json.dumps({"type": "result", "subtype": "success", "is_error": False, "result": "Recib\u00ed 429 pedidos y 401 reclamos."})
t = c.texto_de_error_de_stream(STREAM_GEMINI)
clase("stream de Gemini con error 429 -> su texto se clasifica", c.SIN_CUOTA, t)
t = c.texto_de_error_de_stream(STREAM_CLAUDE)
clase("stream de Claude con is_error -> su texto se clasifica", c.SIN_CUOTA, t)
verifica("un resultado sano no deja texto de error (aunque hable de 429)", c.texto_de_error_de_stream(STREAM_SANO) == "")
verifica("l\u00edneas que no son JSON se ignoran", c.texto_de_error_de_stream("hola\n{roto\n[1,2]") == "")


# B1: una herramienta que falla dentro de una respuesta sana NO es una llamada fallida del modelo. Formato real de Gemini CLI:
# {"type":"tool_result","tool_id":...,"status":"error","error":{"type":...,"message":...}}
def tool_result(mensaje, tipo="file_not_found"):
    return json.dumps({"type": "tool_result", "tool_id": "read_file-1", "status": "error", "error": {"type": tipo, "message": mensaje}})


RESULT_OK = json.dumps({"type": "result", "status": "success", "stats": {"total_tokens": 1234}})
SANO_TOOL_ERROR = "\n".join([json.dumps({"type": "init", "model": "gemini-3.1-pro-preview"}),
                             json.dumps({"type": "tool_use", "tool_name": "read_file", "tool_id": "read_file-1", "parameters": {"file_path": "x"}}),
                             tool_result("File not found: x"), RESULT_OK])
SANO_TOOL_403 = "\n".join([json.dumps({"type": "init", "model": "gemini-3.1-pro-preview"}),
                           tool_result("Request failed with status code 403 Forbidden", "http_error"), RESULT_OK])
verifica("B1: un tool_result con error en una respuesta sana no deja texto de error (None)", c.texto_de_error_de_stream(SANO_TOOL_ERROR) == "")
verifica("B1: ni con un 403 dentro del tool_result", c.texto_de_error_de_stream(SANO_TOOL_403) == "")
verifica("B1: un tool_use no cuenta", c.texto_de_error_de_stream(json.dumps({"type": "tool_use", "error": "x", "is_error": True})) == "")
verifica("B1: el result con status success es \u00e9xito", c.resultado_exitoso(SANO_TOOL_ERROR) and c.resultado_exitoso(SANO_TOOL_403))
verifica("B1: un result con error no es \u00e9xito", not c.resultado_exitoso(STREAM_GEMINI) and not c.resultado_exitoso(STREAM_CLAUDE))
verifica("B1: sin result no hay \u00e9xito", not c.resultado_exitoso(tool_result("File not found")) and not c.resultado_exitoso(""))
verifica("B1: la salida json de un solo objeto sigue dando su clave error",
         "exhausted" in c.texto_de_error_de_stream(json.dumps({"session_id": "x", "error": {"type": "Error", "message": "Resource has been exhausted", "code": 429}})))
verifica("B1: el tool_result NO tapa un error real que viene despu\u00e9s",
         c.texto_de_error_de_stream(tool_result("File not found") + "\n" + json.dumps({"type": "error", "message": "[API Error: 429 Too Many Requests]"})).count("429") == 1)

# R4: \u00abquota\u00bb suelta no es cuota agotada; un 401/403 expl\u00edcito gana autenticaci\u00f3n
ADC = ("Warning: Your application has authenticated using end user credentials from Google Cloud SDK without a quota project. "
       "You might receive a \"quota exceeded\" or \"API not enabled\" error.")
clase("R4: el aviso de ADC (\u00abwithout a quota project\u00bb) solo no es cuota agotada", c.OTRO, "authenticated using end user credentials from Google Cloud SDK without a quota project")
clase("R4: el aviso de ADC + 401 UNAUTHENTICATED -> autenticaci\u00f3n", c.AUTENTICACION, ADC, GEMINI_401)
clase("R4: el aviso de ADC + \u00abstatus code 401\u00bb -> autenticaci\u00f3n", c.AUTENTICACION, ADC, "Request failed with status code 401")
clase("R4: 403 expl\u00edcito gana a \u00abquota exceeded\u00bb", c.AUTENTICACION, "403 Forbidden: quota exceeded for project")
clase("R4: 429 expl\u00edcito sigue siendo cuota aunque diga forbidden", c.SIN_CUOTA, "status 429 forbidden")
clase("R4: \u00abQuota exceeded\u00bb sigue siendo cuota", c.SIN_CUOTA, "Quota exceeded for metric 'x'")
clase("R4: \u00abexceeded your quota\u00bb sigue siendo cuota", c.SIN_CUOTA, "You have exceeded your current quota, please check your plan")
clase("R4: \u00abquota will reset\u00bb sigue siendo cuota", c.SIN_CUOTA, "Your quota will reset after 2h")
clase("R4: \u00abdaily quota exhausted\u00bb sigue siendo cuota", c.SIN_CUOTA, "daily quota exhausted")
clase("R4: la palabra quota suelta -> otro", c.OTRO, "see the quota documentation for details")

# R5: los textos reales de autenticaci\u00f3n de Gemini CLI
clase("R5: \u00abError authenticating: ...\u00bb", c.AUTENTICACION, "Error authenticating: FatalAuthenticationError: Failed to sign in")
clase("R5: \u00abWhen using Gemini API, you must specify the GEMINI_API_KEY environment variable\u00bb", c.AUTENTICACION,
      "When using Gemini API, you must specify the GEMINI_API_KEY environment variable before running.")
clase("R5: el mismo texto sin la primera frase", c.AUTENTICACION, "you must specify the GEMINI_API_KEY environment variable")

# --------------------------------------------------------------------------- la linea de comandos, como proceso real
def cli(*args, entrada=None):
    r = subprocess.run([sys.executable, "-I", str(SCRIPT)] + list(args), input=entrada, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=60)
    return r.returncode, r.stdout.strip()


rc, out = cli("--texto", "API Error: 429 Too Many Requests")
verifica("CLI: --texto imprime la clase y sale 0", rc == 0 and out == c.SIN_CUOTA)
rc, out = cli(entrada=STREAM_CLAUDE)
verifica("CLI: lee una salida stream-json por la entrada y clasifica su evento de error", rc == 0 and out == c.SIN_CUOTA)
rc, out = cli(entrada=SANO_TOOL_403)
verifica("CLI: una respuesta sana con un tool_result 403 es sin_fallo, no autenticacion", rc == 0 and out == c.SIN_FALLO)
verifica("CLI: sin result, un tool_result 403 solo tampoco es autenticacion", c.clase_de_texto(tool_result("Request failed with status code 403 Forbidden", "http_error")) == c.OTRO)
rc, out = cli(entrada="")
verifica("CLI: sin texto es SIN DATOS (2), no una clase", rc == 2 and out == "")
rc, out = cli("--texto", "Invalid API key \u00b7 Please run /login", "--explicar")
verifica("CLI: --explicar agrega la frase en criollo", rc == 0 and out.splitlines()[0] == c.AUTENTICACION and len(out.splitlines()) == 2)

print()
print("%d caso(s), %d falla(s)." % (casos, fallas))
sys.exit(1 if fallas else 0)
