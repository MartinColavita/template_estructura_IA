---
id: datos-de-prueba
tipo: guia
estado: F-Draft
modulo: modulo-ejemplo
title: Datos de prueba — modulo-ejemplo
description: Los datos FICTICIOS que usan las pruebas de punta a punta, uno por fila y con todos sus valores, y la carga base común. Es la fuente de los valores que cita una Tarea de prueba de punta a punta; sin PHI.
tags: [arquitectura, pruebas, punta-a-punta, datos-de-prueba, modulo-ejemplo]
last_updated: 2026-12-14
author: "equipo"
---

# Datos de prueba — modulo-ejemplo

> **Son ficticios.** Ninguna fila es una persona real: sin PHI (`AGENTS.md`, regla de oro 2). Una Tarea de prueba de
> punta a punta cita de acá **el identificador y los valores que usa la prueba**, nunca un nombre suelto
> (`tablero/plantillas/tarea-punta-a-punta.md`); `bin/auditar-tarea.py` lee los identificadores de la primera
> celda de cada fila de estas tablas (`CLI-001`, `RES-001`, `CB-001`: dos a cuatro letras, guion, tres cifras).
>
> **Este archivo nace con filas de molde.** El proyecto lo completa con sus datos de prueba (los de la suite en
> `qa/e2e/src/datos/` tienen que decir lo mismo: `python bin/verificar-datos-de-prueba.py`); lo que todavía no se
> sabe queda `⚠ a definir`, con su `P-nnn` en [[pendientes]].

## Datos de prueba

| Id | Qué es | Valores | Dónde vive |
|---|---|---|---|
| CLI-001 | Cliente ficticio, activo | documento `<documento>` · nombre «PRUEBA, CLIENTE UNO» · estado «activo» | local: ⚠ a definir · desplegado: ⚠ a definir |
| CLI-002 | Cliente ficticio, dado de baja | documento `<documento>` · nombre «PRUEBA, CLIENTE DOS» · estado «baja» | local: ⚠ a definir · desplegado: ⚠ a definir |
| CLI-099 | Documento que no existe (para el error «no encontrado») | documento `<documento>` | no se carga en ningún ambiente |
| RES-001 | Responsable ficticio | nombre «PRUEBA, RESPONSABLE UNO» · disponible los lunes a las 10:00 | local: ⚠ a definir · desplegado: ⚠ a definir |

## Carga base común

| Id | Qué carga | Cómo se crea y cómo se limpia |
|---|---|---|
| CB-001 | Una reserva libre el lunes a las 10:00 a cargo de RES-001 | ⚠ a definir (qué ambiente, por dónde se crea, cómo se limpia al terminar) |

## Cómo se completa

1. Los valores salen del lugar donde el proyecto los crea (un adaptador de prueba del back, una semilla de la base,
   una fábrica de `qa/e2e/src/datos/`): se anota en «Dónde vive» **cuál**.
2. Una persona sin datos reales: documentos, nombres y teléfonos inventados, con marcador (`<documento>`).
3. Un dato nuevo que una prueba necesita se **pregunta** y se agrega acá con su fila; nunca se inventa en la Tarea.
