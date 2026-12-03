---
id: 2026-12-02-postmortem-tablero-neutral-y-arranque
tipo: revision
estado: F-Draft
modulo: general
title: "Postmortem: tablero neutral, arranque con preguntas y suite más rápida"
description: Qué pasó de verdad con M-081, M-082, M-083 y M-085 (y por qué M-084 pasó al lote siguiente), contrastado con su premortem.
tags: [revisiones, postmortem, M-081, M-082, M-083, M-085]
mejoras: [M-081, M-082, M-083, M-085]
last_updated: 2026-12-02
author: "equipo"
---

# Postmortem — tablero-neutral-y-arranque

> Contrasta lo que pasó con el [[2026-12-02-premortem-tablero-neutral-y-arranque]]. Sin culpar personas: se buscan causas.

## Qué se planeó y qué pasó

| Mejora | Qué se planeó | Qué pasó (con números) | Estado final en mejoras.md |
|---|---|---|---|
| M-081 | Con el tablero sin asignar, no se escribe en ninguno | Una frase en el GATE de TABLERO, más la aclaración de que «sin asignar» cuenta como `DEC-006` en `⚠` para NIVEL y congelada | aplicada 2026-12-02 · auditada (con M-082) |
| M-082 | Barreras de tickets para cualquier tablero | `AGENTS.md` +191 caracteres; cada condición de cada GATE conservada (el auditor las comparó una por una); lo de Azure mudado a `tablero-autorizado.md` con una tabla de conceptos por tablero; `cargar-a-azure` de 12.181 a 11.903 caracteres; tickets llegó a su puerta 2 de 2 | aplicada 2026-12-02 · auditada (HALLAZGO: 1 medio y 7 bajos, corregidos) |
| M-083 | Preguntar forma, repos, pipeline e infra; una sola lista de qué falta | 4 banderas y `--que-falta`; pendientes de 83 a 64 con «GitHub, sólo back»; `probar-arrancar-proyecto` de 41 a 73 casos | aplicada 2026-12-02 · auditada dos veces (corregidos) |
| M-085 | Suite más rápida sin perder casos | `bin/_prueba.py`; 47 pruebas de ~520 s a ~210 s en serie, mismos casos, salida idéntica línea por línea en las 4 comparadas; dos mutaciones detectadas igual que antes | aplicada 2026-12-02 · auditada (HALLAZGO: 1 medio y bajos, corregidos) |

## Qué se descartó y por qué

- **M-084 en este lote**: su constructor midió que más del 99 % de `archify` es código que corre (aliviarla no sirve) y
  que sacarla del template toca unos 15 archivos de los otros tres constructores; pasó al lote siguiente, en serie.
- **Renombrar `cargar-a-azure` e `integracion-azure-mcp/`**: 85 y 38 menciones; alcanzó con que la regla general no los
  presente como si valieran para todos.

## Qué salió mal y su causa

| Qué salió mal | Causa (no una persona) | Cómo se evita la próxima |
|---|---|---|
| `AGENTS.md` quedó hablando de «estado terminal» sin decir cuál es en Azure; un modelo que no cargue la guía podía pedir un «sí» donde van dos | Generalizar el término sin dejar su traducción donde se lee siempre | Toda palabra genérica de una barrera lleva su traducción en la misma barrera o en una línea fija de `AGENTS.md` (causa 1 del premortem) |
| Reinstanciar con respuestas distintas dejaba todo mezclado y salía 0, escondiendo un GitLab real | La reescritura sólo miraba celdas vacías y no comparaba con lo ya escrito | Comparar la respuesta con lo escrito y frenar si contradice (causa 4) |
| Con la salida redirigida en Windows, el freno de GitLab reventaba al imprimir `⚠` y se perdía la instrucción para revertir | Salida en cp1252; la prueba sólo miraba el código de salida | Salida en UTF-8 en los scripts que imprimen instrucciones a tipear; la prueba exige el texto y que no haya traceback |
| La suite nueva perdió el límite de tiempo por caso | El camino en proceso no lo heredaba | Tope de 300 s por caso con volcado del stack |
| Un constructor editó por consola dos tramos grandes, contra la regla de la misión | La misión lo prohibía pero no había un control | Una segunda auditoría corta de esos tramos; la próxima misión lo repite |

## Qué se aprendió

- Por tercera vez en el día, un dato que llega a un archivo de reglas o de decisiones fue el punto débil (saltos de
  línea, placeholders, respuestas contradictorias): hay que validarlo y compararlo antes de escribir.
- La medición vieja de la suite (más de una hora) estaba inflada por la carga de seis agentes; en frío, la causa real
  era lanzar un proceso por caso.

## Qué queda pendiente

| Pendiente | Mejora | Por qué no entró |
|---|---|---|
| Sacar `archify` del template e instalarla a pedido | M-084 | Pasa al lote siguiente, en serie |
| `bin/generar-informe.py` (sección 11) sigue mostrando el camino a mano y el bucle de `probar-*` | M-083 | Archivo de nadie en este lote: va con la limpieza de documentos |
| `tablero/GUIA-FUNCIONAL.html` es una guía de Azure | M-082 | Es un adaptador de Azure: queda, con su nombre |

## Auditorías hechas

| Qué se auditó | Quién (motor, contexto limpio, sólo lectura) | Veredicto | Qué se hizo |
|---|---|---|---|
| M-081 y M-082: barreras de tickets, `tablero-autorizado.md` y skills | Otro agente, contexto limpio, sólo lectura | HALLAZGO: 1 medio y 7 bajos | Corregidos |
| M-083: banderas, `--que-falta` y `COMO-USAR` | Otro agente, contexto limpio, sólo lectura | HALLAZGO: 1 alto, 3 medios y bajos | Corregidos |
| M-083: segunda revisión de las correcciones | Otro agente, contexto limpio, sólo lectura | HALLAZGO: 2 medios y 1 bajo | Corregidos con prueba en rojo primero |
| M-085: `_prueba.py` y 47 pruebas | Otro agente, contexto limpio, sólo lectura | HALLAZGO: 1 medio y bajos | Corregidos |
