---
id: 2026-12-14-premortem-qa-e2e-pendientes
tipo: revision
estado: F-Draft
modulo: general
title: "Premortem: pendientes de M-108 (ruteo de las skills de punta a punta, Jira y GitLab, navegador por defecto)"
description: Lote M-108, tanda de pendientes, parte B (ruteo medido con el modelo, adjuntar y «depende de» de Jira y GitLab contra la documentación, y el navegador por defecto); qué puede salir mal y cómo se detecta.
tags: [revisiones, premortem, M-108, qa, playwright, puerta-de-skills, tablero]
mejoras: [M-108]
last_updated: 2026-12-14
author: "equipo"
---

# Premortem — pendientes de M-108 (parte B)

> Se escribe antes de tocar nada. Toma como dadas las decisiones del dueño del 2026-12-14: no hay un tablero de prueba
> autorizado (se verifica contra la documentación oficial y el esquema del MCP, sin escribir en ningún tablero); el
> navegador por defecto del molde queda `chromium` (Edge y Chrome por `E2E_CANAL`); la receta de .NET queda sin probar
> porque el dueño no autoriza instalar el SDK. La parte A (otro worker) prueba la guardia con el hook real,
> `E2E_API_URL` y `--env-file`, `env-cmd`, Chrome y Edge, Linux (WSL) y la receta de Maven; esta parte no toca
> `bin/guardia-punta-a-punta.*`, `bin/README.md` ni `qa/`.

## Qué se va a hacer

- **Lote:** M-108, tanda de pendientes (parte B).
- **Objetivo, en una frase:** que un pedido de punta a punta lo atienda la skill correcta (medido con el modelo, no con
  el buscador), que las filas de adjuntar y de «depende de» de Jira y de GitLab digan lo que la documentación y el
  esquema del MCP verifican (y lo que sigue SIN DATOS), y que el navegador por defecto quede decidido por escrito.
- **Cómo se va a construir:** el corpus (`frases.md`, `frases-control.md`, `sinonimos.md` si corresponde) se amplía primero y
  se mide después; si el modelo rutea mal, se corrige la `description` de la skill que falla (sin pasar 1024
  caracteres) o la línea de `AGENTS.md`, se regeneran los espejos y se vuelve a medir. Las filas de los tableros se
  leen de la documentación (Context7 o la propia de cada API) y del esquema de las herramientas del MCP que el template
  documenta. Quien construye no certifica: la auditoría independiente la lanza el coordinador; hasta entonces, la fila
  queda «sin auditoría independiente (SIN DATOS)».

## Imaginemos que fracasó: por qué

