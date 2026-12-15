---
id: tablero-autorizado
tipo: guia
estado: F-Draft
modulo: tablero
title: "Tablero autorizado — guard de escritura y nombres de cada tablero"
author: equipo
tags: [tablero, guard, seguridad, restriccion, azure-devops, gitlab, jira]
last_updated: 2026-12-14
---

# Tablero autorizado — guard de escritura

**Tablero de este proyecto: el de `DEC-006`** (⚠ sin asignar | local | azure | gitlab | jira | otro). Este archivo es
el **único lugar** del destino autorizado de cada tablero y de cómo se llama cada concepto en cada uno; las reglas de
`AGENTS.md` («Redacción y carga de tickets») hablan en términos genéricos y apuntan acá. El token de un tablero por
MCP suele dar acceso a **toda la organización** (el PAT de Azure no se acota por proyecto): por eso la restricción de
«en qué tablero puede operar el agente» vive en la regla, no en el token.

## Tablero sin asignar (`DEC-006`)

Si `DEC-006` dice «⚠ tablero sin asignar», **no hay tablero autorizado**: no se escribe en ninguno (tampoco en el
local, que lo frena `bin/tablero-local.py`), y un placeholder `{{AZURE_…}}` sin reemplazar más abajo es eso mismo,
no un destino. Leer o redactar sí; para cargar, primero se asigna con `bin/asignar-tablero.py` (vista previa; escribe
con `--confirmado`). Para los GATEs de NIVEL y de tarjeta congelada, «sin asignar» cuenta como `DEC-006` en `⚠`.

## Los conceptos en cada tablero

Las reglas dicen «comentario», «sprint», «estado inicial», «estado terminal»; esto es lo que significan en cada uno.

| Concepto | Azure DevOps | GitLab Issues | Jira | Tablero local |
|---|---|---|---|---|
| Ticket / clave | work item, `#ID` | issue, `#IID` | issue, `PROY-123` | tarjeta, `<id>` del archivo |
| Comentario (lo único que admite una congelada) | `System.History` (`update_work_item`) | nota (`create_issue_note`) | comentario (`addOrEditJiraIssueComment`, antes `addCommentToJiraIssue`) | `comentar` |
| Sprint | Ruta de iteración (`System.IterationPath`) | milestone o iteration (según `arquitectura/gitlab-tablero.md`) | sprint | campo sprint de la tarjeta |
| Estado inicial | `New` | el que fija la ficha de mapeo (abierto, sin etiqueta de estado) | el primero del flujo (p. ej. *To Do*) | `New` |
| Estado en curso | `Active` | según la ficha de mapeo | *In Progress* | `Active` |
| Estado terminal (cerrar) | `Resolved` / `Closed` | cerrado | *Done* | `Closed` |
| Eliminado | `Removed` (o la papelera) | — (borrar un issue, nunca la IA) | — (borrar, nunca la IA) | `Removed` |
| Congelada | en un sprint y con estado distinto de `New` | en un sprint (milestone/iteration) y con estado distinto de New (`bin/gitlab-tablero.py --auditar`) | en un sprint y fuera del estado inicial | no aplica (modo solo) |
| Señal de una Tarea de punta a punta (criterio único, [[plantillas/tarea-punta-a-punta]]; un tablero con campo de actividad puede declarar `Actividad = Testing` en su lugar) | ⚠ según el tablero | la etiqueta `punta-a-punta` | la etiqueta `punta-a-punta` | la etiqueta `punta-a-punta` en las etiquetas de la tarjeta |
| Relación «depende de» (las Tareas de desarrollo que prueba la de punta a punta) | `manage_work_item_link` con `System.LinkTypes.Dependency-Reverse` (predecesor); ⚠ según el proceso del proyecto | «bloqueado por»: `create_issue_link` con `link_type` `is_blocked_by` (en Free sólo `relates_to`; `blocks` y `is_blocked_by` ⚠ plan Premium o superior); verificado contra la documentación y el esquema, sin prueba contra un servidor (SIN DATOS) | «Blocked by»: `createJiraIssueLink` con el tipo «Blocks» (la de punta a punta es la bloqueada); verificado contra la documentación y el esquema, sin prueba contra un servidor (SIN DATOS) | `vincular <id> <otro> --relacion Depends` (guarda `depende_de` en la tarjeta; `ver <id> --json` la da en `campos.depende_de`) |
| Relación «relacionada con» | `manage_work_item_link` con `System.LinkTypes.Related` | «relacionado» (`relates to`) | «relates to» | `vincular <id> <otro> --relacion Related` (simétrica) |
| Adjuntar un archivo (el informe de la evidencia) | `create_work_item_attachment` | subir el archivo con `upload_markdown` y poner el enlace en la nota (`create_issue_note`); límite 100 MiB por defecto, tipos aceptados no documentados; verificado contra la documentación y el esquema, sin prueba contra un servidor (SIN DATOS) | `uploadAttachmentToJiraIssue` (grupo `write_jira`; adjunta un archivo local a la tarjeta; fuente: support.atlassian.com/atlassian-rovo-mcp-server/docs/supported-tools/); por la API REST es `POST /rest/api/3/issue/{clave}/attachments`; verificado contra la documentación y el esquema, sin prueba contra un servidor (SIN DATOS); los tipos y el tamaño que admite la instancia no están documentados | **no se adjunta un `.html`** (`adjuntar` sólo toma png, jpg, gif, webp y pdf): comentario con la ruta local del informe |
| Formato de la descripción | HTML, nunca markdown crudo ([[checklists/mapa-campos-azure]]) | Markdown | el que pida su MCP (⚠ a confirmar al asignar) | Markdown |

