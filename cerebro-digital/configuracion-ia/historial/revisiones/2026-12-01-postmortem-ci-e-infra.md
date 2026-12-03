---
id: 2026-12-01-postmortem-ci-e-infra
tipo: revision
estado: F-Draft
modulo: general
title: "Postmortem: CI del template e infra/ (M-058 y M-059)"
description: Dos mejoras aplicadas el 2026-12-01 sin premortem, antes de que existiera la regla 8.1; se dejan escritas con sus auditorías.
tags: [revisiones, postmortem, M-058, M-059]
mejoras: [M-058, M-059]
last_updated: 2026-12-01
author: "equipo"
---

# Postmortem — ci-e-infra

> Este lote **no empezó con un premortem**: se trabajó el mismo día en que se escribió la regla 8.1. Lo que sigue
> es lo que pasó, sin culpar personas.

## Qué se planeó y qué pasó

| Mejora | Qué se planeó | Qué pasó (con números) | Estado final en mejoras.md |
|---|---|---|---|
| M-058 | Endurecer el CI del propio template | Subido (50276db) **antes** de auditarse: sólo se había corrido el verificador de pipelines, que dio OK en P1 a P8. La auditoría se hizo después: aprobado, con cuatro observaciones bajas, aplicadas en bca5cab. El CI de GitHub corrió en verde con el cambio | aplicada 2026-12-01 · auditada (OK) |
| M-059 | Carpeta `infra/` para el repo de infraestructura y ficha de vista C4 | Revisión independiente antes de subir: un comando de `auditar-iac.py` mal escrito, una promesa que chocaba con el GATE de INFRAESTRUCTURA y el método de arquitectura sin actualizar; corregidos y subidos (a462e78). Dejó la propuesta M-070 | aplicada 2026-12-01 · revisión independiente (HALLAZGO, corregidos) |

## Qué se descartó y por qué

- Escribir «auditada» en M-058 porque el verificador de pipelines daba OK: un script del propio template no es una
  auditoría independiente. Se auditó antes de escribirlo.

## Qué salió mal y su causa

| Qué salió mal | Causa (no una persona) | Cómo se evita la próxima |
|---|---|---|
| M-058 se subió sin auditoría independiente | La regla todavía no existía; el verificador daba OK y se tomó como suficiente | Regla 8.1 (M-075): ninguna mejora se da por hecha sin auditoría |

## Qué se aprendió

- Un verificador en verde dice que se cumplen los chequeos que él conoce; la auditoría encontró lo que el
  verificador no mira (cómo se actualiza el digest, la cancelación que depende de una opción del proyecto).

## Qué queda pendiente

| Pendiente | Mejora | Por qué no entró |
|---|---|---|
| Dependabot y Renovate en el propio template | M-072 | Salió de la auditoría de M-058; es una propuesta nueva |
| Sumar `infra/` al GATE de GITLAB | M-070 | Es una barrera: la decide el dueño |

## Auditorías hechas

| Qué se auditó | Quién (motor, contexto limpio, sólo lectura) | Veredicto | Qué se hizo |
|---|---|---|---|
| M-058: el CI del template | Otro agente, contexto limpio | OK, con observaciones bajas | Aplicadas |
| M-059: `infra/` y la vista C4 | Otro agente, contexto limpio | HALLAZGO: medios | Corregidos |
