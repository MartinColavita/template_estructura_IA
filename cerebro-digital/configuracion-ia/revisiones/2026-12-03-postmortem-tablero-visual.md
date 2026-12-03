---
id: 2026-12-03-postmortem-tablero-visual
tipo: revision
estado: F-Draft
modulo: general
title: "Postmortem: tablero visual propio, solo o vinculado"
description: Qué pasó de verdad con M-096, que creció en cuatro pedidos del dueño durante la construcción, contrastado con su premortem.
tags: [revisiones, postmortem, M-096]
mejoras: [M-096]
last_updated: 2026-12-03
author: "equipo"
---

# Postmortem — tablero-visual

> Contrasta lo que pasó con el [[2026-12-03-premortem-tablero-visual]]. Sin culpar personas: se buscan causas.

## Qué se planeó y qué pasó

| Mejora | Qué se planeó | Qué pasó (con números) | Estado final en mejoras.md |
|---|---|---|---|
| M-096 | Una pantalla de tablero, sola sobre el tablero local o vinculada al de `DEC-006` | Se construyó y creció con cuatro pedidos del dueño: apagado solo sin latidos, la tarjeta completa, el estilo de su app con pestaña nueva, y la tarjeta estilo Jira con descripción renderizada y adjuntos. `probar-tablero-visual` 91 casos, `probar-tablero-local` 89; sin datos reales de la app de origen; sólo `127.0.0.1` | aplicada 2026-12-03 · auditada tres veces (HALLAZGO, corregidos) |

## Qué se descartó y por qué

- **Node como la app de origen**: Python stdlib, como todo `bin/`, para escribir a través de `tablero-local.py`.
- **Versionar los adjuntos**: pueden traer datos de personas; quedan fuera de git por defecto.
- **Congelar tarjetas en el tablero local y en modo solo**: la regla vale para Azure en modo equipo; en local, marca
  informativa.

## Qué salió mal y su causa

| Qué salió mal | Causa (no una persona) | Cómo se evita la próxima |
|---|---|---|
| Guardar una descripción con «Á», «Í» o «”» vaciaba la tarjeta entera, con sus comentarios | La entrada estándar en Windows con `python -I` no es UTF-8, y el archivo se abría para escribir antes de armar el texto | Leer siempre como bytes UTF-8 y escribir a un temporal con reemplazo atómico; casos con acentos en las pruebas |
| La pantalla tenía errores que ninguna prueba veía (sólo abría por el título, el árbol no ocultaba el tablero, subrayado punteado) | Las pruebas miran el servidor, no el navegador | El coordinador probó la pantalla real en un navegador antes de subir |
| Subidas simultáneas con el mismo nombre se pisaban | El nombre se elegía y se escribía en dos pasos | Reserva atómica del nombre; el caso concurrente no se pudo ver en rojo en esta máquina |
| El alcance creció cuatro veces sin actualizar la fila ni el premortem | Pedidos del dueño durante la construcción | El auditor lo marcó; la fila y el premortem se actualizaron antes de cerrar |

## Qué se aprendió

- Probar la pantalla en un navegador real encontró tres problemas que 91 casos automáticos no veían.
- Un dato de una persona (la descripción) volvió a ser el punto débil, esta vez por la codificación.

## Qué queda pendiente

| Pendiente | Mejora | Por qué no entró |
|---|---|---|
| GitLab Issues y Jira en el tablero visual | M-096 | Hoy dan SIN DATOS; se suman cuando un proyecto los use |
| Adjuntos en Azure | M-096 | Fuera del alcance; SIN DATOS |

## Auditorías hechas

| Qué se auditó | Quién (motor, contexto limpio, sólo lectura) | Veredicto | Qué se hizo |
|---|---|---|---|
| M-096, primera versión: red, token, barreras, apagado | Otro agente, contexto limpio, sólo lectura | HALLAZGO: 2 medios y 4 bajos | Corregidos |
| M-096, tarjeta completa | Otro agente, contexto limpio, sólo lectura | HALLAZGO: 1 alto, 1 medio y 4 bajos | Corregidos con prueba en rojo primero |
| M-096, estilo, pestaña nueva, render y adjuntos | Otro agente, contexto limpio, sólo lectura | HALLAZGO: 2 medios y 2 bajos | Corregidos |
