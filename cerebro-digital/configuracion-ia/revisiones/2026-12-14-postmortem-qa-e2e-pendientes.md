---
id: 2026-12-14-postmortem-qa-e2e-pendientes
tipo: revision
estado: F-Draft
modulo: general
title: "Postmortem: pendientes de M-108 (ruteo de las skills de punta a punta, Jira y GitLab, navegador, guardia y canales)"
description: Cierre de la tanda de pendientes de M-108 (2026-12-14 y 2026-12-15): ruteo medido con el modelo, adjuntar y «depende de» de Jira y GitLab contra la documentación, navegador por defecto, guardia con el hook real, Chrome, Edge, Linux y Maven probados de verdad.
tags: [revisiones, postmortem, M-108, qa, playwright, puerta-de-skills, tablero]
mejoras: [M-108]
last_updated: 2026-12-15
author: "equipo"
---

# Postmortem — pendientes de M-108

> Escrito al cerrar la tanda, con lo que pasó. Premortem del mismo tema: `2026-12-14-premortem-qa-e2e-pendientes.md`.
> Dos workers trabajaron en paralelo: **B** (ruteo, Jira y GitLab, navegador; ramas `m108-pendientes-b`) y **A** (guardia, canales,
> Linux, Maven; rama `m108-pendientes-a`, commits `1173e28` y `e6ada97`, integrada en `15c9a69`).
> Quien construyó no certifica: la auditoría independiente (Opus) la lanza el coordinador (abajo, «Auditorías hechas»).

## Qué se planeó y qué pasó