En Jira los nombres de estado son de ejemplo (⚠): se confirman contra el flujo del proyecto al asignarlo.
Las herramientas por función (leer, buscar, crear, actualizar, vincular, adjuntar, «depende de», comentar, quién soy) de cada tablero:
`integracion-azure-mcp/00-index.md` §«Las herramientas por función».

## Tablero local (modo solo, `DEC-006`)

Si el proyecto fijó el **tablero local**, el único tablero autorizado es la carpeta
`cerebro-digital/<modulo>/backlog/` y toda lectura o escritura va por `bin/tablero-local.py`: no hay MCP, no
hay PAT y el guard es la ruta. Los GATEs de `AGENTS.md` aplican igual (dedup con `buscar`, confirmación, borrado con
`--confirmado`), salvo los que son de modo equipo: el de NIVEL y el de tarjeta congelada.

## Jira u otro tablero por MCP (modo equipo, `DEC-006`)

El guard es el mismo con otro dato duro: la **clave del proyecto** (o el espacio) autorizado, que se escribe acá;
antes de crear, editar o comentar se verifica que el destino coincida exactamente. Las operaciones se traducen con
la tabla de herramientas por función de `integracion-azure-mcp/00-index.md`, y el método del toolkit (plantillas,
checklists, GATEs) vale igual.

- **Clave del proyecto autorizado:** `(pendiente)` <completar al asignar el tablero>

## GitLab Issues como tablero (`DEC-006`)

El guard es «Destino autorizado» de la ficha `arquitectura/gitlab.md` (GATE de GITLAB): sólo esa instancia y esas
rutas, comparadas exacto. Qué etiqueta es qué tipo y qué estado lo dice la ficha `arquitectura/gitlab-tablero.md`; sin
ella cargada, nada se traduce (`SIN DATOS`). `bin/gitlab-tablero.py --auditar` mira un export de issues (nunca la API)
y lista las tarjetas congeladas (en un sprint —milestone o iteration, según la ficha— y con estado distinto de New).
Escribir en GitLab (crear, comentar, cerrar un issue) sigue los GATEs de este archivo y el de GITLAB de `AGENTS.md`:
un «sí» por escritura, y el texto pasa antes por `bin/auditar-gitlab.py texto`.
Importar al tablero local (`--a-tablero-local`) escribe sólo en la carpeta `backlog/` del módulo de la ficha de mapeo,
con la huella de la vista previa que vio la persona (`--escribir --plan <huella>`), y **los datos de personas no se
importan**: la descripción y el asignado de cada issue no se copian (el backlog se versiona); la tarjeta lleva tipo,
estado, título, una etiqueta, el sprint y el enlace al issue. Un posible duplicado (mismo título) frena la escritura.

