---
id: 2026-12-04-premortem-portafolio-m107
tipo: revision
estado: F-Draft
modulo: general
title: "Premortem: portafolio, correcciones del uso real (M-107)"
description: Escrito al abrir M-107, aprobada por el dueño el 2026-12-04; corrige tres fallas de bin/portafolio.py halladas al usarlo con un proyecto real.
tags: [revisiones, premortem, M-107, portafolio]
mejoras: [M-107]
last_updated: 2026-12-04
author: "equipo"
---

# Premortem — portafolio, correcciones del uso real

## Qué se va a hacer

- **Lote:** M-107.
- **Objetivo, en una frase:** que la huella y las decisiones del portafolio cuenten sólo el conocimiento de negocio del
  proyecto seguido, que las junturas se detecten también en Python 3.11, y que `estado` sepa en qué módulo del
  orquestador escribir sin adivinarlo.
- **Cómo se va a construir:** primero este premortem; después el cambio en `bin/portafolio.py` con sus casos en
  `bin/probar-portafolio.py` (corridos con `py -3.11` y `py -3.13`), la skill `portafolio` (fuente canónica, espejos con
  `bin/sync-skills.*`) y `bin/README.md`. Lo audita otro agente con contexto limpio y sólo lectura.

## Imaginemos que fracasó: por qué

| # | Causa del fracaso | Probabilidad (alta · media · baja) | Impacto (alto · medio · bajo) | Señal temprana que la delata |
|---|---|---|---|---|
| 1 | La huella vieja (M-106, sobre todo el cerebro) se **compara** con la nueva y da conteos absurdos, o se toma como base y da por **curado** algo que nadie curó | Alta | Alto | `estado` con cientos de «borradas» al día siguiente, o «nunca curado» que pasa a «0 pendientes» sin `curado` |
| 2 | La **detección del módulo** de negocio falla: cuenta `modulo-ejemplo` o `configuracion-ia`, o no encuentra nada y da 0 en silencio | Media | Alto | Una ficha con `modulo-ejemplo` en las decisiones, o «0 pendientes» en un proyecto con fichas propias |
| 3 | **Alcance parcial**: la huella ya se limita al módulo, pero decisiones, infraestructura o el tablero siguen leyendo el template | Media | Medio | «Decisiones nuevas» con DEC-001 de `modulo-ejemplo`, o tarjetas del tablero de ejemplo |
| 4 | La **detección de junturas** en 3.11 da falso positivo en los marcadores de OneDrive (el proyecto vive en OneDrive): archivos legítimos se saltan **en silencio** | Media | Alto | Un `.md` que existe en disco y no aparece en la huella, sin SIN DATOS |
| 5 | Una **juntura que no se detecta** sigue pasando en silencio en algún Python (fallo abierto), que es la falla original | Media | Alto | Una ficha que cuenta contenido de afuera del proyecto seguido |
| 6 | `estado` escribe fichas en un módulo equivocado, o en `modulo-ejemplo`, porque el módulo del orquestador quedó sin guardar o se adivinó | Media | Alto | Un `proyectos/` nuevo en `modulo-ejemplo/`, o la ficha de un proyecto en el módulo del template |
| 7 | La prueba **pasa en 3.13 y se cree que vale para 3.11**: un caso que no corre (sin `mklink`) se imprime como «no corrido» y no como FALLA | Alta | Medio | Un «OK» con líneas «caso no corrido» en la salida |

## Qué se cambia en el diseño por cada causa

