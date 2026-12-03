---
id: revisiones
tipo: indice
estado: F-Draft
modulo: general
title: "Revisiones del ecosistema: premortem y postmortem de cada lote de mejoras"
description: Dónde quedan el premortem con el que empieza un lote de mejoras y el postmortem con el que cierra; cómo se nombra cada archivo y qué controla bin/verificar-revisiones.py.
tags: [revisiones, premortem, postmortem, auditoria, ecosistema]
last_updated: 2026-12-02
author: "equipo"
---

# Revisiones del ecosistema

Un **lote de mejoras** (varias filas `M-nnn` de [[mejoras]] que se trabajan juntas) **empieza con un premortem y
cierra con un postmortem** (`AGENTS.md`, regla 8.1). Los dos se escriben acá y, al cerrar el lote, pasan con
`git mv` a `../historial/revisiones/` (sus filas, a [[mejoras-archivo]]), para que esta carpeta muestre sólo moldes y
el lote en curso. Los wikilinks van por nombre de archivo, así que siguen resolviendo; el método, en [[mejorar-ecosistema]]
(`references/auditoria-y-revisiones.md`).

| Archivo | Cuándo | Molde |
|---|---|---|
| `AAAA-MM-DD-premortem-<tema>.md` | Antes de construir: «imaginemos que fracasó, ¿por qué?», para cambiar el diseño a tiempo | [[molde-premortem]] |
| `AAAA-MM-DD-postmortem-<tema>.md` | Al cerrar el lote: qué pasó de verdad, con números, y qué auditorías se hicieron | [[molde-postmortem]] |

- **El nombre.** `AAAA-MM-DD` es la fecha en que se escribe; `<tema>` va en minúsculas, con guiones, y es **el mismo**
  en el premortem y en el postmortem del lote: así se emparejan.
- **El lote.** El premortem lista sus mejoras en el frontmatter (`mejoras: [M-014, M-015]`). El lote está **cerrado**
  cuando todas están en un estado final (`aplicada`, `rechazada`, `descartada`, `cubierta`, `absorbida`); desde ahí,
  falta su postmortem. Toda mejora aplicada desde el 2026-12-01 está en un lote, aunque sea de una sola.
- **El control.** `python -I bin/verificar-revisiones.py` mira que cada mejora aplicada desde el 2026-12-01 diga su
  auditoría con veredicto en la columna Estado de [[mejoras]] (`auditada (OK)`, `auditada (HALLAZGO: …, corregidos)`,
  `auditada (SIN DATOS: …)` o `sin auditoría independiente`, que cuentan como SIN DATOS) y esté en un lote, y que cada
  lote cerrado tenga un postmortem sin huecos del molde, que nombre todas sus `M-nnn` y traiga al menos una auditoría
  con su veredicto. Lee también lo archivado, con las mismas reglas. Lo anterior a esa
  fecha no se exige: no se reescribe la historia.
- **Qué no va acá.** Los informes crudos de una auditoría van a `borrador/`; acá queda la línea con su veredicto, en el
  postmortem. Un postmortem **no culpa personas**: busca causas.
