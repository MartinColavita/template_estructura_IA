---
id: 2026-12-03-premortem-modern-web-guidance
tipo: revision
estado: F-Draft
modulo: general
title: "Premortem: Modern Web Guidance para el front"
description: Escrito antes de construir M-095, aprobada por el dueño el 2026-12-03; después se pasa al proyecto piloto.
tags: [revisiones, premortem, M-095]
mejoras: [M-095]
last_updated: 2026-12-03
author: "equipo"
---

# Premortem — modern-web-guidance

## Qué se va a hacer

- **Lote:** M-095.
- **Objetivo, en una frase:** que el agente que escribe el front consulte la guía oficial de la plataforma web antes de
  escribir, sin saltear la puerta `desarrollo` ni lo que decide el proyecto.
- **Cómo se va a construir:** un constructor (esfuerzo bajo), prueba primero en el instalador; lo audita otro agente
  (esfuerzo medio). Recién auditado y subido, se pasa al piloto.

## Imaginemos que fracasó: por qué

| # | Causa del fracaso | Probabilidad (alta · media · baja) | Impacto (alto · medio · bajo) | Señal temprana que la delata |
|---|---|---|---|---|
| 1 | Su descripción («MANDATORY: Execute FIRST») **le gana a la puerta** `desarrollo` y el agente salta el método | Alta | Alto | La skill aparece con descripción en el listado |
| 2 | La guía **pisa una decisión del proyecto** (stack, librería de componentes, navegadores) | Media | Medio | Ninguna fila de precedencia que diga quién gana |
| 3 | **Versión sin fijar** (`@latest`): cambia sola y nadie se entera (G5) | Alta | Medio | El comando de instalación sin versión |
| 4 | Las búsquedas **mandan datos del proyecto** afuera | Media | Alto | Consultas con nombres del dominio |
| 5 | **Sin red o sin Node 22**, el front se traba | Media | Medio | Un paso del método que no tiene salida «sin datos» |
| 6 | **Sobregiro**: otra copia pesada en el repo, como pasó con `archify` | Baja | Medio | Archivos de la skill versionados |

## Qué se cambia en el diseño por cada causa

| # | Cambio en el diseño (antes de construir) | Si no se cambia nada, por qué se acepta el riesgo |
|---|---|---|
| 1 | Sólo por nombre en `skillOverrides` (como las asignadas de la Puerta); la llama `desarrollo` desde su guía de front | — |
| 2 | Fila en la tabla de precedencia (G3): Cerebro y `DEC-003` > la guía > el modelo | — |
| 3 | Versión fijada en el comando y en `DEPENDENCIAS-EXTERNAS.md`, con cómo detectar la deriva | — |
| 4 | Verificar qué sale de la máquina; las consultas, sólo términos genéricos de la plataforma | — |
| 5 | Sin red, SIN DATOS y se sigue con el método | — |
| 6 | No se copia al repo: instalación a pedido por máquina | — |

## Cómo se va a medir

- **Qué número dice que salió bien:** la Puerta sin problemas y la skill sólo por nombre; `instalar.py --con-modern-web
  --dry-run` con su prueba en verde; `verificar-skills` en verde.
- **Con qué se mide:** las pruebas de `bin/`, `puerta-skills.py --verificar`, `verificar-skills.py`.
- **Qué número dice que hay que frenar:** la descripción visible en el listado; datos del proyecto en una consulta.
- **Auditoría independiente:** otro agente, con el qué y el porqué.
