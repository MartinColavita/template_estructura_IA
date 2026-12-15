---
id: plantilla-tarea-punta-a-punta
tipo: plantilla
estado: F-Draft
modulo: tablero
title: "Plantilla — Tarea de prueba de punta a punta (de desarrollo)"
author: equipo
tags: [tarea, task, plantilla, redaccion, punta-a-punta, e2e, pruebas]
last_updated: 2026-12-14
---

# Plantilla — Tarea de prueba de punta a punta

La Tarea que pide **las pruebas de punta a punta de desarrollo** de una Historia: la aplicación levantada de
verdad, back y front juntos, probada desde la pantalla con Playwright en la suite del proyecto (`qa/e2e/`, o
`qa/<app>-e2e/` con varias aplicaciones; la herramienta la fija `DEC-003`). No es un caso de prueba de un equipo
de QA con sus propias pruebas automatizadas (otra herramienta, otro repositorio): ésas son de ese equipo y la IA
no las redacta (`DEC-011`).

**Es una tarjeta aparte, vinculada a lo que cubre** (`DEC-011`): **una por Historia**: hija de la Historia que prueba (no de la
Feature) y «depende de» las Tareas de desarrollo que prueba; **no cubre varias Historias**. **Se desarrolla
como su propia tarjeta** (sus pruebas, en su rama y por su Merge Request) y, una vez escrita, **se corre cuando se
pide** correr las pruebas de punta a punta: a mano, sin pipeline.

La redacta **sólo** `redactar-prueba-punta-a-punta`; la carga la hace la puerta [[tickets]] (en el tablero de `DEC-006`, con
sus GATEs de [[tablero-autorizado]]); la escribe `escribir-pruebas-punta-a-punta` y la corre `probar-punta-a-punta`
(las tres, por la puerta `pruebas-punta-a-punta`). Las tres miden con la misma vara:
`python bin/auditar-tarea.py … --titulo "<título>" --etiquetas punta-a-punta`.

**Esta plantilla no reemplaza a la general** ([[plantillas/tarea]]): las Tareas de desarrollo siguen con aquélla.
Por qué existe aparte: una Tarea de punta a punta redactada con la general sale con «<dato>» sin sus valores,
«confirma el guardado» sin el texto, sin carga base, sin ambiente y con «MR enlazado» en la Definición de
terminado, y `escribir-pruebas-punta-a-punta` frena. Con la IA escribiendo, una tarjeta incompleta no la completa
nadie a mano: tiene que salir completa.

Relacionados: [[plantillas/tarea]] · [[checklists/checklist-tarea-punta-a-punta]] ·
[[arquitectura/datos-de-prueba]] · [[tablero-autorizado]]

---

## Cómo se reconoce (criterio único)

Una Tarea es de prueba de punta a punta **si y sólo si** cumple las dos:

1. **Etiqueta** `punta-a-punta` (la señal que existe en todo tablero). Un tablero que tenga un campo de actividad y lo
   declare en [[tablero-autorizado]] puede usar en su lugar `Actividad = Testing` (`bin/auditar-tarea.py … --actividad Testing`). El script acepta esa forma
   siempre que se la pasen: las skills sólo la pasan si el tablero la declara, y sin esa declaración usan la etiqueta.
2. **Título** = `Prueba de punta a punta: <flujo>`. Se acepta con el prefijo de módulo de la plantilla general
   adelante (`Reservas - Prueba de punta a punta: <flujo>`).

Es el mismo criterio en las skills y en `bin/auditar-tarea.py` (`tarea.es_punta_a_punta`). Nada «a ojo»: una Tarea
con «back y front juntos» en el título pero sin esas dos cosas no lo es, y una con el título y sin la etiqueta,
tampoco (el script lo avisa).

**Nunca dos para la misma Historia.** Si ya hay una Tarea que cumple el criterio y prueba esa Historia (hija de la
Historia, o relacionada con ella o con su Feature), no se crea otra: se frena y se pregunta si se actualiza la que
está (dedup de [[deduplicacion-antes-de-crear]]). **Una Tarea de punta a punta por Historia, nunca dos, y no cubre varias** (`DEC-011`,
decisión del dueño del 2026-12-14): si hay que probar varias Historias, son tantas Tareas como Historias. Se vincula a
la **Historia**, no a la Feature.

