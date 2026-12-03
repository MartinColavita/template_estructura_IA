---
id: matriz-asvs
tipo: seguridad
estado: F-Draft
modulo: modulo-ejemplo
title: Matriz de requisitos de ASVS — modulo-ejemplo
description: Qué requisitos de OWASP ASVS del nivel que fija DEC-009 están verificados, no aplican o siguen pendientes, con su evidencia. La llena una persona; la cuenta bin/cobertura-seguridad.py.
tags: [seguridad, asvs, modulo-ejemplo]
last_updated: 2026-12-01
author: "equipo"
---

# Matriz de requisitos de ASVS — modulo-ejemplo

> **Cómo se usa.** Una fila por requisito del nivel que fija `DEC-009` («Nivel de ASVS»), que también dice
> cuántos se esperan. **Nunca el texto del estándar** (licencia CC BY-SA: se lee en la fuente, no se copia): sólo
> el id. La cuenta `python -I bin/cobertura-seguridad.py --modulo modulo-ejemplo [--repo <raíz del código>]
> [--clave-tablero <clave de DEC-006>]`. Con menos filas que las esperadas es `SIN DATOS`; su OK es «OK de lo
> declarado»: que las filas sean los requisitos del estándar lo revisa el verificador contra la fuente.
>
> - **Requisito**: `v5.0.0-<capítulo>.<sección>.<requisito>` (también `v5.0.0-V1.2.5`). Una sola versión por matriz.
> - **Nivel**: `1`, `2` o `3`.
> - **Estado**: `verificado`, `no aplica` o `pendiente`.
> - **Evidencia**: `archivo:línea` relativo a la raíz del código (nunca absoluto, de red ni con `..`) o un ticket
>   (`AB#nnnn` o la clave de `DEC-006`). Sin evidencia válida, un «verificado» es HALLAZGO.
> - **Nota**: el motivo de un «no aplica» (obligatorio).

| Requisito | Nivel | Estado | Evidencia (archivo:línea o ticket) | Nota |
|---|---|---|---|---|
| `<v5.0.0-c.s.r>` | `<1 · 2 · 3>` | `<verificado · no aplica · pendiente>` | `<ruta:línea o AB#nnnn>` | `<motivo>` |

_Últ. modif.: 2026-12-01 — @equipo — plantilla heredada del template (M-057)_
