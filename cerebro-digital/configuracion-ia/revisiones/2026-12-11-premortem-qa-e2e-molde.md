---
id: 2026-12-11-premortem-qa-e2e-molde
tipo: revision
estado: F-Draft
modulo: general
title: "Premortem: molde de pruebas de punta a punta en qa/ (M-108, fase 1)"
description: Lote M-108, decisión del dueño; lleva lo genérico del proyecto e2e de Playwright de un cliente al molde de qa/ del template, sin datos del cliente.
tags: [revisiones, premortem, M-108, qa, playwright]
mejoras: [M-108]
last_updated: 2026-12-11
author: "equipo"
---

# Premortem — molde de pruebas de punta a punta en qa/ (fase 1)

> Se escribe antes de construir. El análisis del origen (solo lectura) está en `borrador/` del núcleo que lo hizo;
> este premortem toma sus decisiones como dadas.

## Qué se va a hacer

- **Lote:** M-108 (fase 1 de cuatro; las fases 2 a 4 quedan en la fila de `mejoras.md`).
- **Objetivo, en una frase:** que cualquier proyecto nuevo arranque sus pruebas de punta a punta con un molde probado,
  sin traer datos del cliente de origen, y que la traza `Historia #id · Escenario: <título>` siga siendo la que lee
  `bin/cobertura-e2e.py`.
- **Cómo se va a construir:** el molde en `qa/plantillas/playwright/` con todo por variables de entorno; el copiado
  con `bin/armar-suite-e2e.py` (que no pisa y rechaza un molde con datos del cliente); la prueba de ese script y del
  esqueleto; un grep final sobre el molde. Lo audita otro agente con contexto limpio. La compilación de TypeScript
  queda SIN DATOS (no se instala nada en esta fase).

## Imaginemos que fracasó: por qué

| # | Causa del fracaso | Probabilidad (alta · media · baja) | Impacto (alto · medio · bajo) | Señal temprana que la delata |
|---|---|---|---|---|
| 1 | Un dato del cliente (dominio, puerto, ruta de otro repo, nombre de tarjeta) queda en el molde y se propaga a cada proyecto nuevo | Media | Alto | El grep de `qa/plantillas/` y la prueba de `armar-suite-e2e` con URLs o nombres |
| 2 | El molde no compila o no corre por una versión mal fijada o por un import que no existe | Media | Medio | `package.json` con rangos (`^`) en vez de versiones exactas; `fixtures.ts` sin `paso` exportado |
| 3 | La traza cambia y `cobertura-e2e.py` deja de ver los Escenarios: parecen sin prueba aunque estén | Baja | Alto | `probar-cobertura-e2e.py` en rojo; el esqueleto escribe una traza distinta de la del origen |
| 4 | `armar-suite-e2e` pisa una suite que la persona ya tenía | Baja | Alto | Un archivo distinto del molde que se reescribe sin aviso |
| 5 | El atributo de identificación queda en `data-testid` cuando DEC-003 dice `automation-id` (o al revés) | Media | Medio | DEC-003 fijado y el script que deja el default con un aviso que nadie lee |
| 6 | Una URL externa corre como si fuera local: la IA queda encendida y el informe no lo dice (aquí la IA no existe en la fase 1, pero la marca de ambiente sí) | Baja | Medio | Un informe sin el aviso de «externo» al apuntar a otro host |
| 7 | La evidencia queda versionada por accidente (`borrador/` o una carpeta del molde) | Baja | Alto | `git status` con `evidencias/` o `resultados/` |
| 8 | La fase 1 se toma como «listo para correr contra DESA» y alguien corre contra un ambiente sin el gate de inventario (fase 2) | Media | Alto | Una corrida con URL externa sin aviso en el informe |

## Qué se cambia en el diseño por cada causa

| # | Cambio en el diseño (antes de construir) | Si no se cambia nada, por qué se acepta el riesgo |
|---|---|---|
| 1 | El molde no tiene URLs ni nombres: `E2E_BASE_URL` con `localhost` por defecto; `bin/armar-suite-e2e.py` y su prueba buscan URLs no locales y las palabras prohibidas que cada persona pasa por variable (no se escriben en el repositorio) | — |
| 2 | Versiones exactas en `package.json` (las del origen, sin `^`), sin `package-lock.json`; la compilación queda SIN DATOS hasta que la persona instale | — |
| 3 | La prueba del esqueleto mira la traza con la misma expresión regular que `cobertura-e2e.py` y se corre junto con ella | — |
| 4 | El copiado no pisa: un archivo existente se deja como está y se reporta; si difiere del molde, sale con HALLAZGO | — |
| 5 | El atributo sale de la fila de DEC-003 sólo si no tiene `⚠`; si no, queda el default y el script lo dice en su salida | — |
| 6 | La clasificación `local` o `externo` sale de la URL (como `presentacionDe` del origen), no de una etiqueta; el informe lo muestra en la cabecera | — |
| 7 | `.gitignore`: `qa/**/resultados/`, `qa/**/evidencias/`, `qa/**/.auth/`, `qa/**/node_modules/`; la evidencia va a `borrador/e2e/<id>/` (ya ignorado) | — |
| 8 | La fase 1 no publica ni apunta a externos sin aviso; la marca de externo es visible en el informe y en la evidencia, y el gate queda como fase 2 | Se acepta que un externo sea posible en fase 1 si la persona lo pone a mano, con el aviso en pantalla |

## Cómo se va a medir

- **Qué número dice que salió bien:** la prueba `bin/probar-armar-suite-e2e.py` en OK (todos sus casos); `bin/probar-armar-e2e.py` en OK
  con los casos nuevos del `paso()`; `bin/probar-cobertura-e2e.py` en OK; `verificar-skills.py`, `probar-hook.py` y
  `probar-sync-espejos.py` en OK; un grep sobre `qa/plantillas/` con 0 coincidencias con los patrones del cliente.
- **Con qué se mide:** esas pruebas de `bin/` (nunca `probar-reglas*`: llaman a modelos); el grep de patrones; `git status`
  limpio de `resultados/`, `evidencias/` y `.auth/`.
- **Qué número dice que hay que frenar:** un solo caso en FALLA; una coincidencia del grep; una URL no local en el molde.
- **Auditoría independiente:** un agente de sólo lectura y contexto limpio recibe el qué y el porqué (este premortem, la
  fila M-108, la lista de archivos y cómo se corren las pruebas), nunca la conclusión; devuelve gravedad, `archivo:línea`,
  qué pasa y cómo se arregla, con un veredicto OK · HALLAZGO · SIN DATOS.
