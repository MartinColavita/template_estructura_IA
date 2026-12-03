---
id: 2026-12-03-postmortem-tablero-compartible
tipo: revision
estado: F-Draft
modulo: general
title: "Postmortem: rediseño, tema y compartir el tablero visual; pruebas con el tablero sin asignar"
description: Qué pasó de verdad con M-097, M-098 y M-099, contrastado con su premortem.
tags: [revisiones, postmortem, M-097, M-098, M-099]
mejoras: [M-097, M-098, M-099]
last_updated: 2026-12-03
author: "equipo"
---

# Postmortem — tablero-compartible

> Contrasta lo que pasó con el [[2026-12-03-premortem-tablero-compartible]]. Sin culpar personas: se buscan causas.

## Qué se planeó y qué pasó

| Mejora | Qué se planeó | Qué pasó (con números) | Estado final en mejoras.md |
|---|---|---|---|
| M-097 | Que `probar-tablero-local` pase con el tablero sin asignar, sin aflojar M-077 | Se arreglaron tres pruebas, no una: un barrido de todas las suites sobre una copia del repo con `DEC-006` sin asignar encontró también `probar-derivar-a-tablero-local` y `probar-gitlab-tablero`. El script no cambió; un caso nuevo prueba que el bloqueo sigue | aplicada · auditada (HALLAZGO, corregidos) |
| M-098 | El estilo de la app del dueño y el panel como Jira, con tema claro y oscuro | Columnas a lo alto, tarjetas con extracto y contadores, panel con «Detalles» editable en línea, descripción siempre renderizada, botón de tema; capturas en los dos temas en un navegador real | aplicada · auditada (HALLAZGO: 2 bajos, corregidos) |
| M-099 | Una foto de sólo lectura y un modo de red local de sólo lectura | `/api/exportar` sin adjuntos ni llamadas de red; `--compartir` con clave, sólo lectura, sólo los latidos propios y tope de 60 minutos. `probar-tablero-visual` 120 casos | aplicada · auditada (HALLAZGO: 1 medio y 3 bajos, corregidos) |

## Qué se descartó y por qué

- **Aflojar `tablero_sin_asignar` para que pasen las pruebas**: causa 1 del premortem; las pruebas traen su propia decisión.
- **Escribir desde el modo compartir, aunque sea el dueño**: se edita arrancando sin la opción.

## Qué salió mal y su causa

| Qué salió mal | Causa (no una persona) | Cómo se evita la próxima |
|---|---|---|
| Con `--compartir`, una visita mantenía el servidor escuchando en la red sin límite | Los latidos de cualquiera alargaban la vida, y el mensaje decía «o cerrá todas las pestañas» | Sólo cuentan los latidos de la propia máquina, con un tope de minutos (causa 3 del premortem) |
| Salir de un campo guardaba texto a medias, y el padre se pisaba sin confirmación | La edición en línea guardaba en cualquier pérdida de foco | Guarda sólo si el foco quedó en la página; el padre muestra ANTES y DESPUÉS |
| Un barrido de `bin/probar-*.py` arrancó `probar-reglas.py`, que llama a los modelos | El loop no excluía esa prueba | Se cortó en el momento, corría en una copia; los barridos la saltean |
| La captura del tema claro salió con las columnas oscuras | El navegador tenía la hoja de estilos vieja en caché | Recargar sin caché antes de capturar |

## Qué se aprendió

- El piloto destapó en un día un error de las pruebas que en el template no se veía: el template no tiene el tablero sin asignar.
- Barrer todas las suites en la condición del piloto encontró dos pruebas más con la misma causa.

## Qué queda pendiente

| Pendiente | Mejora | Por qué no entró |
|---|---|---|
| Columnas propias, estado «Bloqueado», nombre y logo del tablero | M-100 | Pedido después; va en su propio lote |
| `probar-arrancar-proyecto` se cae en un proyecto instanciado | M-101 | Otra causa; propuesta |
| Prueba automática de la edición en línea y del padre | M-098 | Son de la página; se verificaron a mano y con `node --check` |

## Auditorías hechas

| Qué se auditó | Quién (motor, contexto limpio, sólo lectura) | Veredicto | Qué se hizo |
|---|---|---|---|
| M-097, M-098 y M-099: barreras, modo compartir, foto, render y pruebas con el tablero sin asignar | Otro agente, contexto limpio, sólo lectura | HALLAZGO: 1 medio y 5 bajos | Corregidos |
