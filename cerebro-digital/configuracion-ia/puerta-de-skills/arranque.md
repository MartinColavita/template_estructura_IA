---
id: puerta-arranque
tipo: reporte
estado: F-Draft
modulo: general
title: "Tokens del arranque: lo que el proyecto carga en cada sesión de Claude Code"
description: Corridas de bin/medir-arranque.py; cuántos tokens pone el proyecto al abrir una sesión (proyecto menos carpeta vacía), para decidir con números qué se achica y para controlar que no vuelva a crecer.
tags: [puerta-de-skills, tokens, arranque, medicion]
last_updated: 2026-12-11
author: "equipo"
---

# Tokens del arranque

Lo que el proyecto carga al abrir una sesión (`CLAUDE.md` y lo que importa, el listado de skills y de agentes, lo que
imprimen los hooks de inicio) se paga **en todas las sesiones**. `python -I bin/medir-arranque.py --repetir 3
--registrar --nota "<qué cambió>"` lo mide con el modelo real: un `claude -p` corto en la raíz y otro en una carpeta
vacía; **lo del proyecto** es la diferencia (mediana de las corridas). La carpeta vacía es Claude Code mismo más lo de
la máquina (plugins, conectores, memoria del usuario): no depende del proyecto y cambia de una máquina a otra, por eso
se compara siempre «lo del proyecto», medido en la misma máquina antes y después de un cambio.

**Cómo se lee.** Un número que baja no alcanza: achicar el arranque sirve sólo si el modelo sigue eligiendo bien la
skill (`bin/puerta-skills.py --medir` y `--probar-modelo`) y sigue cumpliendo las reglas. Nunca se saca configuración
que funciona para ganar tokens (método completo: [[mejorar-ecosistema]], `references/achicar-el-arranque.md`).

## Corridas

Las agrega `--registrar`; no se editan a mano.

| Fecha | Modelo | Sesión | Corridas | Proyecto | Carpeta vacía | Lo del proyecto | Nota |
|---|---|---|---|---|---|---|---|
| 2026-12-11 | claude-haiku-5-5 | normal | 3 | 79893 | 57834 | 22059 | antes (M-111): cupo 0.02, sin las variables de privacidad |
| 2026-12-11 | claude-haiku-5-5 | aislada | 3 | 56405 | 41885 | 14520 | antes (M-111): cupo 0.02, sin las variables de privacidad |
| 2026-12-11 | claude-haiku-5-5 | normal | 3 | 70162 | 57832 | 12330 | despues (M-111): cupo 0.01 y DISABLE_FEEDBACK_COMMAND + DISABLE_ERROR_REPORTING |
| 2026-12-11 | claude-haiku-5-5 | aislada | 3 | 56515 | 41883 | 14632 | despues (M-111): cupo 0.01 y DISABLE_FEEDBACK_COMMAND + DISABLE_ERROR_REPORTING |
| 2026-12-11 | claude-haiku-5-5 | aislada | 3 | 56933 | 41883 | 15050 | base (M-114): sesion aislada, despues de M-111 |
| 2026-12-11 | claude-haiku-5-5 | aislada | 3 | 56308 | 41880 | 14428 | antes (M-115): sin modelos por defecto |
| 2026-12-11 | claude-haiku-5-5 | normal | 3 | 69980 | 57835 | 12145 | antes (M-115): sin modelos por defecto |
| 2026-12-11 | claude-haiku-5-5 | aislada | 3 | 57985 | 41879 | 16106 | despues (M-115): tabla de modelos en CLAUDE.md y default en settings.json |
| 2026-12-11 | claude-haiku-5-5 | normal | 3 | 71630 | 57832 | 13798 | despues (M-115): tabla de modelos en CLAUDE.md y default en settings.json |
| 2026-12-11 | claude-haiku-5-5 | aislada | 3 | 57376 | 41880 | 15496 | despues (M-115), tabla compacta y la escalera en INSTALACION.md |
| 2026-12-11 | claude-haiku-5-5 | normal | 3 | 71023 | 55809 | 15214 | despues (M-115), tabla compacta y la escalera en INSTALACION.md |
| 2026-12-11 | claude-haiku-5-5 | aislada | 3 | 56975 | 41883 | 15092 | base (M-115): con la tabla de modelos en CLAUDE.md y el default en settings.json |
