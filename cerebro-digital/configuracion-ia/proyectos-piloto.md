---
id: proyectos-piloto
tipo: guia
estado: F-Draft
modulo: general
title: "Proyectos piloto: el vínculo con los proyectos que prueban el template"
tags: [mejoras, piloto, ecosistema, agentes-ia]
last_updated: 2026-12-03
author: "equipo"
---

# Proyectos piloto

Un **proyecto piloto** es un proyecto real arrancado desde este template (`bin/arrancar-proyecto.py`) para ver si la
herramienta, los agentes, las skills y el gateway funcionan en uso. Su agente anota en el `mejoras.md` **del piloto**
todo lo del ecosistema que trabe o falte; esta ficha dice cómo esos hallazgos vuelven al template (M-091).

## Pilotos

| Nombre | Arranque | Cómo se instanció | Estado | Dónde está |
|---|---|---|---|---|
| Reproductor Multimedia Sintel | 2026-12-03 | `arrancar-proyecto.py` en modo solo (`--modo solo`), back y front (`--forma ambos`), tablero sin asignar (sin `--tablero`) | en curso | repo local del dueño; se pasa la ruta al correr el script |

En esta ficha no van rutas de una máquina ni datos de personas: el repo es público.

## Cómo vuelven los hallazgos

1. Se corre `python -I bin/leer-piloto.py --ruta <carpeta del piloto>`: lista las propuestas abiertas del piloto,
   marca cuáles ya tienen fila en el template y muestra el estado del piloto (qué falta por etapa y sus últimos commits).
   HALLAZGO = hay propuestas sin traer; SIN DATOS = la ruta no existe o el piloto no tiene `mejoras.md`.
2. Por cada propuesta **del ecosistema** (no del producto del piloto: eso queda allá), una fila nueva en el
   `mejoras.md` del template, con origen **«piloto <nombre>, M-nnn del piloto»** (así la reconoce el script), de a una
   y con el método de [[mejorar-ecosistema]]: se propone, no se aplica sola.
3. Lo que el piloto ya resolvió por su cuenta se trae igual si el template lo necesita; si no, no se trae.
