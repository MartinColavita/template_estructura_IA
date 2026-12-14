---
id: 2026-12-14-postmortem-qa-e2e-molde-fiel
tipo: revision
estado: F-Draft
modulo: general
title: "Postmortem: molde de pruebas de punta a punta, copia fiel del origen y sin negocio (M-108, fases 2 a 4)"
description: Cierre del lote M-108 (fases 2 a 4): el molde simplificado de la fase 1 se reemplaza por una copia fiel de la suite de Playwright de un proyecto real, sin su negocio; instalado y corrido de verdad; auditoría independiente pendiente.
tags: [revisiones, postmortem, M-108, qa, playwright]
mejoras: [M-108]
last_updated: 2026-12-14
author: "equipo"
---

# Postmortem — molde de pruebas de punta a punta, copia fiel (fases 2 a 4)

> Escrito al cerrar el lote, con lo que pasó. Premortem del mismo tema: `2026-12-14-premortem-qa-e2e-molde-fiel.md`.

## Qué se planeó y qué pasó

| Mejora | Qué se planeó | Qué pasó (con números) | Estado final en mejoras.md |
|---|---|---|---|
| M-108 | Reemplazar el molde de la fase 1 por una copia fiel de la suite de origen, sin negocio: misma estructura, mismos comandos, mismo informe, con IA, entorno local, cobertura, MANUAL y reglas de escribir pruebas; adaptar `armar-suite-e2e.py`, `armar-e2e.py` y sus pruebas | Molde de 42 archivos (la fase 1 tenía 23), con los 14 `npm run` del origen. Grep de los términos del negocio y del cliente sobre `qa/`: 0 coincidencias. Instalado de verdad en `borrador/prueba-molde/`: `npm install`, `npm run tipos` sin errores, `npm run listar` (2 pruebas del molde), `humo` en verde con el navegador visible y sin pantalla, informe en `resultados/informes/<fecha>/index.html` y `ultimo.html`, `npm run evidencia -- 12` (HTML + JSON), `npm run cobertura` (con un front de mentira: selectores, pantallas e identificadores), `entorno-local` (levantar, estado y bajar, sólo lo que levantó), webServer con el back y el front del `.env`, y una corrida con el diagnóstico y el resumen de Claude haiku (8 s). El CSS y el visor de capturas del informe son idénticos byte a byte a los de un informe del origen. `probar-armar-suite-e2e`: 29 casos (eran 25). `probar-armar-e2e`: 23 (eran 17). `probar-cobertura-e2e`: 8 (eran 6). `verificar-skills` en OK | aplicada 2026-12-14 (fases 2 a 4) · sin auditoría independiente (pendiente: la lanza el coordinador) |

## Qué se descartó y por qué

- **Poner el `#<id>` de la Historia en el `describe`, como hacía el esqueleto de la fase 1.** Se descartó: la cobertura, la evidencia y el reporter del origen cuentan como Tarea cada `#<número>` de un título, así que la Historia 7 se habría contado como la Tarea 7. La Historia va en un comentario sobre cada test (lo que ya leía `bin/cobertura-e2e.py`) y la Tarea en el `describe`.
- **Copiar `skills/`, `scripts/sincronizar-skills.mjs`, `scripts/pre-commit.mjs` y `.githooks/`.** Existían porque la suite del origen es un repositorio aparte: en el template la suite vive en `qa/e2e/`, las skills están en `cerebro-digital/configuracion-ia/skills/` y los hooks son los del repositorio.
- **Mantener `levantar-back.mjs` con Maven y Quarkus.** Es de un stack y arma un `pom` aparte para esquivar un problema de ese back: quedó genérico (corre el comando del `.env`) y la receta de Maven va como ejemplo en el README.
- **Copiar `.npmrc` con el registro interno, `renovate.json` y `package-lock.json`.** Son del cliente o los genera la instalación. Queda `.npmrc` con `save-exact=true`.
- **Que un script del molde publique en el tablero.** `evidencia-resumen.mjs` arma el comentario en HTML y en Markdown (para el formato que muestre el tablero de `DEC-006`) y no escribe: publicar es de las skills, con su «sí».
- **Mantener Edge como navegador por defecto, como en el origen.** Se descartó: no está en todas las máquinas ni en todos los sistemas. El default pasó a `chromium`, el que baja `npx playwright install chromium`; Edge y Chrome quedan por `E2E_CANAL`.

