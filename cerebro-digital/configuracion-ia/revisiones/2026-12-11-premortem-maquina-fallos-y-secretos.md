---
id: 2026-12-11-premortem-maquina-fallos-y-secretos
tipo: revision
estado: F-Draft
modulo: general
title: "Premortem: la máquina, los fallos por causa, los tokens y los procesos sin secretos (M-114)"
description: Lote M-114, pedido del dueño; trae la segunda tanda de lo aprendido en el proyecto que adoptó la Puerta, adaptado al template y sin su contenido.
tags: [revisiones, premortem, M-114, seguridad, tokens]
mejoras: [M-114]
last_updated: 2026-12-11
author: "equipo"
---

# Premortem — la máquina, los fallos por causa, los tokens y los procesos sin secretos

> Escrito después de leer la fuente y de construir la primera parte (otra vez: lo dice el postmortem).

## Qué se va a hacer

- **Lote:** M-114.
- **Objetivo, en una frase:** que una corrida contra un modelo se corte sola cuando no puede seguir, que ningún
  token salga a otro host ni lo herede código de terceros, y que la persona sepa si su máquina está lista, sin
  cambiar cómo el template deja elegir el modelo a cada persona.
- **Cómo se va a construir:** las seis partes de la fuente se adaptan una por una a lo que el template ya tiene
  (Doctor, `instalar.py`, `bin/auditoria/secretos.py`, la verificación con Gemini de `desarrollar-asignadas`), con
  prueba sin red y sin modelos; lo audita otro agente con contexto limpio y sólo lectura.

## Imaginemos que fracasó: por qué

| # | Causa del fracaso | Probabilidad (alta · media · baja) | Impacto (alto · medio · bajo) | Señal temprana que la delata |
|---|---|---|---|---|
| 1 | Entra contenido del otro proyecto (sus servidores MCP, su organización, sus variables de token) | Media | Alto | El grep del diff da algo |
| 2 | La clasificación corta por error una corrida sana (un `tool_result` con un 403, un «429 pedidos» en una respuesta) | Media | Alto | Una prueba con respuesta sana que corta |
| 3 | El entorno mínimo rompe algo que funcionaba (un `npx` que necesita una variable de npm) | Media | Medio | `instalar.py --con-modern-web` que falla en una máquina con proxy o registro propio |
| 4 | Un mensaje nuevo (del verificador de la máquina, de un corte) muestra un token o la clave de un proxy | Baja | Alto | Un valor de prueba que aparece en la salida |
| 5 | Un archivo rol → modelo contradice que cada persona elige su modelo | Media | Medio | Un id de modelo versionado que pisa el `/model` de la persona |
| 6 | El respaldo del verificador pasa a Claude cuando programó Claude, y se pierde la independencia | Baja | Alto | Un texto que permite otro motor |
| 7 | Se corre `probar-reglas` contra un modelo para probar el corte | Baja | Medio | Una corrida en `borrador/pruebas-reglas/` de hoy |

## Qué se cambia en el diseño por cada causa

| # | Cambio en el diseño (antes de construir) | Si no se cambia nada, por qué se acepta el riesgo |
|---|---|---|
| 1 | Nombres genéricos; las reglas de MCP se aplican por variable (`GITLAB_*`), no por nombre de servidor; grep antes de cada commit | — |
| 2 | Se porta la corrección B1/R4/R5 de la fuente con sus casos; la línea de comandos dice `sin_fallo` ante un result de éxito | Un texto de error nuevo cae en `otro`: no corta, que es el lado seguro |
| 3 | El entorno mínimo sólo en el `npx` de terceros de `instalar.py`, con sistema, red y los prefijos de Node; los escáneres quedan como estaban | Una variable de npm con nombre de secreto ya no pasa: se dice en la fila de M-114 |
| 4 | `_host` sin usuario ni clave, excepciones con el tipo y nunca el mensaje, pruebas con valores de mentira buscados en la salida | — |
| 5 | No se crea el archivo rol → modelo; se trae el chequeo: ninguna skill ni agente fija un modelo | Si un día el equipo quiere modelos por rol, es otra decisión |
| 6 | El texto dice «otro modelo de Gemini, nunca Claude», máximo 2 saltos, sólo con `sin_cuota` y declarado por la persona | — |
| 7 | `probar-reglas.py` se prueba cargado como módulo con `subprocess.run` de mentira | — |

## Cómo se va a medir

- **Qué número dice que salió bien:** todas las pruebas de `bin/` en OK (menos `probar-reglas.py`, a propósito);
  las nuevas (`probar-clasificar-fallo`, `probar-fallos-de-llamada`, `probar-verificar-maquina`) y los casos nuevos de
  las existentes en OK; `verificar-maquina.py` real en esta máquina sin HALLAZGO; la base del arranque escrita con la
  medición real y dentro del 5 % de la de M-111.
- **Con qué se mide:** las pruebas de `bin/`, `verificar-skills.py`, `verificar-revisiones.py`, `verificar-staged.py`,
  `medir-arranque.py` (gasta 6 llamadas cortas).
- **Qué número dice que hay que frenar:** una FALLA; un valor de prueba en una salida; un hallazgo nuevo en el Doctor.
- **Auditoría independiente:** un agente de sólo lectura y contexto limpio recibe qué se trajo y por qué, y las reglas
  (sin contenido del otro proyecto, gana el template), no la conclusión.
