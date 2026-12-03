---
id: 2026-12-02-postmortem-arranque-app-nueva
tipo: revision
estado: F-Draft
modulo: general
title: "Postmortem: que una app nueva no se trabe (repo de código, ruteo y arreglos del arranque)"
description: Qué pasó de verdad con M-078, M-079 y M-080, construidas en paralelo junto a M-077, contrastado con su premortem.
tags: [revisiones, postmortem, M-078, M-079, M-080]
mejoras: [M-078, M-079, M-080]
last_updated: 2026-12-02
author: "equipo"
---

# Postmortem — arranque-app-nueva

> Contrasta lo que pasó con el [[2026-12-02-premortem-arranque-app-nueva]]. Sin culpar personas: se buscan causas.

## Qué se planeó y qué pasó

| Mejora | Qué se planeó | Qué pasó (con números) | Estado final en mejoras.md |
|---|---|---|---|
| M-078 | Escribir cómo nace el repo de código de una app nueva | `repo-destino.md` §3.4: `git init` local, commit inicial, remoto que crea una persona, URL contra el destino autorizado, primer push con su «sí» (`DEC-005` no lo cubre), credenciales de la persona. `esqueleto-proyectos.md`: forma de la app, monorepo `⚠` parcial, `infra/<repo-infra>` | aplicada 2026-12-02 · auditada (HALLAZGO: 4 medios y 3 bajos, corregidos) |
| M-079 | Cerrar el ruteo | El orquestador suma las puertas de diseño y modernización y disparos de arquitectura; «qué sigue» en 4 skills; una línea en «Skills que se cargan solas». Arquitectura: de 3 de 6 a 5 de 5; diseño y modernización siguen llegando | aplicada 2026-12-02 · auditada (HALLAZGO: 1 medio y 5 bajos, corregidos) |
| M-080 | Arreglos menores del arranque | Doctor con `infra/` (OK sólo con `.git`), `--como infra` en `adoptar-proyecto.py` y `arrancar-proyecto.py`, ejemplos de `INSTALACION.md` sin HALLAZGO; `probar-doctor-sondas` 44 de 44 | aplicada 2026-12-02 · auditada (HALLAZGO: 1 medio y 2 bajos, corregidos) |

## Qué se descartó y por qué

- **Un script para crear el repo**: alcanzó con una instrucción escrita (causa 6 del premortem).
- **Que `armar-mision.py` soporte el monorepo**: el monorepo queda `⚠` parcial; las Tareas de front se despachan a mano.

## Qué salió mal y su causa

| Qué salió mal | Causa (no una persona) | Cómo se evita la próxima |
|---|---|---|
| Para hacer lugar en `cerebro-orquestador` se perdieron «diseñá la arquitectura» y «revisá este plan de infraestructura», justo los pedidos del problema | Recortar una skill cerca del tope sin comparar antes y después | El auditor compara línea por línea lo recortado (causa 2 del premortem) |
| El primer texto de M-078 dejaba un repo sin commits (no sale un worktree) y un push a `develop` que `DEC-005` no cubre | El camino se escribió sin ensayarlo | La auditoría lo ensayó mentalmente contra `git` y `DEC-005` |
| El doctor daba OK para cualquier carpeta dentro de `infra/` | El constructor probó «hay algo» y no «es un repo» | OK sólo con evidencia (`.git`) |
| `medir-invocacion.py` contaba como corrida una herramienta denegada (`Bash`) | Sólo leía los `tool_use`, no sus resultados | Cruza cada uso con su resultado |
| `desarrollar-asignadas`, `planificar-lote` y `cerebro-orquestador` quedaron a menos de 20 caracteres del aviso de 12.000 | Tres mejoras sumaron líneas a las mismas skills | Propuesta C4 (mover texto a `references/`) |

## Qué se aprendió

- El trabajo en paralelo con archivos repartidos funcionó: lo que cruzaba archivos de otro (`--como infra` en
  `arrancar-proyecto.py`, el puntero a §3.4) quedó en una nota de integración y lo aplicó el coordinador.
- Ninguna de las tres pasó la primera auditoría sin cambios.

## Qué queda pendiente

| Pendiente | Mejora | Por qué no entró |
|---|---|---|
| Que el orquestador derive sin buscar antes: lo hizo en 2 de 5 corridas, aunque llegó | M-079 | Llega igual; vigilar en la próxima medición |
| Preguntar al arrancar la forma de la app, dónde viven los repos y la plataforma de pipeline | A2 | Propuesta aparte |
| Bajar `cerebro-orquestador`, `planificar-lote` y `desarrollar-asignadas` lejos del aviso | C4 | Propuesta aparte |

## Auditorías hechas

| Qué se auditó | Quién (motor, contexto limpio, sólo lectura) | Veredicto | Qué se hizo |
|---|---|---|---|
| M-078: `repo-destino.md` y `esqueleto-proyectos.md` | Otro agente, contexto limpio, sólo lectura | HALLAZGO: 4 medios y 3 bajos | Corregidos |
| M-079: orquestador, 4 skills, `AGENTS.md` y la medición | Otro agente, contexto limpio, sólo lectura | HALLAZGO: 1 medio y 5 bajos | Corregidos y vueltos a medir |
| M-080: doctor, `adoptar-proyecto.py`, `INSTALACION.md` | Otro agente, contexto limpio, sólo lectura | HALLAZGO: 1 medio y 2 bajos | Corregidos |
