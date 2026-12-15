# La tabla de completitud: ¿alcanza la tarjeta?

Paso 3 de [escribir-pruebas-punta-a-punta](../SKILL.md). Se lee antes de escribir cualquier prueba.

## Primero, el script

La misma vara con la que se redactó y se cargó la tarjeta, sobre la Descripción de la Tarea y los Criterios de su
Historia, guardados en `borrador/pruebas-punta-a-punta/<N>/` y corridos desde la raíz del repositorio:

```
python bin/auditar-tarea.py borrador/pruebas-punta-a-punta/<N>/tarea.<html|md> --historia borrador/pruebas-punta-a-punta/<N>/historia.<html|md> --titulo "<título>" --etiquetas punta-a-punta --formato <html|markdown> --json
```

- **Cada `HALLAZGO` de un test (`E2E-4`) es un FALTA** de su fila, con el texto del script. Un `HALLAZGO` de la
  Tarea entera (`E2E-1` Ambiente, `E2E-2` Datos de prueba, `E2E-3` Carga base) es FALTA de todas las filas que
  dependen de él. Con algún FALTA se frena, como abajo.
- **Un test con su `⚠` declarado** (el `AVISO` de `E2E-4` que lo nombra) queda `test.fixme`, con su `⚠` en el motivo.
- **`OK` del script no alcanza para escribir**: la tabla se arma igual, con las citas. El script cuenta; las
  citas las pone quien escribe.
- Una tarjeta vieja, con la plantilla general, da `HALLAZGO` en casi todo: se lista qué completar, o se propone
  redactarla de nuevo con [[redactar-prueba-punta-a-punta]] (la carga, y si está congelada el comentario, lo
  decide una persona).

## La tabla

**Antes de escribir nada**, se arma y se muestra una tabla con **todos** los ítems de «Tests a escribir PRIMERO»,
también los que tienen un `⚠`. Cada celda lleva **la cita textual** de la tarjeta (o de la Historia, o de la
fuente que la tarjeta nombre), con de dónde sale, **o «FALTA»** y qué falta:

| Ítem | Acción (cita) | Dato de prueba (cita) | Esperado concreto (cita) | ¿Alcanza? |
|---|---|---|---|---|
| 1 | «identificar a CLI-001» (#‹N›) | FALTA: la tarjeta dice «CLI-001», pero no dónde están su documento ni su estado | «se ve el aviso "Cliente activo" al lado del nombre» (#‹N›) | No |

Qué cuenta como cita, y qué no:

- **Acción:** lo que hace el operador, dicho en la tarjeta («toca el ícono», «guarda»). «Completar la carga» sin
  decir con qué datos es **FALTA**.
- **Dato de prueba:** un dato identificable **con sus valores en una fuente que la tarjeta nombra**. Si la tarjeta
  remite a una carga base o a la ficha de datos de prueba, se lee de ahí; **si no existe, o no tiene los
  valores, es FALTA**. Que el dato exista en `src/datos/` no reemplaza la cita: la tarjeta tiene que decir cuál es.
- **Esperado:** un texto, un valor o un estado **concreto, citado de la tarjeta o de los Escenarios de su
  Historia**. «La pantalla confirma el guardado», «funciona bien» o «se guarda» sin decir cómo se nota son
  **FALTA**. **Nunca se completa con el código del front ni con lo que muestra la app.**
- **Una contradicción** entre la Tarea y su Historia, o entre dos Historias, es **FALTA**: se muestran **las dos
  citas** y se pregunta cuál vale.
- **Un ítem con `⚠`** pasa por la tabla igual que los demás. Si el `⚠` dice qué pruebas bloquea, ese ítem queda
  `test.fixme`; **un `⚠` que no dice qué pruebas bloquea, se pregunta**; al sacar un `fixme` (cuando el `⚠` se
  cierra), el ítem vuelve a pasar por la tabla.
- **Un `⚠` de la tarjeta que ya cerró el Cerebro** (una `DEC-nnn` confirmada) no bloquea: se cita la DEC y se
  lista en el cierre para actualizar la tarjeta. **Cualquier otro `⚠` que dice que bloquea toda la Tarea** se
  frena y se pregunta.

## Con algún FALTA

Se frena la Tarea entera: no se escribe **nada**, ni las pruebas que sí alcanzan. Después de la tabla va la lista
de qué completar en la tarjeta, **lista para pegar** en un comentario, en criollo y ítem por ítem, y **se termina
el turno**:

> *Para escribir las pruebas de la #‹N› falta completar en la tarjeta:*
> *- Test 2: con qué datos se guarda la reserva de prueba (responsable, fecha, hora), o en qué carga base están.*
> *- Test 4: qué texto muestra la pantalla al guardar.*
> *- Test 2: la Historia #‹A› dice que el cartel muestra el identificador; la #‹B› dice que no. ¿Cuál vale?*

Completar la tarjeta lo hace una persona; esta skill no la toca.

**La única excepción:** si la persona dice **explícitamente** «escribí las completas y dejá el resto pendiente» (o
una frase con ese sentido, que nombre las dos cosas), se escriben las que alcanzan y las otras quedan
`test.fixme` con **todos** sus FALTA en el motivo. Un «sí» o un «dale» genéricos no alcanzan.
