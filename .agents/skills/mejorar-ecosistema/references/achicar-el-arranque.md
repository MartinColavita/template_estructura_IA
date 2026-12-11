# Achicar lo que se carga en cada sesión (y medirlo)

Parte de la skill `mejorar-ecosistema`: se lee **antes** de proponer achicar lo que el modelo carga al abrir una
sesión (`AGENTS.md`, el listado de skills, las descripciones de las puertas, la configuración de `.claude/settings.json`)
y antes de medir si un cambio así sirvió. Viene de un proyecto que usó este template, lo achicó y lo midió en dos
vueltas de revisión (M-111); acá queda el **método**, no su contenido.

## Por qué importa

Lo que va en el arranque se paga **en todas las sesiones**, aunque la tarea no lo use, y **compite por la atención**
del modelo con el pedido: cuanto más texto fijo, más fácil que se le diluya la regla que importa. Pero achicar sin
medir es adivinar, y achicar de más rompe cosas que funcionaban.

## Las cuatro mediciones (antes y después, misma máquina)

| Qué | Con qué | Qué número decide |
|---|---|---|
| Tokens del arranque | `python -I bin/medir-arranque.py --repetir 3 --registrar --nota "<antes/después: qué>"` (y `--aislada`) | «Lo del proyecto» = proyecto − carpeta vacía, mediana de 3. Se anota en `puerta-de-skills/arranque.md`; contra la base versionada (`arranque-base.json`, sesión aislada) crecer más de 5 % es HALLAZGO, y un cambio legítimo se acepta con `--actualizar-base` |
| Qué skills ve el modelo con descripción | `python -I bin/puerta-skills.py --medir` y `--medir --modelo <id de ventana chica>` | Ninguna puerta «sólo nombre» en la sesión aislada, con cada modelo que se use |
| Si elige bien la skill | `python -I bin/puerta-skills.py --probar-modelo --registrar` (y `--modelo`, `--motor gemini`) | ≥ 90 % por juego y por sección, con el juego de **control** escrito a ciegas |
| Si sigue cumpliendo las reglas | `bin/probar-reglas.*` con el **mismo calificador** antes y después | Que no baje. **Gasta cuota: se corre sólo si la persona lo pide** |

**El control a ciegas no se toca (M-116).** El juego para ajustar (`frases.md`) se usa para mejorar descripciones e
índices; el de control (`frases-control.md`) sólo mide. Un **segundo control**, escrito a ciegas por **otro agente** que
no vio las skills y etiquetado por un tercero, es el de la **decisión final** y tampoco se usa para ajustar: se guarda
como `puerta-de-skills/frases-control-<n>.md` y `--probar` y `--probar-modelo` lo suman solo si existe. Para el cumplimiento de
reglas, lo mismo: `probar-reglas --recalificar` aplica los chequeos de hoy a las respuestas guardadas de antes, así el
antes y el después se miden con el mismo calificador, y `--autoprueba` prueba cada chequeo en las dos direcciones.

Las cuatro cortan solas si el modelo se queda sin cuota o falla la autenticación (`bin/clasificar-fallo.py`): lo
que falta queda SIN DATOS y no se sigue gastando. `probar-reglas` además muestra los tokens de cada caso (entrada,
caché creada, caché leída, salida) y los guarda en `tokens.json`; no calcula plata: los precios cambian.

Las tres últimas gastan cuota de quien las corre: se corren a mano, nunca en el CI ni en el hook. Un número que
cuenta el modelo no vale: cuenta un script.

## Lo que se aprendió (con su número)

1. **El cupo del listado de skills se mide, no se sube «por las dudas».** `skillListingBudgetFraction` es una
   fracción de la **ventana de contexto del modelo** (por defecto 0,01). Con más cupo, en la sesión normal entran
   también las descripciones de los plugins de cada máquina, que se pagan en cada sesión. En el proyecto de origen,
   0,02 gastaba de más y 0,005 dejaba puertas sólo por nombre. En este template (10 puertas) 0,01 deja las 10
   visibles con Opus y con Haiku (`--medir`, 2026-12-11), y lo del proyecto bajó de 22.059 a 12.330 tokens por sesión
   (−44 %; el total, −12 %). Con el cupo por defecto, las puertas del proyecto **desplazan** descripciones de plugins
   ajenos en vez de sumarse.
