---
id: integracion-azure-mcp-00-index
tipo: guia
estado: F-Draft
modulo: integracion-azure-mcp
title: "Integración Azure DevOps por MCP — índice"
author: equipo
tags: [azure-devops, mcp, ia, automatizacion, tickets, funcional]
last_updated: 2026-12-14
---

# Integración Azure DevOps por MCP

Esta sección conecta tu asistente de IA (Claude Code, opencode, Antigravity o Gemini CLI) con **Azure DevOps** a través de un **servidor MCP**. Es la pieza que convierte el toolkit de redacción de tickets en algo **operativo**: la IA no sólo escribe el texto del ticket, sino que puede **leer** las tarjetas del tablero y —si vos se lo pedís y confirmás— **crearlas o editarlas** directamente en Azure.

## Qué es MCP (en una línea)

MCP (Model Context Protocol) es un estándar que le da a la IA **herramientas** para hablar con sistemas externos. Un "servidor MCP" es un programita que expone esas herramientas; en este caso, las de Azure DevOps (leer y escribir work items, comentarios, wikis, etc.).

## Qué vas a lograr

- **Leer tarjetas**: pedirle a la IA "traé la tarjeta <ID> y decime qué le falta".
- **Analizar el tablero**: "listá los bugs abiertos del sprint actual".
- **Redactar mejor**: la IA lee la tarjeta pobre, la mejora con el toolkit y te la devuelve lista.
- **(Opcional) Escribir**: "mejorá la <ID> y guardá los cambios" o "creá esta historia en el board X" — siempre con **confirmación humana** antes de tocar Azure.

## Qué NO hace por vos

- No decide sola qué escribir en producción: **vos aprobás** cada alta o edición.
- No maneja tu contraseña de {{ORGANIZACION}}: usa un **token personal (PAT)** con permisos acotados.
- No expone datos personales sensibles: **PHI prohibido** en las tarjetas (ver [[05-seguridad-y-phi]]).

## Modelo de permisos (dos niveles)

| Nivel | Qué permite | Cuándo usarlo |
|---|---|---|
| **Solo lectura** | Leer y analizar tarjetas, comentarios, wikis | Por defecto. La mayoría de los funcionales sólo necesita esto. |
| **Lectura y escritura** | Crear y editar tarjetas, dejar comentarios | Sólo si vas a automatizar el **alta/edición**. Requiere scope extra en el PAT. |

Empezá siempre por **solo lectura**. Subís a escritura sólo cuando lo necesites.

## Índice de la sección

1. [[01-crear-pat-azure]] — Crear tu token personal (PAT) en Azure DevOps y elegir los permisos.
2. [[02-guardar-token-envvar]] — Guardar el token como variable de entorno (nunca en un archivo ni en el chat).
3. [[03-configurar-mcp]] — Registrar el servidor MCP en Claude Code, opencode, Antigravity y Gemini CLI.
4. [[04-automatizar-con-ia]] — El flujo del funcional: redactar → leer/crear/actualizar en Azure.
5. [[05-seguridad-y-phi]] — Reglas de seguridad del token y prohibición de PHI.
6. [[06-troubleshooting]] — Errores típicos (token vencido, permisos, URL de la organización; y el certificado solo si tu red intercepta el TLS) y cómo resolverlos.

## Requisitos previos

- Tener cuenta en el **Azure DevOps de la organización** con acceso al proyecto/tablero.
- Tener instalada la herramienta de IA (Claude Code, opencode, Antigravity o Gemini CLI).
- Tener **Node.js** disponible (el servidor MCP se ejecuta con `npx`).
- (Opcional) Solo si tu red corporativa intercepta el TLS de `dev.azure.com`: tener a mano el certificado de tu red. Para la mayoría de las conexiones no hace falta (ver [[03-configurar-mcp]] y [[06-troubleshooting]]).

> Provenance: los datos de configuración del MCP (server, variables, scopes) son los del servidor elegido en esta guía (`@tiberriver256/mcp-server-azure-devops`). **Es una decisión**: si tu organización usa otro servidor MCP de Azure DevOps, las herramientas cambian de nombre; la tabla de abajo las nombra por función para traducirlas. Si algún dato de tu entorno difiere, marcalo como **pendiente** y consultá antes de asumir.

## Las herramientas por función (para cambiar de servidor sin reescribir las skills)

Las skills nombran las herramientas del servidor elegido (los GATEs de `AGENTS.md` hablan de cualquier tablero; los nombres de cada concepto, en [[tablero-autorizado]]). Si se cambia de
servidor, se completa la tercera columna y se reemplaza en las skills; el GATE no cambia.

