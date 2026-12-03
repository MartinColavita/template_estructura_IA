---
id: 2026-12-02-premortem-compactar-y-limpiar
tipo: revision
estado: F-Draft
modulo: general
title: "Premortem: compactar y limpiar el template para compartirlo"
description: Escrito antes de construir M-084 y M-086 a M-089 (archify fuera, skills lejos del tope, AGENTS.md más corto, documentos al día, historia archivada), aprobadas por el dueño el 2026-12-02.
tags: [revisiones, premortem, M-084, M-086, M-087, M-088, M-089]
mejoras: [M-084, M-086, M-087, M-088, M-089]
last_updated: 2026-12-02
author: "equipo"
---

# Premortem — compactar-y-limpiar

## Qué se va a hacer

- **Lote:** M-084, M-086, M-087, M-088, M-089.
- **Objetivo, en una frase:** que el template que se comparte cargue menos en cada sesión, pese menos, no lleve la
  historia de su construcción y no tenga documentos que se contradigan.
- **Cómo se va a construir:** en tres fases por los archivos que comparten: (1) M-084 (archify fuera) y M-086 (skills)
  en paralelo; (2) M-087 (`AGENTS.md`) y M-088 (documentos) en paralelo; (3) M-089 (archivar la historia), último.
  Constructores con esfuerzo bajo; cada uno, auditado por otro agente con esfuerzo medio. Antes de cada commit se
  corre `bin/verificar-revisiones.py` (el lote anterior subió una fila mal redactada).

## Imaginemos que fracasó: por qué

| # | Causa del fracaso | Probabilidad (alta · media · baja) | Impacto (alto · medio · bajo) | Señal temprana que la delata |
|---|---|---|---|---|
| 1 | Al recortar `AGENTS.md` o mover texto de una skill a `references/` **se pierde una regla** que sólo vivía ahí | Media | Alto | Una frase normativa que no aparece en ningún otro archivo |
| 2 | Sin `archify` en el template, un pedido de diagrama **cae en el vacío** o la Puerta queda en rojo | Media | Medio | `puerta-skills.py --verificar` en rojo, o la sección arquitectura sin respuesta para «armame el diagrama» |
| 3 | Archivar `mejoras.md` **rompe** `verificar-revisiones.py`, `generar-informe.py` o la trazabilidad de los postmortems | Alta | Medio | El control en rojo, o un postmortem que nombra una `M-nnn` que ya no se encuentra |
| 4 | Recortar `AGENTS.md` **deja sin seguro** a Gemini y opencode, que no tienen `skillOverrides` | Media | Medio | Una skill que en esas herramientas ya no se dispara |
| 5 | Documentos regenerados que **vuelven a contradecirse** porque las cifras están escritas a mano | Media | Bajo | Una cifra que ningún verificador mira |

## Qué se cambia en el diseño por cada causa

| # | Cambio en el diseño (antes de construir) | Si no se cambia nada, por qué se acepta el riesgo |
|---|---|---|
| 1 | Todo recorte deja un puntero; el auditor busca cada frase recortada en su destino | — |
| 2 | La puerta de arquitectura dice qué hacer sin `archify` (el Mermaid de `radiografiar-codigo.py`) y cómo instalarla | — |
| 3 | El archivo de archivo queda en el repo y el control lo lee; ninguna `M-nnn` desaparece | — |
| 4 | De «Skills que se cargan solas» queda una línea por skill sin descripción visible | — |
| 5 | Las cifras que se puedan, las pone un script o las mira un verificador | — |

## Cómo se va a medir

- **Qué número dice que salió bien:** caracteres de `AGENTS.md` antes y después; MB del template; skills debajo de
  12.000; `verificar-revisiones`, `verificar-skills`, `puerta-skills --verificar` y las pruebas en verde.
- **Con qué se mide:** los verificadores, `du` y la suite.
- **Qué número dice que hay que frenar:** una regla sin destino; un control en rojo.
- **Auditoría independiente:** un auditor por mejora.
