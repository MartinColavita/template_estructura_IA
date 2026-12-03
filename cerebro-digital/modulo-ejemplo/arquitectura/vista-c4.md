---
id: vista-c4
tipo: guia
estado: F-Draft
modulo: modulo-ejemplo
title: Vista C4 — modulo-ejemplo
description: La vista de contexto (quién usa el sistema y con qué otros sistemas habla) y la de contenedores (las piezas que se despliegan y cómo se comunican), en el modelo C4. El código de cada pieza vive en su repositorio y cita esta ficha.
tags: [arquitectura, c4, contexto, contenedores, modulo-ejemplo]
last_updated: 2026-12-01
author: "equipo"
---

# Vista C4 — modulo-ejemplo

> Las dos primeras vistas del modelo C4, en palabras y en un diagrama. Nace **vacía, con una fila de molde** entre
> `<...>`: mientras una tabla no tenga filas cargadas, lo que dependa de ella es `SIN DATOS`. La completa una persona, o `cerebro-curator` con
> su «sí»; cada cambio, con su firma en [[log]]. Sin nombres de personas ni datos reales: roles y sistemas. Cómo se
> diseña: [[arquitectura-e-infraestructura]]. Lo que se despliega en cada ambiente va en [[infraestructura]]; la red,
> en [[red]].

## Contexto: quién usa el sistema y con qué sistemas habla

| Actor o sistema externo | Tipo (persona, sistema propio, sistema de terceros) | Qué hace con el sistema | Cómo se conecta | Fuente (`DEC`, ficha o `archivo:línea`) | Estado |
|---|---|---|---|---|---|
| `<rol de usuario>` | persona | `<para qué lo usa>` | `<navegador, app>` | `<ficha funcional>` o `⚠ supuesto` | `⚠ a confirmar` |

## Contenedores: las piezas que se despliegan

Un contenedor de C4 es algo que se despliega por separado (una aplicación web, una API, una base, una cola), no un
contenedor de Docker.

| Contenedor | Tecnología (la fija `DEC-003`) | Responsabilidad | Habla con | Protocolo | Repositorio (en `back/`, `front/` o `infra/`) | Fuente (`DEC`, ficha o `archivo:línea`) | Estado |
|---|---|---|---|---|---|---|---|
| `<la API>` | `<stack>` | `<qué hace>` | `<la base>` | `<HTTPS, SQL>` | `<back/nombre-del-repo>` | `DEC-003` o `⚠ supuesto` | `⚠ a confirmar` |

## Diagrama

Se escribe en Mermaid, desde las dos tablas de arriba (lo que no está en una tabla no va al diagrama). El método recomienda `C4Context` y `C4Container`; `flowchart` es la alternativa que se ve en cualquier visor:

```mermaid
flowchart LR
  usuario["rol de usuario"] --> web["la aplicación web"]
  web --> api["la API"]
  api --> base[("la base")]
```