| # | Causa del fracaso | Probabilidad (alta · media · baja) | Impacto (alto · medio · bajo) | Señal temprana que la delata |
|---|---|---|---|---|
| 1 | El ruteo medido sale inflado: los pedidos nuevos copian las palabras de la `description` de la skill, o se escriben sabiendo cuál es la respuesta, y el acierto no dice nada del uso real | Alta | Alto | Un 100 % redondo sobre pedidos que se parecen en 60 % o más a la descripción; ningún pedido con otras palabras |
| 2 | Se ajusta la skill con el juego de control y deja de ser control: un pedido de `frases-control.md` que falla se corrige tocando la `description` y se vuelve a medir con ese mismo juego | Media | Alto | Un cambio de `description` justificado por un pedido de `frases-control.md` y no de `frases.md` |
| 3 | Las cuatro skills nuevas se confunden entre sí y con `disenar-pruebas`, `automatizar-e2e` y `desarrollo`: «escribí las pruebas de punta a punta» cae en `automatizar-e2e` (que ya dice ese texto literal) cuando el pedido es de una Tarea del tablero de desarrollo, o al revés | Alta | Medio | Un par de skills que se llevan los mismos pedidos en la tabla de fallas de `--probar-modelo` |
| 4 | Se corrige una `description` y se pasa del límite de 1024 caracteres, o se agranda `escribir-pruebas-punta-a-punta` (ya cerca del tope) y `verificar-skills` queda en rojo | Media | Medio | `verificar-skills` en rojo; el conteo de caracteres de la skill sobre 1000 |
| 5 | Una `description` corregida para que ruteen las nuevas le roba pedidos a otra skill que ya acertaba: el acierto de `frases.md` baja en otra sección | Media | Alto | La corrida de los dos juegos completos muestra fallas en skills que no se tocaron |
| 6 | El índice de la puerta de `desarrollo` (`references/indice-seccion.md`) o los espejos (`.claude/skills/`, `.agents/skills/`) quedan desfasados tras tocar una `description` | Alta | Medio | `puerta-skills --verificar` o `verificar-skills` en rojo; un espejo con diff |
| 7 | Los pedidos nuevos traen negocio de un cliente o PHI, o se numeran con ids que parecen reales | Baja | Alto | El grep de términos del negocio sobre lo agregado; un id que no sea de ejemplo |
| 8 | La corrida con el modelo falla por cuota, por un `claude` que no está o por una respuesta ilegible, y se informa un acierto de otra cosa (el buscador orientativo) como si fuera el del modelo | Media | Alto | La salida 2 (SIN DATOS) de `--probar-modelo`; un informe sin la línea de la tanda ni el modelo usado |
| 9 | La corrida del modelo se registra (`--registrar`) con un juego a medias o con un número que no se corresponde con los archivos finales (se editó una frase después de medir) | Media | Medio | La versión del juego (sha256) de `corridas.md` distinta del archivo de la rama |
| 10 | Se escribe en `tablero-autorizado.md` y en `00-index.md` una herramienta o un parámetro de Jira o de GitLab que la documentación no confirma, o de memoria, y el ⚠ se cambia por una afirmación falsa | Media | Alto | Una fila sin fuente (URL o archivo del esquema) o con una herramienta que no figura en el MCP documentado |
| 11 | La documentación consultada es de otra versión o plan: `is_blocked_by`/`blocks` en GitLab existe sólo en un plan de pago, y la fila promete algo que en el plan gratuito no está; o Jira Cloud y Jira Data Center difieren en la API | Alta | Medio | Una fila sin el plan o la versión; el texto de la documentación que dice «Premium» o «Cloud» |
| 12 | Se confunde «verificado contra la documentación» con «probado»: la fila sale sin el SIN DATOS y alguien da por bueno un adjunto o un vínculo que nunca se ejecutó | Media | Alto | Una fila sin la frase «sin prueba contra un servidor (SIN DATOS)» |
| 13 | El template documenta un MCP de Jira que no existe (o no lo documenta) y se inventa el esquema: las herramientas de Jira quedan con nombres supuestos | Alta | Alto | Un nombre de herramienta de Jira que no sale de ningún archivo del repo ni de la documentación del proveedor |
| 14 | Por verificar se llama a un MCP o a una API real (aunque sea en lectura) contra un servidor que no está en el inventario autorizado | Baja | Alto | Una llamada `mcp__gitlab-*` o `mcp__azure-devops-*` en el transcript; el GATE de GITLAB y el de SERVIDOR lo prohíben |
| 15 | `DEC-011` pierde coherencia: la fila nueva del navegador contradice lo que el README del molde dice del canal, o toca una fila que otro worker (parte A) edita en `bin/README.md` y hay conflicto al integrar | Media | Medio | Un conflicto en el merge; `qa/README.md` o `playwright.md` diciendo `msedge` como default |
| 16 | La receta de .NET parece probada en la fila de M-108 porque se omitió decir que no se corrió | Media | Medio | La fila de M-108 sin «.NET: sin probar (el dueño no autoriza instalar el SDK)» |
| 17 | La PC con pocos recursos se satura (el modelo en tandas de a muchos pedidos, más otra corrida) y la medición falla por tiempo y no por ruteo | Media | Medio | Tandas con errores de tiempo; salida 2 sin causa clara |
| 18 | La fila M-108 queda marcada como auditada sin auditoría independiente, o el postmortem omite lo que no se pudo verificar | Baja | Alto | `verificar-revisiones.py` en rojo; una fila con «auditada» sin auditor |

## Qué se cambia en el diseño por cada causa

