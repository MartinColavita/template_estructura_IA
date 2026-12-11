---
id: 2026-12-11-premortem-calificador-y-faltantes
tipo: revision
estado: F-Draft
modulo: general
title: "Premortem: el mismo calificador antes y después, y los faltantes de la Puerta (M-116)"
description: Lote M-116, pedido del dueño a partir de una auditoría de faltantes; trae lo que quedó afuera sin decisión de las dos tandas del proyecto que adoptó la Puerta.
tags: [revisiones, premortem, M-116, reglas, medicion]
mejoras: [M-116]
last_updated: 2026-12-11
author: "equipo"
---

# Premortem — el mismo calificador antes y después, y los faltantes de la Puerta

> Escrito con la construcción empezada (lo dice el postmortem).

## Qué se va a hacer

- **Lote:** M-116.
- **Objetivo, en una frase:** poder medir el cumplimiento de reglas antes y después de un cambio con el mismo
  calificador, sin gastar cuota para recalificar, con chequeos que miden el contenido y no la forma.
- **Cómo se va a construir:** se adapta al `probar-reglas.py` del template lo que hacía falta (no se porta el archivo
  de allá, que tiene otros casos); cada chequeo corregido lleva su caso en `--autoprueba`; las reglas se tocan sólo si el
  template tiene el mismo hueco; lo audita otro agente con contexto limpio.

## Imaginemos que fracasó: por qué

| # | Causa del fracaso | Probabilidad (alta · media · baja) | Impacto (alto · medio · bajo) | Señal temprana que la delata |
|---|---|---|---|---|
| 1 | Un chequeo corregido se ablanda tanto que pasa una respuesta mala | Media | Alto | `--autoprueba` sin casos malos para ese chequeo |
| 2 | Se rompe lo que M-114 agregó (corte por cuota, tokens, tapado) al reescribir la corrida | Media | Alto | `probar-fallos-de-llamada.py` en rojo |
| 3 | Se corre `probar-reglas` contra un modelo para probar las opciones nuevas | Baja | Medio | Una carpeta nueva en `borrador/pruebas-reglas/` |
| 4 | Se cambia una barrera de `AGENTS.md` sin que el template tenga el hueco, o se pasa el techo | Media | Medio | `verificar-reglas-divididas.py` en rojo; un texto que repite lo que ya decía |
| 5 | Entra contenido del otro proyecto en los casos nuevos (sus tarjetas, su dominio) | Media | Alto | El grep del diff |
| 6 | El juego de control extra se usa para ajustar | Baja | Medio | Un cambio de descripción justificado con ese juego |

## Qué se cambia en el diseño por cada causa

| # | Cambio en el diseño (antes de construir) | Si no se cambia nada, por qué se acepta el riesgo |
|---|---|---|
| 1 | Cada chequeo tocado lleva, en `AUTOPRUEBA`, al menos una respuesta buena y una mala | — |
| 2 | La corrida reescrita conserva corte, tokens y tapado; la prueba de M-114 se adapta y suma casos | — |
| 3 | Todo se prueba sin modelos: `--autoprueba`, `--recalificar` y `--repetir` con la herramienta de mentira | — |
| 4 | Se compara la redacción del template en modo solo y en modo equipo; se agrega sólo lo que falta, y se mide el techo | — |
| 5 | Los casos nuevos usan el dominio de ejemplo del template (reservas de salas, tarjetas #2000xx) | — |
| 6 | La lección dice que el control extra es el de la decisión final y no se usa para ajustar | — |

## Cómo se va a medir

- **Qué número dice que salió bien:** `--autoprueba` con todas como se esperaba; `probar-fallos-de-llamada.py`,
  `probar-puerta-skills.py` y el resto de las pruebas de `bin/` en OK; `verificar-reglas-divididas.py` bajo el techo.
- **Con qué se mide:** las pruebas de `bin/` y `--autoprueba`. Ningún modelo.
- **Qué número dice que hay que frenar:** una FALLA; un chequeo tocado sin caso malo; el techo pasado.
- **Auditoría independiente:** un agente de sólo lectura y contexto limpio recibe qué se trajo y por qué, no la conclusión.