---

## Campos de la tarjeta

Los nombres de cada campo en cada tablero: [[tablero-autorizado]]. Acá, qué va:

| Campo | Qué va |
|---|---|
| Título | `Prueba de punta a punta: <flujo>` (el flujo de la Historia, en criollo) |
| Etiquetas | `punta-a-punta` (la señal del criterio único) y, si se quiere, el tema |
| Actividad | Sólo en un tablero que tiene ese campo y lo declara en [[tablero-autorizado]]: `Testing` |
| Estimación | La de [[estimar-story-points]] (los puntos van en la sección «Esfuerzo IA» de la Descripción); el campo de esfuerzo del tablero, si lo tiene, según [[tablero-autorizado]] |
| Prioridad | La de la Historia |
| Historia padre | La Historia que prueba |
| «Depende de» | Las Tareas de desarrollo que prueba (tienen que estar mergeadas) |
| «Relacionada con» | Otras Tareas o Historias relacionadas que no son lo que se prueba (no se usa para cubrir otras Historias) |

**Formato de la Descripción:** el del tablero de `DEC-006` ([[tablero-autorizado]]): **HTML** en Azure; **Markdown**
en el tablero local, GitLab Issues y los que muestran Markdown (Jira u otro: ⚠ a confirmar al asignar el tablero).
Abajo van los dos esqueletos, con las mismas secciones en el mismo orden; `bin/auditar-tarea.py` lee los dos
(`--formato markdown` o `--formato html`, o lo detecta si no hay ambigüedad) y corre los mismos chequeos `E2E-n`.
Las skills usan **el del tablero de `DEC-006`**, nunca el otro.

---

## Los bloques, uno por uno

### Ambiente (fijo, no se pregunta)

Siempre el mismo texto: **corre en local, y en el ambiente desplegado de pruebas sólo si hay uno autorizado** (el de
`arquitectura/ambientes.md`, que figure en el inventario autorizado); **el cierre se propone sólo con la corrida en el
desplegado en verde**. En local se corre mientras se escribe, y se deja la evidencia; en el desplegado, para cerrar
(`DEC-011`). **Sin un desplegado autorizado se prueba en local** (lo decide el dev en el momento): la evidencia local
queda en la tarjeta y **el cierre no se propone**, lo decide una persona. Nunca en test, preproducción ni producción.

### Datos de prueba

Cada dato que usa un test se **cita de la ficha** [[arquitectura/datos-de-prueba]] **con los valores que la
prueba usa**: nunca un nombre suelto. «CLI-001» solo no alcanza; «CLI-001 (ficticio): documento `<documento>`,
nombre «PRUEBA, CLIENTE UNO», estado «activo»» sí. Los datos son **ficticios**: **sin PHI**. Un dato que la ficha
tiene `⚠ a definir` (los del ambiente desplegado, mientras no estén) va en su renglón con el `⚠` y su `P-nnn`,
**y** ese `P-nnn` en «⚠ Datos a confirmar»: así no frena la Tarea, y las pruebas que lo usan llevan su `⚠` y
quedan `test.fixme`. Un `⚠` sin declarar sí frena.

### Carga base

Con qué datos se completa **lo que la prueba no verifica** (los datos de otra pantalla, fechas, tramos que el test
sólo necesita guardados), o qué carga base común de la ficha se usa. Si no hace falta ninguna, se dice: «No hace
falta: los tests sólo identifican al cliente».

### Tests a escribir PRIMERO

Una línea por test, numerada (`<ol>`):

```
N. Dado <dato de prueba concreto> · Cuando <acción en pantalla> · Entonces <resultado observable, con el texto literal entre «» o el valor/estado exacto> [RN-…] (⚠ P-nnn)
```

- **Dado:** un dato de la ficha (`CLI-001`) o un valor literal. «Un cliente con alertas» no es un dato.
- **Cuando:** lo que hace el operador en la pantalla («identifica a CLI-001», «presiona "Guardar"»).
- **Entonces:** lo que se ve, **literal**: el texto entre «», el valor o el estado exacto. Si verifica la base:
  **tabla, columna y valor**. Si pide back y front juntos: el **endpoint del contrato** de donde tiene que venir el
  dato (sin dobles: la prueba espera la respuesta del back).
