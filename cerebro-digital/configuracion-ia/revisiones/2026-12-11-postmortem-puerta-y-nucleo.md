---
id: 2026-12-11-postmortem-puerta-y-nucleo
tipo: revision
estado: F-Draft
modulo: general
title: "Postmortem: traer lo aprendido de la Puerta de Skills y el núcleo de reglas (M-111)"
description: Cierre de M-111; qué se trajo, adaptó y descartó del proyecto que adoptó la Puerta, los tokens del arranque antes y después, las auditorías y lo que queda para decidir (M-112, M-113).
tags: [revisiones, postmortem, M-111, puerta-de-skills, tokens]
mejoras: [M-111]
last_updated: 2026-12-11
author: "equipo"
---

# Postmortem — traer lo aprendido de la Puerta de Skills y el núcleo de reglas

> Lo que pasó de verdad, con números. Sin culpar personas: las causas están en el diseño y en las pruebas.

## Qué se planeó y qué pasó

| Mejora | Qué se planeó | Qué pasó (con números) | Estado final en mejoras.md |
|---|---|---|---|
| M-111 | Traer el mecanismo, los scripts, las mediciones y las lecciones del otro proyecto, sin su contenido; medir el arranque antes y después | Tokens del arranque (Haiku, mediana de 3, `bin/medir-arranque.py`): lo del proyecto en la sesión normal **22.059 → 12.330 (−44 %)**; total de la sesión **79.893 → 70.162 (−12 %)**; en la aislada **14.520 → 14.632** (ruido: ahí no hay plugins). `--medir` con 0,01: **0 puertas sólo nombre** con Opus y con Haiku. Pruebas: 72 suites de `bin/` en OK (~3.600 casos; `probar-reglas.py` salteada a propósito); `probar-puerta-skills` 218 → 254 casos; nuevas `probar-medir-arranque` (18) y `probar-reglas-divididas` (25). Doctor: los mismos 3 HALLAZGO que en `develop`, ninguno nuevo | aplicada 2026-12-11 · auditada (HALLAZGO: 1 medio y 5 bajos en dos rondas, corregidos) |

### Traído, adaptado y descartado

| Qué | Decisión | Por qué |
|---|---|---|
| Medir los tokens reales del arranque contra una carpeta vacía | **Traído como script** (`bin/medir-arranque.py`, registro `arranque.md`) | Allá se midió a mano; acá queda repetible, con mediana, `--aislada`, `--techo` y SIN DATOS ante una corrida ilegible |
| `skillListingBudgetFraction` en 0,01 | **Traído, medido acá** | El template tiene 10 puertas (allá 3): se midió con `--medir` con Opus y con Haiku antes de dejarlo |
| `DISABLE_FEEDBACK_COMMAND` y `DISABLE_ERROR_REPORTING` | **Traído** | Privacidad sin apagar funciones |
| No usar `CLAUDE_CODE_MCP_ALLOWLIST_ENV`, `CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC` ni `DISABLE_TELEMETRY` | **Adaptado**: lección escrita; `DISABLE_TELEMETRY` **se dejó** | La puso M-095 para la CLI de `modern-web-guidance`; sacarla es decisión del dueño (M-113). Gana el template |
| Puerta en dos niveles (subsección y subpuerta), `--modelo`, `--motor gemini`, `skills.disabled` de Gemini | **Traído el mecanismo, opcional** | Sin subsecciones el template queda igual (índices idénticos); `skills.disabled` sólo si existe `.gemini/settings.json` (el template no lo trae) |
| Puerta **por rol** (3 roles en vez de 10 funciones) | **Descartado** para el template | Lo usa una persona que hace todas las funciones; las 10 puertas por función se midieron 106/106 en el control. Queda documentado cuándo conviene |
| Núcleo chico + reglas por tema (`AGENTS.md` partido) | **Adaptado**: se trajo el verificador con el **techo de 22 KiB siempre activo**; **no se partió** | Choca con el encabezado de `AGENTS.md` y M-087 (barreras enteras porque valen aunque no se cargue ninguna skill): gana el template. El método de cada tema ya vive afuera; lo que queda son barreras (~5 KB). Propuesto como M-112 |
| La primera oración de cada descripción distingue a la skill de su vecina | **Traído como lección** | Cambiar descripciones de puertas medidas en 100 % sin volver a medir el ruteo (`--probar-modelo`, gasta cuota) sería adivinar |
| Modelo editable por persona (`settings.local.json`, `CLAUDE_CODE_SUBAGENT_MODEL[_FORCE]`) | **Traído como documentación** | El template no fija modelo en `settings.json` |
| `probar-reglas.py` del otro proyecto (calificador corregido, `--recalificar`, `--repetir`, 40 casos) | **Descartado** por ahora | Sus casos son de ese proyecto y el script del template es otro; correrlo gasta cuota (sólo a pedido). Queda la lección: medir el cumplimiento antes y después con el mismo calificador |
| Segundo juego de control y sus frases, skills y reglas por tema de allá | **Descartado** | Contenido del otro proyecto |
| Filtro de MCP para Gemini | **Descartado** (allá también se sacó) | Lección 2: nunca sacar configuración que funciona |

