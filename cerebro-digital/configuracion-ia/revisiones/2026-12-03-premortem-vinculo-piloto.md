---
id: 2026-12-03-premortem-vinculo-piloto
tipo: revision
estado: F-Draft
modulo: general
title: "Premortem: vínculo con el proyecto piloto"
description: Premortem de M-091, la ficha proyectos-piloto.md y bin/leer-piloto.py.
tags: [revisiones, premortem, piloto]
mejoras: [M-091]
last_updated: 2026-12-03
author: "equipo"
---

# Premortem — vínculo con el proyecto piloto

> Se escribe **antes de construir**: «pasaron tres semanas y el lote fracasó: ¿por qué?».
> Método: [[mejorar-ecosistema]] (`references/auditoria-y-revisiones.md`).

## Qué se va a hacer

- **Lote:** M-091.
- **Objetivo, en una frase:** que los hallazgos del ecosistema que anota el agente del piloto vuelvan al `mejoras.md` del template sin perderse.
- **Cómo se va a construir:** prueba primero (`bin/probar-leer-piloto.py`), construye un agente en su worktree, audita otro con contexto limpio.

## Imaginemos que fracasó: por qué

| # | Causa del fracaso | Probabilidad (alta · media · baja) | Impacto (alto · medio · bajo) | Señal temprana que la delata |
|---|---|---|---|---|
| 1 | Quedaron rutas de la máquina del dueño o datos personales en el repo público | media | alto | una ruta absoluta o un nombre de persona en la ficha, el script o la prueba |
| 2 | El script escribe en el piloto (o en el template) | baja | alto | la prueba ve archivos nuevos en la carpeta del piloto |
| 3 | Da OK sin datos cuando el piloto no tiene `mejoras.md` o la ruta no existe | media | alto | un OK con «0 propuestas» sobre una carpeta vacía |
| 4 | Sobregiro: un script cuando alcanzaba la ficha | media | bajo | el script no se corre nunca y la ficha basta |

## Qué se cambia en el diseño por cada causa

| # | Cambio en el diseño (antes de construir) | Si no se cambia nada, por qué se acepta el riesgo |
|---|---|---|
| 1 | La ruta se pasa al correr (`--ruta`); la ficha dice «repo local del dueño» y nada más | — |
| 2 | Sólo lectura; un caso de la prueba verifica que la carpeta del piloto no cambia | — |
| 3 | Ruta inexistente o sin `mejoras.md` → SIN DATOS (2), con su caso en la prueba | — |
| 4 | Script chico, stdlib, que sólo cuenta lo que una persona no debería contar a mano (qué falta traer) | Se acepta: contar a mano «qué ya se trajo» es lo que la regla de `AGENTS.md` pide que haga un script |

## Cómo se va a medir

- **Qué número dice que salió bien:** la prueba en OK (7 casos) y, sobre el piloto Sintel, M-092 y M-093 reconocidas cuando su fila cite el id del piloto («M-003 del piloto», por ejemplo).
- **Con qué se mide:** `bin/probar-leer-piloto.py`.
- **Qué número dice que hay que frenar:** un OK sobre una carpeta sin `mejoras.md`, o un archivo nuevo en el piloto.
- **Auditoría independiente:** recibe el pedido del dueño, la ficha, el script y su prueba; devuelve un veredicto por causa de esta tabla.
