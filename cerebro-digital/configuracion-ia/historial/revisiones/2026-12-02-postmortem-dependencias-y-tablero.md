---
id: 2026-12-02-postmortem-dependencias-y-tablero
tipo: revision
estado: F-Draft
modulo: general
title: "Postmortem: actualización de dependencias del template y saltos de línea en el tablero local"
description: Qué pasó de verdad con M-072 (Dependabot y Renovate) y M-074 (el tablero local frena saltos de línea), contrastado con su premortem.
tags: [revisiones, postmortem, M-072, M-074]
mejoras: [M-072, M-074]
last_updated: 2026-12-02
author: "equipo"
---

# Postmortem — dependencias-y-tablero

> Contrasta lo que pasó con el [[2026-12-02-premortem-dependencias-y-tablero]]. Sin culpar personas: se buscan causas.

## Qué se planeó y qué pasó

| Mejora | Qué se planeó | Qué pasó (con números) | Estado final en mejoras.md |
|---|---|---|---|
| M-072 | Dependabot para las acciones de GitHub y Renovate opcional para la imagen de GitLab, sin duplicar propuestas ni sacar el pin | `.github/dependabot.yml` y `renovate.json` (sólo `gitlabci`), y la sección en la guía de cadena de suministro. Todas las claves existen en la documentación oficial (el auditor las chequeó contra el esquema). La auditoría encontró que ninguno de los dos actúa hasta que su archivo llega a `main`, y dos detalles más; corregidos en la guía | aplicada 2026-12-02 · auditada (HALLAZGO: 1 medio y 2 bajos de documentación, corregidos) |
| M-074 | El tablero local frena `\n` y `\r` en todo campo que llega al encabezado, sin escribir nada | Prueba en rojo primero; queda en 62 de 62 casos. Los dos llamadores siguen en verde (9 y 84 casos). La auditoría pidió no juntar los espacios de un comentario y probar que el archivo queda igual; corregido | aplicada 2026-12-02 · auditada (HALLAZGO: 3 bajos, corregidos) |

## Qué se descartó y por qué

- **Que Renovate también maneje las acciones de GitHub**: duplicaría las propuestas de Dependabot; una herramienta
  por ecosistema.
- **Frenar también `\x0b`, `\x85`, ` ` y parecidos**: el script lee el encabezado cortando sólo por `\n` (y el
  modo texto convierte `\r`), así que no inyectan claves; el auditor lo verificó en el lector.

## Qué salió mal y su causa

| Qué salió mal | Causa (no una persona) | Cómo se evita la próxima |
|---|---|---|
| La guía decía que las actualizaciones corrían contra `develop` sin aclarar que se activan recién en `main` | El constructor documentó la rama de destino y no de dónde lee la configuración cada herramienta | El auditor lee la documentación oficial de cada clave (causa 1 del premortem, que apareció como hueco de documentación y no de clave) |
| Al aplicar las correcciones, un reemplazo por consola rompió `bin/tablero-local.py` (las barras invertidas de una regex se convirtieron en saltos reales y un segundo reemplazo pegó en otra línea) | Editar código con escapes por un heredoc de la consola | Las correcciones con escapes se hacen con la herramienta nativa de edición; se restauró desde git y se reaplicó así |
| El constructor terminó sin informe («Espero el resultado.») | La misión pedía correr la suite completa, que tarda; el agente cortó esperándola | La misión del constructor no espera la suite completa: la corre el coordinador al subir |

## Qué se aprendió

- El premortem acertó la causa 4 (cubrir sólo `crear` y sólo `\n`): la prueba nació con los tres saltos y todos los
  subcomandos, y la auditoría sumó lo único que faltaba (que el archivo quede igual).
- La causa 2 (Renovate decorativo) se aceptó y quedó escrita: el archivo es opcional y la guía dice qué hace falta.

## Qué queda pendiente

| Pendiente | Mejora | Por qué no entró |
|---|---|---|
| Que Dependabot y Renovate empiecen a proponer | M-072 | Se activan cuando `develop` se mergea a `main`, que lo decide el dueño |
| Confirmar que Dependabot mantiene el pin por SHA con su comentario `# vX` | M-072 | La documentación oficial no lo dice; se verá en su primera propuesta |

## Auditorías hechas

| Qué se auditó | Quién (motor, contexto limpio, sólo lectura) | Veredicto | Qué se hizo |
|---|---|---|---|
| M-072: `.github/dependabot.yml`, `renovate.json` y la guía | Otro agente, contexto limpio, sólo lectura | HALLAZGO: 1 medio y 2 bajos de documentación | Corregidos |
| M-074: `bin/tablero-local.py` y su prueba | Otro agente, contexto limpio, sólo lectura | HALLAZGO: 3 bajos | Corregidos |
