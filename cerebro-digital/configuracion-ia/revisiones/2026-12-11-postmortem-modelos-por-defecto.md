---
id: 2026-12-11-postmortem-modelos-por-defecto
tipo: revision
estado: F-Draft
modulo: general
title: "Postmortem: modelos por defecto por tipo de trabajo (M-115)"
description: Cierre de M-115; el default de modelos del equipo, su escalera para cambiarlo sin commitear, cómo se reconcilió con el chequeo de M-114, el costo en el arranque y la auditoría.
tags: [revisiones, postmortem, M-115, modelos]
mejoras: [M-115]
last_updated: 2026-12-11
author: "equipo"
---

# Postmortem — modelos por defecto por tipo de trabajo

> Lo que pasó de verdad, con números. Sin culpar personas: las causas están en el diseño y en las pruebas.

## Qué se planeó y qué pasó

| Mejora | Qué se planeó | Qué pasó (con números) | Estado final en mejoras.md |
|---|---|---|---|
| M-115 | Traer el default de modelos del equipo y la escalera para cambiarlo sin commitear, sin contradecir el chequeo de M-114 | `settings.json`: sesión `opus` con esfuerzo `medium` (y `modelSettings`), sub-agentes sin modelo en `sonnet`. `CLAUDE.md`: la tabla por tipo de trabajo, compacta. `INSTALACION.md`: la escalera. `nucleo-productor` y `nucleo-verificador` sin `inherit`. `verificar-skills.py` compara `settings.json` con la tabla (`probar-verificar-skills` 50 → 63 casos) y el hook le pasa `CLAUDE.md` y los agentes (`probar-hook` 10 → 12). Arranque (sesión aislada): 14.428 → 15.496 / 15.092, **+664 a +1.068 tokens (+4,6 % a +7,4 %)**; base nueva 15.092 | aplicada 2026-12-11 · auditada (HALLAZGO: 3 medios y 6 bajos, corregidos) |

## Cómo se reconcilió con el chequeo de M-114

Se eligió **un solo lugar para el default y nada que lo copie**: la tabla de `CLAUDE.md` (lo que lee la persona y el
modelo) y `.claude/settings.json` (lo que aplica Claude Code), que `verificar-skills.py` obliga a coincidir. Las skills y
los agentes siguen sin escribir un modelo (el chequeo de M-114 sigue igual); el modelo de cada trabajo se pasa
**explícito al lanzar** (a un sub-agente, como alias) y se anuncia. Se descartó la otra forma (agentes con modelo por
rol y un chequeo que los compare con la tabla) porque copia el modelo en varios archivos, que es lo que se desfasaba
allá, y porque un `model:` en el agente gana sobre la variable de cada persona y obliga a usar `_FORCE` para pisarlo.

Efecto a la vista: `nucleo-productor` y `nucleo-verificador` dejaron `model: inherit`. Con la precedencia que documenta
Claude Code (modelo pasado al lanzar, después el `model:` del agente, después `CLAUDE_CODE_SUBAGENT_MODEL`, después el
de la conversación), lanzados sin modelo pasan de heredar el de la sesión (Opus) a Sonnet, que es lo que la tabla dice
para producir y auditar. Los `orquestador-*` siguen en `inherit`: se usan como sesión principal y están negados como
sub-agentes en `settings.json`.

## Qué se descartó y por qué

- **Los agentes con modelo por rol**: ver arriba.
- **La escalera entera en `CLAUDE.md`**: con ella el arranque daba 16.106 (+11,6 %); se compactó y la escalera pasó a
  `INSTALACION.md`, que no se carga en cada sesión.
- **Los nombres de agentes y de skills del otro proyecto en la tabla**: la tabla habla de tipos de trabajo.

## Qué salió mal y su causa

| Qué salió mal | Causa (no una persona) | Cómo se evita la próxima |
|---|---|---|
| La fila de mejoras y el commit decían «+3,0 %» cuando contra el «antes» del mismo día era +7,4 % | Se comparó contra la base de M-114 (otra medición del mismo estado, con 4 % de diferencia por ruido) en vez de contra el «antes» | Reportar siempre antes contra después del mismo día, y la base como control aparte |
| El chequeo nuevo se caía con un `settings.json` que no es un objeto, daba OK con una fila sin modelo y HALLAZGO con `modelSettings` de otra versión | Casos borde no pensados al escribirlo | Casos nuevos en la prueba para cada uno |
| La auditoría no pudo confirmar la precedencia de los modelos (SIN DATOS) | No tenía la documentación a mano | Se citó la documentación oficial en el postmortem; el texto de `CLAUDE.md` suma que a un sub-agente el modelo va como alias |
| El premortem otra vez después de empezar | La medición «antes» y la construcción arrancaron juntas | Abrir el premortem con el pedido |

## Qué se aprendió

- Una tabla chica en un archivo que se carga siempre igual cuesta ~700 a 1.000 tokens por sesión: se midió y se compactó
  antes de aceptarla.
- El ruido entre dos mediciones iguales (~400 tokens, ~3 %) es del orden del umbral de 5 %: una sola medición no alcanza
  para decir «bajo el umbral».

## Qué queda pendiente

| Pendiente | Mejora | Por qué no entró |
|---|---|---|
| Confirmar en una corrida real que un sub-agente lanzado con el alias de la tabla corre en ese modelo | — | Gasta cuota; la precedencia está documentada |
| M-112 y M-113 | M-112, M-113 | Siguen para decidir |

## Auditorías hechas

| Qué se auditó | Quién (motor, contexto limpio, sólo lectura) | Veredicto | Qué se hizo |
|---|---|---|---|
| `b1475f2..d198855` (los 3 commits del lote) | `nucleo-verificador`, Claude Opus 5.5, contexto limpio, sólo lectura; recibió el qué y el porqué, no la conclusión | HALLAZGO: 3 medios (precedencia sin confirmar —SIN DATOS—, caída con `settings.json` que no es objeto, el +3 % contra otra base) y 6 bajos (fila sin modelo, `modelSettings` de otra versión, `opusplan`, tilde, prueba del hook, efecto de quitar `inherit`); sin contenido del otro proyecto | Corregidos en el commit de cierre; la precedencia, verificada contra la documentación oficial; `opusplan` queda como diferencia (es otro modelo según el modo) |
| a36f72b (las correcciones) | `nucleo-verificador`, Claude Opus 5.5, contexto limpio, sólo lectura (acotada) | OK en los cuatro puntos, sin regresiones; dos observaciones bajas: las pruebas del hook cubren regresiones más que esa corrección, y un renglón largo en `CLAUDE.md` | El renglón se acomodó en el commit de cierre |
