---
id: 2026-12-03-postmortem-tablero-configurable
tipo: revision
estado: F-Draft
modulo: general
title: "Postmortem: columnas propias, estado Bloqueado, nombre y logo del tablero"
description: Qué pasó de verdad con M-100, contrastado con su premortem.
tags: [revisiones, postmortem, M-100]
mejoras: [M-100]
last_updated: 2026-12-03
author: "equipo"
---

# Postmortem — tablero-configurable

> Contrasta lo que pasó con el [[2026-12-03-premortem-tablero-configurable]]. Sin culpar personas: se buscan causas.

## Qué se planeó y qué pasó

| Mejora | Qué se planeó | Qué pasó (con números) | Estado final en mejoras.md |
|---|---|---|---|
| M-100 | Columnas propias con grupo, «Bloqueado» con motivo, nombre y logo, sin que una columna saltee una barrera | Construido y corregido en cuatro rondas de auditoría. `backlog/tablero.json` con grupo y equivalente para Azure por columna; todas las barreras miran el grupo; candado para escrituras simultáneas; grupo «desconocido» para tarjetas sin columna. `probar-tablero-local` pasó de 90 a 212 casos; el tablero visual, la importación desde GitLab, la derivación y la documentación en verde, también con el tablero sin asignar | aplicada · auditada (HALLAZGO, corregidos) |

## Qué se descartó y por qué

- **Bloqueo del sistema operativo para el candado**: necesita un archivo permanente; queda una ventana mínima en
  sistemas POSIX, escrita en el código y en el README.
- **Embeber el logo en la foto exportada**: podría ser la foto de una persona y la foto sale de la máquina.

## Qué salió mal y su causa

| Qué salió mal | Causa (no una persona) | Cómo se evita la próxima |
|---|---|---|
| Un nombre de columna con un espacio al final cerraba o borraba una tarjeta sin confirmación, y en la segunda ronda seguía abierto por otro camino | El nombre se comparaba exacto en unos lugares y recortado en otros | Normalizar una vez y ubicar cada tarjeta por su columna resuelta, en todos los caminos (causa 1 del premortem) |
| En modo equipo, la tarjeta congelada se podía editar, vincular, adjuntar o mover por la configuración | La regla se había puesto sólo en mover | Una sola regla en la escritura de la configuración que compara cada tarjeta antes y después |
| Tarjetas sin columna caían en «en curso» y una cerrada se reabría (archivo roto, merge) | Valor por defecto optimista | Grupo «desconocido»: no cuenta como abierta, no se pasa a Azure y no se escribe hasta arreglarlo (causa 6) |
| El constructor cerró todos los procesos de Edge de la máquina para destrabar una captura | Un `taskkill` por nombre de imagen | Sólo se termina el proceso propio, por su identificador; quedó en cada misión |
| Un reemplazo hecho con un script rompió una función, que se corrigió | Edición fuera de la herramienta de edición | Sólo la herramienta de edición |

## Qué se aprendió

- Una función que deja nombrar los estados multiplica los caminos de escritura: cuatro rondas de auditoría con contexto
  limpio encontraron cada una un hueco que las pruebas del constructor no veían.
- Una sola invariante («toda tarjeta que cambia de grupo pasa por las barreras») cerró más que cada parche por camino.

## Qué queda pendiente

| Pendiente | Mejora | Por qué no entró |
|---|---|---|
| Que reabrir una tarjeta cerrada pida un «sí» | M-102 | Ya era así antes de M-100; se propone aparte |
| Prueba propia de la derivación con tarjetas sin columna y de la comparación de equivalentes | M-100 | Cambio defensivo sin un camino que hoy lo dispare |

## Auditorías hechas

| Qué se auditó | Quién (motor, contexto limpio, sólo lectura) | Veredicto | Qué se hizo |
|---|---|---|---|
| M-100 completo | Otro agente, contexto limpio, sólo lectura | HALLAZGO: 1 alto, 3 medios y 6 bajos | Corregidos |
| Correcciones de la primera ronda | Otro agente, contexto limpio, sólo lectura | HALLAZGO: 1 alto, 2 medios y 6 bajos | Corregidos |
| Correcciones de la segunda ronda | Otro agente, contexto limpio, sólo lectura | HALLAZGO: 2 medios y 4 bajos | Corregidos |
| Correcciones de la tercera ronda | Otro agente, contexto limpio, sólo lectura | HALLAZGO: 1 medio y 3 bajos | Corregidos; el medio, verificado por el coordinador con la reproducción del auditor |
