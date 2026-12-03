---
id: 2026-12-01-premortem-lote-m057
tipo: revision
estado: F-Draft
modulo: general
title: "Premortem: lote M-057 (fase 2 de cada función) y núcleo de revisiones"
description: Escrito antes de lanzar los seis agentes en paralelo; ocho causas posibles de fracaso, cada una con lo que se cambió en el diseño.
tags: [revisiones, premortem, M-057, M-075]
mejoras: [M-057, M-075]
last_updated: 2026-12-01
author: "equipo"
---

# Premortem — lote-m057

> Lote: M-057 (fase 2 de cada función: diez scripts) y M-075 (el núcleo de auditoría, premortem y postmortem).

**Qué se va a hacer.** Nueve scripts de medición (DORA; parches, respaldos y alertas; ASVS y amenazas; OpenSCAP;
cluster y cuenta de nube; GitLab como tablero y como código) y la regla del núcleo de auditoría, premortem y
postmortem. Seis agentes en paralelo, cada uno en su worktree; cada resultado lo audita otro agente con contexto
limpio antes de integrarse a `develop`.

## Imaginemos que fracasó: por qué

| # | Causa | Probabilidad | Impacto | Qué se cambia ya |
|---|---|---|---|---|
| 1 | Los scripts dan **OK sin datos**: con el template vacío o un export incompleto, informan «todo bien» | Media | Alto: un control que miente es peor que ninguno | La auditoría de cada uno busca explícitamente «OK sin datos»; el caso «template recién clonado → SIN DATOS» es obligatorio |
| 2 | **Formatos inventados** que nadie produce: el script lee un JSON que ninguna herramienta real exporta | Alta | Medio: el script queda decorativo | Cada formato se documenta con el comando exacto que lo produce; el auditor verifica que ese comando exista |
| 3 | **Conflictos al integrar**: seis ramas tocan lo mismo (README de `bin/`, puertas, lector compartido) | Media | Medio | Nadie toca archivos compartidos: cada agente deja su integración en `borrador/integracion-*.md` y la aplica el coordinador, de a una |
| 4 | **Ramas viejas**: los worktrees salen de `a462e78`, antes del commit de `vista-arquitectura.py` y del arreglo del lector de tablas | Alta | Bajo | Rebase de cada rama sobre `develop` al integrar, y la suite completa después de cada una |
| 5 | Un script **cruza una barrera**: se conecta a un servidor, llama una API o escribe en GitLab o el tablero | Baja | Alto | Las misiones lo prohíben; el auditor lo busca en el código (`socket`, `urllib`, `subprocess` con red) |
| 6 | **Sobregiro**: nueve scripts que nadie va a usar en un template | Media | Medio | El postmortem mide cuáles quedaron nombrados en una puerta y con su comando; los que no, se proponen sacar |
| 7 | La regla del núcleo **infla `AGENTS.md`** o se repite con la regla 8 y `DEC-005` | Media | Medio | El auditor compara el texto nuevo con lo existente y mide el tamaño |
| 8 | El control `verificar-revisiones.py` **exige el pasado** y frena todo | Baja | Medio | Fecha de corte (2026-12-01): lo anterior no se exige |

## Cómo se va a medir
- Cada script: su prueba, mutantes y el caso del template vacío en SIN DATOS.
- Cada integración: la suite completa en verde y el CI.
- El postmortem: cuántas auditorías encontraron algo real, cuántas causas de esta tabla pasaron de verdad.
