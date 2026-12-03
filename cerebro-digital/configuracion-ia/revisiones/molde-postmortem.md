---
id: molde-postmortem
tipo: plantilla
estado: F-Draft
modulo: general
title: "Molde: postmortem de un lote de mejoras"
description: Se copia como AAAA-MM-DD-postmortem-<tema>.md al cerrar un lote de mejoras del ecosistema; al copiarlo, id, tipo (revision), title y mejoras se completan.
tags: [revisiones, postmortem, molde]
mejoras: [M-nnn]
last_updated: 2026-12-01
author: "equipo"
---

# Postmortem — <tema>

> Se escribe **al cerrar el lote**, con lo que pasó de verdad, no con lo que se planeó. **Sin culpar personas**: se
> buscan causas (una regla que faltaba, una prueba que ayudaba, un dato que no estaba). El tema es el mismo que el de
> su premortem. Todo `<…>` se llena: el que quede, el control lo marca. Método: [[mejorar-ecosistema]] (`references/auditoria-y-revisiones.md`).

## Qué se planeó y qué pasó

| Mejora | Qué se planeó | Qué pasó (con números) | Estado final en mejoras.md |
|---|---|---|---|
| <M-nnn> | <lo del premortem> | <medida antes → después; casos de prueba; mutantes muertos> | <aplicada AAAA-MM-DD · auditada (OK)> |

## Qué se descartó y por qué

- <qué resultado o qué camino se tiró, y la evidencia: «el 98,7 % se descartó porque la prueba le daba la respuesta al modelo»>.

## Qué salió mal y su causa

| Qué salió mal | Causa (no una persona) | Cómo se evita la próxima |
|---|---|---|
| <…> | <…> | <regla, prueba o script; si es un cambio, su M-nnn> |

## Qué se aprendió

- <lo que cambia cómo se trabaja; si vale para siempre, va como propuesta a mejoras.md>.

## Qué queda pendiente

| Pendiente | M-nnn | Por qué no entró |
|---|---|---|
| <…> | <M-nnn> | <…> |

## Auditorías hechas

Una línea por auditoría independiente, con su veredicto (OK · HALLAZGO · SIN DATOS) y qué se hizo con él.

| Qué se auditó | Quién (motor, contexto limpio, sólo lectura) | Veredicto | Qué se hizo |
|---|---|---|---|
| <M-nnn: el script y su prueba> | <otro agente, contexto limpio> | <HALLAZGO: 2 altos> | <corregidos; re-auditado: OK> |
