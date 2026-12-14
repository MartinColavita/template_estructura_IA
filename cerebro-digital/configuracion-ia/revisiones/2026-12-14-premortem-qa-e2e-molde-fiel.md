---
id: 2026-12-14-premortem-qa-e2e-molde-fiel
tipo: revision
estado: F-Draft
modulo: general
title: "Premortem: molde de pruebas de punta a punta, copia fiel del origen y sin negocio (M-108, fases 2 a 4)"
description: Lote M-108 fases 2 a 4, decisión cerrada del dueño; reemplaza el molde simplificado de la fase 1 por una copia fiel de la suite de Playwright que se usa en el trabajo, sin nada del negocio ni del cliente.
tags: [revisiones, premortem, M-108, qa, playwright]
mejoras: [M-108]
last_updated: 2026-12-14
author: "equipo"
---

# Premortem — molde de pruebas de punta a punta, copia fiel (fases 2 a 4)

> Se escribe antes de construir. El origen (la suite de Playwright de un proyecto de trabajo, rama `main`) se lee y no se toca;
> este premortem toma como dada la decisión del dueño: **copia fiel**, misma estructura, mismos comandos y mismo informe,
> sin nada del negocio ni del cliente, y sin el tablero de un proveedor en particular (la evidencia se publica en el tablero de `DEC-006`).

## Qué se va a hacer

- **Lote:** M-108, fases 2 a 4 (la fase 1 está aplicada y auditada; este lote la reemplaza por el molde fiel). Las skills de
  referencia de la fase 3 las hace otro worker en paralelo, en otro worktree: acá sólo se tocan el molde, los scripts de `bin/`
  que lo arman y lo miden, y los documentos de `qa/`.
- **Objetivo, en una frase:** que quien clone el template tenga, desde la instalación hasta los reportes, lo mismo que se usa
  en el origen (informe HTML con el mismo formato, diagnóstico con IA, evidencia por Tarea, cobertura, entorno local, manual),
  con cada dato del negocio reemplazado por una variable del `.env` o por un ejemplo ficticio.
- **Cómo se va a construir:** copiar cada archivo del origen y cambiar sólo lo que nombra al negocio; el molde reemplaza al de
  la fase 1; `bin/armar-suite-e2e.py` y `bin/armar-e2e.py` se adaptan a la estructura nueva con casos nuevos en sus pruebas;
  se instala y se corre de verdad en una carpeta no versionada, y se compara el informe contra uno del origen. Lo audita otro
  agente con contexto limpio (lo lanza el coordinador).

## Imaginemos que fracasó: por qué

| # | Causa del fracaso | Probabilidad (alta · media · baja) | Impacto (alto · medio · bajo) | Señal temprana que la delata |
|---|---|---|---|---|
| 1 | Queda un rastro del negocio o del cliente (un nombre de pantalla, una regla, un dominio, un puerto, una tarjeta, una ruta de otro repo) en alguno de los ~45 archivos copiados, y se propaga a cada proyecto nuevo | Alta | Alto | El grep de `qa/` con los términos del negocio; `bin/armar-suite-e2e.py` rechazando el molde |
| 2 | «Genericizar» le saca función: el informe, el diagnóstico con IA, el entorno local o la cobertura quedan más pobres que los del origen y el dueño no tiene lo que usa en el trabajo | Media | Alto | El informe del molde con otra estructura que uno del origen; un `npm run` del origen que no existe en el molde |
| 3 | Chocan las dos trazas: el `#<id>` de la Tarea (que cuentan la cobertura, la evidencia y el reporter del origen) y `Historia #<id> · Escenario: <título>` (que lee `bin/cobertura-e2e.py`). Una Historia numerada en un título se cuenta como si fuera una Tarea | Alta | Alto | Una prueba con `Historia #7` en un título que aparece en `npm run cobertura` como «Tarea #7» |
| 4 | El código no compila o no corre al sacar el negocio: un import a un Page Object que ya no está, un tipo de un dato que se borró | Media | Medio | `npm run tipos` con errores en la instalación real |
| 5 | El entorno local deja de ser seguro: baja un proceso que no levantó él, o la IA recibe datos reales fuera de local, o una clave viaja al proceso de la IA | Baja | Alto | Casos de `entorno-local.mjs` sin la huella (número y hora de inicio); `E2E_IA_FUERA_DE_LOCAL` que no hace falta; las variables `E2E_CLAVE`, `E2E_USUARIO` y `E2E_DB_*` pasando al hijo |
| 6 | `bin/armar-suite-e2e.py` da falsos positivos o falsos negativos sobre un molde diez veces más grande: un enlace de documentación lo frena, o `evidencias/README.md` no se copia por estar en la lista de exclusión, o `MANUAL.html` queda sin revisar porque la revisión sólo mira `.md`, `.ts`, `.mjs` y `.json` | Alta | Medio | La primera corrida de `armar-suite-e2e.py` sobre el molde nuevo |
| 7 | Quien ya copió el molde de la fase 1 se encuentra con otros nombres de carpeta y de variable (`soporte/` por `src/soporte/`, `E2E_AMBIENTE` por `AMBIENTE`, `borrador/e2e/` por `evidencias/`) y `armar-suite-e2e.py` le informa HALLAZGO en cada archivo | Media | Bajo | Un proyecto con la fase 1 que vuelve a correr el script |
| 8 | La evidencia, el `.env`, la sesión del login o el back local generado quedan versionados por accidente, o la evidencia (que puede traer capturas de una pantalla real) se publica sin el «sí» | Media | Alto | `git status` con `evidencias/`, `resultados/`, `.auth/` o `.back-local/`; un script que escribe en el tablero |
| 9 | Dos workers tocan los mismos archivos (`mejoras.md`, `automatizar-e2e/references/playwright.md`) y el coordinador integra mal | Media | Medio | Un conflicto al juntar las dos ramas |
| 10 | Se da por «instalado y verificado» algo que sólo se probó contra un servidor trivial: la receta de Maven/Quarkus o la de .NET, que no se pueden correr acá, quedan documentadas como si se hubieran probado | Media | Medio | El README que afirma que una receta anda sin haberla corrido |

