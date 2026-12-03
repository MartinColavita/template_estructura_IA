---
id: 2026-12-02-premortem-dependencias-y-tablero
tipo: revision
estado: F-Draft
modulo: general
title: "Premortem: actualización de dependencias del template y saltos de línea en el tablero local"
description: Escrito antes de construir M-072 (Dependabot y Renovate en el propio template) y M-074 (el tablero local rechaza saltos de línea en los campos del encabezado).
tags: [revisiones, premortem, M-072, M-074]
mejoras: [M-072, M-074]
last_updated: 2026-12-02
author: "equipo"
---

# Premortem — dependencias-y-tablero

## Qué se va a hacer

- **Lote:** M-072, M-074.
- **Objetivo, en una frase:** que las acciones y la imagen fijadas por hash del CI del template avisen cuando
  envejecen, y que ningún llamador pueda meter una clave en el encabezado de una tarjeta del tablero local.
- **Cómo se va a construir:** un agente constructor (prueba primero para M-074), en `develop` sin worktree porque son
  dos cambios chicos que no se pisan; lo audita otro agente con contexto limpio y sólo lectura.

## Imaginemos que fracasó: por qué

| # | Causa del fracaso | Probabilidad (alta · media · baja) | Impacto (alto · medio · bajo) | Señal temprana que la delata |
|---|---|---|---|---|
| 1 | La configuración de Dependabot o Renovate tiene una clave inventada o de otra versión y la plataforma la ignora en silencio | Media | Medio | Una clave que no figura en la documentación oficial |
| 2 | Renovate no corre en GitLab sin un runner o una app instalada, y el archivo queda decorativo | Alta | Bajo | El archivo existe pero nadie lo dispara |
| 3 | Las actualizaciones automáticas sacan el pin por hash (pasan a `@v4`) y debilitan la cadena de suministro | Baja | Alto | Un Merge Request propuesto con una etiqueta en vez de un hash |
| 4 | El rechazo de saltos de línea cubre `crear` pero no `editar` ni `tomar`, o deja pasar `\r` | Media | Medio | Una prueba que sólo usa `\n` y sólo `crear` |
| 5 | El rechazo rompe a `gitlab-tablero.py` u otro llamador que hoy pasa texto ya aplanado | Baja | Medio | La suite completa en rojo |
| 6 | Sobregiro: un archivo de configuración que nadie mantiene en un template | Media | Bajo | Ningún documento dice qué hacer con los Merge Requests que llegan |

## Qué se cambia en el diseño por cada causa

| # | Cambio en el diseño (antes de construir) | Si no se cambia nada, por qué se acepta el riesgo |
|---|---|---|
| 1 | El constructor cita la documentación oficial de cada clave; el auditor la verifica | — |
| 2 | El archivo de Renovate se documenta como opcional, con lo que hace falta para que corra; no se promete que corra solo | Se acepta: el template no instala una app por su cuenta |
| 3 | Dependabot mantiene el formato `@<hash> # vX` (lo hace por defecto); Renovate con `pinDigests` | — |
| 4 | La prueba cubre `\n`, `\r` y `\r\n`, en todos los subcomandos que escriben campos del encabezado | — |
| 5 | La suite completa antes de subir | — |
| 6 | Una línea en `despliegue-continuo/references/cadena-de-suministro.md` dice que el template lo aplica a sí mismo y quién revisa los Merge Requests | — |

## Cómo se va a medir

- **Qué número dice que salió bien:** la prueba de `tablero-local` con los casos nuevos en rojo antes y en verde
  después; la suite completa en verde; el CI de GitHub en verde con `.github/dependabot.yml`.
- **Con qué se mide:** `bin/probar-tablero-local.py`, el hook de pre-commit y el CI.
- **Qué número dice que hay que frenar:** cualquier prueba existente en rojo.
- **Auditoría independiente:** el auditor recibe el qué y el porqué de M-072 y M-074 y el diff; devuelve un veredicto
  OK, HALLAZGO o SIN DATOS por cada mejora, con evidencia.