| Mejora | Qué se planeó | Qué pasó (con números) | Estado final en mejoras.md |
|---|---|---|---|
| M-108 (ruteo de las 4 skills de punta a punta) | Sumarlas al corpus de la Puerta, medir con el modelo (`--probar-modelo --motor claude`, modelo por defecto) y corregir lo que rutee mal sin agrandar `escribir-pruebas-punta-a-punta` | Corpus: **+26 pedidos en `frases.md`** (362 → 388) y **+8 en `frases-control.md`** (106 → 114), genéricos, con contrastes hacia `disenar-pruebas`, `automatizar-e2e`, `desarrollo` y `tickets`. **Antes de ajustar:** `frases` 343/383 = 89,6 % (una tanda descartada: SIN DATOS) y su sección desarrollo **28/60 = 46,7 %**; `frases-control` 103/114 = 90,4 %. La causa: los pedidos de punta a punta caían todos en `pruebas-punta-a-punta` (la línea de `AGENTS.md` mandaba ahí «redactar, escribir y correr» y las skills viajan por nombre), incluso los que antes iban a `automatizar-e2e` y `disenar-pruebas`. **Corrección:** sólo la línea «Por función» de `AGENTS.md` (distingue la Tarea de prueba de una Historia o un flujo) y, aparte, el texto de `cargar-a-azure` y `tickets`; ninguna `description` creció (`escribir-pruebas-punta-a-punta` no se tocó). **Después (corridas registradas en `corridas.md`):** `frases` 380/388 = 97,9 %, 382/388 = 98,4 % y **375/388 = 96,7 % (la última, con el estado final)**; `frases-control` 113/114 = 99,1 %, 114/114 = 100 % y **113/114 = 99,1 % (la última)**; desarrollo 57/61 en la última. Sin tandas contaminadas en las registradas. Buscador orientativo sin cambios (`frases` 52,8 % antes y después; `frases-control` 27,4 % → 28,9 %) | aplicada 2026-12-15 · sin auditoría independiente (SIN DATOS) |
| M-108 (`cargar al tablero` rutea a `cargar-a-azure`) | Que un pedido que no nombra Azure no vaya a la skill de Azure | Causa: no es la descripción (las skills de una sección viajan **sólo por nombre**, `skillOverrides`) sino el **nombre** `cargar-a-azure`, y por diseño es la hoja genérica de «cargar una tarjeta» (su cuerpo lee `tablero-autorizado` y el corpus ya espera `cargar-a-azure` para «creá la tarjeta en el board», «dalo de alta», «subilo al board»). Se neutralizaron las frases de disparo de `cargar-a-azure` y de `tickets` («cargá esto al tablero»), el título y la bajada de `cargar-a-azure` («el nombre es histórico») y la línea de `AGENTS.md` (`tickets` elige la skill; `cargar-a-azure` carga a cualquier tablero de `DEC-006`). **El pedido «cargá al tablero la tarea de prueba de punta a punta que acabamos de redactar» sigue yendo a `cargar-a-azure` en las tres corridas posteriores**: el texto no lo corrige; lo corrige el renombre, que toca 52 archivos y es una propuesta aparte (abajo) | aplicada en lo textual · el renombre queda pendiente |
| M-108 (Jira y GitLab: adjuntar y «depende de») | Cambiar el ⚠ por lo verificado contra la documentación y el esquema, sin escribir en ningún tablero | `tablero-autorizado.md` y `integracion-azure-mcp/00-index.md` con herramienta, parámetros, plan o versión y fuente por celda y la frase «verificado contra la documentación y el esquema, sin prueba contra un servidor (SIN DATOS)». **GitLab:** `create_issue_link` (`link_type` `relates_to`·`blocks`·`is_blocked_by`; `POST /projects/:id/issues/:issue_iid/links`) y `upload_markdown` (`POST /projects/:id/uploads`, 100 MiB por defecto); esquema leído de las herramientas del MCP. **Jira:** `createJiraIssueLink` del MCP de Atlassian (el template decía `createIssueLink`: **corregido**) o `POST /rest/api/3/issueLink` (`outwardIssue` bloquea, `inwardIssue` queda bloqueada); el MCP documentado no trae herramienta de adjuntos, sólo la API REST (`POST /rest/api/3/issue/{key}/attachments`, `X-Atlassian-Token: no-check`). Hallazgo extra: `addCommentToJiraIssue` se renombró `addOrEditJiraIssueComment` en la v2 del MCP de Atlassian (anotado). El template no documenta un MCP de Jira propio y no se leyó el esquema del servidor de Atlassian | aplicada 2026-12-15 · sin auditoría independiente (SIN DATOS) |
| M-108 (navegador por defecto) | Dejar escrita la decisión del dueño | `DEC-011` suma la fila «Navegador por defecto de la suite»: `chromium`; Edge y Chrome por `E2E_CANAL`; firma en `cerebro-digital/log.md` | aplicada 2026-12-14 · sin auditoría independiente (SIN DATOS) |
| M-108 (guardia con el hook real, parte A) | Probar la guardia con Claude Code de verdad, la URL de la API, `--env-file`, `env-cmd` | Hook real en una copia temporal (`claude -p` con haiku, `--strict-mcp-config`, `--allowedTools Bash`): sin marca, `cd qa/e2e && npm test` **frenado** con el mensaje de la guardia y `npm run listar` pasa; con marca local, `AMBIENTE=desa npm test` **frenado** con el mensaje de ambiente, y `node --env-file=.env.desa scripts/correr.mjs` y `E2E_API_URL=<ajena> npm test` también. La guardia mira `E2E_API_URL` y `node --env-file` / `--env-file-if-exists` (entre archivos gana el último; el entorno gana), con estructura interna por capas y la marca con `url_api` validada contra el inventario. `env-cmd` 11.0.0 medido: varios `-f` leen sólo el último; `-e a,b` junta y gana el último; pisa el entorno salvo `--no-override`; la guardia se ajustó a eso. `probar-guardia-punta-a-punta` **388 → 489 casos** (101 nuevos), todos OK; al integrar, corrida propia: **489 casos OK** | aplicada 2026-12-15 · sin auditoría independiente (SIN DATOS) |
| M-108 (canales, Linux y recetas, parte A) | Probar Chrome, Edge, Linux y las recetas de back | `E2E_CANAL=chrome` (158.0.8127.108) y `msedge` (159.0.4402.55): humo y evidencia de una Tarea aprobados. **Linux** (WSL2 Ubuntu 24.04 con WSLg, autorizado por el dueño, Node 26.15.0 portátil verificado con `SHASUMS256.txt`; `libatomic1` por `.deb` extraído sin sudo, en un Linux normal con `apt`): `npm install`, `playwright install chromium` sin `--with-deps`, tipos, listar, humo sin y con pantalla, `npm test`, evidencia aprobada, informe/abrir-informe (sin `xdg-open` no rompe) y `entorno-local` levantar/estado/bajar, **sin cambios de código**; todo borrado de WSL después. **Maven** (Java 21, Maven 3.9.9, Quarkus 3.2.10): la receta original **fallaba por CORS** (Quarkus 3.2 ignora `quarkus.http.cors.enabled`; usa `quarkus.http.cors=true`): corregida en el README del molde; con eso levantar, humo, evidencia aprobada y bajar OK; la primera levantada es lenta (caché de Maven vacía) y `E2E_ESPERA_BACK_S` quedó documentado. **.NET: sin probar** (el dueño no autorizó instalar el SDK; la receta lo dice). **Mac: sin probar** | aplicada 2026-12-15 · sin auditoría independiente (SIN DATOS) |