## Qué se descartó y por qué

- **Partir `AGENTS.md`** como allá: ver la tabla; queda para el dueño (M-112), con el verificador listo (`--perdidas`, `GATES`, `SKILL_REGLAS`).
- **Sacar `DISABLE_TELEMETRY`**: la lección dice que apaga funciones, pero la puso una decisión del template; queda M-113.
- **Regenerar `INFORME-ESQUELETO.html`**: no se regenera desde M-090 (2026-12-02) y hacerlo ahora mezclaría en este lote el contenido de M-091 a M-107; queda como pendiente aparte.

## Qué salió mal y su causa

| Qué salió mal | Causa (no una persona) | Cómo se evita la próxima |
|---|---|---|
| El premortem se escribió después de comparar y de construir parte | La comparación con la fuente ya era construcción (portar el script) | Escribir el premortem apenas se lee el pedido, antes de abrir la fuente |
| `probar-instalar.py` falló (16/21) en el barrido | Su repo de mentira copia a mano los módulos que carga `verificar-skills.py`; el módulo nuevo no estaba en la lista | Corregido; cualquier módulo nuevo de `verificar-skills.py` se busca en las pruebas que copian scripts (`grep "'puerta-skills.py'" bin/`) |
| `--generar` escribía a medias con un `.gemini/settings.json` ilegible | El código portado validaba la estructura antes de escribir pero no ese archivo | Se valida antes de escribir nada; prueba nueva |
| Sin `AGENTS.md`, el núcleo salía «al día (None de … bytes)» | El enganche en `verificar-skills.py` no distinguía «no hay núcleo» | Dice «no se verificó», como los conteos sin documentos; prueba nueva |
| Una prueba propia esperaba OK con un número que daba HALLAZGO (techo mal calculado) | Aritmética del caso hecha de memoria | Se corrigió al primer rojo; las pruebas se corren antes de commitear |

## Qué se aprendió

- **Medir el arranque cambia la conversación**: el ahorro grande no vino de achicar texto del repo, sino de no inflar el
  cupo del listado, que metía descripciones de plugins de la máquina en cada sesión del proyecto. Sin medir contra una
  carpeta vacía no se veía.
- **El cupo depende del modelo**: se midió con dos ventanas antes de cambiarlo; con una sola se podía romper el ruteo de
  quien usa un modelo de ventana chica.
- **Lo que no se puede traer, se deja listo y se propone**: el verificador del núcleo corre hoy sólo el techo y queda
  armado para la decisión de M-112.
- Las corridas de medición en este worktree no tenían los espejos de agentes (no se versionan): «lo del proyecto» no
  incluye las descripciones de los 11 agentes (~1.000 tokens). Antes y después se midió igual, así que la comparación
  vale; el número absoluto de una instalación completa es algo mayor.

## Qué queda pendiente

| Pendiente | Mejora | Por qué no entró |
|---|---|---|
| Partir las barreras de `AGENTS.md` en un renglón con su detalle en reglas por tema | M-112 (propuesta) | Choca con M-087; exige medir el cumplimiento con `probar-reglas` (gasta cuota) |
| `DISABLE_TELEMETRY` en `.claude/settings.json` apaga las *feature flags* de Claude Code | M-113 (propuesta) | Decisión de M-095; hay que verificar si `DO_NOT_TRACK` alcanza para la CLI |
| Medir el ruteo (`--probar-modelo`) con el cupo 0,01 y, si se decide, ajustar la primera oración de las puertas | — | Gasta cuota; `--medir` ya muestra las 10 puertas visibles |
| Regenerar `INFORME-ESQUELETO.html` (sin regenerar desde M-090) | — | Mezclaría otros lotes |
| La segunda tanda del otro proyecto (verificar el entorno, fallos por causa, tokens por caso, workers sin secretos heredados, un archivo rol → modelo) | — | Llega en un pedido aparte |

## Auditorías hechas

| Qué se auditó | Quién (motor, contexto limpio, sólo lectura) | Veredicto | Qué se hizo |
|---|---|---|---|
| `ee222f4..b7c961f` (los 6 commits del lote) | `nucleo-verificador`, Claude Opus 5.5, contexto limpio, sólo lectura; recibió el qué y el porqué, no la conclusión | HALLAZGO: 0 bloqueantes, 1 medio (núcleo sin `AGENTS.md` como «al día») y 4 bajos (`--generar` a medias con Gemini ilegible, espera de más tras el último intento, docstring, dos huecos de prueba); sin contenido del otro proyecto | Corregidos en 8d9a5b7 |
| 8d9a5b7 (las correcciones) | `nucleo-verificador`, Claude Opus 5.5, contexto limpio, sólo lectura (acotada) | OK en los seis puntos, sin regresiones; HALLAZGO bajo: el reintento de Gemini no tenía prueba | Prueba agregada en el commit de cierre (`probar-puerta-skills`, 254 casos). **Esa prueba no tuvo otra re-verificación independiente** |