## Qué se cambia en el diseño por cada causa

| # | Cambio en el diseño (antes de construir) | Si no se cambia nada, por qué se acepta el riesgo |
|---|---|---|
| 1 | Se copia archivo por archivo y se cambia sólo lo que nombra al negocio, con el grep de términos del negocio como control de salida; lo que sólo existe en el origen porque es un repo aparte no se copia; cada exclusión queda anotada en la entrega | — |
| 2 | Misma estructura de carpetas (`src/auth`, `config`, `datos`, `informe`, `paginas`, `soporte`, `scripts`, `tests`), mismos `npm run`, mismos módulos del informe; se compara el HTML generado con uno del origen y se anota cada diferencia | — |
| 3 | La traza de la Historia (`// Historia #<id> · Escenario: <título>`) va **en un comentario sobre cada test**, nunca en un título: así `bin/cobertura-e2e.py` la sigue leyendo y la cobertura, la evidencia y el reporter sólo cuentan el `#<id>` del `describe`. El esqueleto de `armar-e2e.py` deja de poner `Historia #<id>` en el `describe`; se prueba con un caso que cruza las dos coberturas | — |
| 4 | Se instala de verdad (`npm install`, `npm run tipos`, `npm run listar`) y se corre `humo` contra un servidor local trivial | — |
| 5 | Se conservan sin cambios la verificación por huella de `entorno-local.mjs`, el filtro de variables antes de lanzar la IA, y «sólo en local» como valor por defecto del diagnóstico con IA | — |
| 6 | La prueba de `armar-suite-e2e.py` suma casos: `evidencias/README.md` sí se copia y `evidencias/<otra cosa>` no; el `.html` entra en la revisión; el molde nuevo corre OK; los enlaces de documentación no llevan URL | — |
| 7 | Es un molde que se copia una vez por proyecto: se documenta el paso de la fase 1 a esta en el README; el script ya informa sin pisar. No se mantiene la compatibilidad con los nombres viejos | Se acepta: la fase 1 estuvo aplicada tres días y ningún proyecto la usa todavía |
| 8 | `.gitignore` de la raíz y el del molde con `.back-local/`, `resultados/`, `evidencias/*` (menos su README), `.auth/`, `node_modules/` y `.env`; ningún script del molde escribe en el tablero (eso es de las skills, con su «sí») | — |
| 9 | Sólo se tocan los archivos que la misión nombra; la fila M-108 de `mejoras.md` y `playwright.md` se editan con el mínimo cambio, para que el coordinador los junte sin conflicto | Se acepta un conflicto chico en `mejoras.md`: lo resuelve el coordinador |
| 10 | Lo que no se corrió se dice: las recetas por stack van como ejemplos «sin probar acá»; el único stack probado es Node | — |

## Cómo se va a medir

- **Qué número dice que salió bien:** 0 coincidencias del grep de términos del negocio sobre `qa/`; `bin/probar-armar-suite-e2e.py`,
  `bin/probar-armar-e2e.py` y `bin/probar-cobertura-e2e.py` en OK con sus casos nuevos; `verificar-skills.py` y
  `verificar-revisiones.py` en OK; en la instalación real, `npm run tipos` sin errores, `npm run listar` con las pruebas
  del molde, `humo` en verde con el informe en `resultados/informes/<fecha>/index.html` y `ultimo.html`, y `npm run evidencia`
  y `npm run cobertura` corriendo.
- **Con qué se mide:** esas pruebas de `bin/` (nunca `probar-reglas*`: llaman a modelos); el grep; la instalación real en una
  carpeta no versionada de `borrador/`; la comparación del informe contra uno del origen; `git status` limpio de lo que se genera.
- **Qué número dice que hay que frenar:** una sola coincidencia del grep; un caso en FALLA; un error de `npm run tipos`; una
  estructura de informe que no coincide con la del origen sin una razón anotada.
- **Auditoría independiente:** la lanza el coordinador al final, con otro agente de contexto limpio y sólo lectura, que
  recibe el qué y el porqué (este premortem, la fila M-108, la lista de archivos y cómo se corren las pruebas), nunca la
  conclusión. Hasta entonces, la fila queda «auditoría pendiente»: no se marca como auditada.
