---
id: 2026-12-02-premortem-tablero-sin-asignar
tipo: revision
estado: F-Draft
modulo: general
title: "Premortem: el tablero se asigna en el momento, no Azure por defecto"
description: Escrito antes de construir M-077 (pasos 3 y 4 del análisis del tablero), aprobada por el dueño el 2026-12-02.
tags: [revisiones, premortem, M-077]
mejoras: [M-077]
last_updated: 2026-12-02
author: "equipo"
---

# Premortem — tablero-sin-asignar

## Qué se va a hacer

- **Lote:** M-077.
- **Objetivo, en una frase:** instanciar sin elegir tablero deja el tablero «sin asignar» y nada se escribe en ningún
  tablero hasta asignarlo con `bin/asignar-tablero.py`; Azure deja de ser el default de modo equipo.
- **Cómo se va a construir:** un constructor (esfuerzo bajo), prueba primero en `bin/probar-arrancar-proyecto.py` y en
  la prueba nueva del script; lo audita otro agente con contexto limpio (esfuerzo medio). Sin tocar `AGENTS.md` (el
  paso 1 del análisis, que cambia barreras, no entra).

## Imaginemos que fracasó: por qué

| # | Causa del fracaso | Probabilidad (alta · media · baja) | Impacto (alto · medio · bajo) | Señal temprana que la delata |
|---|---|---|---|---|
| 1 | Con el tablero «sin asignar», alguna skill o script **escribe igual** (en el tablero local, o toma Azure de un placeholder) | Media | Alto | Un `{{AZURE_*}}` sin reemplazar que un script lee como destino, o `tablero-local.py` que crea sin mirar DEC-006 |
| 2 | Los `{{AZURE_*}}` que quedan sin reemplazar hacen fallar el doctor, el hook o un verificador de placeholders | Alta | Medio | El doctor o `verificar-*` en rojo sobre una instancia nueva |
| 3 | `asignar-tablero.py` cambia el destino autorizado **sin que lo decida una persona**, o pisa un tablero con tarjetas | Media | Alto | Escribe sin `--confirmado`, o no avisa del tablero anterior |
| 4 | El reemplazo de la línea de DEC-006 es frágil (regex) y otra vez informa un cambio que no hizo | Media | Medio | Una segunda asignación sin diferencia en el archivo |
| 5 | Se rompe el arranque de los que ya pasan `--tablero` (local, azure, gitlab) | Baja | Medio | Una prueba existente en rojo |

## Qué se cambia en el diseño por cada causa

| # | Cambio en el diseño (antes de construir) | Si no se cambia nada, por qué se acepta el riesgo |
|---|---|---|
| 1 | El constructor busca quién lee DEC-006 o `{{AZURE_*}}` como destino y, con «sin asignar», frena (SIN DATOS); prueba de que no se escribe | — |
| 2 | Se corre el doctor y los verificadores sobre una instancia sin asignar | — |
| 3 | Vista previa por defecto; escribe sólo con `--confirmado`; avisa si el tablero anterior tiene tarjetas | — |
| 4 | Después de escribir, el script relee el archivo y verifica el cambio; si no está, sale con error (nunca OK) | — |
| 5 | Suite de `probar-arrancar-proyecto.py` completa | — |

## Cómo se va a medir

- **Qué número dice que salió bien:** casos nuevos en rojo antes y en verde después; las pruebas existentes en verde;
  el doctor sobre una instancia sin asignar, sin hallazgos nuevos.
- **Con qué se mide:** las pruebas de `bin/`, el doctor y el hook.
- **Qué número dice que hay que frenar:** cualquier escritura en un tablero con DEC-006 sin asignar.
- **Auditoría independiente:** el auditor recibe el qué y el porqué de M-077; devuelve OK, HALLAZGO o SIN DATOS.
