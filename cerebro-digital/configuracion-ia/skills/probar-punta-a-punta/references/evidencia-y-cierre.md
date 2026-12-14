# Leer la evidencia, proponer el cierre y publicar en el tablero

Pasos 5 a 8 de [probar-punta-a-punta](../SKILL.md), y cómo se publica una evidencia ya generada.

## 5. Leer las evidencias

Por cada Tarea: `node scripts/evidencia-resumen.mjs <número> --desde <inicio de la corrida, UTC>
[--datos-de-prueba] [--sin-adjunto] [--sin-detalle]` (o `--archivo <nombre.json>` para una puntual).

Qué comentario sale depende de `evidencia.ambienteClave`, y **lo decide el script**, sin que se le pida nada:

| `ambienteClave` | Comentario | Informe adjunto | Cierre |
|---|---|---|---|
| `local` | El completo. Su **último párrafo** es «Probado en LOCAL: a la espera de la prueba en el ambiente desplegado» | Sí, si el tablero admite adjuntar | **Nunca**: el script lo dice en los `motivos` |
| `desa` (el ambiente desplegado) | **Reducido por defecto**: usa los datos de la base del ambiente. Completo **sólo con `--datos-de-prueba`**, que va únicamente si la persona pidió **esta** corrida con datos de prueba (mockeados), dicho explícitamente al pedirla (pregunta 2). No se deduce, no se arrastra de otra corrida, y un «sí» genérico al cierre no alcanza | Sólo con `--datos-de-prueba` | Si `propuestaDeCierre.permitida` es verdadero (paso 6). **No depende del adjunto** |
| `externo`, `sin-ambiente` o `SIN DATOS` | Siempre reducido, **aunque se pase `--datos-de-prueba`** | **No, ni con un «sí»** | No: lo dicen los `motivos` |

El comentario reducido sale sin el detalle de las fallas, sin los motivos y sin el texto de los errores, con
`adjuntarRecomendado` en falso y `comentarioReducido` en verdadero. El script elige la evidencia de **esta**
corrida (la **más nueva** con `fecha` posterior al inicio) y hace todo lo que antes había que hacer a mano: el
título, si se puede proponer cierre, el comentario y su escape. **Lo que devuelve se usa tal cual**: no se lee el
`.json` ni el HTML, y no se redacta nada. Un script que no está en la suite es SIN DATOS: no se reemplaza a mano.

| `estado` | Qué se hace |
|---|---|
| `OK` | Se sigue con lo de abajo |
| `SIN DATOS` | La corrida no dejó evidencia: no se publica ni se comenta, y se dice el `motivo` |
| `ERROR` | **Se frena y se avisa** con el `motivo` (por ejemplo, un `formato` más nuevo que el que conoce el script) |

De un `OK` se usa: `evidencia.titulo` (En verde · Con pendientes · Con fallas · Sin ejecutar · No arrancó);
`evidencia.ambienteClave`; `evidencia.pruebas` (`total`, `aprobadas`, `fallidas`, `pendientes`);
`evidencia.detalle[]` (las que fallaron traen `diagnostico`, `donde`, `confianza`, `causa`, `solucion`,
`verificar`); `evidencia.errores`; `evidencia.advertencias`; `evidencia.archivoHtml` y `evidencia.bytes`;
`propuestaDeCierre` (`permitida` y, si no, los `motivos`, **tal cual**); `adjuntarRecomendado`;
`comentarioReducido` (si viene en falso y no es local ni el desplegado con datos de prueba pedidos, **no se
escribe nada** y se avisa); y `comentarioHtml` y `comentarioMarkdown`, el mismo comentario para la tarjeta, ya escapado, uno en cada
formato: se postea **tal cual** el que muestre el tablero de `DEC-006` (el formato que fija [[tablero-autorizado]]:
HTML o Markdown). Si no se va a adjuntar con el comentario completo, se vuelve a pedir el resumen **con los mismos
argumentos más `--sin-adjunto`**, para que el comentario no nombre un archivo que no está.

## 6. La propuesta de cierre (no cierra nada)

Se propone cierre **sólo con una corrida en el desplegado y en verde** (`propuestaDeCierre.permitida` verdadero).
Si es falso, los `motivos` se muestran tal cual y no se propone nada. **Si no hay un ambiente desplegado autorizado** (la corrida fue en
local por decisión del dev, paso 1), la evidencia local queda en la tarjeta con su comentario y **el cierre no se propone**: se dice
*«Sin un ambiente desplegado autorizado no propongo el cierre: lo decide una persona.»* Con una corrida en el desplegado, en verde, se propone cerrar:

