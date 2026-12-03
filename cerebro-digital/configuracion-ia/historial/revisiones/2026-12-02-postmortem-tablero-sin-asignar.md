---
id: 2026-12-02-postmortem-tablero-sin-asignar
tipo: revision
estado: F-Draft
modulo: general
title: "Postmortem: el tablero se asigna en el momento, no Azure por defecto"
description: Qué pasó de verdad con M-077 (tablero sin asignar, asignar-tablero.py y la corrección de CRLF de instanciar.py), contrastado con su premortem.
tags: [revisiones, postmortem, M-077]
mejoras: [M-077]
last_updated: 2026-12-02
author: "equipo"
---

# Postmortem — tablero-sin-asignar

> Contrasta lo que pasó con el [[2026-12-02-premortem-tablero-sin-asignar]]. Sin culpar personas: se buscan causas.

## Qué se planeó y qué pasó

| Mejora | Qué se planeó | Qué pasó (con números) | Estado final en mejoras.md |
|---|---|---|---|
| M-077 | Sin `--tablero`, tablero «sin asignar» en cualquier modo; `bin/asignar-tablero.py` para asignarlo después; reinstanciar con otro tablero frena. Sumada a pedido del dueño: la corrección de CRLF de `instanciar.py` | Construida con prueba primero (7 casos en rojo en el arranque; el script nuevo no existía). Después de la auditoría: `probar-asignar-tablero` 31 de 31, `probar-arrancar-proyecto` 40 de 40, `probar-tablero-local` 62 de 62. Con los 344 `.md` en CRLF, `DEC-003` y `DEC-006` se reescriben y conservan el fin de línea | aplicada 2026-12-02 · auditada (HALLAZGO: 2 altos, 2 medios y 2 bajos, corregidos) |

## Qué se descartó y por qué

- **Restaurar solo los placeholders de Azure al pasar a otro tablero**: habría que adivinar qué texto era placeholder;
  el script frena y explica cómo hacerlo con git.
- **Cambiar el GATE de TABLERO de `AGENTS.md` en este lote**: es una barrera; queda como M-081 para que la decida el dueño.

## Qué salió mal y su causa

| Qué salió mal | Causa (no una persona) | Cómo se evita la próxima |
|---|---|---|
| Un valor placeholder (`{{AZURE_ORG}}`) en `asignar-tablero.py` dejaba `DEC-006` en «azure» con el GATE sin reemplazar: proyecto trabado | El script escribía `DEC-006` antes de reemplazar y validar | Validar todo antes de escribir y escribir la decisión al final (causa 4 del premortem, en otra forma) |
| Un salto de línea en `--azure-org` inyectaba una línea en el GATE, en `instanciar.py` y en `asignar-tablero.py` | La validación sólo hacía `strip()` | Un validador compartido (`validar_dato_tablero()`); el mismo patrón que M-074 en el tablero local |
| `tablero-local.py` escribía con el tablero sin asignar si la carpeta no estaba junto a un `decisiones.md` | El chequeo fallaba abierto | Falla cerrado: mira todos los módulos (causa 1 del premortem, que apareció) |

## Qué se aprendió

- El premortem acertó la causa 1 (escribir igual con «sin asignar»); la auditoría la encontró en un camino que el
  constructor no probó.
- Dos veces en el mismo día (M-074 y M-077) un dato de una persona pudo inyectar una línea en un encabezado: todo dato
  que va a un archivo de reglas o de tarjetas se valida contra saltos de línea.

## Qué queda pendiente

| Pendiente | Mejora | Por qué no entró |
|---|---|---|
| Una línea en el GATE de TABLERO para el tablero sin asignar | M-081 | Es una barrera: la decide el dueño |
| Reglas de tickets de `AGENTS.md` en términos de cualquier tablero (paso 1 del análisis) | B1 | Es una barrera: la decide el dueño |

## Auditorías hechas

| Qué se auditó | Quién (motor, contexto limpio, sólo lectura) | Veredicto | Qué se hizo |
|---|---|---|---|
| M-077: `instanciar.py`, `asignar-tablero.py`, `tablero-local.py`, `arrancar-proyecto.py`, ensayos en copias | Otro agente, contexto limpio, sólo lectura | HALLAZGO: 2 altos, 2 medios y 2 bajos | Corregidos con prueba en rojo primero; el de `AGENTS.md`, a M-081 |
