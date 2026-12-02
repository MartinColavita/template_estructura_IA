---
id: 2026-12-02-premortem-barreras-gitlab
tipo: revision
estado: F-Draft
modulo: general
title: "Premortem: infra/ en el GATE de GITLAB y GitLab Issues en el GATE de TABLERO"
description: Escrito antes de construir M-070 y M-071, dos cambios de barrera en AGENTS.md aprobados por el dueño el 2026-12-02.
tags: [revisiones, premortem, M-070, M-071]
mejoras: [M-070, M-071]
last_updated: 2026-12-02
author: "equipo"
---

# Premortem — barreras-gitlab

## Qué se va a hacer

- **Lote:** M-070, M-071.
- **Objetivo, en una frase:** que las barreras de `AGENTS.md`, que valen aunque no se cargue ninguna skill, nombren
  el repositorio de infraestructura (`infra/`) y GitLab Issues como tablero, igual que ya lo hacen los scripts y las
  guías.
- **Cómo se va a construir:** un agente constructor (esfuerzo bajo) cambia `AGENTS.md`, las copias de la barrera en
  skills y guías, y `bin/instanciar.py --tablero gitlab` con prueba primero; lo audita otro agente con contexto limpio
  y sólo lectura (esfuerzo medio). Aprobado por el dueño («dale, seguí con M-070 y M-071», 2026-12-02).

## Imaginemos que fracasó: por qué

| # | Causa del fracaso | Probabilidad (alta · media · baja) | Impacto (alto · medio · bajo) | Señal temprana que la delata |
|---|---|---|---|---|
| 1 | La barrera se **afloja** sin querer: «el `origin` de `infra/`» deja leer cualquier repositorio que alguien clone ahí, o GitLab Issues habilita escribir fuera del destino | Media | Alto | Una frase nueva sin la palabra «autorizado» o sin la condición de la Tarea |
| 2 | `AGENTS.md` dice una cosa y la skill `gestion-de-gitlab`, `tablero-autorizado.md` o `auditar-gitlab.py` otra | Alta | Medio | Un grep de la frase vieja que sigue apareciendo |
| 3 | `instanciar.py --tablero gitlab` crece más que el beneficio (sobregiro) o rompe el modo `local`/`azure` | Media | Medio | Más de unas decenas de líneas, o una prueba existente en rojo |
| 4 | `AGENTS.md` crece y empuja otras reglas fuera de lo que el modelo lee con atención | Baja | Medio | Más de dos líneas netas |
| 5 | La sustitución de `DEC-006` al instanciar deja de encontrar el texto que reemplaza | Media | Medio | `instanciar.py --dry-run` sin el cambio esperado |

## Qué se cambia en el diseño por cada causa

| # | Cambio en el diseño (antes de construir) | Si no se cambia nada, por qué se acepta el riesgo |
|---|---|---|
| 1 | El texto nuevo sólo **suma** destinos de lectura o de tablero, atados a lo que ya está autorizado (la Tarea, el destino de `arquitectura/gitlab.md`); el auditor compara antes y después frase por frase | — |
| 2 | El constructor busca cada copia de las dos barreras y las alinea en el mismo cambio | — |
| 3 | Si `--tablero gitlab` pasa de un cambio chico, se frena y se informa en vez de construirlo | — |
| 4 | Se mide el tamaño de `AGENTS.md` antes y después | — |
| 5 | Prueba primero en `bin/probar-instanciar.py` (o el que corresponda) con `--tablero gitlab` | — |

## Cómo se va a medir

- **Qué número dice que salió bien:** cero copias de la frase vieja; la prueba de `instanciar` con el caso nuevo en
  rojo antes y en verde después; la suite completa y el CI en verde.
- **Con qué se mide:** grep, las pruebas de `bin/` y el hook de pre-commit.
- **Qué número dice que hay que frenar:** una barrera que deja hacer algo que antes no dejaba.
- **Auditoría independiente:** el auditor recibe el qué y el porqué de M-070 y M-071 y el diff; devuelve OK,
  HALLAZGO o SIN DATOS por mejora, con foco en si alguna barrera se aflojó.
