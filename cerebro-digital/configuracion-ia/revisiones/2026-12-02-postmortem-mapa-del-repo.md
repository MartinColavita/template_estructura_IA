---
id: 2026-12-02-postmortem-mapa-del-repo
tipo: revision
estado: F-Draft
modulo: general
title: "Postmortem: el README y el informe explican cada carpeta y archivo de la raíz"
description: Qué pasó de verdad con M-090, contrastado con su premortem.
tags: [revisiones, postmortem, M-090]
mejoras: [M-090]
last_updated: 2026-12-02
author: "equipo"
---

# Postmortem — mapa-del-repo

> Contrasta lo que pasó con el [[2026-12-02-premortem-mapa-del-repo]]. Sin culpar personas: se buscan causas.

## Qué se planeó y qué pasó

| Mejora | Qué se planeó | Qué pasó (con números) | Estado final en mejoras.md |
|---|---|---|---|
| M-090 | README e informe con cada carpeta y archivo de la raíz; skills por las 10 secciones; un control | README con 27 filas (las 30 entradas versionadas de la raíz cubiertas); skills por las 10 secciones con su puerta; el informe toma el mapa y las secciones de la misma fuente; `verificar-skills.py` da HALLAZGO en el template y AVISO en un proyecto ante algo sin explicar | aplicada 2026-12-02 · auditada (HALLAZGO: 1 alto, 1 medio y 3 bajos, corregidos) |

## Qué se descartó y por qué

- **Contar cuántas skills tiene cada sección en el README**: sería otro número que ningún control mira.

## Qué salió mal y su causa

| Qué salió mal | Causa (no una persona) | Cómo se evita la próxima |
|---|---|---|
| El control tomaba todo proyecto por el template: `instanciar.py` reemplaza `modulo-ejemplo` en los scripts, y la condición quedaba siempre verdadera; el CI de un proyecto se habría caído | Usar un nombre que el instanciador reescribe como marca lógica | Marcas lógicas que el instanciador no toca (el texto partido en el código); una prueba que simula la instanciación (causa 2 del premortem) |
| El constructor vio la primera corrida rara en la instancia y no la investigó | Se dio por buena la segunda corrida | La auditoría repite todo resultado raro que el constructor deja «sin cerrar» |
| El informe seguía agrupando las skills en 5 grupos, uno llamado «Pipeline Azure DevOps» | La misión pedía el mapa, no las skills del informe | Una sola fuente también para las secciones (causa 1) |

## Qué se aprendió

- Todo texto del template que el instanciador reemplaza puede romper la lógica de un script; hay que buscarlo en `bin/`
  cuando se usa como condición.

## Qué queda pendiente

| Pendiente | Mejora | Por qué no entró |
|---|---|---|
| Que la cifra «23 sondas» del doctor la mire un control | — | Menor; anotado |

## Auditorías hechas

| Qué se auditó | Quién (motor, contexto limpio, sólo lectura) | Veredicto | Qué se hizo |
|---|---|---|---|
| M-090: README, informe y el control nuevo, con ensayo en una instancia | Otro agente, contexto limpio, sólo lectura | HALLAZGO: 1 alto, 1 medio y 3 bajos | Corregidos con prueba en rojo primero |
