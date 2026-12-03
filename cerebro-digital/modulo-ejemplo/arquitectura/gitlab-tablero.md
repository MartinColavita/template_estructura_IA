---
id: gitlab-tablero
tipo: guia
estado: F-Draft
modulo: modulo-ejemplo
title: GitLab como tablero — modulo-ejemplo
description: Cómo se traduce un issue de GitLab al modelo del tablero (tipo, estado, padre y sprint) cuando DEC-006 fija GitLab Issues como tablero. La lee bin/gitlab-tablero.py; mientras sólo tenga el molde, todo es SIN DATOS.
tags: [arquitectura, gitlab, tablero, modulo-ejemplo]
last_updated: 2026-12-01
author: "equipo"
---

# GitLab como tablero — modulo-ejemplo

> Para el proyecto cuyo tablero es **GitLab Issues** en vez de Azure DevOps (`DEC-006`). GitLab no tiene «tipo» ni
> «estado» como Azure: los pone el equipo con **etiquetas**. Esta ficha dice cuál es cuál, y la lee un script,
> siempre igual: `python -I bin/gitlab-tablero.py --auditar --issues <export.json>`.
> Nace con **una fila de molde**: mientras no haya una fila cargada en «Tipo por etiqueta» y en «Estado por
> etiqueta», el script da `SIN DATOS` y no traduce nada. La completa una persona; cada cambio es una decisión, con
> su firma en [[log]]. En qué GitLab se lee, lo dice «Destino autorizado» de [[gitlab]].

## Tipo por etiqueta

| Etiqueta de GitLab | Tipo del tablero |
|---|---|
| `<tipo::Historia>` | `<Epica · Feature · Historia · Tarea · Bug · Habilitador>` |

## Estado por etiqueta

| Etiqueta de GitLab | Estado del tablero |
|---|---|
| `<estado::en-curso>` | `<Active · Resolved · Closed · Removed>` |

Lo que **no** se configura, porque lo fija GitLab:

- Un issue **abierto sin etiqueta de estado** es `New`; uno **cerrado sin etiqueta de estado**, `Closed`.
- Un issue cerrado con una etiqueta que dice `Resolved` o `Removed` toma ese estado.
- Abierto con una etiqueta de `Closed` o `Removed`, o cerrado con una de `New` o `Active`, es una contradicción:
  `HALLAZGO`, y el script no lo traduce.

## Ajustes

| Ajuste | Valor |
|---|---|
| Fuente del padre | `<descripcion · campo · ninguna>` |
| Sprint | `<milestone · iteration · ninguno>` |
| Tipos nativos | `<sí · no>` |

| Ajuste | Qué quiere decir |
|---|---|
| **Fuente del padre** | `descripcion`: una línea `Padre: #<número>` en la descripción del issue. `campo`: el export trae el padre (`parent_iid`, o `parent.iid`); la API REST de issues **no** lo da: sale de GraphQL, de la jerarquía de work items (`widgets → hierarchy → parent`), y lo agrega quien arma el export. `ninguna`: no se sabe, y lo que depende del padre queda `SIN DATOS` |
| **Sprint** | Qué cuenta como sprint para la tarjeta congelada: el `milestone` o la `iteration` (Premium). `ninguno`: no hay sprints, y la tarjeta congelada queda `SIN DATOS` |
| **Tipos nativos** | `sí`: un issue sin etiqueta de tipo cuyo tipo nativo es `task` es una Tarea, y uno `incident`, un Bug. `no` o vacío: sólo cuentan las etiquetas |

## Propuesta del template (⚠ a decidir)

Etiquetas con ámbito (`tipo::` y `estado::`), que GitLab deja tener de a una por issue: así un issue no puede
tener dos tipos ni dos estados. No la lee el script: se copia arriba, con el «sí» del equipo.

```
Tipo por etiqueta:   tipo::Epica -> Epica · tipo::Feature -> Feature · tipo::Historia -> Historia
                     tipo::Tarea -> Tarea · tipo::Bug -> Bug · tipo::Habilitador -> Habilitador
Estado por etiqueta: estado::en-curso -> Active · estado::resuelto -> Resolved · estado::descartado -> Removed
Ajustes:             Fuente del padre: descripcion · Sprint: milestone · Tipos nativos: no
```

## Al tablero local

`python -I bin/gitlab-tablero.py --a-tablero-local --issues <export.json>` muestra lo que crearía y una **huella**;
con el «sí» de la persona sobre esa lista, el mismo comando con `--escribir --plan <huella>`. Escribe sólo en la
carpeta `backlog/` de este módulo. **La descripción y el asignado de cada issue no se copian** (pueden traer datos de
personas, y el backlog se versiona): la tarjeta lleva tipo, estado, título, una etiqueta, el sprint y el enlace al
issue. Un posible duplicado (mismo título en el tablero local) frena la escritura.

## Lo que esta ficha no guarda

- **El export de issues**: lo baja una persona (o el MCP) y queda en `borrador/gitlab/` (no se versiona).
- **El tablero mismo**: vive en GitLab; esta ficha sólo dice cómo leerlo.
- **Quién puede escribir en GitLab**: lo fijan el GATE de GITLAB y el de TABLERO de [[AGENTS]].

_Últ. modif.: 2026-12-01 — @equipo — plantilla heredada del template (M-057)_