- **Los textos literales salen de la fuente que decide** (el Cerebro; la maqueta que declara la Historia, con su
  pantalla y versión; la Historia), y se cita de cuál. **Nunca** «se muestra correctamente», «confirma el
  guardado» ni «se ven sus datos»: no se pueden verificar.
- **La regla** `[RN-…]` o `[DEC-…]` va en cada test.
- **Lo que ninguna fuente define** se pregunta al redactar; si la respuesta es «a definir», el test lleva su `⚠`
  **y** un ítem en «⚠ Datos a confirmar» que lo nombra («Bloquea el test 3»). Ese test se escribe como
  `test.fixme` hasta que se cierre. La vaguedad **sin** `⚠` declarado no se acepta.

### Definición de terminado

**La evidencia y el comentario en la tarjeta, y las pruebas mergeadas en la rama principal de la suite**: en una
Tarea de punta a punta la evidencia reemplaza al Merge Request de la aplicación, así que **nunca** «MR enlazado a
la Historia». Las pruebas sí entran por su propio Merge Request, y el cierre se propone recién cuando está
mergeado.

### ⚠ Datos a confirmar

Obligatoria, como en la general: cada pendiente con su `P-nnn` o su pregunta, y **qué tests bloquea**. Sin
pendientes: «Ninguno.».

---

## Esqueleto HTML (la fuente única de las secciones)

`bin/auditar-tarea.py` lee de este bloque la lista de `<h3>`, en este orden. Si se cambia acá, el script lo sigue
solo (el esqueleto en Markdown de abajo tiene que llevar las mismas secciones: lo controla
`bin/probar-auditar-punta-a-punta.py`). Para un tablero que muestra HTML (Azure).

**Tarea de punta a punta** (Descripción de la tarjeta):
```html
<h3>Objetivo</h3><p>Probar con la app levantada, back y front juntos, el flujo de la Historia #NNNN: ...</p>
<hr>
<h3>Qué prueba</h3><ul><li><b>Historia:</b> #NNNN</li><li><b>Tareas de desarrollo:</b> #NNNN, #NNNN (tienen que estar mergeadas)</li></ul>
<table>
<tr><th>Escenario de la Historia #NNNN</th><th>Qué parte prueba esta Tarea</th><th>Tests que lo verifican</th></tr>
<tr><td>&lt;título del Escenario, textual&gt;</td><td>&lt;la unión back y front de ese Escenario&gt;</td><td>&lt;n.º&gt;</td></tr>
</table>
<p><b>No cubre:</b> &lt;título del Escenario, textual&gt; (#NNNN) · ...</p>
<hr>
<h3>Ambiente</h3><p>Corre en local y, si hay un ambiente desplegado de pruebas autorizado, en el desplegado. El cierre se propone sólo con la corrida en el desplegado en verde; sin desplegado, la evidencia local queda en la tarjeta y el cierre lo decide una persona <i>[DEC-011]</i>.</p>
<hr>
<h3>Datos de prueba</h3><p>Ficticios, de la ficha <a href="URL/cerebro-digital/modulo-ejemplo/arquitectura/datos-de-prueba.md">datos-de-prueba.md</a>. Sin PHI.</p><ul><li><b>CLI-001</b>: documento <code>...</code> · nombre «...» · ...</li></ul>
<hr>
<h3>Carga base</h3><p>&lt;con qué datos se completa lo que la prueba no verifica, o cuál común se usa&gt;</p>
<hr>
<h3>Tests a escribir PRIMERO</h3><ol><li>Dado <b>CLI-001</b> ... · Cuando el operador ... · Entonces se ve «...» <i>[RN-TEMA-01]</i></li></ol>
<hr>
<h3>Material de apoyo</h3><ul><li><b>Maqueta:</b> ‹pantalla› · Versión: ‹vX.Y› · <a href="URL">...</a> — la que declara la Historia; de ahí salen los textos literales</li><li><b>Documento fuente:</b> <a href="URL">...</a></li></ul>
<hr>
<h3>Definición de terminado</h3><ul><li>Los tests 1 a N pasan en local, sin dobles, y en el ambiente desplegado si está autorizado.</li><li>La evidencia y el comentario en la tarjeta <i>[DEC-011]</i>.</li><li>Las pruebas, mergeadas en la rama principal de la suite.</li></ul>
<hr>
<h3>⚠ Datos a confirmar</h3><ul><li>&lt;pregunta o P-nnn&gt;. Bloquea el test N.</li></ul>
```

