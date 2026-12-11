---
id: 2026-12-11-premortem-modelos-por-defecto
tipo: revision
estado: F-Draft
modulo: general
title: "Premortem: modelos por defecto por tipo de trabajo (M-115)"
description: Lote M-115, decisión del dueño; trae el default de modelos del equipo y su escalera para cambiarlo sin commitear, reconciliado con el chequeo de M-114.
tags: [revisiones, premortem, M-115, modelos]
mejoras: [M-115]
last_updated: 2026-12-11
author: "equipo"
---

# Premortem — modelos por defecto por tipo de trabajo

> Escrito con la construcción ya empezada (tercera vez en el día; lo dice el postmortem).

## Qué se va a hacer

- **Lote:** M-115.
- **Objetivo, en una frase:** que el template traiga un modelo por defecto para cada tipo de trabajo, que cada persona
  pueda cambiar sin commitear, sin contradecir el chequeo de M-114 de que nada copia un modelo.
- **Cómo se va a construir:** `settings.json` y la tabla de `CLAUDE.md` como único lugar del default; `verificar-skills.py`
  controla que digan lo mismo; los agentes no fijan modelo; se mide el arranque antes y después; lo audita otro agente.

## Imaginemos que fracasó: por qué

| # | Causa del fracaso | Probabilidad (alta · media · baja) | Impacto (alto · medio · bajo) | Señal temprana que la delata |
|---|---|---|---|---|
| 1 | El default contradice el chequeo de M-114 o lo deja sin sentido | Media | Medio | `verificar-skills.py` en rojo, o un chequeo que ya no frena nada |
| 2 | La tabla y `settings.json` se desfasan con el tiempo | Media | Medio | Uno dice Opus y el otro Sonnet |
| 3 | La tabla infla el arranque más allá del umbral | Media | Medio | `medir-arranque.py` con HALLAZGO contra la base |
| 4 | Un sub-agente cambia de modelo sin que nadie lo vea (de Opus a Sonnet) y rinde peor | Media | Medio | Un agente que antes heredaba la sesión y ahora toma el default |
| 5 | Entra contenido del otro proyecto (sus agentes, su auditor) | Baja | Alto | El grep del diff |
| 6 | Se pierde la elección de cada persona | Baja | Alto | Un texto que obliga en vez de recomendar |

## Qué se cambia en el diseño por cada causa

| # | Cambio en el diseño (antes de construir) | Si no se cambia nada, por qué se acepta el riesgo |
|---|---|---|
| 1 | Un solo lugar (tabla + `settings.json`); skills y agentes siguen sin copiar un modelo, y el modelo se pasa al lanzar | — |
| 2 | `verificar-skills.py` compara las dos fuentes y el hook le pasa `CLAUDE.md` | — |
| 3 | Tabla compacta; la escalera, en `INSTALACION.md`; se mide con la base | Si pasa el umbral, se acepta con `--actualizar-base` a la vista |
| 4 | Los dos agentes que cambian (`nucleo-productor`, `nucleo-verificador`) se nombran en la fila y en el postmortem; la tabla dice Opus medio para un cambio crítico | El default es Sonnet alto para producir y auditar, como decidió el dueño |
| 5 | Tabla genérica: tipos de trabajo, sin nombres de agentes ni de skills | — |
| 6 | La tabla dice «default» y la escalera, que gana lo de la persona | — |

## Cómo se va a medir

- **Qué número dice que salió bien:** `verificar-skills.py` con «modelos: al día»; casos nuevos en
  `probar-verificar-skills.py`; todas las pruebas de `bin/` en OK (menos `probar-reglas.py`); el arranque dentro del 5 %
  de la base. Línea de base: 14.428 tokens del proyecto (sesión aislada).
- **Con qué se mide:** `bin/verificar-skills.py`, las pruebas de `bin/`, `bin/medir-arranque.py`.
- **Qué número dice que hay que frenar:** una FALLA, un HALLAZGO de modelos, el arranque sobre el umbral.
- **Auditoría independiente:** un agente de sólo lectura y contexto limpio recibe qué se trajo y por qué, no la conclusión.
