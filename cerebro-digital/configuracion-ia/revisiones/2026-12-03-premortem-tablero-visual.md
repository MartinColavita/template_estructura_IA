---
id: 2026-12-03-premortem-tablero-visual
tipo: revision
estado: F-Draft
modulo: general
title: "Premortem: tablero visual propio, solo o vinculado"
description: Escrito antes de construir M-096, aprobada por el dueño el 2026-12-03.
tags: [revisiones, premortem, M-096]
mejoras: [M-096]
last_updated: 2026-12-03
author: "equipo"
---

# Premortem — tablero-visual

## Qué se va a hacer

- **Lote:** M-096.
- **Objetivo, en una frase:** una pantalla de tablero que funciona sola sobre el tablero local y se vincula al tablero
  de `DEC-006` sin saltear ninguna barrera.
- **Cómo se va a construir:** un constructor (esfuerzo bajo), prueba primero; lo audita otro agente (esfuerzo medio).

## Imaginemos que fracasó: por qué

| # | Causa del fracaso | Probabilidad (alta · media · baja) | Impacto (alto · medio · bajo) | Señal temprana que la delata |
|---|---|---|---|---|
| 1 | Se cuelan **datos reales** de la app de origen (org, proyecto, equipo) en el repo público | Media | Alto | Un nombre de org o proyecto real en el diff |
| 2 | La pantalla **escribe salteando barreras**: cierra con un gesto, mueve una tarjeta congelada, escribe con el tablero sin asignar, escribe fuera del destino autorizado | Media | Alto | Un movimiento sin confirmación, o un pedido a una org que no sale de `tablero-autorizado.md` |
| 3 | El servidor **atiende fuera de la máquina** o el token llega al navegador | Baja | Alto | Escucha en `0.0.0.0`; el token en una respuesta |
| 4 | Una página de otro sitio **manda pedidos** al servidor local (CSRF, DNS rebinding) | Media | Alto | Sin control de `Host` y `Origin` |
| 5 | Duplica la lógica del tablero local en vez de usar `tablero-local.py`, y las dos divergen | Media | Medio | Escrituras a los archivos sin pasar por el script |
| 6 | **Sobregiro**: un framework o dependencias | Baja | Medio | Un `package.json` o un `pip install` |
| 7 | (Sumada con el alcance nuevo: descripción renderizada y adjuntos.) El render **ejecuta código** de una descripción, o un adjunto **lee o escribe fuera** de su carpeta | Media | Alto | `innerHTML` con texto del usuario; un nombre de adjunto con `..` |
| 8 | (Ídem.) Una captura adjunta con **datos de personas** termina versionada | Media | Alto | Binarios en `backlog/adjuntos/` en un commit |

## Qué se cambia en el diseño por cada causa

| # | Cambio en el diseño (antes de construir) | Si no se cambia nada, por qué se acepta el riesgo |
|---|---|---|
| 1 | El destino sale de `tablero-autorizado.md`; grep de valores reales antes de entregar | — |
| 2 | Estado terminal con confirmación; congelada sólo comentario; sin asignar sólo lectura; destino exacto | — |
| 3 | Sólo `127.0.0.1`; el token sólo en el servidor | — |
| 4 | Control de `Host` y `Origin` y `Content-Type` JSON en las escrituras, como la app de origen | — |
| 5 | Toda escritura local pasa por `tablero-local.py` | — |
| 6 | Python stdlib y una página sin dependencias | — |
| 7 | Render propio sin `innerHTML`, enlaces e imágenes con lista blanca; adjuntos validados por su contenido, nombre saneado, servidos sólo desde su carpeta | — |
| 8 | Aviso de PHI al adjuntar; los adjuntos no se versionan por defecto | — |

## Cómo se va a medir

- **Qué número dice que salió bien:** su prueba en verde con los casos de barrera en rojo primero; ningún dato real en el
  diff; `verificar-skills`, `verificar-revisiones` y el control de mapa en verde.
- **Con qué se mide:** las pruebas de `bin/` y grep.
- **Qué número dice que hay que frenar:** una escritura que saltea una barrera.
- **Auditoría independiente:** otro agente, con el qué y el porqué.