| # | Cambio en el diseño (antes de construir) | Si no se cambia nada, por qué se acepta el riesgo |
|---|---|---|
| 1 | Los pedidos se escriben en el registro de quien habla («corré lo de punta a punta de la #9101», «dejá la evidencia en la tarjeta»), y una parte de ellos con sinónimos y sin la jerga de la descripción («probá el flujo completo de la 9101 y subí el resultado a la tarjeta»); se calcula el parecido con las descripciones y se reporta | — |
| 2 | Las frases nuevas entran en las dos mediciones, pero el ajuste de `description` sólo se justifica con una falla de `frases.md`; si falla una de `frases-control.md`, se informa y no se corrige con ella (se escribe otra en `frases.md` que represente el mismo problema, o se declara) | — |
| 3 | Pedidos de contraste en las tres direcciones: de desarrollo con Tarea del tablero → las cuatro skills; de plan de pruebas o armar el esqueleto desde el Gherkin → `disenar-pruebas` / `automatizar-e2e`; de código → `desarrollo`; y de un equipo de QA con su propia herramienta → `disenar-pruebas` o `automatizar-e2e`, nunca las cuatro | — |
| 4 | Antes de editar una `description`, se cuenta; la que está cerca del tope, `escribir-pruebas-punta-a-punta`, no se agranda: se acorta algo para sumar algo o se toca otra | — |
| 5 | Tras cualquier cambio, se vuelven a correr **los dos juegos enteros** y se comparan los fallos con la corrida anterior (que ya está en `corridas.md`); un fallo nuevo en una skill ajena revierte el cambio | — |
| 6 | Siempre `--generar` y `sync-skills`; se verifica `puerta-skills --verificar`, `verificar-skills` y espejos sin diff antes de cerrar | — |
| 7 | Pedidos genéricos (turnos, pedidos, afiliados ya existen en el corpus como ejemplos): números de tarjeta `9101`+ inventados; grep de términos de negocio de origen como control de salida | — |
| 8 | Sólo vale la salida de `--probar-modelo`; el buscador (`--buscar`, `--probar`) se reporta como orientativo y aparte; una salida 2 se informa como SIN DATOS, no como acierto | — |
| 9 | Se mide con la versión final del archivo; si se edita una frase, se vuelve a medir; `--registrar` sólo con el juego completo | — |
| 10 | Cada fila lleva su fuente (URL de la documentación o archivo del esquema del repo, y la herramienta del MCP del template); lo que la fuente no dice, no se escribe | — |
| 11 | Cada fila dice el plan o la versión (GitLab: Free/Premium/Ultimate y el campo `link_type`; Jira Cloud REST v3 y, si difiere, Data Center) | — |
| 12 | El texto del cambio es exactamente: «verificado contra la documentación y el esquema, sin prueba contra un servidor (SIN DATOS)» | — |
| 13 | Se busca primero en el repo (`integracion-azure-mcp/`, `herramientas-por-funcion`, `tablero-autorizado`) qué MCP de Jira documenta el template; si no hay, se dice y el camino de Jira es la API REST de Jira Cloud, sin inventar una herramienta del MCP | — |
| 14 | No se llama a ningún MCP de tablero ni a ninguna API: sólo documentación (Context7 o la de cada API) y los archivos del repo | — |
| 15 | Una fila nueva en `DEC-011` (no se reescribe una existente) y un grep de `msedge` en `qa/`, `automatizar-e2e/` y las skills para confirmar el default; `bin/README.md` y `qa/` no se tocan (son de A); lo que A cambie del navegador se integra después | Se acepta un conflicto chico: lo resuelve la integración posterior |
| 16 | La fila de M-108 dice por escrito qué quedó sin probar (.NET, por decisión del dueño) | — |
| 17 | Las corridas del modelo van de a una y en serie; si un juego falla por tiempo, se repite aislado | — |
| 18 | La fila suma esta tanda como «aplicada» y «sin auditoría independiente (SIN DATOS)»; `verificar-revisiones.py` se corre antes de cerrar (y el postmortem lo escribo después, cuando el coordinador mande el reporte de A) | — |

## Cómo se va a medir

- **Qué número dice que salió bien:** acierto de skill de `--probar-modelo` sobre las frases de punta a punta nuevas (las del
  juego `frases` y las del `frases-control`), con su línea de base: la corrida de `frases-control` del 2026-12-02 (106/106
  en skill, 92/106 en el paso 1) y la de `frases` hoy, medidas antes de cambiar nada; ninguna skill ajena a las cuatro, a
  `disenar-pruebas`, `automatizar-e2e` y `desarrollo` baja respecto de esa línea de base. En los tableros: las dos filas
  (adjuntar y «depende de») de GitLab y de Jira con herramienta o endpoint, plan o versión y fuente, y la frase de SIN
  DATOS.
- **Con qué se mide:** `python -I bin/puerta-skills.py --verificar`, `--probar` (orientativo) y `--probar-modelo --motor
  claude` en los dos juegos; `bin/verificar-skills.py`, `bin/verificar-staged.py --todo` y `bin/sync-skills.*`. Un número
  que cuenta el modelo en el chat no vale. `bin/probar-reglas.py` no se corre.
- **Qué número dice que hay que frenar:** un acierto del modelo en el juego `frases` menor al de la línea de base en una
  skill que no se tocó; una `description` de más de 1024 caracteres; una fila de un tablero sin fuente; cualquier llamada
  a un MCP de tablero.
- **Auditoría independiente:** la lanza el coordinador, con otro agente de contexto limpio y sólo lectura, que recibe este
  premortem, la fila M-108, la lista de archivos tocados, las salidas de `--probar-modelo` y las fuentes citadas de
  cada fila, nunca la conclusión. Hasta entonces: «sin auditoría independiente (SIN DATOS)».
