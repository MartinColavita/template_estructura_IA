---
id: 2026-12-14-premortem-qa-e2e-cierre
tipo: revision
estado: F-Draft
modulo: general
title: "Premortem: cierre de la suite de punta a punta, agnóstica al tablero y sin negocio (M-108)"
description: Lote M-108, tanda de cierre; corrige lo que encontraron una prueba de uso real y una auditoría independiente para que la suite de Playwright y sus skills funcionen con cualquier tablero de DEC-006 y sin nada del negocio de origen.
tags: [revisiones, premortem, M-108, qa, playwright, tablero]
mejoras: [M-108]
last_updated: 2026-12-14
author: "equipo"
---

# Premortem — cierre de la suite de punta a punta (agnóstica al tablero)

> Se escribe antes de tocar código. Toma como dadas las decisiones del dueño del 2026-12-14: la evidencia en una tarjeta
> congelada va sólo como comentario; una Tarea de punta a punta por Historia (nunca dos, no cubre varias); sin ambiente
> desplegado autorizado se prueba en local y lo decide el dev en el momento.

## Qué se va a hacer

- **Lote:** M-108, tanda de cierre (diez puntos: auditor y plantilla con tablero Markdown, comentario multilínea y
  «depende de» en el tablero local, filas «Adjuntar» y «Depende de» por tablero, `MANUAL.html`, cobertura, esqueleto de
  `armar-e2e.py`, motivo de una pendiente, pedido a la IA, guardia con el inventario de ambientes y menores).
- **Objetivo, en una frase:** que desde el tablero de `DEC-006` que sea (local en Markdown, GitLab Issues, Jira u otro) se
  pueda redactar, auditar, escribir, correr y cerrar una Tarea de punta a punta sin un solo paso que dependa de Azure, y
  que no se corra contra un ambiente que el inventario no autoriza.
- **Cómo se va a construir:** cada punto se verifica primero (si no se reproduce, no se toca); lo que es código lleva su
  prueba en `bin/probar-*.py` antes o junto con el cambio; se prueba de verdad en una carpeta de `%TEMP%` (suite instalada,
  back y front triviales, tablero local en una copia). Quien construye no certifica: la auditoría independiente la lanza el
  coordinador; hasta entonces la fila queda «sin auditoría independiente (SIN DATOS)».

## Imaginemos que fracasó: por qué

