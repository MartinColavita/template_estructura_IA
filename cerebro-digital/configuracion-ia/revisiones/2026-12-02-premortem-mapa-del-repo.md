---
id: 2026-12-02-premortem-mapa-del-repo
tipo: revision
estado: F-Draft
modulo: general
title: "Premortem: el README y el informe explican cada carpeta y archivo de la raíz"
description: Escrito antes de construir M-090, a partir de la pregunta del dueño del 2026-12-02.
tags: [revisiones, premortem, M-090]
mejoras: [M-090]
last_updated: 2026-12-02
author: "equipo"
---

# Premortem — mapa-del-repo

## Qué se va a hacer

- **Lote:** M-090.
- **Objetivo, en una frase:** que quien abre el template entienda qué es cada carpeta y cada archivo de la raíz, en el
  README y en el informe, y que un control avise si aparece algo sin explicar.
- **Cómo se va a construir:** un constructor (esfuerzo bajo), prueba primero para el control; lo audita otro agente
  (esfuerzo medio).

## Imaginemos que fracasó: por qué

| # | Causa del fracaso | Probabilidad (alta · media · baja) | Impacto (alto · medio · bajo) | Señal temprana que la delata |
|---|---|---|---|---|
| 1 | El README y el informe **dicen cosas distintas** sobre la misma carpeta | Media | Medio | Dos descripciones escritas a mano para la misma carpeta |
| 2 | El control **falla en un proyecto instanciado** (carpetas que el proyecto agrega, `node_modules`, `.venv`) | Media | Medio | HALLAZGO en una instancia nueva |
| 3 | El README **crece de más** y repite lo que ya dicen `COMO-USAR` e `INSTALACION` | Media | Bajo | Secciones duplicadas |
| 4 | Reagrupar las skills por sección **rompe** el control de conteos o de ruteo del README | Media | Medio | `verificar-skills.py` en rojo |

## Qué se cambia en el diseño por cada causa

| # | Cambio en el diseño (antes de construir) | Si no se cambia nada, por qué se acepta el riesgo |
|---|---|---|
| 1 | Una sola fuente de la descripción de cada carpeta (la tabla del README) y el informe la lee de ahí | — |
| 2 | El control mira sólo lo versionado (`git ls-files`) y tiene una lista de ignorados; AVISO, no HALLAZGO, en un proyecto | — |
| 3 | Una línea por carpeta o archivo, con puntero al detalle | — |
| 4 | Correr `verificar-skills.py` y su prueba | — |

## Cómo se va a medir

- **Qué número dice que salió bien:** cero carpetas o archivos versionados de la raíz sin explicar; el README y el
  informe con la misma descripción; controles en verde.
- **Con qué se mide:** el control nuevo, `verificar-skills.py`, la prueba del informe.
- **Qué número dice que hay que frenar:** el control en rojo sobre una instancia nueva.
- **Auditoría independiente:** otro agente, con el qué y el porqué.
