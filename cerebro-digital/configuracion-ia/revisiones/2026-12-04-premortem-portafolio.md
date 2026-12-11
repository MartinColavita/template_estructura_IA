---
id: 2026-12-04-premortem-portafolio
tipo: revision
estado: F-Draft
modulo: general
title: "Premortem: portafolio de proyectos seguidos"
description: Escrito al abrir M-106, aprobada por el dueño el 2026-12-04.
tags: [revisiones, premortem, M-106]
mejoras: [M-106]
last_updated: 2026-12-04
author: "equipo"
---

# Premortem — portafolio

## Qué se va a hacer

- **Lote:** M-106.
- **Objetivo, en una frase:** que un proyecto orquestador sepa cómo viene cada proyecto que sigue, y traiga su
  conocimiento cuando junta masa, sin escribir nunca en ellos.
- **Cómo se va a construir:** un constructor (esfuerzo bajo) con el script, su prueba y la skill; lo audita otro
  agente con contexto limpio y sólo lectura.

## Imaginemos que fracasó: por qué

| # | Causa del fracaso | Probabilidad (alta · media · baja) | Impacto (alto · medio · bajo) | Señal temprana que la delata |
|---|---|---|---|---|
| 1 | El script **escribe en el proyecto seguido** (una ficha, un candado de git, un índice refrescado) | Media | Alto | Un `git status` sucio en el proyecto seguido después de `estado` |
| 2 | La ficha generada **copia un secreto o un dato de una persona** del proyecto seguido | Media | Alto | Contenido de una ficha, de la infraestructura o un título de tarjeta en la ficha generada |
| 3 | Una **ruta rota** tira todo el `estado` o se informa como «sin novedades» | Media | Medio | Una traza o un OK con un proyecto que no existe |
| 4 | El **umbral** nunca salta o salta siempre (la huella cuenta el backlog, o `curado` se corre antes de aprobar) | Media | Medio | «PARA CURAR» en cada corrida, o nunca |
| 5 | Se edita a mano una ficha generada y la próxima corrida la pisa | Media | Bajo | Diferencias manuales en `proyectos/*-estado.md` |
| 6 | Se agrega como seguido el propio orquestador, una carpeta adentro o una ruta de red | Baja | Medio | Fichas generadas que se cuentan a sí mismas, lecturas lentas por la red |

## Qué se cambia en el diseño por cada causa

| # | Cambio en el diseño (antes de construir) | Si no se cambia nada, por qué se acepta el riesgo |
|---|---|---|
| 1 | Toda lectura es de archivos o git con `GIT_OPTIONAL_LOCKS=0`; la prueba compara un hash de todo el proyecto seguido antes y después | — |
| 2 | La ficha lleva sólo conteos, títulos del log y de decisiones, nombres de archivo y fechas; de la infraestructura, sólo estado y fecha; caso de prueba con un secreto y un dato de persona sembrados | Los títulos del log y el asunto del último commit los escribe el proyecto: se aceptan como resúmenes, recortados a una línea |
| 3 | Ruta rota = SIN DATOS de ese proyecto (salida 2), los demás se informan igual; cualquier error = SIN DATOS sin traza | — |
| 4 | La huella excluye `backlog/`; `curado` lo corre la skill sólo después de la aprobación del resumen; casos bajo y sobre el umbral | — |
| 5 | Marca «generada, no editar» en cada ficha; lo que vale pasa por `cerebro-curator` | — |
| 6 | `agregar` frena con el orquestador, una carpeta adentro o que lo contiene, la misma carpeta con otro alias y rutas `\\` | Una unidad de red mapeada con letra no se detecta: se acepta (lectura lenta, nunca escritura) |

## Cómo se va a medir

- **Qué número dice que salió bien:** `bin/probar-portafolio.py` en OK con los casos de cada causa; `verificar-skills`
  y `probar-sync-espejos` en OK con 39 skills.
- **Con qué se mide:** las pruebas de `bin/`.
- **Qué número dice que hay que frenar:** cualquier caso en FALLA, o un archivo cambiado en el proyecto seguido.
- **Auditoría independiente:** el auditor recibe el pedido (qué y por qué) y los archivos, no esta conclusión, y
  devuelve un veredicto por chequeo (OK, HALLAZGO, SIN DATOS).