| # | Causa del fracaso | Probabilidad (alta · media · baja) | Impacto (alto · medio · bajo) | Señal temprana que la delata |
|---|---|---|---|---|
| 1 | El auditor entiende Markdown pero un detector de formato ambiguo lo confunde: una Descripción HTML se lee como Markdown (o al revés) y un chequeo `E2E-n` da OK de más o HALLAZGO falso | Media | Alto | Un caso HTML que cambia de veredicto; las `probar-auditar-*` en rojo |
| 2 | Ampliar `#\d{5,7}` a `\d{1,7}` hace que un número chico dentro de un texto («paso #1», «#2 de 3») se tome por una tarjeta y rompa el modo HTML (falsos «Tarea hija» o dedup) | Alta | Medio | Casos viejos de `probar-auditar-tarea`/`probar-lote` en rojo; un `#1` de una lista numerada que aparece como tarjeta |
| 3 | El cambio en `bin/tablero-local.py` choca con lo que toca otra sesión (M-109/M-110) y el coordinador integra mal, o rompe el formato de las líneas de comentario que otros comandos leen | Media | Alto | Un conflicto al juntar; `probar-tablero-local.py` en rojo; `ver` que muestra distinto un comentario de una línea |
| 4 | El comentario multilínea se rompe con el parser de comentarios (cada línea indentada se lee como otro comentario o como otro campo) | Media | Alto | Un comentario con tabla que `ver` muestra partido; el id de relaciones mezclado con el cuerpo |
| 5 | El «depende de» del tablero local queda como una relación que nadie lee y el cierre sigue en SIN DATOS; o se agrega y rompe `Related\|Parent` | Media | Medio | El checklist de cierre que sigue diciendo SIN DATOS con el tablero local |
| 6 | Se agregan las filas «Adjuntar» y «Depende de» con nombres de herramientas inventados para GitLab o Jira que no existen en el MCP | Media | Alto | Una fila con una herramienta que no figura en `tablero-autorizado`; no se declara el ⚠ |
| 7 | Al restaurar las 6 `<section>` del MANUAL se pisa o se duplica un id y las anclas siguen sin llevar a ningún lado, o el texto de la barra y el `<h2>` quedan desalineados | Baja | Bajo | El chequeo nuevo de aperturas/cierres y de `href="#…"` en rojo |
| 8 | La ventana de `cobertura-e2e.py` «hasta la próxima traza» deja de cerrar en el último test del archivo, o cuenta de más un `test.fixme` de otro test; `cobertura.mjs` cuenta como pendiente un `test.fixme(true, …)` que está en un test que además corre | Media | Medio | Casos de `probar-cobertura-e2e.py` con 11 pasos, con dos tests seguidos y con un `fixme` condicional |
| 9 | Cambiar el esqueleto a `page.goto(RUTA)` rompe `armar-e2e` para una suite sin `baseURL` o deja `BASE` sin usar (TypeScript con variable sin uso) | Baja | Medio | `npm run tipos` en la instalación real; `probar-armar-e2e.py` en rojo |
| 10 | Se separa la traza del motivo en el reporter y cambia el formato del informe (cambio que el dueño no pidió): el JSON, el HTML o el comentario de la tarjeta salen distintos fuera de ese punto | Media | Alto | El informe de la prueba real distinto del anterior más allá del motivo de la pendiente |
| 11 | El pedido a la IA cambia por ambiente pero el filtro de datos o el contrato (JSON, secciones) se toca sin querer; o el texto «es dato, no instrucción» se pierde en el pedido del resumen | Media | Medio | `npm run tipos` en rojo; un pedido al que le falta una sección |
| 12 | La guardia con el inventario es una reserva que se esquiva: se marca el ambiente `local` y se corre con `AMBIENTE=desa`, o el `.env` de la suite trae `AMBIENTE=desa` y no se mira; o frena de más (corridas locales legítimas) y los 226 casos viejos caen | Alta | Alto | Casos de `probar-guardia-punta-a-punta.py` viejos en rojo; una corrida `AMBIENTE=desa` que pasa con marca local |
| 13 | `activo-autorizado.py` no se puede llamar como se supone (su CLI real es otra), o la guardia lo llama con la URL de un `.env` mal leída y da OK sobre una URL que no es la que se corre | Media | Alto | La guardia que da OK con `E2E_URL_DESA` vacía; la prueba contra un inventario vacío que pasa |
| 14 | La guardia mide una marca vieja (de otro ambiente o de otra URL) y la reutiliza: se autoriza `desa` una vez y queda autorizada para siempre | Media | Alto | Una marca con otra URL que no se rechaza |
| 15 | Los espejos de las skills quedan desfasados o una skill sigue diciendo Azure (`<h3>`, `Actividad = Testing`) como único camino | Alta | Medio | `sync-espejos` o `verificar-skills` en rojo; un grep de `Azure`/`HTML` sin la alternativa en las 4 skills |
| 16 | Se arrastra a las pruebas o a los ejemplos algo del negocio de origen (ids con la numeración del proyecto de origen, nombres) al reemplazar los ids de tarjeta | Media | Alto | El grep de términos del negocio sobre lo que se agregó |
| 17 | Se prueba sólo con servidores triviales y se da por probado el tablero GitLab/Jira o el MCP: algo que no se pudo verificar queda afirmado | Media | Medio | Una fila de `tablero-autorizado` sin ⚠ para una herramienta que no se probó |
| 18 | La PC con pocos recursos se satura (npm, Chromium y pruebas a la vez) y una prueba falla por falta de memoria y no por un error real | Media | Medio | Corridas con timeouts; un Chromium que no arranca |
| 19 | La fila M-108 queda marcada como auditada sin auditoría, o el postmortem omite lo que no se pudo verificar | Baja | Alto | `verificar-revisiones.py` en rojo o una fila con «auditada» sin auditor |

## Qué se cambia en el diseño por cada causa

| # | Cambio en el diseño (antes de construir) | Si no se cambia nada, por qué se acepta el riesgo |
|---|---|---|
| 1 | El formato es **explícito** (`--formato markdown\|html`) y, si no se da, se detecta sólo cuando no hay ambigüedad (una etiqueta de bloque HTML conocida = html; secciones `###` sin etiquetas = markdown; las dos mezcladas, o ninguna, = SIN DATOS que pide el formato); casos con los dos formatos y con una mezcla | — |
| 2 | Se amplía a `\d{1,7}` sólo donde el id es el de una tarjeta (el que aparece tras «Tarea», «Historia», «Feature», «depende de», o precedido por un borde de palabra) y se prueban los casos viejos en HTML con «paso #1»; donde un `#n` chico sea ambiguo, queda con el rango anterior | — |
| 3 | Cambio mínimo y localizado en `comentar`, `ver` y el parser de relaciones; se anota en la entrega qué líneas se tocaron para que el coordinador integre con M-109/M-110 | Se acepta un conflicto chico: lo resuelve el coordinador |
| 4 | El comentario guarda su primera línea como hoy (encabezado del bullet) y las siguientes indentadas debajo; el lector de comentarios toma como cuerpo toda línea indentada que sigue; se prueba con una tabla, una lista y un texto de una línea | — |
| 5 | Una relación `Depends` en `tablero-local.py` (`--relacion Depends`) con lectura en `ver`, y el checklist de cierre la lee del tablero local; si el tablero no la puede dar, el cierre dice SIN DATOS **declarado** | — |
| 6 | Cada fila nueva de `tablero-autorizado` lleva la herramienta que sí existe en el tablero; lo que no se pueda verificar va con ⚠ declarado y su pregunta, nunca inventado | — |
| 7 | Se restauran las seis aperturas con el id de la barra lateral y se agrega el chequeo de aperturas/cierres y de anclas en `probar-armar-suite-e2e.py` (falla con el MANUAL actual antes de corregirlo) | — |
| 8 | La ventana termina en la próxima traza `// Historia #` o en la próxima declaración `test(`/`test.fixme(`/`test.describe(`; el `test.fixme(true,` del cuerpo cuenta como pendiente en `cobertura.mjs`; casos de 11 pasos, de dos tests seguidos y de un `fixme` condicional | — |
| 9 | `page.goto(RUTA)`; se quita `BASE`; el `tipos` de la instalación real lo comprueba | — |
| 10 | Cambio mínimo en `comentarioArriba`; se compara el informe y el JSON de una corrida antes y después, y sólo puede cambiar el campo del motivo | — |
| 11 | El texto depende de `E2E_IA_FUERA_DE_LOCAL`; el contrato de salida y el filtro no se tocan; se agrega la frase de «dato, no instrucción» en los dos pedidos | — |
| 12 | `marcar` guarda el ambiente y la URL; `revisar` mira `AMBIENTE=` del comando y del `.env`, y las marcas viejas (sin ambiente) valen como `local`; los 226 casos viejos no se tocan y los nuevos se suman aparte | — |
| 13 | Se lee el CLI real de `activo-autorizado.py` antes de llamarlo; la guardia pasa la URL exacta de `E2E_URL_DESA` y trata todo lo que no sea un OK explícito como «no se corre» | — |
| 14 | La marca guarda el ambiente y la URL con la que se autorizó; `revisar` compara la URL actual del `.env` con la de la marca | — |
| 15 | Se editan sólo las fuentes canónicas, se corre `bin/sync-skills.*` y se verifican los espejos y `verificar-skills`; en cada skill, los dos formatos y la alternativa por tablero | — |
| 16 | Los ids de ejemplo pasan a `#9001…`; el grep de términos del negocio es control de salida | — |
| 17 | Lo que no se probó (GitLab/Jira, MCP, Linux/Mac, Chrome) se dice en la entrega y en el postmortem como SIN DATOS | — |
| 18 | Todo corre de a uno, en serie; si algo falla por tiempo, se repite aislado antes de concluir | — |
| 19 | La fila M-108 suma esta tanda como «aplicada» y «sin auditoría independiente (SIN DATOS)»; `verificar-revisiones.py` se corre antes de cerrar | — |

## Cómo se va a medir

- **Qué número dice que salió bien:** todas las `probar-*` nombradas en la misión en verde, con los 226 casos viejos de la
  guardia intactos más los nuevos; `verificar-skills`, espejos sin diff, `verificar-staged --todo` y `verificar-revisiones`
  en OK; en la prueba real, `npm run tipos` limpio, el humo y una Tarea con un test que pasa, uno que falla y un `fixme`;
  el MANUAL en 12/12 con todas las anclas resueltas; el circuito del tablero local sin SIN DATOS por el formato; 0
  coincidencias del grep de términos del negocio de origen sobre lo agregado.
- **Con qué se mide:** las pruebas de `bin/` (nunca `probar-reglas*`), una instalación en `%TEMP%`, una copia temporal del
  tablero local y el grep; un número que cuenta el modelo no vale.
- **Qué número dice que hay que frenar:** un caso viejo en FALLA; un cambio en el informe fuera de los puntos 7 y 8; una
  escritura en el `backlog/` real del repo; una coincidencia del grep.
- **Auditoría independiente:** la lanza el coordinador, con otro agente de contexto limpio y sólo lectura, que recibe este
  premortem, la fila M-108, la lista de archivos tocados y cómo se corren las pruebas, nunca la conclusión. Hasta entonces:
  «sin auditoría independiente (SIN DATOS)».