2. **Nunca se saca configuración que funciona para ganar tokens.** Allá se probó filtrar los MCP que carga Gemini y se
   sacó entero: rompía herramientas que andaban, por un ahorro que no lo valía. Lo mismo con las variables de entorno:
   `CLAUDE_CODE_MCP_ALLOWLIST_ENV` puede romper un MCP que funciona; `DISABLE_TELEMETRY` y
   `CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC` apagan además la descarga de *feature flags* (Remote Control y otras
   funciones). Para no mandar conversaciones ni reportes de error por fuera de la conversación alcanzan
   `DISABLE_FEEDBACK_COMMAND` (apaga `/feedback`, `/bug` y `/share`) y `DISABLE_ERROR_REPORTING`.
3. **Núcleo chico + reglas por tema** (*progressive disclosure*): un `AGENTS.md` que se carga siempre, con cada barrera
   en un renglón y un índice «antes de X, leé Y», y el detalle en archivos que la skill lee como **primer paso**. Allá:
   58.169 → 15.434 bytes (−73 %), con el mismo cumplimiento de reglas medido antes y después. Se corta **moviendo, no
   reescribiendo**, y `bin/verificar-reglas-divididas.py --perdidas --base <ref>` prueba que ninguna línea se perdió;
   el techo del núcleo lo controla el mismo script en cada commit. **En este template no se aplicó**: las barreras van
   enteras en `AGENTS.md` porque valen aunque no se cargue ninguna skill (M-087), y el método de cada tema ya vive
   afuera; partirlas es una decisión aparte, con su fila en `mejoras.md`.
4. **La primera oración de cada descripción dice qué pedido atiende esa skill** y en qué se diferencia de la vecina
   con la que se confunde (allá: dos skills de desarrollo en paralelo que sólo cambiaban por el entorno, y dos de
   conocimiento que sólo cambiaban por para quién eran). Es la oración que `--generar` copia al índice de la puerta, y
   la que el modelo lee para elegir adentro. Con ese ajuste el ruteo medido llegó a ~98 % en los dos juegos de control.
5. **Puerta en dos niveles cuando un rol tiene muchas skills.** `metadata.subseccion` agrupa las skills de una sección
   y `rol: subpuerta` da una puerta por subsección, con su propio índice (`bin/puerta-skills.py --generar`). Sirve
   cuando dos grupos se confunden (allá: el *texto* de un ticket contra la *tarjeta* del tablero). Es opcional: una
   sección sin subsecciones sigue igual. Antes de reagrupar se mide el ruteo con `--probar-modelo`.
6. **Un modelo por tipo de trabajo, que cada persona baja sin tocar el repo (M-115).** El default del equipo vive en
   un solo lugar, la tabla «Modelos por tipo de trabajo» de `CLAUDE.md`, que `.claude/settings.json` aplica (sesión
   en Opus con esfuerzo medio, sub-agentes sin modelo en Sonnet; `bin/verificar-skills.py` controla que digan lo
   mismo); las skills y los agentes no copian un modelo: se pasa explícito al lanzar. Gana lo más específico:
   `/model` y `/effort` en la sesión; `.claude/settings.local.json` (git lo ignora); la variable `ANTHROPIC_MODEL`;
   para los subagentes, `CLAUDE_CODE_SUBAGENT_MODEL` (y `CLAUDE_CODE_SUBAGENT_MODEL_FORCE=1` para todos).

## Cómo se propone

Como toda mejora: una fila en `mejoras.md` con la medición de antes, de a una, y se aplica sólo lo aprobado. Al
cerrar, la medición de después en `arranque.md` (y en `corridas.md` si se midió el ruteo) y la línea en el postmortem.
