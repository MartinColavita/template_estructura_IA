# Contexto adicional

Parte de la skill `sincronizar-backlog`: se lee cuando el proyecto usa el tablero local (`DEC-006`), o cuando hace falta el documento de apoyo de un tema (mapeo, drift, cobertura, setup del MCP) o la skill vecina.

## Precondición de escritura

Con Azure: **MCP configurado y PAT con escritura** (Work Items Read & Write); setup: [[integracion-azure-mcp/00-index]].
Con otro tablero, su acceso de escritura ([[tablero-autorizado]]). Si falta el MCP o el PAT es de solo lectura →
**no se escribe**: se entrega el árbol propuesto como texto pegable y se le dice al usuario que lo cargue a mano.

## Tablero

> **Tablero (`DEC-006`):** «el board» es el de `DEC-006` (el local, con `bin/tablero-local.py` y sin MCP); su destino, los nombres de cada concepto y sus herramientas, en [[tablero-autorizado]]. Mismos GATEs en todos.
> La bajada 1:1 del árbol la hace `bin/derivar-a-tablero-local.py <ficha>` (idempotente; sin Tareas); esta skill
> redacta cada nodo después, con `redactar-tarea`.

## Contexto adicional

- Mapeo, tags, relaciones y documento fuente: [[organizacion-y-trazabilidad]]
- Actualizar tarjetas desfasadas y avisar al equipo (drift): [[cambios-en-el-backlog]]
- Auditar cobertura y detectar desfases (solo lectura): [[consultar-backlog]]
- Chequear la consistencia del set de Tareas antes de cerrar: [[analizar-tareas]]
- Setup MCP / PAT / seguridad: [[integracion-azure-mcp/00-index]]
- Paso previo (dejar la ficha lista): el Cerebro (`cerebro-digital/`)
- Redacción/escritura de un ticket suelto: [[redactar-tarea]] · [[cargar-a-azure]]
- Aprendizaje del toolkit: [[historial/README]]