- **La propia Tarea de punta a punta.** Se muestran su Estado, su **Definición de terminado** (para que la
  persona vea lo que la corrida no cubre, por ejemplo, que no queden datos de prueba en la base) y los
  pendientes sin resolver de sus comentarios, leídos como dice [[comentar-tarea]] en «Antes de cerrar una
  Tarea». Si no se pudo leer, es **SIN DATOS** y no se propone. **En una Tarea de punta a punta, la evidencia
  reemplaza al Merge Request de la app** en su Definición de terminado. **Lo que sí cuenta es que sus pruebas
  estén en la rama principal de la suite**: si la corrida fue desde la principal al día con `origin`, están; si
  fue desde otra rama (la `task/<N>-…` de [[escribir-pruebas-punta-a-punta]]), se busca el Merge Request de esa
  rama (en sólo lectura, en el `origin` del repositorio): **mergeado**, se propone; **abierto, cerrado sin
  mergear, o sin Merge Request**, la evidencia se deja igual pero **no se propone el cierre**: *«Las pruebas de
  la #‹N› todavía están en el Merge Request ‹!NN›, sin mergear: el cierre lo propongo cuando entren.»*; **no se
  pudo leer**: SIN DATOS.
- **Las Tareas de desarrollo de las que depende**, leídas de **dos fuentes**: la línea «Tareas de desarrollo» de la
  sección «Qué prueba» de su Descripción (la tiene todo tablero) y el vínculo «depende de» del tablero, con la
  herramienta de la fila «Relación «depende de»» de las herramientas por función ([[tablero-autorizado]] y
  `integracion-azure-mcp/00-index.md`; en el tablero local, `python bin/tablero-local.py ver <id> --json` y
  `campos.depende_de`). **Si el tablero no puede leer el vínculo** (la fila trae ⚠ y no se pudo verificar), no
  se cae en SIN DATOS: se usa la Descripción y se dice *«No pude leer los vínculos "depende de" del tablero: uso
  los de la Descripción.»* Si las dos fuentes difieren, se muestran las dos y se pregunta. Las de desarrollo (por su Actividad, si el tablero la tiene, o por tener un Merge Request), **siempre que no sea un despliegue**
  (una Tarea de despliegue va con las demás dependencias, sin proponer nada). Para cada una se muestran el
  Estado, su Merge Request y los pendientes sin resolver. El Merge Request se toma del **comentario de cierre** y
  se verifica en sólo lectura: **mergeado**, se propone el cierre; **abierto o cerrado sin mergear**, no se
  propone; **no se pudo leer, o sin comentario de cierre con un Merge Request**: SIN DATOS.
- **Las demás dependencias** (por ejemplo, el despliegue del back o del front) se listan aparte, **sin proponer
  nada**. Si no hay ningún `#ID` ni en la Descripción ni en los vínculos, las dependencias son **SIN DATOS**. Una
  Tarea ya cerrada se lista como cerrada.

**El Estado lo cambia una persona.** La skill sólo lo propone: con la Tarea en un sprint y tomada, el GATE de
TARJETA CONGELADA no deja a la IA cambiarlo, y un estado terminal tiene sus «sí» ([[AGENTS]]); en ningún caso lo
cambia esta skill.

## 7. El mensaje de cierre (uno solo), y se termina el turno

1. Tabla: Tarea · asignada a · rama y commit con que se corrió · `titulo` · aprobadas / fallidas / pendientes ·
   diagnóstico de cada falla (lado y resumen) · ruta del HTML. Si la evidencia trae `errores`, se dice que la
   corrida no arrancó, o que tuvo errores, y por qué. Las Tareas sin pruebas van con «Falta escribir las pruebas».
2. Las `advertencias` de cada evidencia (por ejemplo, un HTML grande que puede superar el límite de adjuntos del
   tablero).
3. **Qué se publica, según el ambiente** (regla de oro 2 de [[AGENTS]]: sin PHI):
   - **Local:** el informe adjunto (si el tablero admite adjuntar) y el comentario completo. Sin propuesta de cierre.
   - **Desplegado:** por defecto, el comentario reducido y **sin adjunto**, porque usa los datos de la base del
     ambiente y las capturas, los videos y los textos de la pantalla pueden traerlos: *«Como la corrida fue en el
     ambiente desplegado, a la tarjeta va sólo el resultado con las cifras; el informe queda en tu máquina.»* La
     propuesta de cierre va igual: **no depende** del adjunto. El completo, sólo si la corrida se pidió con datos
     de prueba (`--datos-de-prueba`).
   - **Externo o desconocido:** **no se adjunta el HTML ni se publica la `causa`, ni con un «sí»**: el reducido,
     que queda sólo en la máquina de quien corrió. Sin propuesta de cierre.

   Con el comentario reducido, el diagnóstico de cada falla se le muestra a la persona en el chat, **marcado para
   revisar**, y no sale de ahí.
