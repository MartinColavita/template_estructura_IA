---
name: pruebas-punta-a-punta
description: >-
  Puerta a las pruebas de punta a punta DE DESARROLLO (Playwright, la suite qa/e2e/): redactar su Tarea, escribirlas,
  correrlas o dejar su evidencia en la tarjeta. Ubica la suite con bin/repo-e2e.py, elige la skill del circuito
  (redactar-prueba-punta-a-punta, escribir-pruebas-punta-a-punta, probar-punta-a-punta) y frena las pruebas de un
  equipo de QA con su propia herramienta o repositorio. Usar ante los pedidos de redactar, escribir o correr pruebas
  de punta a punta (end to end) de desarrollo, o de dejar su evidencia. Para planear qué se automatiza o armar el
  esqueleto desde el Gherkin: disenar-pruebas y automatizar-e2e.
metadata:
  seccion: desarrollo
---

# Pruebas de punta a punta → el circuito de la suite

Las pruebas de punta a punta **de desarrollo** son las que escribe y corre el equipo que desarrolla, con la IA,
en la suite del proyecto: `qa/e2e/` (o `qa/<app>-e2e/` con varias aplicaciones), versionada en este repositorio, con
el motor que fija `DEC-003`. Se trabajan **por Tarea** del tablero (la «Tarea de prueba de punta a punta»), en tres
pasos que miden con la misma vara (`bin/auditar-tarea.py`).

**El flujo (`DEC-011`):** la prueba es **una tarjeta aparte**, vinculada a lo que cubre (hija de la Historia que
prueba y, si cubre varias de la misma Feature, ⚠ a confirmar por el dueño, «relacionada con» las demás) → **se desarrolla como su propia
tarjeta** (se redacta, se escriben sus pruebas en su rama y entran por su Merge Request) → una vez escrita, **se
corre cuando se pide** correr las pruebas: a mano, sin pipeline, lo ya desarrollado.

1. **Ubicar la suite:** `python bin/repo-e2e.py` da su carpeta (con varias, `--app <nombre>`; si QA tiene su
   propio repositorio, la variable de entorno `E2E_PROYECTO`). Si sale SIN DATOS, se muestra su mensaje y se termina
   el turno: dice cómo armarla (`python bin/armar-suite-e2e.py`, que copia el molde de `qa/plantillas/playwright/`);
   no se arma sola ni se sigue de memoria.
2. **Leer la skill entera** que corresponde y seguirla:

| Pedido | Skill |
|---|---|
| Redactar la Tarea de prueba de punta a punta de una Historia | [[redactar-prueba-punta-a-punta]] |
| Escribir en Playwright las pruebas de una Tarea | [[escribir-pruebas-punta-a-punta]] |
| Correr las pruebas, o dejar una evidencia en la tarjeta | [[probar-punta-a-punta]] |
| Planear **qué** se automatiza de una Historia, o armar el esqueleto desde su Gherkin | [[disenar-pruebas]] · [[automatizar-e2e]] |

`disenar-pruebas` y `automatizar-e2e` atienden el trabajo **por Historia** y cualquier tipo de aplicación; para una
aplicación web (o Electron), cuando el pedido es de una Tarea de prueba de punta a punta, **le delegan a este
circuito**.

## Dev y QA

Estas skills son de las pruebas de **desarrollo**. Si el proyecto tiene además un equipo de QA con sus propias
pruebas automatizadas (otra herramienta, otro repositorio, otro equipo), la IA **no las corre, no las escribe ni
las publica** (`DEC-011`). Ante un pedido ambiguo («corré las pruebas»,
«las automatizadas», «las end to end»), **se pregunta cuáles** antes de hacer nada.

## Lo que no se saltea

- Toda corrida de la suite entra por [[probar-punta-a-punta]] y pasa por su tanda de preguntas: en Claude Code lo
  controla una guardia (`bin/guardia-punta-a-punta.sh`, un hook de la configuración del proyecto para Claude Code) que frena el comando
  que corre las pruebas si no hay una marca vigente.
- Las barreras de [[AGENTS]] valen igual: GATE de TABLERO, de confirmación, de tarjeta congelada, de SERVIDOR y de
  PRUEBA ACTIVA (un ambiente real se toca sólo si figura en el inventario autorizado, y nunca producción).
