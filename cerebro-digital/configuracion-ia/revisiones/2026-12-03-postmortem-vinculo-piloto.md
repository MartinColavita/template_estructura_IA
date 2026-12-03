---
id: 2026-12-03-postmortem-vinculo-piloto
tipo: revision
estado: F-Draft
modulo: general
title: "Postmortem: vínculo con el proyecto piloto"
description: Qué pasó de verdad con M-091 (ficha proyectos-piloto.md y bin/leer-piloto.py), contrastado con su premortem.
tags: [revisiones, postmortem, M-091]
mejoras: [M-091]
last_updated: 2026-12-03
author: "equipo"
---

# Postmortem — vinculo-piloto

> Contrasta lo que pasó con el [[2026-12-03-premortem-vinculo-piloto]]. Sin culpar personas: se buscan causas.

## Qué se planeó y qué pasó

| Mejora | Qué se planeó | Qué pasó (con números) | Estado final en mejoras.md |
|---|---|---|---|
| M-091 | Un vínculo para saber si el ecosistema funciona en el primer proyecto real | Ficha `proyectos-piloto.md` y `bin/leer-piloto.py` (10 casos, rojo primero). Contra el piloto real: 90 filas, 90 heredadas, 0 sin traer, OK. Sin datos personales ni rutas de la máquina | aplicada 2026-12-03 · auditada (HALLAZGO: 2 altos, 1 medio y 3 bajos, corregidos) |

## Qué se descartó y por qué

- **Mostrar el estado del piloto (`--que-falta`, `git log`) desde el template**: corría código del piloto y no
  cambiaba el veredicto; el estado se ve corriendo `--que-falta` en el piloto.

## Qué salió mal y su causa

| Qué salió mal | Causa (no una persona) | Cómo se evita la próxima |
|---|---|---|
| El worktree del constructor salió de `main` en vez de `develop` | El aislamiento por worktree de la herramienta toma la rama por defecto; ya había pasado en el lote M-057 | El coordinador crea el worktree desde la base aprobada y se lo pasa al constructor; el constructor verifica la base antes de empezar (lo hizo y frenó) |
| Contra el piloto real, todo lo que listaba eran falsos positivos | El piloto hereda `mejoras.md` y el historial del template; la prueba usaba carpetas armadas a mano, sin herencia | Probar contra el piloto real antes de dar por hecho; propuesta M-094 (el proyecto arranca sin la historia del template) |
| Daba OK con un `mejoras.md` vacío | El caso sin filas no estaba en la prueba (causa 3 del premortem) | SIN DATOS sin tabla o sin filas |
| El constructor editó por consola dos veces | La regla estaba en la misión, sin control | El coordinador verificó la integridad de esos archivos (sintaxis y caracteres de control) antes de integrar |

## Qué se aprendió

- El primer contacto con un proyecto real encontró, en minutos, tres cosas que dos días de auditorías sobre el
  template no veían: el margen de tamaño de las skills (M-092), `documentos/` fuera de los worktrees (M-093) y la
  historia heredada (M-094).

## Qué queda pendiente

| Pendiente | Mejora | Por qué no entró |
|---|---|---|
| Margen de tamaño de las skills tras instanciar | M-092 | Propuesta nueva del piloto |
| `documentos/` en los worktrees | M-093 | Propuesta nueva del piloto |
| Proyecto nuevo sin la historia del template | M-094 | Propuesta nueva del piloto |

## Auditorías hechas

| Qué se auditó | Quién (motor, contexto limpio, sólo lectura) | Veredicto | Qué se hizo |
|---|---|---|---|
| M-091: ficha y `bin/leer-piloto.py`, también contra el piloto real | Otro agente, contexto limpio, sólo lectura | HALLAZGO: 2 altos, 1 medio y 3 bajos | Corregidos con prueba en rojo primero |
