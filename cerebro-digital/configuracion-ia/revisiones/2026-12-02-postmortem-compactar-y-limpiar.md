---
id: 2026-12-02-postmortem-compactar-y-limpiar
tipo: revision
estado: F-Draft
modulo: general
title: "Postmortem: compactar y limpiar el template para compartirlo"
description: Qué pasó de verdad con M-084 y M-086 a M-089 (archify fuera, skills lejos del tope, AGENTS.md más corto, documentos al día, historia archivada), contrastado con su premortem.
tags: [revisiones, postmortem, M-084, M-086, M-087, M-088, M-089]
mejoras: [M-084, M-086, M-087, M-088, M-089]
last_updated: 2026-12-02
author: "equipo"
---

# Postmortem — compactar-y-limpiar

> Contrasta lo que pasó con el [[2026-12-02-premortem-compactar-y-limpiar]]. Sin culpar personas: se buscan causas.

## Qué se planeó y qué pasó

| Mejora | Qué se planeó | Qué pasó (con números) | Estado final en mejoras.md |
|---|---|---|---|
| M-084 | `archify` fuera del template | El template pesa 15,2 MB menos; se instala a pedido; un diagrama va a `arquitectura-e-infraestructura`; `name-only` se conserva aunque no esté en el repo | aplicada · auditada (HALLAZGO: 3 medios y 3 bajos, corregidos) |
| M-086 | Skills lejos del tope de compactación | Siete skills de 11.041 a 11.604 caracteres; ningún aviso de tamaño en todo el template | aplicada · auditada (OK, 4 bajos; 2 aplicados) |
| M-087 | `AGENTS.md` sin lo que ya vive en otro lado | De 22.396 a 19.918 caracteres por sesión y subagente; barreras idénticas palabra por palabra | aplicada · auditada (HALLAZGO: 2 medios y bajos, corregidos) |
| M-088 | Documentos al día | Informe con el arranque de hoy; sin cifras ni mejoras viejas; `COMO-USAR` en el control de conteos | aplicada · auditada (OK, 4 bajos, corregidos) |
| M-089 | Archivar la historia | `mejoras.md` de 80 KB a 7 KB; 80 filas y 15 revisiones a `historial/`; ninguna `M-nnn` perdida (89 = 9 + 80, byte a byte); el control lee los dos lugares y no se ablandó | aplicada · auditada (OK, 3 bajos, corregidos) |

## Qué se descartó y por qué

- **Aliviar `archify` en vez de sacarla**: más del 99 % es código que corre.
- **Que un proyecto nuevo arranque con `mejoras.md` vacío**: `instanciar.py` trabaja sobre el mismo repo; borrar la
  historia en el lugar necesita su propio diseño.
- **Bajar `AGENTS.md` 4.000 caracteres**: lo que queda son barreras; el ahorro real fue 2.478.

## Qué salió mal y su causa

| Qué salió mal | Causa (no una persona) | Cómo se evita la próxima |
|---|---|---|
| El recorte de `AGENTS.md` dejó a los workers sin el freno de G6 y sin la regla «sin otro agente, nunca auditada» | `armar-mision.py` les manda leer sólo dos secciones de `AGENTS.md`; el constructor no sabía quién lee qué | El auditor buscó quién lee `AGENTS.md` (causa 1 del premortem); volvieron en una línea cada una |
| Sin `archify` en el repo, su descripción completa (instalada global en la máquina) volvió al listado | `skillOverrides` se generaba sólo con las skills de la fuente | `name-only` para toda skill asignada, esté o no en el repo |
| Un pedido de diagrama quedó sin skill que lo tome | El ruteo nombraba un script en vez de una skill | Va a la puerta de arquitectura (causa 2) |
| El control de revisiones quedaba ciego si se borraba `historial/` | «Si no existe, no se exige» | SIN DATOS si `mejoras.md` enlaza al archivo y falta (causa 3) |

## Qué se aprendió

- Antes de recortar un texto que se carga siempre hay que saber **quién lo lee y qué partes**: un script puede
  depender de una sección entera.
- Correr `verificar-revisiones.py` antes de cada commit (lección del lote anterior) evitó subir filas mal redactadas.

## Qué queda pendiente

| Pendiente | Mejora | Por qué no entró |
|---|---|---|
| Que un proyecto nuevo arranque sin la historia del template | M-089 | Necesita su propio diseño |
| Fijar la versión de `archify` al instalarla | M-084 | No se pudo verificar sin instalar el CLI `skills` |
| El README y el informe, carpeta por carpeta y archivo por archivo de la raíz | M-090 | Pedido del dueño al final del lote |

## Auditorías hechas

| Qué se auditó | Quién (motor, contexto limpio, sólo lectura) | Veredicto | Qué se hizo |
|---|---|---|---|
| M-084: `archify` fuera | Otro agente, contexto limpio, sólo lectura | HALLAZGO: 3 medios y 3 bajos | Corregidos |
| M-086: siete skills | Otro agente, contexto limpio, sólo lectura | OK, con 4 bajos | 2 aplicados |
| M-087: `AGENTS.md` | Otro agente, contexto limpio, sólo lectura | HALLAZGO: 2 medios y bajos | Corregidos |
| M-088: documentos e informe | Otro agente, contexto limpio, sólo lectura | OK, con 4 bajos | Corregidos |
| M-089: historia archivada | Otro agente, contexto limpio, sólo lectura | OK, con 3 bajos | Corregidos |
