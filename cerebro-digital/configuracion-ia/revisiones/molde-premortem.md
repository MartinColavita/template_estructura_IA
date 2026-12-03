---
id: molde-premortem
tipo: plantilla
estado: F-Draft
modulo: general
title: "Molde: premortem de un lote de mejoras"
description: Se copia como AAAA-MM-DD-premortem-<tema>.md antes de construir un lote de mejoras del ecosistema; al copiarlo, id, tipo (revision), title y mejoras se completan.
tags: [revisiones, premortem, molde]
mejoras: [M-nnn]
last_updated: 2026-12-01
author: "equipo"
---

# Premortem — <tema>

> Se escribe **antes de construir**. La pregunta no es «¿qué podría salir mal?» (invita a tranquilizarse) sino
> **«pasaron tres semanas y el lote fracasó: ¿por qué?»**, que obliga a contar la historia del fracaso. Lo escribe
> quien coordina; conviene que otro agente, con contexto limpio, sume causas sin leer las ya escritas.
> Método: [[mejorar-ecosistema]] (`references/auditoria-y-revisiones.md`).

## Qué se va a hacer

- **Lote:** <M-nnn, M-nnn> (las mismas del frontmatter).
- **Objetivo, en una frase:** <qué cambia en cómo trabajan los agentes>.
- **Cómo se va a construir:** <prueba primero, quién construye, quién audita>.

## Imaginemos que fracasó: por qué

| # | Causa del fracaso | Probabilidad (alta · media · baja) | Impacto (alto · medio · bajo) | Señal temprana que la delata |
|---|---|---|---|---|
| 1 | <la prueba ayuda al modelo y el número sale inflado> | <media> | <alto> | <un resultado demasiado bueno> |
| 2 | <…> | <…> | <…> | <…> |

## Qué se cambia en el diseño por cada causa

| # | Cambio en el diseño (antes de construir) | Si no se cambia nada, por qué se acepta el riesgo |
|---|---|---|
| 1 | <la prueba no le dice al modelo qué se mide> | <—> |
| 2 | <…> | <…> |

## Cómo se va a medir

- **Qué número dice que salió bien:** <medida, con su línea de base>.
- **Con qué se mide:** <script de `bin/` o prueba; un número que cuenta el modelo no vale>.
- **Qué número dice que hay que frenar:** <umbral>.
- **Auditoría independiente:** <qué va a recibir el auditor y qué tiene que devolver>.
