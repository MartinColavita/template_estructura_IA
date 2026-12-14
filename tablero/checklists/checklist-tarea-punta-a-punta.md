---
id: checklist-tarea-punta-a-punta
tipo: checklist
estado: F-Draft
modulo: tablero
title: "Checklist — Tarea de prueba de punta a punta"
author: equipo
tags: [checklist, tarea, punta-a-punta, e2e, pruebas]
last_updated: 2026-12-14
---

# Checklist — Tarea de prueba de punta a punta

Se corre **antes de cargar** la tarjeta y **antes de escribir sus pruebas**, con la misma vara:

```
python bin/auditar-tarea.py <borrador.html> --historia <criterios-de-la-Historia.html> --titulo "<título>" --etiquetas punta-a-punta
```

La cuenta la hace el script (**un `HALLAZGO` es `NO`; si no corrió, es `SIN DATOS`, nunca `OK`**); lo que pide
criterio lo mira quien redacta y, después, otro agente. Plantilla: [[plantillas/tarea-punta-a-punta]]. Skill que la
redacta: `redactar-prueba-punta-a-punta`.

## Lo que mide el script

| Fila | Qué se mira | Cómo se arregla un HALLAZGO |
|---|---|---|
| E2E-0 | Cumple el criterio único: etiqueta `punta-a-punta` y título «Prueba de punta a punta: ‹flujo›» | Corregir el título o la etiqueta; si no es de punta a punta, que el título no lo diga |
| ESQ | Las secciones del esqueleto de la plantilla, en su orden | Completar la que falta |
| E2E-1 | «Ambiente» afirma que corre en local y en el desplegado, sin negarlo | Poner el texto fijo de la plantilla |
| E2E-2 | «Datos de prueba» enlaza la ficha y trae los **valores** de cada dato; un dato a definir lleva su `⚠ P-nnn` declarado | Copiar los valores de la ficha; declarar el pendiente |
| E2E-3 | «Carga base» escrita | Decir con qué datos se completa lo que la prueba no verifica |
| E2E-4 | Cada test: `Dado` con dato concreto, `Cuando` con acción, `Entonces` con resultado **literal** (entre «» o en `<code>`), y su `[RN-…]`; sin «correctamente» ni «confirma el guardado» | Escribir el literal de la fuente que decide; o declarar el `⚠` y bloquearlo en «Datos a confirmar» |
| E2E-5 | La Definición de terminado pide la **evidencia** y **no** un Merge Request enlazado | Reemplazar por la evidencia y las pruebas mergeadas |
| Escenarios | Las filas de «Qué prueba» más la línea «No cubre» son **todos** los Escenarios de la Historia, y los tests que citan existen | Agregar el Escenario que falta a una de las dos |
| Reglas | Cada `[RN-…]` existe en el Cerebro | Corregir la cita o preguntar |
| Sin PHI, sin markdown crudo, sin rutas inventadas, tamaño | Los chequeos de siempre de [[checklist-historia]] y de la Tarea general | Los de siempre |

## Lo que mira quien redacta (el script no lo ve)

- [ ] Cada texto literal del `Entonces` sale de la **fuente que decide** (el Cerebro, la maqueta que declara la
      Historia, la Historia), y se cita de cuál en «Material de apoyo». Nunca de lo que muestra la app.
- [ ] Si el test verifica la base: tabla, columna y valor. Si pide back y front: el endpoint del contrato.
- [ ] Los valores de cada dato de prueba son los de la ficha (`python bin/verificar-datos-de-prueba.py`).
- [ ] La carga base alcanza para completar lo que la prueba no verifica.
- [ ] Dos Historias que se contradicen: se preguntó, no se eligió una.
- [ ] Nunca dos Tareas de punta a punta para la misma Historia (dedup).
- [ ] Es una tarjeta aparte, vinculada a lo que cubre (`DEC-011`): Historia padre = la que prueba; «relacionada con» = las
      demás Historias de la misma Feature, si cubre varias (⚠ a confirmar por el dueño, `DEC-011`); «depende de» = las Tareas de desarrollo que prueba.
- [ ] Sin dato real de una persona: marcadores (`<documento>`, `<persona>`).

## Antes de cargarla al tablero

La carga es de la puerta `tickets`, con sus GATEs ([[tablero-autorizado]]): tablero, deduplicación, nivel, tarjeta
congelada y un «sí» sobre el contenido ya mostrado. Esta checklist no los reemplaza.
