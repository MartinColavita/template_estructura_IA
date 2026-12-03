# Precondiciones, alta o edición y contexto

Parte de la skill `cargar-a-azure`: se lee antes de intentar la carga (MCP y PAT), al decidir si es alta o edición (paso 1), y cuando hace falta el setup o el mapa de campos.

## Tablero

> **Tablero (`DEC-006`):** «el board» es el de `DEC-006` (el local, con `bin/tablero-local.py` y sin MCP); su destino, los nombres de cada concepto y sus herramientas, en [[tablero-autorizado]]. Mismos GATEs en todos.
> **Del tablero local a Azure (M-100):** un estado propio del tablero local («Bloqueado», «Cancelado»…) se manda por su
> `equivalente` —el de `bin/tablero-local.py listar --json`: New, Active, Resolved, Closed o Removed, según su grupo
> o el que fije la columna—, **nunca** el nombre
> propio tal cual; el motivo de un Bloqueado va como comentario (`System.History`). Una tarjeta con `equivalente`
> nulo (grupo `desconocido`: su columna no está en `tablero.json`) es SIN DATOS: no se manda hasta arreglar la configuración.

## Precondiciones (verificar antes de intentar)

1. **MCP configurado.** Servidor `@tiberriver256/mcp-server-azure-devops` vía
   `npx -y`, con las env vars cargadas. Detalle y setup: [[integracion-azure-mcp/00-index]].
2. **PAT con scope de ESCRITURA.** Alta/edición requiere **Work Items (Read & Write)**.
   El PAT lo crea **cada usuario el suyo** (auditoría por persona), con caducidad y
   mínimo scope, y vive como **env var** (`AZDO_PAT`) — **nunca** en un `.md` que la
   IA lea ni pegado en el chat.
3. Si falta el MCP o el PAT es de solo lectura → **no se escribe**: se entrega el
   texto pegable y se le dice al usuario que lo cargue a mano (copiá y pegá). Arriba de
   todo va el aviso *«No busqué duplicados: buscalos vos en el tablero antes de pegar.»*,
   y en el Bloque de GATES la dedup y la tarjeta congelada dicen **SIN DATOS**, nunca OK.

## Paso 1: alta o edición

Determinar si es **alta** (nuevo) o **edición** (existe `#ID`):
- Alta → `create_work_item` (proyecto, tipo, título, campos).
- Edición → `update_work_item` (ID + campos a cambiar). Antes de editar, leer el
  estado actual con `get_work_item` para armar el diff real y no pisar datos.
  **Si está en un sprint y ya tomada, está congelada (en modo equipo): no se edita.** Se frena, se avisa en
  criollo y se ofrece dejar el DIFF como comentario ([[cambios-en-el-backlog]] §4).

## Contexto adicional

- Setup del MCP y el PAT: [[integracion-azure-mcp/00-index]]
- Mapa de campos del board (qué campo del ticket va a qué campo de Azure):
  [[checklists/mapa-campos-azure]]
- Redacción previa del ticket: [[redactar-tarea]]
