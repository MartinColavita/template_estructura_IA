# Redactar la Tarea de punta a punta — el lote, la ficha y los casos

Detalle de [redactar-prueba-punta-a-punta](../SKILL.md): se lee cuando el pedido viene de un lote, cuando el
dato no está en la ficha o cuando el caso no es el feliz.

## En un lote

En el modo lote de la puerta [[tickets]] (y en [[sincronizar-backlog]], si deriva Tareas), un renglón con el criterio único **lo
redacta esta skill con su plantilla, dentro del mismo lote**: `bin/lote.py` le arma la misión con esta skill, la
plantilla y la ficha cuando el ítem se declara con `--etiquetas punta-a-punta` y el título «Prueba de punta a punta:
…», y al auditarlo le pasa título y etiquetas al script. No se abre otro turno ni se crea otra tarjeta: va con
el mismo «sí» del cierre. Como cualquier agente del lote, **no le pregunta al humano**: lo que no sabe lo
devuelve como P con «Recomiendo: …», y queda como `⚠` declarado en la tarjeta. `bin/lote.py` frena un renglón
con título de punta a punta y sin la etiqueta, uno que dice «punta a punta» sin la forma del criterio, y una
segunda Tarea de punta a punta para la misma Historia.

## La ficha de datos de prueba

[[arquitectura/datos-de-prueba]] tiene los datos **ficticios** con todos sus valores, y de dónde sale cada uno.
**Si una prueba necesita un dato que la ficha no tiene**, no se inventa: se pregunta (paso 5) y, con la
respuesta, se propone el agregado a la ficha, con la confirmación de siempre. Mientras tanto, el test va con su
`⚠` declarado **y sin un `CLI-nnn` inventado**: el Dado describe el dato («un cliente dado de baja, a agregar a
la ficha»). Un identificador que no está en la ficha es HALLAZGO del script aunque haya `⚠`.

**Antes de citar la ficha** se corre `python bin/verificar-datos-de-prueba.py`: compara la ficha con los datos de
la suite (`qa/e2e/src/datos/`). Un `HALLAZGO` quiere decir que la ficha o la suite quedaron viejas: se avisa en la
entrega y no se citan valores que no coinciden. Sin la suite, el chequeo es NO_AUDITABLE y se dice.

## Casos que no son el feliz

| Si… | Se hace |
|---|---|
| La Historia no tiene Escenarios | No se redacta: sin Escenarios no hay qué probar. Primero hay que completar la Historia ([[auditar-historia]]) |
| Hay que preguntar el nivel y no hay una frase del humano que lo declare | Se pregunta el nivel y se termina el turno (paso 0): el pedido no alcanza |
| La Historia ya tiene su Tarea de punta a punta | Se frena y se pregunta si se actualiza (paso 2) |
| Piden una Tarea que cubra varias Historias | No: una por Historia, nunca dos (`DEC-011`). Se ofrece redactar una por cada Historia, cada una con su «sí» |
| El tablero muestra Markdown (el local, GitLab Issues) | La tarjeta se redacta con el «Esqueleto Markdown» de [[plantillas/tarea-punta-a-punta]] (el de HTML, en Azure), y el script va con el mismo `--formato`; sin él lo detecta y, si es ambiguo, da SIN DATOS (no se adivina). Los Criterios de la Historia pueden estar en cualquiera de los dos; el script reconoce un `#12` como un `#9001`. |
| El pedido es de un equipo de QA con pruebas propias | No es esta skill: se dice y no se redacta nada |
| El pedido es ambiguo («las pruebas de la #NNNN») | Se pregunta: ¿de punta a punta de desarrollo, o de ese otro equipo? |
| Dos Historias se contradicen | Se pregunta con las dos citas; el test queda con su `⚠` hasta la respuesta |
| La maqueta y el Cerebro dicen textos distintos | Gana el Cerebro y se avisa en la entrega |
| Un dato de prueba no está en la ficha | Se pregunta, se propone para la ficha, y el test va con su `⚠` |
| El script no corrió | La entrega dice SIN DATOS: no está lista |
| Piden redactar «todas las Tareas» de una Historia | Es el modo lote de la puerta [[tickets]]: el renglón de punta a punta vuelve acá |

## Contexto adicional

- Plantilla y criterio único: [[plantillas/tarea-punta-a-punta]] · su checklist: [[checklists/checklist-tarea-punta-a-punta]].
- La carga y sus GATEs: la puerta [[tickets]].
- Escribir y correr las pruebas: [[escribir-pruebas-punta-a-punta]] · [[probar-punta-a-punta]].
- Pruebas de desarrollo y de un equipo de QA propio, y la tarjeta aparte vinculada a lo que cubre: `DEC-011`.

## Ejemplo (genérico)

> «Redactá la Tarea de prueba de punta a punta de la Historia #‹N›.» La skill lee la Historia, sus Tareas de
> desarrollo, la ficha del flujo, la maqueta que declara la Historia y la ficha de datos de prueba; ve que la
> Historia no tiene todavía una Tarea con el criterio; arma seis tests «Dado CLI-001 · Cuando … · Entonces se ve
> «…»», con el ambiente fijo y la carga base; corre el script (0 hallazgos, 3 tests con su `⚠` declarado) y
> entrega la tarjeta, la salida del script y tres preguntas con su recomendación. No carga nada.
