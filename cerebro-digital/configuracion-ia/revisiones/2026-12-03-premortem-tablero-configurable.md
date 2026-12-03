---
id: 2026-12-03-premortem-tablero-configurable
tipo: revision
estado: F-Draft
modulo: general
title: "Premortem: columnas propias, estado Bloqueado, nombre y logo del tablero"
description: Escrito antes de construir M-100, aprobada por el dueño el 2026-12-03.
tags: [revisiones, premortem, M-100]
mejoras: [M-100]
last_updated: 2026-12-03
author: "equipo"
---

# Premortem — tablero-configurable

## Qué se va a hacer

- **Lote:** M-100.
- **Objetivo, en una frase:** que cada proyecto configure las columnas de su tablero local (con «Bloqueado» de
  fábrica), su nombre y su logo, sin que una columna nueva saltee una barrera.
- **Cómo se va a construir:** un constructor (esfuerzo bajo), prueba primero; lo audita otro agente (esfuerzo medio).

## Imaginemos que fracasó: por qué

| # | Causa del fracaso | Probabilidad (alta · media · baja) | Impacto (alto · medio · bajo) | Señal temprana que la delata |
|---|---|---|---|---|
| 1 | Un estado nuevo **terminal o de eliminado no pide confirmación**, porque las barreras miran nombres fijos (`Closed`, `Resolved`, `Removed`) | Alta | Alto | Un `if estado in ('Closed', …)` que sigue en el código |
| 2 | **Sacar o renombrar una columna deja tarjetas huérfanas** en un estado que ya no existe | Media | Alto | Una tarjeta que no aparece en ninguna columna |
| 3 | La configuración **rompe el pase a Azure** (`cargar-a-azure`, `sincronizar-backlog`): un estado propio no tiene equivalente | Media | Alto | Un estado local mandado tal cual a Azure |
| 4 | El **logo ejecuta código** (SVG con script) o es otra cosa disfrazada de imagen, o trae la foto de una persona | Media | Alto | Un SVG aceptado; un archivo validado sólo por la extensión |
| 5 | Con el tablero **vinculado**, la pantalla deja cambiar los estados de la plataforma | Baja | Alto | Un botón de configuración activo en modo Azure |
| 6 | Un archivo de configuración roto **deja el tablero sin columnas** o tira la página | Media | Medio | Un JSON mal formado que no cae a los estados por defecto |
| 7 | Un proyecto con tarjetas viejas pierde sus estados al prender la configuración | Media | Medio | Tarjetas en `Active` que desaparecen |

## Qué se cambia en el diseño por cada causa

| # | Cambio en el diseño (antes de construir) | Si no se cambia nada, por qué se acepta el riesgo |
|---|---|---|
| 1 | Cada estado tiene su grupo (inicial, en curso, terminal, eliminado) y **toda** barrera mira el grupo; prueba por cada barrera con un estado terminal de nombre nuevo | — |
| 2 | Sacar o renombrar una columna con tarjetas pide adónde moverlas y confirmación con ANTES y DESPUÉS; renombrar mueve las tarjetas en el mismo paso | — |
| 3 | El grupo es el equivalente para Azure (inicial → `New`, en curso → `Active`, terminal → `Closed`, eliminado → `Removed`); el pase usa el grupo | — |
| 4 | Sólo PNG, JPEG o WebP, validados por su contenido, hasta 1 MB; nada de SVG; aviso de no subir fotos de personas | — |
| 5 | Con el tablero vinculado, la configuración de columnas es de sólo lectura; nombre y logo, sí | — |
| 6 | Sin archivo o con uno roto: los cinco estados de siempre, con aviso | — |
| 7 | Los cinco estados de siempre quedan como base y no se pueden sacar mientras tengan tarjetas | — |

## Cómo se va a medir

- **Qué número dice que salió bien:** las pruebas de `tablero-local` y del tablero visual en verde, con los casos de
  cada causa en rojo primero; captura en un navegador real.
- **Con qué se mide:** las pruebas de `bin/` y el navegador.
- **Qué número dice que hay que frenar:** un estado terminal nuevo que cierra sin confirmación.
- **Auditoría independiente:** otro agente, con el qué y el porqué.