## Qué salió mal y su causa

| Qué salió mal | Causa (no una persona) | Cómo se evita la próxima |
|---|---|---|
| El renombre de `totalPlanificados` y `planificadas` (el grep de términos del negocio los encontraba por la raíz «planific») dejó una referencia sin cambiar y `npm run tipos` dio un error | Se cambió con una búsqueda de texto en cada archivo, sin compilar después | Se compiló en la instalación real y el error apareció antes del commit: `npm run tipos` es parte de la salida del lote |
| Un `\f` de una ruta de Windows (`..\..\front`) dentro de un texto de Python quedó como un salto de página dentro del `MANUAL.html` | El texto del script no era crudo | Se buscó el carácter en el archivo generado y se corrigió; el control de caracteres de control del hook lo habría frenado igual |
| La variable `datosDePrueba` del origen coincidía con el grep (`osde` dentro de «dat**osDe**Prueba») | El término del cliente es una subcadena de un nombre común | Se renombró a `conDatosPrueba`: el grep da 0 y no se tapó con una excepción |
| `npm run cobertura` marcó un selector roto («…») que no existía | La expresión que busca `locator('#…')` leyó un comentario del Page Object de ejemplo | Se reescribió el comentario sin esa forma; los comentarios del ejemplo no llevan literales de selector |
| La lista de exclusión de `armar-suite-e2e.py` incluía `evidencias`, y con la copia fiel esa carpeta trae un `README.md` que sí es del molde | La lista de la fase 1 asumía que `evidencias/` sólo tenía lo que deja una corrida | `de_corrida()`: de `evidencias/` sólo se copia su README, con casos propios; `.back-local` y los `.html` también entran en la lista y en la revisión |
| `automation-id` en el README y el MANUAL se leía como «atributo fijo del cliente» | Se describió el valor alternativo de `DEC-003` con su nombre propio | En el molde se habla de «el atributo de identificación (`data-testid` por defecto)»; `automation-id` queda sólo en `bin/` y en `DEC-003` |

## Qué se aprendió

- Una copia fiel se hace copiando archivo por archivo y cambiando sólo lo que nombra al negocio; reescribir «con las mismas ideas» (la fase 1) dejó un informe de 134 líneas contra las 732 del origen. Comparar el HTML generado contra uno del origen (CSS y visor idénticos) es la prueba de que no se perdió función.
- Dos trazas sólo conviven si una vive en los títulos y la otra en los comentarios; la prueba que cruza `armar-e2e.py`, `cobertura.mjs` y `cobertura-e2e.py` es la que lo garantiza.
- Un grep de términos del negocio que usa subcadenas cortas (`osde`) encuentra nombres comunes: conviene correrlo seguido durante la copia, no sólo al final.

## Qué queda pendiente

| Pendiente | Mejora | Por qué no entró |
|---|---|---|
| Auditoría independiente de este lote | M-108 | La lanza el coordinador al final, con otro agente de contexto limpio; hasta entonces la fila dice «sin auditoría independiente» |
| Publicar la evidencia en el tablero con su «sí» (G4), el gate de inventario antes de correr contra un ambiente (`bin/activo-autorizado.py`) y las skills de referencia | M-108 (fase 3) | Las hace otro worker en paralelo, en otro worktree |
| Las recetas de Maven y de .NET del README, la prueba con Edge o Chrome (`E2E_CANAL`) y `npm run informe` en Linux o Mac | M-108 | Sólo se probó Node, con el Chromium de Playwright y en Windows; las recetas van como ejemplos «sin probar acá» |
| La línea de `automatizar-e2e/SKILL.md` que nombra `objetos/` (el molde ahora usa `src/paginas/`) | M-108 | El `SKILL.md` es del otro worker; se avisa al coordinador |
| Pruebas de escritorio y móvil | M-108 | Fuera del molde de Playwright |

## Auditorías hechas

| Qué se auditó | Quién (motor, contexto limpio, sólo lectura) | Veredicto | Qué se hizo |
|---|---|---|---|
| M-108 fases 2 a 4: el molde fiel, `armar-suite-e2e.py`, `armar-e2e.py` y sus pruebas, sobre el commit `961a3b2` | Otro agente con contexto limpio, que lanza el coordinador | SIN DATOS (pendiente: todavía no se hizo) | Nada: la fila de `mejoras.md` queda «sin auditoría independiente» hasta que se haga y se registre su veredicto |
