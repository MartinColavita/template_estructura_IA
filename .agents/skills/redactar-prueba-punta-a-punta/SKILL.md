---
name: redactar-prueba-punta-a-punta
description: >-
  Redactar UNA Tarea de prueba de punta a punta DE DESARROLLO (etiqueta punta-a-punta, título «Prueba de punta a punta:
  <flujo>») a partir de su Historia y de las Tareas de desarrollo que prueba, con su plantilla propia: Ambiente fijo
  (local y desplegado), Datos de prueba citados de la ficha con sus valores, Carga base, y cada test «Dado <dato> ·
  Cuando <acción> · Entonces <resultado literal> [RN-…]». Lo que ninguna fuente define lo pregunta en UNA tanda con
  recomendación; con «a definir» queda como ⚠ declarado. Antes de entregar corre bin/auditar-tarea.py en modo punta a
  punta. Es la ÚNICA skill que redacta estas Tareas (redactar-tarea, el modo lote y sincronizar-backlog le delegan
  el renglón). NO es para las pruebas de un equipo de QA propio. SÓLO redacta: la carga va por la puerta tickets,
  con todos sus GATEs. Usar cuando se pida «redactá la Tarea de prueba de punta a punta de la Historia #NNNN»,
  «/redactar-prueba-punta-a-punta». Español (Argentina), sin PHI.
metadata:
  seccion: desarrollo
---

# Redactar la Tarea de prueba de punta a punta (de desarrollo)

Redacta **una** Tarea de prueba de punta a punta para una Historia (o, si se pide, para varias de la misma
Feature), con la plantilla [[plantillas/tarea-punta-a-punta]], y la deja lista para que la cargue la puerta
[[tickets]]. **No escribe en el tablero.**

Es el primer paso del circuito de las pruebas de punta a punta de desarrollo (la puerta es
[[pruebas-punta-a-punta]]); los tres pasos miden con la misma vara (`bin/auditar-tarea.py` en modo punta a punta):

| Paso | Skill | Qué hace |
|---|---|---|
| 1 | **esta** | Redacta la tarjeta completa |
| 2 | [[escribir-pruebas-punta-a-punta]] | Escribe las pruebas en la suite (`qa/e2e/`), a partir de la tarjeta |
| 3 | [[probar-punta-a-punta]] | Las corre y deja la evidencia en la tarjeta |

> **Por qué existe.** Una Tarea de punta a punta redactada con la plantilla general sale con el dato sin sus
> valores, «confirma el guardado» sin el texto, sin carga base ni ambiente y con «MR enlazado» en la Definición
> de terminado, y escribir las pruebas frena. Una tarjeta incompleta no la completa nadie a mano: tiene que salir
> completa.

## Dónde corre

Todo vive en este repositorio: la Historia se redacta contra el Cerebro, la plantilla y la ficha de datos de
prueba ([[arquitectura/datos-de-prueba]]), y se mide con los scripts de `bin/`, que se corren desde la raíz. La
suite que las pruebas van a llenar es la que da `python bin/repo-e2e.py`.

## Cómo se reconoce (criterio único)

Una Tarea es de prueba de punta a punta **si y sólo si** tiene la **etiqueta `punta-a-punta`** y el **título «Prueba de
punta a punta: ‹flujo›»** (con o sin el prefijo de módulo); un tablero con campo de actividad que lo declare en
[[tablero-autorizado]] puede usar `Actividad = Testing` en lugar de la etiqueta. Es el mismo criterio en [[redactar-tarea]],
el modo lote de la puerta [[tickets]], [[sincronizar-backlog]], [[escribir-pruebas-punta-a-punta]] y en `bin/auditar-tarea.py`.
Nada «a ojo».

## Barreras