4. Por cada tarjeta, el comentario (`comentarioHtml` o `comentarioMarkdown`) **como se va a ver** y, si va, el archivo que se adjunta, con su tamaño.
   **Si el tablero no permite adjuntar el informe** (la fila «Adjuntar un archivo a la tarjeta» de las herramientas
   por función no trae una herramienta verificada —Jira, ⚠—, o es el tablero local, que sólo adjunta capturas y pdf, nunca un
   `.html`), no se adjunta: va **sólo el comentario** con las cifras y, como último párrafo, la ruta local del informe
   (relativa a la suite, `<carpeta de evidencias>/<Tarea>/<informe>`, sin la carpeta de la persona): *«Informe
   completo en la máquina de quien corrió: `evidencias/<Tarea>/<informe>.html`.»* Se muestra en el preview, y el
   comentario se pide con `--sin-adjunto` para que no nombre un archivo adjunto que no está. Si la tarjeta está congelada
   se dice en criollo: *«Esta tarjeta ya está en el sprint y la tomó alguien: sólo se le puede dejar un
   comentario, sin adjunto.»*
5. La propuesta de cierre del paso 6, o los motivos por los que no hay, aclarando que **el Estado lo cambia una
   persona**.
6. **Las Tareas de otra persona, aparte**, con la pregunta: *«¿Les dejo el resultado también a las tarjetas de
   ‹persona›, o solo te lo muestro?»*
7. Las pruebas generales y las de una funcionalidad o regla (opción d), si se corrieron, aparte y sin tarjeta,
   con la ruta de su informe general.

## 8. Con el «sí», escribir en el tablero

Escribir en el tablero es **publicar**: va por las barreras de [[AGENTS]] («Barreras al escribir en el tablero»)
y por la puerta [[tickets]]; un «sí» vale para el lote mostrado, y lo que no estaba en el cierre no se escribe.
Por cada tarjeta:

1. **GATE de TARJETA CONGELADA**, primero: si está en un sprint y con estado distinto del inicial, sólo se
   comenta (sólo el comentario, ningún otro campo): **ni adjunto ni nada más**. Es decisión del dueño (`DEC-011`,
   2026-12-14): adjuntar la evidencia en una tarjeta congelada **no**, sólo el comentario. Después, el **GATE de
   TABLERO**: se lee la tarjeta y se compara su destino con el que fija [[tablero-autorizado]] para el tablero de
   `DEC-006`; si no coincide, o no se pudo leer, no se escribe nada en esa tarjeta y se avisa.
2. **Con el comentario reducido, este paso se saltea** (`comentarioReducido` en verdadero, o
   `adjuntarRecomendado` en falso): no se adjunta nada. Si no, **adjuntar** el HTML con la herramienta de
   adjuntar del tablero (la fila «Adjuntar un archivo a la tarjeta» de las herramientas por función,
   `integracion-azure-mcp/00-index.md`; en GitLab, subir el archivo y poner el enlace en la nota), con
   `evidencia.archivoHtml` (ya es absoluta) y **sin** texto de comentario: el comentario va por
   [[comentar-tarea]]. Nunca se reemplaza ni se borra un adjunto anterior: cada corrida es otro archivo, con su
   fecha.
3. **Comentar** con [[comentar-tarea]] (el campo del comentario y ningún otro), con el comentario del formato del tablero (`comentarioHtml` o `comentarioMarkdown`) tal cual. En el tablero local el comentario es multilínea
   y se pasa por un archivo: `python bin/tablero-local.py comentar <id> --desde <archivo> --autor ia` (conserva las líneas, y `ver` las muestra iguales).
4. **Si el adjunto falla, no se postea el comentario** que dice que se adjuntó: se frena y se avisa. **Si el
   adjunto salió y el comentario falla**, se reintenta **sólo el comentario**.

## Publicar una evidencia ya generada

Cuando se pide «dejá la evidencia en la tarjeta» sin correr nada: (1) `node scripts/evidencia-resumen.mjs <tarea>`
y se muestran sus `candidatos`, de la más nueva a la más vieja (fecha, ambiente y resultado); **la persona elige
cuál**. (2) `… --archivo <nombre.json elegido>`, y se sigue desde el paso 5 con lo que devuelve; el script decide
por el ambiente de la evidencia: una del desplegado, externa o de ambiente desconocido sale reducida y sin
adjunto, y **en este camino una del desplegado va siempre reducida** (`--datos-de-prueba` no se usa: los datos de
prueba se declaran al pedir la corrida, no después). (3) Una evidencia anterior al formato actual sale con el
resultado recalculado y el motivo en `propuestaDeCierre`: no se propone cierre. (4) La evidencia no dice desde qué
rama se corrió: para proponer el cierre de la Tarea de punta a punta, sus pruebas tienen que estar hoy en la rama
principal de la suite (`cobertura.mjs --json --tareas <tarea>` las encuentra); si no están, se publica igual y no
se propone.
