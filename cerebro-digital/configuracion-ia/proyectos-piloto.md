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
| Reproductor Multimedia del proyecto piloto | 2026-12-03 | `arrancar-proyecto.py` en modo solo (`--modo solo`), back y front (`--forma ambos`), tablero sin asignar (sin `--tablero`) | en curso | repo local del dueño; se pasa la ruta al correr el script |

En esta ficha no van rutas de una máquina ni datos de personas: el repo es público.

## Cómo vuelven los hallazgos

1. Se corre `python -I bin/leer-piloto.py --ruta <carpeta del piloto>`: lista las propuestas propias y abiertas del
   piloto y marca cuáles ya tienen fila en el template. El piloto nace con el `mejoras.md` y el archivo del template:
   una fila con el mismo número **y** la misma propuesta que el template es herencia y no cuenta. HALLAZGO = hay
   propuestas sin traer; SIN DATOS = la ruta no existe, o el piloto no tiene `mejoras.md` con su tabla.
   El estado del piloto se ve corriendo en el piloto `python -I bin/arrancar-proyecto.py --que-falta`.
   **En el piloto**, cada propuesta nueva sigue la numeración de su `mejoras.md` y lleva en «Señal (fuente)» la
   palabra «piloto». Es lo más simple: no cambia el formato ni el control de numeración que ya existe, y el número
   que choca con uno del template se distingue igual porque la propuesta es otra.
2. Por cada propuesta **del ecosistema** (no del producto del piloto: eso queda allá), una fila nueva en el
   `mejoras.md` del template, con origen **«piloto <nombre>, M-nnn del piloto»** (así la reconoce el script), de a una
   y con el método de [[mejorar-ecosistema]]: se propone, no se aplica sola.
3. Un hallazgo observado en el piloto que no tiene fila allá (por ejemplo, visto al arrancarlo) se trae con origen
   **«piloto <nombre> (sin fila en el piloto)»**; el script no lo empareja con nada.
4. Lo que el piloto ya resolvió por su cuenta se trae igual si el template lo necesita; si no, no se trae.
