---
id: 2026-12-03-premortem-tablero-compartible
tipo: revision
estado: F-Draft
modulo: general
title: "Premortem: rediseño, tema y compartir el tablero visual; pruebas con el tablero sin asignar"
description: Escrito antes de construir M-097, M-098 y M-099, aprobadas por el dueño el 2026-12-03.
tags: [revisiones, premortem, M-097, M-098, M-099]
mejoras: [M-097, M-098, M-099]
last_updated: 2026-12-03
author: "equipo"
---

# Premortem — tablero-compartible

## Qué se va a hacer

- **Lote:** M-097, M-098 y M-099.
- **Objetivo, en una frase:** que el tablero visual se vea como la app del dueño y como Jira, con tema claro u oscuro,
  que se pueda mostrar a otras personas sin abrir una puerta de escritura, y que sus pruebas pasen en cualquier
  proyecto.
- **Cómo se va a construir:** un constructor (esfuerzo bajo) para M-098 y M-099; M-097 el coordinador; lo audita otro
  agente (esfuerzo medio).

## Imaginemos que fracasó: por qué

| # | Causa del fracaso | Probabilidad (alta · media · baja) | Impacto (alto · medio · bajo) | Señal temprana que la delata |
|---|---|---|---|---|
| 1 | Para que pasen las pruebas se **afloja el bloqueo de M-077** en el script, y un proyecto con el tablero sin asignar vuelve a poder escribir | Media | Alto | Un cambio en `tablero_sin_asignar` en vez de en la prueba |
| 2 | El modo `--compartir` **deja escribir** desde otra máquina, o se ve sin el secreto | Media | Alto | Un `POST` que no da 403 en ese modo; una respuesta sin el secreto |
| 3 | El modo `--compartir` **escucha en la red sin que lo pidan**, o queda prendido | Baja | Alto | Otro `bind` que no sea `127.0.0.1` sin la opción |
| 4 | La foto exportada **lleva datos de personas** (adjuntos) o código que llama a un servidor | Media | Alto | Un `<img src=/adjuntos/…>` o un `fetch` en el HTML exportado |
| 5 | El rediseño **rompe una barrera** ya probada (estado terminal sin confirmar, pisar sin ANTES y DESPUÉS) o el render vuelve a usar `innerHTML` | Media | Alto | Casos de M-096 en rojo; `innerHTML` con texto del usuario |
| 6 | Se ve bien en un tema y mal en el otro | Media | Medio | Contraste pobre en la captura de uno de los dos |
| 7 | **Sobregiro**: una librería de componentes o un framework | Baja | Medio | Un `<script src=http…>` o un `package.json` |

## Qué se cambia en el diseño por cada causa

| # | Cambio en el diseño (antes de construir) | Si no se cambia nada, por qué se acepta el riesgo |
|---|---|---|
| 1 | La prueba arma su propio `decisiones.md` con `DEC-006` asignada al lado del `backlog/` temporal; el script no se toca, y se suma un caso que prueba que sin asignar sigue frenando | — |
| 2 | En ese modo el servidor no registra ninguna ruta de escritura (403) y exige el secreto en cada pedido | — |
| 3 | Sólo con `--compartir`, con aviso en la consola de la dirección y de cómo cortarlo; se apaga igual sin latidos | — |
| 4 | La foto se arma sin adjuntos (las imágenes de la descripción quedan como texto), sin scripts de red y con aviso de PHI antes de exportar | — |
| 5 | Las 91 y 89 pruebas en verde; grep de `innerHTML` | — |
| 6 | Captura en un navegador real en los dos temas antes de subir | — |
| 7 | Sin dependencias: CSS y JS propios | — |

## Cómo se va a medir

- **Qué número dice que salió bien:** `probar-tablero-local` en verde con `DEC-006` sin asignar en el repo;
  `probar-tablero-visual` en verde con los casos nuevos de `--compartir` y de la foto; capturas en los dos temas;
  `verificar-skills`, `verificar-revisiones` y el control de mapa en verde.
- **Con qué se mide:** las pruebas de `bin/`, grep y el navegador.
- **Qué número dice que hay que frenar:** una escritura que entra por `--compartir` o un tablero sin asignar que escribe.
- **Auditoría independiente:** otro agente, con el qué y el porqué.
