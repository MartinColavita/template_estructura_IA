---
id: 2026-12-03-postmortem-modern-web-guidance
tipo: revision
estado: F-Draft
modulo: general
title: "Postmortem: Modern Web Guidance para el front"
description: Qué pasó de verdad con M-095, contrastado con su premortem.
tags: [revisiones, postmortem, M-095]
mejoras: [M-095]
last_updated: 2026-12-03
author: "equipo"
---

# Postmortem — modern-web-guidance

> Contrasta lo que pasó con el [[2026-12-03-premortem-modern-web-guidance]]. Sin culpar personas: se buscan causas.

## Qué se planeó y qué pasó

| Mejora | Qué se planeó | Qué pasó (con números) | Estado final en mejoras.md |
|---|---|---|---|
| M-095 | La guía oficial de la plataforma web en el método de front, sin saltear la puerta ni lo que decide el proyecto | Versión 1.0.3 fijada (verificado su `integrity` y el tag), instalada sólo para Claude Code y sólo por nombre; telemetría apagada en la configuración del proyecto; paso en `tdd-stack-front.md` con SIN DATOS sin red o a los 60 s; fila de precedencia; «Navegadores soportados» en `DEC-003`; `legacy-scan` como medición. Pruebas: instalar 21/21, puerta 218/218, arranque 74/74 | aplicada 2026-12-03 · auditada (HALLAZGO: 2 medios y 4 bajos, corregidos) |

## Qué se descartó y por qué

- **Copiar la skill al repo**: la lección de `archify`; se instala a pedido por máquina.
- **Instalarla en todos los agentes**: fuera de Claude Code no hay `skillOverrides` y su descripción le ganaría a
  `desarrollo`; ahí el método la llama por `npx`.

## Qué salió mal y su causa

| Qué salió mal | Causa (no una persona) | Cómo se evita la próxima |
|---|---|---|
| La instalación iba a todos los agentes detectados | El comando heredado de `archify` no nombraba el agente | `-a claude-code`, también para `archify` (causa 1 del premortem) |
| En Windows la instalación real nunca corría (`npx` es `npx.cmd`) | Heredado de `archify`; el `--dry-run` no ejecuta nada | `shutil.which`, con su prueba simulada |
| La telemetría manda a Google el texto de cada búsqueda | Comportamiento del paquete; la primera versión sólo pedía consultas genéricas | Apagada siempre en `.claude/settings.json` y en el método (causa 4) |

## Qué se aprendió

- Un `--dry-run` en verde no prueba la instalación real: hace falta un caso que simule la ejecución.

## Qué queda pendiente

| Pendiente | Mejora | Por qué no entró |
|---|---|---|
| Fijar la versión de `archify` con el tag en la URL | M-084 | El CLI lo admite; queda para otra vuelta |
| Pasar M-095 al proyecto piloto | M-095 | Se hace recién con esto auditado y subido, a pedido del dueño |

## Auditorías hechas

| Qué se auditó | Quién (motor, contexto limpio, sólo lectura) | Veredicto | Qué se hizo |
|---|---|---|---|
| M-095: instalador, puerta, método, precedencia, `DEC-003` y el código del paquete 1.0.3 | Otro agente, contexto limpio, sólo lectura | HALLAZGO: 2 medios y 4 bajos | Corregidos con prueba en rojo primero |