| # | Cambio en el diseño (antes de construir) | Si no se cambia nada, por qué se acepta el riesgo |
|---|---|---|
| 1 | La huella guarda `version` y `modulos`. Una huella sin esa versión o con otros módulos es **«a recalcular»**: no se compara, y el conteo arranca de cero como en un proyecto nunca curado; la fecha de la curación anterior se muestra, pero no cuenta como curación. Caso de prueba con una huella de M-106 sembrada | — |
| 2 | Módulos de negocio = carpetas de `cerebro-digital/` con al menos un `.md`, sin `configuracion-ia` ni `modulo-ejemplo` (ni ocultas). Se pueden fijar con `agregar --modulo-seguido` (se guarda en el registro, y ahí manda). Sin módulo: SIN DATOS del proyecto, no 0. Casos: sólo plantilla, registrado y excluido por nombre | Un módulo de negocio con un nombre igual al de la plantilla no se puede seguir: se acepta (el nombre lo reserva la plantilla) |
| 3 | Un solo recorte: `modulos_de(ruta, registrados)` lo usan la huella, `decisiones`, `infraestructura` y el tablero; el log del proyecto (`cerebro-digital/log.md`) se sigue leyendo entero y se dice en la ficha. Caso: decisiones de un módulo que no está en la lista no cuentan | El log del proyecto copiado del template muestra entradas del template hasta que el proyecto escriba las suyas: se acepta y se documenta |
| 4 | `enlace()` no depende de `os.path.isjunction` (3.12+): en Windows usa `st_file_attributes` (bit de punto de reanálisis) y `st_reparse_tag`; un marcador de la nube (`0x9000xxxx`) **no** es enlace; una etiqueta desconocida **sí** (falla cerrado). Caso con `lstat` simulado | Una etiqueta de reanálisis futura se trata como enlace: se acepta (SIN DATOS visible, nunca silencio) |
| 5 | Al arrancar, si no se puede determinar si algo es enlace (sin `st_reparse_tag` en Windows), FRENA con el motivo y pide Python 3.12+ o 3.11 con soporte. Caso: la prueba de la capacidad | — |
| 6 | El módulo del orquestador se guarda en el registro (`modulo_orquestador`) con `agregar --modulo` o `estado --modulo`. Sin él, `estado` FRENA **antes** de leer nada. `modulo-ejemplo` y `configuracion-ia` no reciben fichas, ni se aceptan en el registro (se revalida al leer). Casos: sin módulo, con la plantilla, con uno que no existe, y persistencia entre corridas | — |
| 7 | En la prueba, un `mklink` que no corre cuenta como **FALLA** en Windows (no como «no corrido»); el resultado final dice cuántos casos no corrieron, y debe ser 0 en Windows. Se corre con `py -3.11` y `py -3.13` | En Linux o macOS, los casos de junturas se saltean con un aviso (no hay junturas): se acepta, la máquina del equipo es Windows |

## Cómo se va a medir

- **Qué número dice que salió bien:** `bin/probar-portafolio.py` en **OK** con `py -3.11` y con `py -3.13`, con 0 casos
  no corridos en Windows; el número de casos sube desde 75 con un caso por cada causa de la tabla anterior.
  Línea de base: con `py -3.11` hoy da **7 fallas** (las junturas), con `py -3.13` da 75 OK.
- **Con qué se mide:** las pruebas de `bin/` y `bin/verificar-skills.py`, `bin/probar-hook.py`,
  `bin/probar-sync-espejos.py`, y `bin/verificar-revisiones.py` para el registro del lote. Ningún número que cuente el
  modelo. **No** se corre `probar-reglas*`.
- **Qué número dice que hay que frenar:** cualquier FALLA en cualquiera de las dos versiones; un proyecto seguido con
  un archivo cambiado después de la corrida; una ficha generada con contenido de un proyecto que no es el suyo.
- **Auditoría independiente:** un agente de solo lectura y contexto limpio recibe el qué (las tres correcciones y los
  criterios de arriba) y el porqué (los tres casos de uso real), **no** esta conclusión ni el diff ya comentado. Tiene
  que devolver un veredicto por chequeo (OK, HALLAZGO o SIN DATOS) para: alcance de la huella, versión de la huella,
  detección de junturas en 3.11 y 3.13, módulo del orquestador, y que la prueba corra de verdad en las dos versiones.
