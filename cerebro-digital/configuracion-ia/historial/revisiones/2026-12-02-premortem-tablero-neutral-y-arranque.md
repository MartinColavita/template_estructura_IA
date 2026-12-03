---
id: 2026-12-02-premortem-tablero-neutral-y-arranque
tipo: revision
estado: F-Draft
modulo: general
title: "Premortem: tablero neutral, arranque con preguntas, archify liviana y suite más rápida"
description: Escrito antes de construir en paralelo M-081 a M-085, aprobadas por el dueño el 2026-12-02 («seguí con todo lo que puedas»).
tags: [revisiones, premortem, M-081, M-082, M-083, M-085]
mejoras: [M-081, M-082, M-083, M-085]
last_updated: 2026-12-02
author: "equipo"
---

# Premortem — tablero-neutral-y-arranque

## Qué se va a hacer

- **Lote:** M-081, M-082, M-083, M-085. (M-084 empezó acá: su constructor midió y no cambió nada, porque sacarla del template toca archivos de los otros tres; pasó al lote siguiente, en serie.)
- **Objetivo, en una frase:** que el template arranque una app nueva sin suponer Azure, sin filas que no aplican, más
  liviano y con una suite que no tarde más de una hora.
- **Cómo se va a construir:** cuatro constructores en paralelo (esfuerzo bajo) con archivos repartidos: tablero
  (M-081 y M-082), arranque (M-083), archify (M-084) y suite (M-085). Cada uno lo audita otro agente (esfuerzo medio).
  Después, en otro lote, compactar y archivar la historia (necesitan que estos terminen).

## Imaginemos que fracasó: por qué

| # | Causa del fracaso | Probabilidad (alta · media · baja) | Impacto (alto · medio · bajo) | Señal temprana que la delata |
|---|---|---|---|---|
| 1 | Al reescribir las barreras de tickets en términos genéricos se **afloja** alguna (deduplicación, confirmación, congelada, nivel, borrado) o se pierde un caso de Azure que sí hacía falta | Media | Alto | Una frase de un GATE que ya no está en ningún lado |
| 2 | Las skills de tickets cambian su descripción y **dejan de dispararse** («cargá esto a Azure») | Media | Medio | La medición de invocación de tickets baja |
| 3 | Las preguntas nuevas del arranque **rompen el modo desatendido** o vuelven a pedir lo que M-077 dejó para después | Media | Medio | `probar-arrancar-proyecto.py` en rojo |
| 4 | Marcar «no aplica» **esconde** algo que sí aplicaba (un GitLab que existe) | Baja | Medio | Una ficha de GitLab marcada «no aplica» con el repo en GitLab |
| 5 | Sacar `archify` del template **rompe** la Puerta (sección arquitectura), los conteos («39 habilidades») o el informe | Alta | Medio | `puerta-skills.py --verificar` o `verificar-skills.py` en rojo |
| 6 | Acelerar la suite **pierde casos** o mutantes (una prueba que ya no prueba lo que probaba) | Media | Alto | Menos casos contados que antes |
| 7 | Cuatro agentes en el mismo árbol **se pisan** (`AGENTS.md`, `COMO-USAR`, pruebas de `bin/`) | Media | Medio | `git diff` con cambios que nadie reporta |

## Qué se cambia en el diseño por cada causa

| # | Cambio en el diseño (antes de construir) | Si no se cambia nada, por qué se acepta el riesgo |
|---|---|---|
| 1 | El auditor compara cada GATE antes y después, frase por frase; lo de Azure se muda a [[tablero-autorizado]], no se borra | — |
| 2 | Se conservan los disparos «cargá esto a Azure» en las descripciones; se mide `--caso tickets` | — |
| 3 | Las preguntas tienen banderas; sin ellas, en modo desatendido, quedan `⚠` como hoy | — |
| 4 | «No aplica» sólo con la respuesta explícita de la persona, nunca inferido | — |
| 5 | Primero se mide qué pesa; se prefiere aliviar (sacar lo que no se usa) a sacarla; si se saca, se ajustan Puerta, conteos e informe en el mismo cambio | — |
| 6 | Se cuentan los casos antes y después por prueba; deben ser iguales o más | — |
| 7 | Archivos repartidos por misión; lo cruzado, a `borrador/integracion-<mejora>.md` | — |

## Cómo se va a medir

- **Qué número dice que salió bien:** GATEs completos (auditor); tickets y vecinas siguen llegando a su puerta; la
  suite tarda la mitad o menos con los mismos casos; el template pesa menos; pruebas en verde.
- **Con qué se mide:** `medir-invocacion.py`, conteo de casos, tiempos, `du`, las pruebas y el hook.
- **Qué número dice que hay que frenar:** un GATE que pierde una condición; menos casos en la suite.
- **Auditoría independiente:** un auditor por mejora.