> La sección «Esfuerzo IA» la agrega [[estimar-story-points]] al final, como en la general.

## Esqueleto Markdown (tablero local, GitLab Issues y los que muestran Markdown)

Las mismas secciones, con `###`, listas con `-` y numeradas con `1.`, la tabla con `|` y el código en comillas
invertidas. Los marcadores de lo que se completa van con `‹…›` (un `<…>` suelto lo toma por una etiqueta y no se ve).

**Tarea de punta a punta (Markdown)** (Descripción de la tarjeta):
```markdown
### Objetivo

Probar con la app levantada, back y front juntos, el flujo de la Historia #NNNN: ...

---

### Qué prueba

- **Historia:** #NNNN
- **Tareas de desarrollo:** #NNNN, #NNNN (tienen que estar mergeadas)

| Escenario de la Historia #NNNN | Qué parte prueba esta Tarea | Tests que lo verifican |
|---|---|---|
| ‹título del Escenario, textual› | ‹la unión back y front de ese Escenario› | ‹n.º› |

**No cubre:** ‹título del Escenario, textual› (#NNNN) · ...

---

### Ambiente

Corre en local y, si hay un ambiente desplegado de pruebas autorizado, en el desplegado. El cierre se propone sólo con la corrida en el desplegado en verde; sin desplegado, la evidencia local queda en la tarjeta y el cierre lo decide una persona *[DEC-011]*.

---

### Datos de prueba

Ficticios, de la ficha [datos-de-prueba.md](URL/cerebro-digital/modulo-ejemplo/arquitectura/datos-de-prueba.md). Sin PHI.

- **CLI-001**: documento `...` · nombre «...» · ...

---

### Carga base

‹con qué datos se completa lo que la prueba no verifica, o cuál común se usa›

---

### Tests a escribir PRIMERO

1. Dado **CLI-001** ... · Cuando el operador ... · Entonces se ve «...» *[RN-TEMA-01]*

---

### Material de apoyo

- **Maqueta:** ‹pantalla› · Versión: ‹vX.Y› · [nombre](URL) — la que declara la Historia; de ahí salen los textos literales
- **Documento fuente:** [nombre](URL)

---

### Definición de terminado

- Los tests 1 a N pasan en local, sin dobles, y en el ambiente desplegado si está autorizado.
- La evidencia y el comentario en la tarjeta *[DEC-011]*.
- Las pruebas, mergeadas en la rama principal de la suite.

---

### ⚠ Datos a confirmar

- ‹pregunta o P-nnn›. Bloquea el test N.
```

---

## Ejemplo (genérico)

> **Título:** `Prueba de punta a punta: reservar un turno` · **Etiqueta:** punta-a-punta ·
> **Historia padre:** #‹ID› · **Depende de:** #‹ID back›, #‹ID front›
>
> **Datos de prueba:** **CLI-001** (ficticio, de la ficha): documento `<documento>` · nombre
> «PRUEBA, CLIENTE UNO».
>
> **Carga base:** una reserva libre el lunes a las 10:00 a cargo del responsable **RES-001** de la ficha.
>
> **Tests a escribir PRIMERO:**
> 1. Dado **CLI-001** · Cuando el operador elige el lunes a las 10:00 y presiona «Reservar» ·
>    Entonces se ve «Turno reservado para el lunes 10:00» `[RN-RES-01]`
> 2. Dado **CLI-001** con el turno del test 1 · Cuando lo vuelve a reservar · Entonces se ve
>    «Ese turno ya está tomado» `[RN-RES-02]` ⚠ P-0xx
>
> **⚠ Datos a confirmar:** P-0xx: el texto del aviso de turno tomado no está en la maqueta.
> Bloquea el test 2.
>
> **Definición de terminado:** los tests 1 y 2 pasan en local y, si está autorizado, en el desplegado; la evidencia y el comentario en
> la tarjeta `[DEC-011]`; las pruebas, mergeadas en la rama principal de la suite.