| Función | `@tiberriver256/mcp-server-azure-devops` | Otro servidor | Tablero local (`bin/tablero-local.py`) | Jira (MCP de Atlassian; ⚠ verificar los nombres en tu versión) | GitLab Issues (MCP de GitLab; ⚠ verificar los nombres en tu versión) |
|---|---|---|---|---|---|
| Leer un work item | `get_work_item` | `<completar>` | `ver <id>` | `getJiraIssue` | `get_issue` |
| Buscar work items | `search_work_items` / `list_work_items` | `<completar>` | `buscar "<texto>"` / `listar` | `searchJiraIssuesUsingJql` | `list_issues` (export → `bin/gitlab-tablero.py`) |
| Crear un work item | `create_work_item` | `<completar>` | `crear --tipo … --titulo …` | `createJiraIssue` | `create_issue` |
| Actualizar un work item (campos, Estado, comentario vía `System.History`) | `update_work_item` | `<completar>` | `editar` / `estado` / `comentar` | `editJiraIssue` / `transitionJiraIssue` / `addOrEditJiraIssueComment`, antes `addCommentToJiraIssue` | `update_issue` / `create_issue_note` |
| Vincular dos work items (Parent / Related) | `manage_work_item_link` | `<completar>` | `vincular <id> <otro> --relacion …` | `createJiraIssueLink` (el tipo, p. ej. «Blocks» o «Relates»; no `createIssueLink`) o el campo `parent` (⚠ sin verificar); verificado contra la documentación y el esquema, sin prueba contra un servidor (SIN DATOS) | `create_issue_link` |
| Leer los comentarios | `get_work_item_comments` | `<completar>` | `ver <id>` (sección Comentarios) | `getJiraIssue` (campo `comment`) | `list_issue_discussions` |
| Adjuntar un archivo a la tarjeta (M-108) | `create_work_item_attachment` (`filePath` absoluto) | `<completar>` | `adjuntar <id> --desde <archivo>` sólo png, jpg, gif, webp o pdf (por sus bytes, hasta 5 MB); **un `.html` no se adjunta: el informe se cita en el comentario con su ruta local** | `uploadAttachmentToJiraIssue` (grupo `write_jira`: adjunta un archivo local a la tarjeta); también `downloadJiraIssueAttachment` (`read_jira`) y `deleteJiraIssueAttachment` (`delete_jira`, desactivada por defecto: nunca la IA). Por la API REST de Jira Cloud es `POST /rest/api/3/issue/{issueIdOrKey}/attachments`: multipart, campo `file`, encabezado `X-Atlassian-Token: no-check`. Fuentes: support.atlassian.com/atlassian-rovo-mcp-server/docs/supported-tools/ y developer.atlassian.com/cloud/jira/platform/rest/v3/api-group-issue-attachments/. verificado contra la documentación y el esquema, sin prueba contra un servidor (SIN DATOS); los tipos y el tamaño que admite la instancia no están documentados | `upload_markdown` (`project_id`, `file_path`; es `POST /projects/:id/uploads`, multipart `file`; devuelve `markdown`, que va en la nota con `create_issue_note`). Límite por defecto 100 MiB, configurable por el administrador; la documentación no lista los tipos aceptados, así que si una instancia acepta un `.html` queda sin verificar. Fuentes: docs.gitlab.com/api/project_markdown_uploads/ y esquema del MCP de GitLab. verificado contra la documentación y el esquema, sin prueba contra un servidor (SIN DATOS) |
| Relación «depende de» (la Tarea de punta a punta depende de las Tareas que prueba) (M-108) | `manage_work_item_link` con `relationType` `System.LinkTypes.Dependency-Reverse` (predecesor) sobre la Tarea que depende; ⚠ el nombre depende del proceso del proyecto: confirmarlo contra los tipos de enlace | `<completar>` | `vincular <id> <otro> --relacion Depends` (guarda `depende_de` en la tarjeta `<id>`; `ver <id> --json` la da en `campos.depende_de`) | `createJiraIssueLink` del MCP de Atlassian (no `createIssueLink`) con el tipo «Blocks», o `POST /rest/api/3/issueLink`: `outwardIssue` es la que bloquea (la Tarea de desarrollo) e `inwardIssue` la bloqueada (la de punta a punta, «Blocked by»); responde 201 sin cuerpo (el id del vínculo sale de `issue/<clave>?fields=issuelinks`); pide el permiso «Link issues»; el nombre del tipo es el de la instancia (`GET /rest/api/3/issueLinkType`). Fuentes: developer.atlassian.com/cloud/jira/platform/rest/v3/api-group-issue-links/ y el skill dependency-map de github.com/atlassian/atlassian-mcp-server. verificado contra la documentación y el esquema, sin prueba contra un servidor (SIN DATOS); la dirección se confirma en el primer vínculo real | `create_issue_link` (`project_id`, `issue_iid`, `target_project_id`, `target_issue_iid`, `link_type` ∈ `relates_to` · `blocks` · `is_blocked_by`; es `POST /projects/:id/issues/:issue_iid/links`) con `is_blocked_by` sobre la Tarea de punta a punta apuntando a la de desarrollo; hace falta permiso de edición en las dos; se lee con `list_issue_links`. ⚠ Plan: `relates_to` está en Free desde la 13.4; la documentación marca «issue bloqueada» como Premium/Ultimate y la página de la API dice Free/Premium/Ultimate sin separar tipos: sin Premium se usa `relates_to` y la línea «Tareas de desarrollo» de la Descripción. Fuentes: docs.gitlab.com/api/issue_links/ y esquema del MCP de GitLab. verificado contra la documentación y el esquema, sin prueba contra un servidor (SIN DATOS); la dirección y el plan se confirman en la primera instancia real |
| Saber quién soy (para `AssignedTo=@Me`) | `get_me` | `<completar>` | `--asignado <nombre>` en `listar` | `atlassianUserInfo` | `whoami` |