## Azure DevOps (modo equipo, `DEC-006`)

### Único tablero autorizado (dato duro)

- **Organización:** `{{AZURE_ORG}}` — `https://dev.azure.com/{{AZURE_ORG}}`
- **Proyecto / board:** `{{AZURE_PROYECTO}}`
- **Team:** `{{AZURE_TEAM}}`
- **URL de referencia:** `https://dev.azure.com/{{AZURE_ORG}}/%7B%7BAZURE_PROYECTO%7D%7D/_backlogs/backlog/%7B%7BAZURE_TEAM%7D%7D/Epics`
- Proceso: `(pendiente)` <completar: p. ej. Agile customizado — confirmar contra el tablero>
- Tipos de work item: `(pendiente)` <completar: esperado User Story / Task / Bug / Feature / Epic — confirmar>
- Flujo de estados: `(pendiente)` <completar: p. ej. New → Active → … → Closed>
- Ruta de iteración (formato): `(pendiente)` <completar: p. ej. `<Proyecto>\<Equipo> - Sprint NN`>
- Área (AreaPath): `(pendiente)` <completar>

(Fuente única del dato: este archivo; [[contexto-proyecto]] apunta acá. Si el proyecto real usa otro string exacto
—p. ej. plural— se corrige acá, en un solo lugar.)

### Acceso del token (verificar antes de operar)

El PAT del MCP **debe tener acceso** al proyecto autorizado. **Antes de operar, verificarlo con un smoke test de solo lectura**: listar los proyectos de la organización (`list_projects`) y leer un work item cualquiera de `{{AZURE_PROYECTO}}` (`get_work_item`). Si el proyecto no aparece en la lista o devuelve **"Project not found"**, el token no sirve para este tablero (Azure responde igual si el proyecto no existe **o** si el token no tiene permiso): hace falta un token con acceso a ese proyecto, y hasta tenerlo **no se opera el pipeline**. El guard sigue siendo correcto en todos los casos: si el destino no es el autorizado, **no se escribe**.

### Guard (obligatorio antes de escribir)

Antes de CUALQUIER `create_work_item` / `update_work_item` / `manage_work_item_link` (alta, edición, asignación, cambio de estado o comentario):

1. El destino es **siempre** el tablero autorizado de arriba: el skill usa ese `project` / `team`, no otro.
2. Si el pedido nombra **otro** org/proyecto/team, o el destino no se puede determinar con certeza → **NO se escribe**. Se muestra la advertencia y se frena.
3. (Recomendado) verificar la organización real contra `AZURE_DEVOPS_ORG_URL` / `get_me` antes del primer write; si no es `{{AZURE_ORG}}`, abortar.
4. Las **lecturas** (consultar/auditar) también se acotan al proyecto autorizado; si se consultara otro, avisar.

## Advertencia (texto para mostrar y frenar)

> ⛔ **Tablero no autorizado.** El destino (org=`<X>` / proyecto=`<Y>` / team=`<Z>`, o la clave, la ruta o la carpeta del tablero de `DEC-006`) no coincide con el único tablero autorizado (en Azure: org=`{{AZURE_ORG}}` / proyecto=`{{AZURE_PROYECTO}}` / team=`{{AZURE_TEAM}}`; en los demás, el de su sección de arriba). **No creé ni modifiqué ninguna tarjeta.** Si hay que operar en otro tablero, pedí autorización explícita para cambiar el tablero autorizado (`bin/asignar-tablero.py`).

## Cambiar el tablero autorizado

Se cambia **solo** con `bin/asignar-tablero.py` (vista previa; escribe con `--confirmado`) o editando este archivo
con confirmación humana. No se «autoriza» un tablero distinto por un pedido suelto en el chat.
