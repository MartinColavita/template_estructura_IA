---
id: 2026-12-11-premortem-puerta-y-nucleo
tipo: revision
estado: F-Draft
modulo: general
title: "Premortem: traer lo aprendido de la Puerta de Skills y el núcleo de reglas (M-111)"
description: Escrito al abrir M-111, pedida por el dueño; trae al template el mecanismo, los scripts, las mediciones y las lecciones de un proyecto que adoptó la Puerta y partió su AGENTS.md, sin su contenido.
tags: [revisiones, premortem, M-111, puerta-de-skills, tokens]
mejoras: [M-111]
last_updated: 2026-12-11
author: "equipo"
---

# Premortem — traer lo aprendido de la Puerta de Skills y el núcleo de reglas

> Escrito después de comparar la fuente con el template y antes de commitear: la comparación ya había empezado a
> construir (lo dice el postmortem).

## Qué se va a hacer

- **Lote:** M-111.
- **Objetivo, en una frase:** que el template cargue menos en cada sesión **medido con el modelo real**, sin perder
  ruteo ni reglas, y que traiga las herramientas para medirlo y para partir el núcleo cuando se decida.
- **Cómo se va a construir:** comparar la rama del otro proyecto (sólo lectura, con `git show`) contra el template;
  traer el mecanismo y los scripts generalizados, con su prueba sin red; medir los tokens del arranque antes y después
  con un script nuevo; el cupo del listado se cambia sólo si `--medir` no pierde puertas; lo audita otro agente con
  contexto limpio y sólo lectura.

## Imaginemos que fracasó: por qué

| # | Causa del fracaso | Probabilidad (alta · media · baja) | Impacto (alto · medio · bajo) | Señal temprana que la delata |
|---|---|---|---|---|
| 1 | Entra **contenido del otro proyecto** (nombres de la organización, del producto, del tablero, personas, números de decisiones o reglas de allá) copiado con un script o un texto | Media | Alto | El grep del diff contra la lista de palabras prohibidas da algo |
| 2 | Bajar el **cupo del listado** a 0,01 deja puertas sólo por nombre en el template (tiene 10 puertas, allá 3) y el ruteo cae sin que nadie lo vea | Media | Alto | `--medir` muestra una puerta «sólo nombre», sobre todo con un modelo de ventana chica |
| 3 | El **número de tokens** sale de una sola corrida y se toma ruido por mejora | Media | Medio | Diferencias de cientos de tokens entre corridas iguales |
| 4 | Se **parte `AGENTS.md`** como allá y se pierde el «valen aunque no se cargue ninguna skill» de las barreras, que el template decidió a propósito (M-087) | Media | Alto | Un renglón de barrera sin su detalle en el núcleo |
| 5 | Se **saca configuración que funciona** (variables de entorno, la de telemetría que puso M-095) para seguir la lección al pie de la letra | Media | Medio | Un diff que borra una clave de `settings.json` |
| 6 | El puerto de `puerta-skills.py` **pisa lo propio del template** (las ASIGNADAS, `sync-espejos.py`, los dos juegos) o rompe índices y `skillOverrides` | Media | Alto | `--verificar` con HALLAZGO o los índices cambian sin subsecciones |
| 7 | Las **mediciones con el modelo** ensucian las métricas de sesiones (`sesiones.jsonl`) y la tendencia dice MEJOR/PEOR por ruido | Alta | Bajo | Sesiones de 0 minutos sin skills después de medir |
| 8 | Se **corre `probar-reglas`** sin pedido (gasta cuota) para «medir el cumplimiento» | Baja | Medio | Un barrido de `bin/probar-*.py` que no lo saltea |

## Qué se cambia en el diseño por cada causa

| # | Cambio en el diseño (antes de construir) | Si no se cambia nada, por qué se acepta el riesgo |
|---|---|---|
| 1 | Se trae el código con nombres genéricos (`ASIGNADAS`, `GATES`, `SKILL_REGLAS` vacíos o del template) y el grep del diff se corre antes de cada commit; la evidencia va al postmortem | — |
| 2 | `--medir` gana `--modelo`: se mide con Opus y con Haiku antes de dejar 0,01; si una puerta cae, queda 0,02 | El reporte de `--medir` es del modelo, no un conteo de la herramienta: se acepta (es el mismo método que eligió 0,02 en M-068) |
| 3 | `bin/medir-arranque.py --repetir 3`, mediana de cada lado, sesión normal y aislada, y SIN DATOS ante cualquier corrida ilegible | — |
| 4 | El núcleo **no se parte** en el template; se trae el verificador con el techo del núcleo siempre activo y el resto listo para cuando se decida; partir las barreras queda como propuesta aparte | El ahorro de partir las barreras (~5 KB) queda para una decisión del dueño |
| 5 | Sólo se **agregan** `DISABLE_FEEDBACK_COMMAND` y `DISABLE_ERROR_REPORTING`; `DISABLE_TELEMETRY` y `DO_NOT_TRACK` quedan (decisión de M-095) y lo que apagan queda como propuesta aparte | — |
| 6 | Se parte del script de allá y se le devuelve lo del template; la prueba del template (218 casos) tiene que seguir en OK, más los casos nuevos | — |
| 7 | Las corridas llevan `CEREBRO_MEDICION=1` y `registrar-sesion.py` no las cuenta | `--medir` y `--probar-modelo` siguen como antes |
| 8 | No se corre `probar-reglas*`; el cumplimiento de reglas no se mide en este lote (el núcleo no cambia de texto) | Sin medición del cumplimiento: se acepta porque `AGENTS.md` no cambia |

## Cómo se va a medir

- **Qué número dice que salió bien:** «lo del proyecto» de `bin/medir-arranque.py --repetir 3` baja en la sesión
  normal y no sube en la aislada; línea de base (2026-12-11, Haiku): **22.059** normal y **14.520** aislada. `--medir`
  sin puertas «sólo nombre» con Opus y con Haiku. Todas las pruebas de `bin/` en OK (menos `probar-reglas.py`).
- **Con qué se mide:** `bin/medir-arranque.py`, `bin/puerta-skills.py --medir`, las pruebas de `bin/`,
  `bin/verificar-skills.py`, `bin/verificar-revisiones.py`. Ningún número que cuente el modelo, salvo `--medir` (dicho).
- **Qué número dice que hay que frenar:** una puerta «sólo nombre»; una prueba en FALLA; un resultado del grep de
  palabras prohibidas; «lo del proyecto» que sube en la sesión aislada más que el ruido entre corridas.
- **Auditoría independiente:** un agente de sólo lectura y contexto limpio recibe el qué y el porqué (la lista de
  traído, adaptado y descartado, y la regla de no traer contenido del otro proyecto), no la conclusión, y devuelve un
  veredicto por punto.
