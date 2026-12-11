---
id: 2026-12-04-premortem-tablero-proyectos
tipo: revision
estado: F-Draft
modulo: general
title: "Premortem: proyectos con color en el tablero"
description: Escrito antes de construir M-103, aprobada por el dueño el 2026-12-04.
tags: [revisiones, premortem, M-103]
mejoras: [M-103]
last_updated: 2026-12-04
author: "equipo"
---

# Premortem — tablero-proyectos

## Qué se va a hacer

- **Lote:** M-103.
- **Objetivo, en una frase:** que un tablero agrupe tarjetas de varios proyectos y se distinga cada uno por su color,
  sin abrir ningún camino nuevo que saltee las barreras.
- **Cómo se va a construir:** un constructor (esfuerzo bajo), prueba primero; lo audita otro agente (esfuerzo medio).

## Imaginemos que fracasó: por qué

| # | Causa del fracaso | Probabilidad (alta · media · baja) | Impacto (alto · medio · bajo) | Señal temprana que la delata |
|---|---|---|---|---|
| 1 | Cambiar el proyecto de una tarjeta **saltea una barrera** (congelada en modo equipo, tablero sin asignar, vaciar sin confirmación) | Media | Alto | `editar --campo proyecto` sin los chequeos de los otros campos |
| 2 | Un nombre o un color de proyecto **inyecta código** en la pantalla o en la foto (CSS o HTML) | Media | Alto | Un color tomado tal cual en un `style` |
| 3 | **Sacar o renombrar un proyecto** deja tarjetas apuntando a uno que no existe | Media | Medio | Tarjetas sin color ni filtro |
| 4 | Un color **ilegible** en uno de los dos temas | Media | Medio | Contraste pobre en una captura |
| 5 | Se repiten los huecos de M-100 (espacios al borde, mayúsculas, Unicode parecido, carreras de escritura) | Media | Medio | Nombres comparados exactos en un lugar y normalizados en otro |

## Qué se cambia en el diseño por cada causa

| # | Cambio en el diseño (antes de construir) | Si no se cambia nada, por qué se acepta el riesgo |
|---|---|---|
| 1 | `proyecto` pasa por las mismas barreras que el resto de los campos | — |
| 2 | El color sale de una paleta fija por nombre (nunca un valor libre); el nombre va por texto, nunca HTML | — |
| 3 | Sacar con tarjetas exige adónde moverlas y confirmación con ANTES y DESPUÉS; renombrar mueve las tarjetas en el mismo paso, bajo el candado de M-100 | — |
| 4 | La paleta trae su valor para cada tema; captura en los dos | — |
| 5 | Se reutiliza la validación y la normalización de nombres de columna de M-100 | — |

## Alcance ampliado de M-103 (agregado después de construir)

> Estas filas **no** se escribieron antes de construir: el premortem original cubría sólo `proyecto`, y M-103 sumó
> «quién lo hace» (`ejecuta`) y los tableros vinculados de sólo lectura. Se agregan a partir de la auditoría, para
> que el alcance del premortem coincida con el del lote; no valen como premortem previo.

| # | Causa del fracaso | Probabilidad | Impacto | Cambio en el diseño o por qué se acepta |
|---|---|---|---|---|
| 6 | `ejecuta` se vende como barrera («el agente no puede tomar lo de una persona») cuando el script no sabe quién lo invoca | Alta | Alto | `ejecuta` es sólo una etiqueta para filtrar; la separación es convención de las skills y la barrera real queda abierta en M-104. El script no frena por `ejecuta` ni lee `TABLERO_MISION_EJECUTOR` |
| 7 | Un control a medias (`--como` obligatorio) cambia la interfaz de `tomar` para todos y rompe los flujos documentados (`DEC-005`, la pantalla) | Media | Medio | `--como` se acepta por compatibilidad y no tiene efecto; `tomar` queda como antes |
| 8 | Un tablero vinculado con una ruta de red, un symlink o un junction hace que leer toque la red o salga del módulo | Media | Alto | Rutas de red y puntos de reanálisis rechazados al agregar y SIN DATOS al leer, sin tocar la red |
| 9 | Leer otro backlog sin tope cuelga la pantalla o la deja escribir en el otro | Media | Medio | Sólo lectura, nunca escribe en el otro; topes por vinculado y por pedido; SIN DATOS si se pasan |

## Cómo se va a medir

- **Qué número dice que salió bien:** las pruebas del tablero en verde con los casos de cada causa en rojo primero;
  captura en un navegador real en los dos temas.
- **Con qué se mide:** las pruebas de `bin/` y el navegador.
- **Qué número dice que hay que frenar:** una escritura que saltea una barrera por el campo nuevo.
- **Auditoría independiente:** otro agente, con el qué y el porqué.
