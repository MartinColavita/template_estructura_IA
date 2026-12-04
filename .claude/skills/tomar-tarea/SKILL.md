---
name: tomar-tarea
description: >-
  Antes de ponerse a trabajar una historia/tarea/bug del tablero (Azure, GitLab o
  local), "tomarla": asignarla a la persona y pasarla a en curso (Active), avisando ANTES si ya la tomó otra
  persona (evita que dos trabajen la misma en paralelo y se desincronicen). Usar
  cuando se pida "tomo esta HU", "voy a trabajar la #NNNN", "asigname / agarro la
  tarea", "empiezo con la historia X", "/tomar-tarea". Lee por MCP (solo lectura);
  la asignación y el cambio de estado se escriben con confirmación. Español (Argentina).
metadata:
  seccion: tickets
---

# Tomar tarea (coordinación / evitar desincronización)

> **Tablero (`DEC-006`):** «el board» es el de `DEC-006` (el local, con `bin/tablero-local.py` y sin MCP); su destino, los nombres de cada concepto y sus herramientas, en [[tablero-autorizado]]. Mismos GATEs en todos.

> **Quién lo hace (M-103) — convención, no barrera:** en el tablero local cada tarjeta puede llevar `ejecuta`
> (`persona` o `agente-<función>`), una **etiqueta** para filtrar quién lo hace. La regla es de las skills: **un
> agente sólo toma, mueve a en curso o se asigna tarjetas con su propio `ejecuta`** (`listar --ejecuta
> agente-<función>`, y recién ahí `tomar <id> --quien <yo>`) y **no toca lo de una persona** (`persona` o
> sin `ejecuta`), ni cambia un `ejecuta` ajeno. El script no sabe quién lo invoca y **no frena por `ejecuta`**: no
> impide que alguien tome trabajo ajeno (`--como` se acepta por compatibilidad y no tiene efecto). Lo cuida la
> misión y la auditoría independiente. Cambiar un `ejecuta` ya decidido sigue siendo edición destructiva
> (`--confirmado`, con ANTES y DESPUÉS). Si el tablero debe imponer esta regla, y cómo, está abierto en M-104.

Resuelve el problema de dos personas agarrando el mismo work item en momentos
distintos. Usa los campos nativos de Azure **Assigned To** (quién la tiene) y
**State** (New → Active…) para dejar claro que está tomada y **avisar si ya lo está**.

## Regla de oro
- **Las barreras de escritura son las de [[AGENTS]]** («Barreras al escribir en el tablero»): antes de cambiar
  `AssignedTo`/`State` se verifica que la tarjeta sea del tablero autorizado ([[tablero-autorizado]]).
- **Chequear ANTES de tomar.** Si ya está Assigned a otra persona o en Active, AVISAR (quién y desde cuándo) y **no pisarla** sin tu confirmación explícita.
- **Escritura con confirmación.** Cambiar Assigned To / State es una acción con efecto: mostrás qué vas a cambiar y se hace con tu OK — no en el mismo impulso. Ese OK es el «sí» del plan de [[desarrollar-asignadas]] cuando el plan lista la tarjeta, o lo da `DEC-005` confirmada ([[AGENTS]], «Autorización permanente»).
- **Tarjeta congelada (en modo equipo):** una tarjeta en un sprint y ya tomada no se reasigna ni se le cambia el Estado: sólo se comenta. Tomar una que está en `New` sí se puede —todavía no está congelada—, y es justamente la escritura que la congela ([[cambios-en-el-backlog]] §4).
- **No inventar · sin PHI · español (Argentina).**

## Flujo
1. **Traer la tarjeta** por MCP: `get_work_item` (solo lectura). Si te pasan un `#ID`, usalo; si no, `search_work_items` / `list_work_items` para ubicarla.
2. **Chequear coordinación:** mirar `System.AssignedTo` y `System.State`.
   - **Libre** (sin asignar / New) → paso 3.
   - **Ya tomada** (Assigned a otra persona o en Active) → **AVISAR**: "ya la tiene `<persona>` desde `<fecha>`, en estado `<estado>`" y **esperar tu decisión** (¿la tomás igual?, ¿coordinás?). No escribir sin confirmación. *(«¿La tomás igual?» vale sólo si **no** está en un sprint: ver el caso siguiente.)*
   - **Ya es tuya y está en Active** → no hay nada que escribir.
   - **Ya tomada, en un sprint y con Estado distinto de `New`** (en modo equipo) → está **congelada**: la IA **no la reasigna**, ni con confirmación. Avisa quién la tiene y ofrece dejar un comentario con @mención para coordinar; si hay que reasignarla, lo hace una persona desde Azure.
3. **Tomarla** (con tu OK): `update_work_item` → `AssignedTo` = vos, `State` = Active.
   Si está en un sprint, el preview lo avisa: *«Al tomarla queda congelada: desde ahí sólo se
   puede comentar.»*
4. (Opcional) dejar un comentario "tomada por `<vos>` el `<fecha>`" con `[[comentar-tarea]]`.

## Sin barrera de auditoría

Tomar una Tarea **no** exige el sello de [[auditar-tarea]] (decisión de diseño del template): las
auditorías son opcionales y corren sólo si alguien las pide. Exigirlas acá gastaba muchos
tokens y volvía a preguntar cosas ya cerradas o que no hacían falta para arrancar.

Si al trabajarla aparece un hueco o un gris, no se frena: queda **como pendiente en la
tarjeta** ([[comentar-tarea]] §«Pendientes a confirmar»), y se mira **antes de cerrarla**.

## Contexto adicional
- Herramientas MCP y escritura con confirmación: [[integracion-azure-mcp/04-automatizar-con-ia]] · [[integracion-azure-mcp/00-index]].
- Dejar comentarios en la tarjeta: [[comentar-tarea]].

---

### Ejemplo (genérico)
> A las 9 hs, la persona A escribe "tomo la #NNNN". La skill hace `get_work_item`,
> ve que está libre y —con su OK— la asigna a A y la pasa a Active. A las 11 hs la
> persona B escribe "voy a trabajar la #NNNN": la skill ve que ya está Assigned a A
> desde las 9 hs y **avisa** en vez de dejar que B la trabaje en paralelo. B coordina
> con A. No hay desincronización.
