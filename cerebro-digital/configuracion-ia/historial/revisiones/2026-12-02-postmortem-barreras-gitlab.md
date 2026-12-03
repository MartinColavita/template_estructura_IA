---
id: 2026-12-02-postmortem-barreras-gitlab
tipo: revision
estado: F-Draft
modulo: general
title: "Postmortem: infra/ en el GATE de GITLAB y GitLab Issues en el GATE de TABLERO"
description: Qué pasó de verdad con M-070 y M-071, dos cambios de barrera en AGENTS.md aprobados por el dueño, contrastado con su premortem.
tags: [revisiones, postmortem, M-070, M-071]
mejoras: [M-070, M-071]
last_updated: 2026-12-02
author: "equipo"
---

# Postmortem — barreras-gitlab

> Contrasta lo que pasó con el [[2026-12-02-premortem-barreras-gitlab]]. Sin culpar personas: se buscan causas.

## Qué se planeó y qué pasó

| Mejora | Qué se planeó | Qué pasó (con números) | Estado final en mejoras.md |
|---|---|---|---|
| M-070 | Sumar el repositorio de infraestructura a la excepción de lectura del GATE de GITLAB | Una frase en `AGENTS.md`; no había otra copia. La auditoría marcó que `infra/` es carpeta del Cerebro y no un repositorio: ahora dice «el `origin` del repositorio clonado en `back/<repo>`, `front/<app>` o `infra/<repo>`» | aceptada 2026-12-02 · aplicada 2026-12-02 · auditada (HALLAZGO: 1 bajo, corregido) |
| M-071 | Nombrar GitLab Issues en el GATE de TABLERO y elegirlo al instanciar | El GATE, el renglón de escrituras (con `create_issue`, `update_issue`, `create_issue_note`), una línea en cuatro skills de tickets, `DEC-006` de la plantilla sin el `⚠` de GitLab y `--tablero gitlab` en `instanciar.py` y `arrancar-proyecto.py`. Prueba en rojo primero; queda en 30 de 30 casos. `AGENTS.md` sigue en 146 líneas | aceptada 2026-12-02 · aplicada 2026-12-02 · auditada (HALLAZGO: 2 medios y 3 bajos, corregidos) |

## Qué se descartó y por qué

- **Exigir, al instanciar con `gitlab`, que `arquitectura/gitlab.md` ya tenga destino**: sin una fila cargada,
  `auditar-gitlab.py` da SIN DATOS y la IA no lee ni escribe; falla cerrado, así que alcanza con anotarlo en «lo que sigue».
- **Sacar el `⚠` de «Clave de los tickets»** de `DEC-006`: la clave la confirma cada proyecto; no es parte de M-071.

## Qué salió mal y su causa

| Qué salió mal | Causa (no una persona) | Cómo se evita la próxima |
|---|---|---|
| El renglón que dice a qué escrituras se aplican los GATEs de tablero seguía nombrando sólo Azure y el tablero local | La propuesta nombraba una sola frase del GATE y el constructor cambió exactamente esa | Al cambiar una barrera, el constructor lee el bloque entero, no sólo la frase de la propuesta |
| Las skills de tickets no conocían GitLab Issues | Era la causa 2 del premortem; el constructor buscó copias del GATE y no los lugares que dependen de él | Buscar también quién **aplica** la barrera, no sólo quién la **copia** |
| Un renglón de `AGENTS.md` quedó de 170 caracteres después de reacomodar | Reacomodo a mano de un párrafo | Lo vio el coordinador al revisar el diff; corregido |

## Qué se aprendió

- Ninguna barrera se aflojó: el foco del premortem (causa 1) fue lo primero que miró el auditor, frase por frase.
- Las correcciones las verificó el coordinador con las pruebas (30 de 30, `verificar-skills` y la Puerta de Skills
  sin problemas), sin una segunda auditoría.

## Qué queda pendiente

| Pendiente | Mejora | Por qué no entró |
|---|---|---|
| `cargar-a-azure/SKILL.md` quedó en 12.181 caracteres, sobre el aviso de 12.000 | M-071 | Debajo del tope de 12.500; recortarla es otra mejora |
| La tarjeta congelada habla en términos de Azure (`System.History`, «Ruta de iteración»); el equivalente de GitLab sólo está en la guía | M-071 | Reescribir ese GATE para todos los tableros es una barrera más: se decide aparte |

## Auditorías hechas

| Qué se auditó | Quién (motor, contexto limpio, sólo lectura) | Veredicto | Qué se hizo |
|---|---|---|---|
| M-070: GATE de GITLAB | Otro agente, contexto limpio, sólo lectura | HALLAZGO: 1 bajo | Corregido |
| M-071: GATE de TABLERO, skills de tickets, `DEC-006` e `instanciar.py` | Otro agente, contexto limpio, sólo lectura | HALLAZGO: 2 medios y 3 bajos | Corregidos |
