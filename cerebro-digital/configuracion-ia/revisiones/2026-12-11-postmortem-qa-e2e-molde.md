---
id: 2026-12-11-postmortem-qa-e2e-molde
tipo: revision
estado: F-Draft
modulo: general
title: "Postmortem: molde de pruebas de punta a punta en qa/ (M-108, fase 1)"
description: Cierre del lote M-108 (fase 1): el molde de Playwright en qa/plantillas/, su copiado con revision previa, y los dos bajos de la auditoria corregidos; fases 2 a 4 quedan pendientes.
tags: [revisiones, postmortem, M-108, qa, playwright]
mejoras: [M-108]
last_updated: 2026-12-11
author: "equipo"
---

# Postmortem — molde de pruebas de punta a punta en qa/ (fase 1)

> Escrito al cerrar el lote, con lo que pasó. Premortem del mismo tema: `2026-12-11-premortem-qa-e2e-molde.md`.

## Qué se planeó y qué pasó

| Mejora | Qué se planeó | Qué pasó (con números) | Estado final en mejoras.md |
|---|---|---|---|
| M-108 | Molde genérico en `qa/plantillas/playwright/` sin datos del cliente; `bin/armar-suite-e2e.py` que no pisa y revisa el molde; esqueleto de `armar-e2e.py` con `paso()`; ignorados y docs | Molde de 23 archivos, sin URLs no locales, correos, IPs, `AB#` ni nombres del cliente (grep de patrones: 0 coincidencias). `probar-armar-suite-e2e`: 21 casos en la primera versión y 25 tras la auditoría (commit `2122881`). `probar-armar-e2e`: 16 casos y 17 con el cruce contra `cobertura-e2e`. `verificar-skills` y `verificar-revisiones` en OK. La compilación TypeScript quedó SIN DATOS: no se instaló nada | aplicada 2026-12-11 (fase 1, commits `dd777a6` y `2122881`) · auditada (OK: auditoría independiente sobre `dd777a6`, dos bajos corregidos) |

## Qué se descartó y por qué

- **Escribir en el repositorio las palabras prohibidas del cliente** (nombres de empresa, dominios internos). Se descartó: el molde es genérico y el nombre del cliente no tiene que quedar en el repositorio. Las palabras entran por la variable `E2E_PALABRAS_PROHIBIDAS_CLIENTE`, que cada persona define en su entorno.
- **Diagnóstico con IA dentro del informe** en esta fase: se descartó por la decisión 5 (sin IA dentro del reporter); queda para la fase 2 o 3.
- **Publicar la evidencia en la tarjeta** en esta fase: se descartó (decisión 3). Va a `borrador/e2e/`, una carpeta por historia, nunca versionada.

## Qué salió mal y su causa

| Qué salió mal | Causa (no una persona) | Cómo se evita la próxima |
|---|---|---|
| El control de molde dejaba pasar un nombre de host suelto (sin `http://`, por ejemplo un dominio interno con `.local` o `.ar`). La revisión sólo miraba URLs con esquema, IPs, correos y `AB#` | El patrón de «dato que no puede estar en el molde» cubría las formas con esquema, pero no la forma sin esquema, que es la más común en un archivo de configuración | Patrón genérico de host con punto y terminación de red conocida (`.ar`, `.com`, `.net`, `.local`, `.corp`, `.internal`), con `example.*` y `localhost` permitidos. Caso en `probar-armar-suite-e2e.py` (`commit 2122881`) |
| `evidencias/` podía copiarse al proyecto y revisarse como si fuera del molde | La lista de carpetas que no se copian (`node_modules`, `resultados`, `.auth`) no incluía lo que genera una corrida. Es la misma lista que usa la revisión, así que una sola exclusión alcanza para las dos cosas | `evidencias` en `EXCLUIDOS_DIR`, con caso en la prueba (`commit 2122881`) |

## Qué se aprendió

- Un control que revisa datos sensibles tiene que cubrir las formas en que aparecen sin marca: un host suelto, no sólo una URL con `http://`. Una prueba con esos casos, además de los típicos, lo deja claro.
- Las listas de exclusión de la copia y de la revisión son una sola: si una carpeta no se copia, tampoco se revisa, y eso se prueba con un caso propio.

## Qué queda pendiente

| Pendiente | Mejora | Por qué no entró |
|---|---|---|
| Compilación TypeScript y `npm install` del molde en un proyecto real | M-108 | Lo instala la persona; la IA no instala nada en esta fase. Queda SIN DATOS. **Actualización 2026-12-14:** probado con el «sí» del dueño en una copia temporal: `npm install`, `tsc` y la prueba de humo en OK; con la app apagada, el diagnóstico «ambiente» sale bien |
| Publicar la evidencia en la tarjeta (con su «sí», G4) | M-108 (fase 2) | Fase siguiente del plan aprobado |
| Gate de inventario para URLs externas (`bin/activo-autorizado.py`) | M-108 (fase 2) | Fase siguiente del plan aprobado |
| Diagnóstico con IA dentro del informe; pruebas de escritorio y móvil; skills de referencia | M-108 (fases 2 a 4) | Fuera de la fase 1 por decisión 5 y por alcance |
| Re-auditoría independiente de la corrección de los dos bajos | M-108 | La corrección la verifican las pruebas nuevas; no se pidió otra auditoría |

## Auditorías hechas

| Qué se auditó | Quién (motor, contexto limpio, sólo lectura) | Veredicto | Qué se hizo |
|---|---|---|---|
| M-108: el molde, `bin/armar-suite-e2e.py` y su prueba, sobre `dd777a6` | Otro agente (Opus 5.5 bajo), contexto limpio, sólo lectura | OK (dos bajos) | Los dos bajos se corrigieron en `2122881` con sus casos en `probar-armar-suite-e2e.py`. Esa corrección no tuvo re-auditoría independiente; la verifican las pruebas, que dan OK (25 de 25 y 17 de 17) |
