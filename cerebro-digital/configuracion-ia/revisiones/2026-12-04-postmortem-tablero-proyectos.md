---
id: 2026-12-04-postmortem-tablero-proyectos
tipo: revision
estado: F-Draft
modulo: general
title: "Postmortem: proyectos con color, «quién lo hace» y tableros vinculados"
description: Qué pasó de verdad con M-103, contrastado con su premortem; la barrera mecánica persona/agente queda abierta en M-104.
tags: [revisiones, postmortem, M-103, M-104]
mejoras: [M-103]
last_updated: 2026-12-04
author: "equipo"
---

# Postmortem — tablero-proyectos

> Se escribe al cerrar el lote, con lo que pasó de verdad. Sin culpar personas: se buscan causas. Premortem:
> [[2026-12-04-premortem-tablero-proyectos]]. Método: [[mejorar-ecosistema]] (`references/auditoria-y-revisiones.md`).

## Qué se planeó y qué pasó

| Mejora | Qué se planeó | Qué pasó (con números) | Estado final en mejoras.md |
|---|---|---|---|
| M-103 | Proyectos con color en el tablero local y visual, sin abrir caminos que salteen las barreras; ampliado a pedido del dueño con «quién lo hace» (`ejecuta`) y tableros vinculados de sólo lectura | Proyectos con paleta fija por nombre (nunca un color libre), `proyecto` por las mismas barreras que el resto; `ejecuta` como etiqueta con filtro (`listar --ejecuta/--solo-agentes/--solo-personas`); vínculo de sólo lectura con topes y rutas de red rechazadas. `bin/probar-tablero-local.py`: 379 de 379 casos (212 al cerrar M-100); `bin/probar-tablero-visual.py`: OK, 205 controles | aplicada 2026-12-04 · auditada (OK) |

## Qué se descartó y por qué

- **La barrera mecánica «un agente no toma trabajo de una persona».** Se llegó a construir (`--como` obligatorio en
  `tomar`, exigido en `estado` a en curso y en `editar --campo asignado`, frenos por `TABLERO_MISION_EJECUTOR`) y se
  sacó: el script no sabe quién lo invoca, así que `--como` y la variable de entorno son declarativos, y cada control
  se esquivaba por otro camino (otro subcomando, la pantalla, el archivo a mano). Además cambiaba la interfaz de
  `tomar` para todos y rompía los flujos documentados. Queda `ejecuta` como etiqueta, la separación como convención de
  `consultar-backlog`, `tomar-tarea` y `desarrollar-asignadas`, y `--como` aceptado sin efecto por compatibilidad.

## Qué salió mal y su causa

| Qué salió mal | Causa (no una persona) | Cómo se evita la próxima |
|---|---|---|
| El alcance creció (`ejecuta`, vinculados) después del premortem, que cubría sólo `proyecto` | La ampliación del pedido no reabrió el premortem antes de construir | Ante una ampliación de alcance, se agregan sus causas al premortem **antes** de construir; acá se agregaron después y quedaron marcadas como tales |
| Se construyó una barrera que no podía cerrar | No se preguntó primero qué identidad tiene el script de quien lo invoca | Antes de una barrera, se escribe de dónde saca el dato que la decide; si es declarativo, es convención. La barrera real, en M-104 |

## Qué se aprendió

- Un control que depende de lo que declara quien lo invoca no es una barrera: es una convención, y se documenta como
  tal en las skills en vez de venderse como control del script.
- Una etiqueta con filtro da casi todo el valor (ver qué es de quién) sin cambiar la interfaz de nadie.

## Qué queda pendiente

| Pendiente | Mejora | Por qué no entró |
|---|---|---|
| Decidir si el tablero local **impone** que un agente no tome trabajo de una persona, y cómo (identidad de quien invoca, permisos por proceso, otra vía) | M-104 | Necesita una decisión del dueño sobre de dónde sale la identidad; queda propuesta |
| Prueba de `probar-arrancar-proyecto.py` en un proyecto ya instanciado | M-101 | Fuera de este lote; sigue propuesta |
| Reabrir una tarjeta desde un estado terminal o eliminado con «sí» y ANTES y DESPUÉS | M-102 | Fuera de este lote; sigue propuesta |

## Auditorías hechas

| Qué se auditó | Quién (motor, contexto limpio, sólo lectura) | Veredicto | Qué se hizo |
|---|---|---|---|
| M-103: el control persona/agente construido a medias | Otro agente, contexto limpio, sólo lectura | HALLAZGO: el control se esquivaba por otros caminos y cambiaba la interfaz de `tomar` | Se sacó el control; `ejecuta` queda como etiqueta y la barrera pasa a M-104 |
| M-103: auditoría final (script, pruebas, pantalla y skills) | Dos auditores independientes, contexto limpio, sólo lectura | OK | Se cierra el lote |