## Qué se descartó y por qué

- **Ajustar la `description` de `escribir-pruebas-punta-a-punta` o de las otras tres.** La falla no estaba en ellas: las skills de la sección viajan por nombre, y el modelo las elegía por lo que decía `AGENTS.md`. Se tocó la línea y ninguna descripción creció.
- **Ajustar con `frases-control.md`.** Las correcciones de la línea de `AGENTS.md` se justificaron con fallas de `frases.md`; el control sólo midió. Ojo: los 8 pedidos de control que se agregaron **no son a ciegas** (los escribió quien conocía las skills), así que su 99 % no vale como control independiente de esas filas.
- **Un pedido de `frases.md` que falla por naturaleza** (el de «cargá al tablero…») **no se reetiquetó para que pase**: el corpus ya espera `cargar-a-azure` para «creá la tarjeta en el board», y una fila que contradice eso se queda como evidencia de que el nombre confunde.
- **Calificar las tandas con Grep al corpus.** Las cinco corridas intermedias de `frases` salieron SIN DATOS porque el modelo hizo `Grep` sobre `puerta-de-skills/` en una o varias tandas; la guardia anti-trampa las descartó (no se contaron como aciertos). Las tres registradas salieron sin tandas contaminadas.
- **Hacer subsecciones en `desarrollo` para que `pruebas-punta-a-punta` sea subpuerta.** El verificador exigiría una subsección para cada skill de la sección; es un cambio de estructura que no se pidió, y bastaba la línea de `AGENTS.md`.
- **Conectarse al servidor de Atlassian a leer el esquema del MCP.** Habría tocado un servidor externo; se verificó contra la documentación y se dejó SIN DATOS.
- **Escribir o leer en un tablero para probar el adjunto y el vínculo.** Decisión del dueño: no hay tablero de prueba autorizado.

## Qué salió mal y su causa

