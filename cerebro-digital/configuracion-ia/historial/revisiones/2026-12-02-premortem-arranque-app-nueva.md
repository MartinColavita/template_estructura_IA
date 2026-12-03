---
id: 2026-12-02-premortem-arranque-app-nueva
tipo: revision
estado: F-Draft
modulo: general
title: "Premortem: que una app nueva no se trabe (repo de código, ruteo y arreglos del arranque)"
description: Escrito antes de construir en paralelo M-078, M-079 y M-080, aprobadas por el dueño el 2026-12-02 (A1, A4 y A5 del análisis).
tags: [revisiones, premortem, M-078, M-079, M-080]
mejoras: [M-078, M-079, M-080]
last_updated: 2026-12-02
author: "equipo"
---

# Premortem — arranque-app-nueva

## Qué se va a hacer

- **Lote:** M-078, M-079, M-080.
- **Objetivo, en una frase:** que quien arranca una app nueva llegue del requerimiento al primer Merge Request sin
  trabarse: el repo de código tiene quien lo cree, cada pedido llega a su puerta y cada etapa dice cuál sigue.
- **Cómo se va a construir:** tres constructores en paralelo (esfuerzo bajo) con archivos repartidos, al mismo tiempo
  que M-077 (que tiene `instanciar.py`, `arrancar-proyecto.py` y su skill); lo que toca un archivo de otro queda en
  `borrador/integracion-<mejora>.md` y lo aplica el coordinador. Cada uno lo audita otro agente (esfuerzo medio).

## Imaginemos que fracasó: por qué

| # | Causa del fracaso | Probabilidad (alta · media · baja) | Impacto (alto · medio · bajo) | Señal temprana que la delata |
|---|---|---|---|---|
| 1 | M-078 deja a la IA **crear repos o clonar** sin un «sí», o crear un remoto en GitLab/GitHub (sale del repositorio: G4, GATE de GITLAB) | Media | Alto | Un paso que hace `git remote add` o crea un proyecto en la plataforma |
| 2 | M-079 hace pasar `cerebro-orquestador`, `planificar-lote` o `desarrollar-asignadas` **del tope de 12.500** y se pierde su cola al compactar | Alta | Medio | `verificar-skills.py` con HALLAZGO de tamaño |
| 3 | El cambio de ruteo hacia arquitectura **roba pedidos** a `archify` o a despliegue | Media | Medio | La medición de invocación baja en otra sección |
| 4 | Los agentes en paralelo **se pisan** (`esqueleto-proyectos.md`, `desarrollar-asignadas`, `arrancar-proyecto.py`) | Media | Medio | `git diff` con cambios que nadie reporta |
| 5 | M-080 silencia en el doctor un HALLAZGO real al «arreglar» los ejemplos de enlace | Baja | Medio | Un cambio en el detector del doctor en vez de en el ejemplo |
| 6 | Sobregiro: un script nuevo para crear repos cuando alcanzaba una instrucción | Media | Bajo | Un archivo nuevo en `bin/` sin una razón que no cubra `git init` |

## Qué se cambia en el diseño por cada causa

| # | Cambio en el diseño (antes de construir) | Si no se cambia nada, por qué se acepta el riesgo |
|---|---|---|
| 1 | El repo se crea **sólo local** (`git init -b develop`) con un «sí»; el remoto lo crea una persona en la plataforma | — |
| 2 | Medir el tamaño antes y después; si no entra, mover texto a `references/` en el mismo cambio | — |
| 3 | Volver a medir arquitectura con `medir-invocacion.py --caso arquitectura` (3 corridas) y una sección vecina | — |
| 4 | Archivos repartidos por misión; el coordinador mira `git diff --stat` antes de integrar | — |
| 5 | Se cambia el ejemplo, no el detector | — |
| 6 | Primero instrucción escrita; un script sólo si hay un control que contar | — |

## Cómo se va a medir

- **Qué número dice que salió bien:** arquitectura llega a su puerta en al menos 2 de 3 corridas; `verificar-skills`
  sin HALLAZGO; el doctor de una instancia nueva sin el HALLAZGO de los ejemplos; pruebas de los scripts tocados en verde.
- **Con qué se mide:** `bin/medir-invocacion.py`, `bin/verificar-skills.py`, el doctor y las pruebas de `bin/`.
- **Qué número dice que hay que frenar:** una escritura fuera del repositorio sin «sí»; una skill sobre 12.500.
- **Auditoría independiente:** un auditor por mejora, con el qué y el porqué, nunca la conclusión.