- **Sólo pruebas de punta a punta de DESARROLLO** (la suite del proyecto, con la herramienta de `DEC-003`).
  **Nunca casos de prueba de un equipo de QA con sus propias pruebas automatizadas** (otra herramienta, otro
  repositorio, «plan de pruebas de QA», «casos de prueba», «regresión»): ésos son de ese equipo y la IA no los
  redacta (`DEC-011`). Si el pedido es de ese tipo, se dice y no se redacta nada. **Si es
  ambiguo** («armá las pruebas de la #NNNN»), se pregunta cuáles, antes de leer o redactar.
- **Sólo redacta.** No llama a ninguna herramienta de escritura del tablero. La carga va por la puerta
  [[tickets]], con todos sus GATEs (tablero, dedup, nivel, tarjeta congelada, confirmación). Las tarjetas que ya
  existen no se tocan: una corrección de una congelada va como comentario ([[comentar-tarea]]).
- **Una Tarea de punta a punta por Historia, nunca dos** (`DEC-011`, decisión del dueño). Si ya hay una Tarea que
  cumple el criterio y prueba esa Historia (hija de ella), **se frena y se pregunta si se actualiza esa** (paso 2).
  La Tarea se vincula a la **Historia** (no a la Feature) y **no cubre varias Historias**: si el pedido es probar
  varias, son tantas Tareas como Historias. Su «relacionada con» sólo apunta a Tareas o Historias que no son lo
  que prueba.
- **No inventar.** Lo que ninguna fuente define se pregunta (paso 5). Lo que la persona deja «a definir» queda
  como `⚠` **declarado**. Lo que no se acepta es la vaguedad sin declarar.
- **Una contradicción entre fuentes del mismo rango se pregunta siempre.** Nunca se elige una.
- **Sin PHI.** Sólo los datos ficticios de la ficha [[arquitectura/datos-de-prueba]].
- **El nivel (GATE de NIVEL de [[AGENTS]]).** Es una Tarea: en modo solo (`DEC-006` fijada) no se pregunta; en
  modo equipo, o con `DEC-006` en `⚠`, antes de leer o redactar se confirma, **en su propio turno**, que es
  contexto de desarrollo/planning y que la Tarea es técnica, para un dev (paso 0). El pedido mismo no alcanza; da
  OK sólo citando textual una frase del humano, de esta conversación. En un lote, la pregunta va en el arranque
  del modo lote de la puerta [[tickets]].
- **Español (Argentina)**, en criollo: la tarjeta la lee también quien la completa.

## Flujo

### 0. El nivel (su propio turno)

Si corresponde preguntarlo (modo equipo o `DEC-006` en `⚠`) y no hay ya una frase del humano —que no sea el
pedido— que diga que es contexto de desarrollo/planning, se pregunta y **se termina el turno**, sin leer ni
redactar: *«Antes de armarla: ¿esto es contexto dev/planning y la Tarea de prueba de punta a punta es técnica,
para un dev?»* Con el «sí», se sigue y en la entrega se cita textual esa frase.

### 1. Leer (sólo lectura)

Del tablero de `DEC-006` ([[tablero-autorizado]]: por su MCP, o `bin/tablero-local.py ver <id>`):

- **La Historia:** título, Descripción y **Criterios de aceptación** (sus Escenarios).
- **Las Tareas de desarrollo** de la Historia (sus hijas que no cumplen el criterio): qué endpoint expone cada
  una (el Contrato técnico) y qué pantalla. De ahí salen los endpoints que nombran los tests y el «No cubre».
- **Las fuentes que deciden** ([[redaccion-de-tickets]], «Fuentes que deciden», en ese orden): el Cerebro
  (`[RN-…]`, `[DEC-…]`, la ficha del flujo y sus pendientes), **la maqueta que declara la Historia** (pantalla y
  versión: la Tarea prueba esa versión; si la Historia no la declara, se pregunta) y lo que la persona ya
  respondió.
- **La ficha de datos de prueba:** [[arquitectura/datos-de-prueba]].

Sin acceso al tablero, o si no se pudo leer la Historia: **SIN DATOS**, se dice qué falta y se frena. Una
Historia pegada en el chat vale como leída.

### 2. ¿Ya tiene una? (dedup: nunca dos para la misma Historia)

Se buscan las Tareas que cumplen el criterio único entre las hijas de la Historia y las relacionadas con ella (una
Tarea relacionada que su «Qué prueba» dice que prueba a esta o a sus Escenarios también cuenta: es la misma
Historia con la tarjeta mal vinculada). **Si hay una que la prueba**, se frena con su `#ID`, título y Estado y se pregunta: *«La Historia
#‹N› ya está cubierta por la Tarea de prueba de punta a punta #‹ID›. ¿La actualizo (te muestro qué cambiaría) o
no hago nada?»*. Sin acceso al tablero, este paso es **SIN DATOS** y se dice en la entrega. Actualizar es pisar
la Descripción: va por la puerta [[tickets]] con su ANTES y su DIFF, y si la tarjeta está congelada, como
comentario. No reemplaza al dedup de la carga ([[deduplicacion-antes-de-crear]]), que vuelve a correr: es para
no redactar de más.

### 3. Qué Escenarios prueba

La Tarea prueba **la unión**: lo que sólo se ve con back y front levantados de verdad. Cada Escenario de la
Historia va en la tabla de «Qué prueba» (con sus tests) o en la línea «No cubre», con la Tarea de desarrollo que
lo prueba por su lado (`#ID`). Filas más «No cubre» son todos los Escenarios del padre: lo cuenta el script.

### 4. Los tests, uno por línea

Con la plantilla (§«Tests a escribir PRIMERO»): `N. Dado <dato concreto> · Cuando <acción en pantalla> · Entonces
<resultado observable, literal> [RN-…] (⚠ P-nnn)`.

- **Dado:** un dato de la ficha (`CLI-001`) y, en «Datos de prueba», **los valores que usa la prueba**, copiados
  de la ficha. Si el dato no está en la ficha, es una pregunta (paso 5) y una propuesta para la ficha.
- **Entonces:** el texto literal entre «», el valor o el estado exacto, **de la fuente que decide**, citando de
  cuál en «Material de apoyo». Si verifica la base: tabla, columna y valor. Si pide back y front: el endpoint del
  contrato de donde viene el dato (sin dobles).
- **Ambiente**, **Carga base** y **Definición de terminado** según la plantilla: el ambiente es fijo y no se
  pregunta; la Definición de terminado pide la evidencia y las pruebas mergeadas, nunca un «MR enlazado a la
  Historia».

### 5. Lo que no se sabe: UNA tanda de preguntas

Todo lo que ninguna fuente define **y cambia un test** se pregunta **junto, en una sola tanda, numerado y con una
recomendación en cada pregunta**: el texto exacto de un aviso, los valores de la carga base, cómo se crea y se
limpia en el desplegado, o una contradicción entre dos Historias (con **las dos citas**).

- **Se entrega el borrador junto con las preguntas**, como quedaría si la respuesta fuera «a definir».
- **«A definir»** → el test lleva su `⚠ P-nnn` **y** un ítem en «⚠ Datos a confirmar» que nombra los tests que
  bloquea. La Tarea se puede cargar igual; esos tests quedan `test.fixme` hasta que se cierre.
- **Una respuesta concreta** → se aplica y la pregunta desaparece. Lo que la respuesta fija para el proyecto (un
  texto de pantalla, un dato nuevo) es conocimiento: se propone guardarlo en el Cerebro por su flujo
  ([[cerebro-orquestador]], `cerebro-curator`), con la confirmación de siempre.

### 6. La misma vara: el script

Antes de entregar, sobre el borrador:

```
python bin/auditar-tarea.py <borrador.html|.md> --historia <criterios-de-la-Historia> --titulo "<título>" --etiquetas punta-a-punta --formato <html|markdown>
```

**El formato es el del tablero de `DEC-006`** ([[tablero-autorizado]]): **HTML** en Azure y **Markdown** en el tablero
local, GitLab Issues y los que muestran Markdown. La tarjeta se redacta con el esqueleto de ese formato
([[plantillas/tarea-punta-a-punta]], «Esqueleto HTML» o «Esqueleto Markdown») y el script se corre con el mismo
`--formato`; sin `--formato` lo detecta, y si es ambiguo da SIN DATOS (no se adivina). Los Criterios de la Historia
pueden estar en cualquiera de los dos. `#12` o `#9001`: el script reconoce el número del tablero que sea.

Un **HALLAZGO** se corrige antes de entregar (si depende de una respuesta que falta, es una pregunta del paso 5 y
el test queda con su `⚠`). Lo que el script lista en «Lo que este script NO mira» lo revisa quien redacta. **Sin
la salida del script, el borrador no se entrega como listo**: se entrega como SIN DATOS.

### 7. Entregar

Un solo mensaje: **(0)** el resultado de la búsqueda de duplicados; si la Historia la pegó la persona (sin
tablero), arriba del bloque pegable, fuera de él: *«No busqué duplicados: buscalos vos en el tablero antes de
pegar.»*; **(1)** la tarjeta como se va a ver y sus campos (título, etiqueta `punta-a-punta`, estimación,
prioridad, Historia padre, «depende de» y «relacionada con»; el nombre de cada campo, en [[tablero-autorizado]]); **(2)** la salida del script; **(3)** las preguntas, numeradas, con su
recomendación; **(4)** cómo sigue: *«Con tus respuestas la ajusto; la carga la hace la puerta tickets, con sus
GATEs.»*

La Descripción va a **`borrador/punta-a-punta/<Historia>-<fecha>.html`** (o `.md`, según el formato del tablero; nunca se versiona) y la salida del script al
lado, en `<mismo nombre>.auditoria.txt`; en la entrega se nombran las dos rutas.

## Más detalle

[references/casos-y-ficha.md](references/casos-y-ficha.md): la ficha de datos de prueba y su control, el lote, y
los casos que no son el feliz.