| Qué salió mal | Causa (no una persona) | Cómo se evita la próxima |
|---|---|---|
| Al sumar las 4 skills, el acierto de la sección desarrollo cayó a 46,7 % y volvieron a fallar pedidos viejos (`automatizar-e2e`, `disenar-pruebas`) | La línea de `AGENTS.md` mandaba todo lo de punta a punta a una skill y las demás viajan sólo por nombre; el premortem lo había previsto (causas 3 y 5) pero no con ese mecanismo | Se midió antes y después con el modelo, no con el buscador (que no cambió y no vio nada); regla: toda skill nueva de una sección con puerta se mide con `--probar-modelo` al sumarse |
| Tres redacciones de la línea de `AGENTS.md` dieron resultados distintos (95,9 % a 97,9 %): una sola oración con dos skills mandaba siempre a la primera; «con su `#NNNN`» hacía que la Historia 9101 pareciera una Tarea | El modelo lee la línea como lista de destinos y como pista del número | La línea nombra **un destino por frase** y distingue por la tarjeta («Prueba de punta a punta: …»), no por tener número |
| Las corridas varían entre 96,7 % y 98,4 % con el mismo código | Variación del modelo entre corridas (el orden de tandas y las semillas son fijos) | Una diferencia de 1 a 2 puntos entre dos corridas no es una mejora ni una regresión; el número que vale se registra con su fecha y se lo compara con una **banda**, no con un punto |
| «Cargá al tablero…» sigue yendo a `cargar-a-azure` aunque se neutralizó el texto | Las skills viajan por nombre y el nombre dice Azure; la descripción casi no pesa | Propuesta de renombre (abajo), no un parche de texto |
| La receta de Maven del README del molde fallaba (CORS) | Estaba escrita para Quarkus 2 y nadie la había corrido | Se corrió de verdad con Quarkus 3.2.10 y se corrigió; el README pasó a decir con qué versión se probó |
| El template citaba `createIssueLink` para Jira (no existe en el MCP de Atlassian) y un nombre de comentario viejo | Se habían escrito de memoria, con ⚠ | Cada celda lleva su fuente; lo que no se pudo leer, SIN DATOS |
| Una inserción de filas del corpus se aplicó dos veces | Se corrió el mismo script con y sin `-I` | Se revirtió con `git checkout` y se volvió a correr una vez; los scripts de edición del corpus no deben ser re-ejecutables sin chequear la ancla |
| Se apagó la PC en medio de la medición | Causa externa | Los cambios estaban en el árbol sin commitear; se revisaron antes de seguir y las mediciones registradas son las de los commits |

## Qué se aprendió

- Con skills que viajan por nombre, el ruteo lo deciden el **nombre** y la línea de `AGENTS.md`; la `description` de una skill de una sección con puerta casi no pesa. Una medición con el modelo tiene que acompañar a cada skill nueva.
- Un corpus de ruteo con un solo pedido de contraste por skill no alcanza: los que más fallaron fueron los de contraste entre `escribir-pruebas-punta-a-punta`, `automatizar-e2e` y `disenar-pruebas`; conviene tres por par.
- «Verificado contra la documentación» no es «probado»: las filas de Jira y GitLab quedan con SIN DATOS declarado.
- Probar de verdad rindió: una receta de Maven y una guardia que parecían bien tenían un agujero cada una.

## Qué queda pendiente

| Pendiente | Mejora | Por qué no entró |
|---|---|---|
| Adjuntar y «depende de» de Jira y de GitLab sin prueba contra un servidor (plan de GitLab para `blocks` / `is_blocked_by`, dirección real del vínculo, tipos de adjunto) | `M-108` | No hay tablero de prueba autorizado (decisión del dueño) |
| Receta de .NET sin probar; Mac sin probar | `M-108` | El dueño no autorizó instalar el SDK; no hay Mac disponible |
| Límites documentados de la guardia: `.env-cmdrc.js`, `dotenv -c`, `cmd /c` sin comillas, `xargs`, `eval`, scripts con otro nombre | `M-108` | Es una red que frena las formas conocidas, no una cerradura (documentado en el encabezado de la guardia y en `bin/README.md`) |
| Pruebas de escritorio y móvil | `M-108` | Fuera del molde, por diseño |
| Renombrar `cargar-a-azure` (el pedido «cargá al tablero…» sigue yendo a ella): 52 archivos y los espejos | propuesta a registrar | Es un cambio de nombre de una skill; se propone **de a una** y lo decide una persona (`AGENTS.md`, instrucción 8) |

## Auditorías hechas

Una línea por auditoría independiente, con su veredicto (OK · HALLAZGO · SIN DATOS) y qué se hizo con él.

| Qué se auditó | Quién (motor, contexto limpio, sólo lectura) | Veredicto | Qué se hizo |
|---|---|---|---|
| M-108, tanda de pendientes (ramas `m108-pendientes-a` y `m108-pendientes-b`, integradas) | Otro agente (Opus), contexto limpio y sólo lectura, lanzado por el coordinador | SIN DATOS: todavía no se lanzó | La fila queda «sin auditoría independiente (SIN DATOS)» hasta que vuelva su veredicto |
