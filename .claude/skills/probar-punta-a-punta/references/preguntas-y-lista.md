# Las preguntas, la lista de Tareas y el chequeo previo

Pasos 1 a 3 de [probar-punta-a-punta](../SKILL.md).

## 1. Las preguntas, todas juntas

**Sin excepciones.** Toda corrida de la suite pasa por esta tanda, también cuando el pedido trae algo que esta
skill no contempla: un worktree, la rama de un Merge Request sin mergear, «quiero verlo». Eso se suma como dato a
la pregunta que corresponde y no saltea las preguntas. En Claude Code lo controla una guardia (paso 4): sin las
respuestas, el comando que corre las pruebas se frena.

Antes, sin preguntar:

- Leer del `.env` de la suite **sólo estas variables**, con este patrón exacto:
  `^(AMBIENTE|E2E_(VELOCIDAD|SIN_PANTALLA|IA|IA_FUERA_DE_LOCAL|IA_MODELO|IA_TIMEOUT|IA_RESUMEN|ABRIR_INFORME|LENTITUD|PAUSA_PASO|URL_DESA|BASE_URL|API_URL|RUTA_BACK|RUTA_FRONT|IGNORAR_HTTPS|CANAL|AUTH|AUTH_HORAS))=`.
  Ninguna es una credencial; un patrón más amplio las traería (por ejemplo, `E2E_USUARIO` o `E2E_CLAVE`). **El
  `.env` se lee con la terminal**, porque está en `.gitignore` y algunas herramientas no lo dejan leer con la
  herramienta de archivos:
  - bash: `grep -E '<patrón>' .env`
  - PowerShell: `(Select-String -Path .env -Pattern '<patrón>').Line` (con `.Line`: en PowerShell 7 la salida
    directa trae códigos de color).

  Si no se puede leer, es **SIN DATOS**: el `.env.example` no es el `.env`, y lo que dice no se presenta como la
  configuración de la persona.
- Leer las Tareas de la persona en el tablero de `DEC-006` (por su MCP, o `bin/tablero-local.py`), para la
  pregunta 1.
- Ver en qué rama está el repositorio (`git branch --show-current`). Si no es la rama principal, se dice en la
  pregunta 1: *«Estás en la rama `‹rama›`: corro las pruebas de esa rama, que todavía no están en la principal.»*

Lo que la persona ya contestó en la conversación no se vuelve a preguntar. Va una sola tanda, numerada, en este
orden, con la recomendación en cada una, y **se termina el turno sin correr nada**:

> 1. **¿Qué corro?** Voy a correr las pruebas de punta a punta de desarrollo (la suite del proyecto), no las
>    automatizadas de un equipo de QA propio.
>    a. Solo tus Tareas de punta a punta (recomendado): ‹N› tarjetas, ‹#IDs›.
>    b. Todas las pruebas de la suite: las de todas las Tareas, de cualquier persona (‹quiénes›), más las generales.
>    c. Tareas puntuales: decime los números.
>    d. Una funcionalidad o una regla: decime cuál (por ejemplo, «reservas» o «RN-RES-014»). Te muestro qué
>       pruebas encontré, de qué Tarea es cada una, y las corro con tu «sí».
> 2. **¿En qué ambiente?**
>    a. Local (recomendado): tu máquina, con datos de prueba. Se deja la evidencia en la tarjeta, pero **el
>       cierre se propone recién con la prueba en el ambiente desplegado**.
>    b. El ambiente desplegado de pruebas (el de `arquitectura/ambientes.md`), **sólo si su dirección está en el
>       inventario autorizado**: antes de armar esta pregunta lo verifico (abajo); si no está, te lo digo y te
>       ofrezco correr en local, y lo decidís vos. Si todo pasa, te propongo el cierre. Como usa los datos de su base, a la tarjeta va sólo un comentario con las cifras, sin el informe.
>       Si esta corrida es con datos de prueba (mockeados), decímelo así, ahora, y va el comentario completo con
>       el informe.
>
>    Hoy el `.env` dice `AMBIENTE=‹valor›`. Si querés otro, lo cambio solo para esta corrida; el `.env` no se toca.
> 3. **¿Querés ver la corrida en pantalla?** Sí (recomendado): se abre el navegador. No: corre sin ventana. Si es
>    sí: **¿a velocidad rápida (la de siempre, recomendado) o lenta (1 s entre acciones y 1,5 s por paso, para
>    seguirla con la vista)?**
> 4. **¿Diagnóstico y resumen con IA?** La IA diagnostica lo que falle y, aunque todo pase, escribe un resumen de
>    la corrida arriba del informe. Con Claude (recomendado), con Gemini, o sin IA (el diagnóstico y el resumen
>    salen por reglas). *Si el ambiente es el desplegado* (o la corrida va a ser externa), la IA queda apagada,
>    porque la pantalla puede tener datos reales, y va una opción aparte: **¿la prendo igual? (no recomendado)**.
> 5. **¿Abro el informe al terminar?** Es el informe general de la corrida, no la evidencia que se publica. Por
>    defecto, sí. Con varias corridas se abre sólo el de la última.

**Si en el `.env` hay una variable que cambia lo que se pregunta** (`E2E_IA_FUERA_DE_LOCAL=1`,
`E2E_ABRIR_INFORME=0`), se dice en la pregunta que corresponde. La respuesta de la persona le gana, porque la
corrida la pasa explícita.

**Si el `.env` trae una URL que no es la del ambiente**, la corrida saldría «externa»: en local, un
`E2E_BASE_URL` o un `E2E_API_URL` que no son de `localhost`; en el desplegado, un `E2E_BASE_URL` que no es el
suyo. Se avisa en la pregunta 2, en criollo (*«tu configuración apunta a otra dirección, así que la corrida
saldría como externa y no serviría para proponer un cierre»*), y para esta corrida se pasan las URLs del ambiente
elegido: en local, `E2E_BASE_URL` y `E2E_API_URL` locales (con `E2E_BASE_URL` definida el motor no levanta nada
solo, así que **la skill levanta back y front** con `entorno-local.mjs`, paso 4; no se pasan vacías); en el
desplegado, `AMBIENTE=desa` con la URL de `E2E_URL_DESA` (y, si hace falta pisarla, `E2E_BASE_URL` con esa misma).

**Un ambiente que corre contra algo real** (cualquier URL que no sea de esta máquina) se toca **sólo si figura en
el inventario autorizado** (GATE de SERVIDOR de [[AGENTS]]: `bin/activo-autorizado.py`). Si no figura o no se
puede saber, no se corre. Una prueba dinámica **nunca es activa contra producción** (GATE de PRUEBA ACTIVA), y la
suite escribe datos, así que cuenta como **activa**. Lo respalda un script, no sólo esta skill (una red que frena las formas conocidas, no una cerradura): ver el punto siguiente.

**Si el dev elige el ambiente desplegado (respuesta 2b), antes de seguir** se verifica con el script la URL de
`E2E_URL_DESA` (la que leyó la skill del `.env`, nunca una que escriba la persona ni el modelo):

```
python -I bin/activo-autorizado.py --url "<E2E_URL_DESA>" --prueba activo
```

- **Sale 0:** la URL es el Destino exacto de una fila de tipo `url` del inventario, que admite pruebas activas y no es
  producción. Se sigue con el chequeo de que responde (abajo) y, en el paso 4, `marcar --ambiente desa` repite esta
  verificación y guarda el ambiente en la marca.
- **No hay `E2E_URL_DESA` en el `.env`, no figura en el inventario (sale 1) o da SIN DATOS (sale 2; también si el
  inventario está vacío, como nace el del template):** **no se corre contra ese ambiente.** Se le dice al dev, en
  criollo y con el motivo, y se le ofrece correr en local; **lo decide él en el momento**, y se termina el turno
  esperando su respuesta. Ejemplo: *«No puedo correr contra el ambiente desplegado: su dirección no figura en el
  inventario de activos autorizados (el script dice: ‹motivo›). ¿Corro en local, con datos de prueba? Si querés
  el desplegado, primero hay que cargar esa dirección en el inventario (lo hace una persona).»* No se pasa al
  desplegado «para probar» ni se cambia solo a local.
- **La corrida externa** (una `E2E_BASE_URL` que no es de `localhost`) tiene la misma barrera: su URL se verifica con
  el mismo comando y, en el paso 4, `marcar --ambiente externo --url <esa URL>`.

**Si la respuesta 2 es el desplegado**, antes de seguir se verifica que responda, con un comando que anda igual en
bash y en PowerShell:

```
node -e "require('https').get(process.argv[1],{rejectUnauthorized:false},r=>console.log(r.statusCode)).on('error',e=>console.log(e.code))" <URL del ambiente desplegado>
```

Un número entre 200 y 399 es que responde. Cualquier otra cosa (`ETIMEDOUT`, `ENOTFOUND`, `ECONNREFUSED`, un 404,
un 500) es que no: se avisa, se propone local **y se espera el «sí»** antes de correr. El comando prueba sólo
https: con un error de conexión se dice **«no responde por https»**, no «no responde», y se muestra el código del
error. No valida el certificado: si responde con uno no válido y el `.env` no trae `E2E_IGNORAR_HTTPS=1`, el
navegador lo va a rechazar, y se avisa.

**Cada corrida lleva todas las respuestas explícitas**, sin tocar el `.env`:

| Pregunta | Cómo se pasa, siempre |
|---|---|
| 2, ambiente | `AMBIENTE=local` o `AMBIENTE=desa` (el ambiente desplegado). Si el `.env` trae `E2E_BASE_URL` o `E2E_API_URL`, además las URLs del ambiente |
| 3, pantalla | Sí, rápida: atajo `--rapido` · Sí, lenta: atajo `--lento` · No: atajo `--sin-pantalla`. Con «sí», además, `E2E_SIN_PANTALLA=0` |
| 4, IA | `E2E_IA=claude`, `gemini` o `no`; `E2E_IA_RESUMEN=1`, o `0` si la IA es sólo para el diagnóstico; y `E2E_IA_FUERA_DE_LOCAL=0`, salvo con el «sí» explícito para prenderla fuera de local (`=1`). Fuera de local, sin ese «sí», el resumen sale por reglas |
| 5, informe | `E2E_ABRIR_INFORME=1` o `0`. Con varias corridas, `0` en todas menos la última |

Los atajos van después del número de Tarea: `node scripts/evidencia.mjs <tarea> --lento`. Le ganan también a un
`E2E_LENTITUD` o `E2E_PAUSA_PASO` del `.env`.

## 2. La lista de Tareas

| Respuesta 1 | De dónde sale |
|---|---|
| a, mías | El tablero, sólo lectura: Tareas asignadas a la persona, con «Prueba de punta a punta» en el título y la etiqueta `punta-a-punta` (o `Actividad = Testing`, en un tablero que la declara), que no estén cerradas |
| b, todas | `tareasConPruebas` de la cobertura (no se busca a mano en `tests/`), más las pruebas generales. Del tablero se lee el título, el estado y a quién está asignada cada Tarea |
| c, puntuales | Los números que dio la persona. Se verifica en el tablero que existan y a quién están asignadas |
| d, una funcionalidad o regla | Se busca en la suite, sin correr nada, con `node node_modules/@playwright/test/cli.js test --list --reporter=json`: por los títulos (`--grep`) o por una carpeta o archivo de `tests/`. Se muestra qué pruebas encontró, cada una con su archivo y su Tarea (`#<número>` del título), y se espera el «sí» antes de correrlas |

**Cómo se arma la búsqueda de la opción d.** `--grep` es una **expresión regular**: una **regla** se busca **sin
corchetes** (`--grep "RN-RES-029"`, no `"[RN-RES-029]"`); una **frase en criollo** casi nunca está tal cual en un
título: se buscan **palabras sueltas** y sus sinónimos, unidas en **un solo selector** con `|` (`--grep
"reserva|turno"`). Cómo se lee el resultado: **código 0** encontró pruebas; **código 1 y `No tests found`**: no
hay pruebas para esa búsqueda (y si el pedido era de una Tarea, se avisa como abajo); **cualquier otro error**
(un `SyntaxError`, otro código): la búsqueda dio error, con el mensaje: no es «no hay pruebas». De las
encontradas se marcan las **pendientes** (`expectedStatus: skipped`: `test.fixme` o `test.skip`): no dan ni
verde ni rojo.

**Con la opción d**, las pruebas encontradas se corren juntas con `node scripts/correr.mjs <atajos> --grep
"<selector>"` (o con la carpeta o el archivo), **siempre con exactamente el mismo selector con el que se
listaron**. Esa corrida deja el **informe general**, no la evidencia por Tarea: se reporta aparte y no va a
ninguna tarjeta; para dejar el resultado en las tarjetas se corren por número de Tarea (opción c).

Las pruebas de cada Tarea se cuentan con `node scripts/cobertura.mjs --json --tareas <lista>`. Con la opción b se
corre sin `--tareas` y `estados.tareasSinPruebas` sale `SIN DATOS` **a propósito**.

- **`estados`** dice, por sección, si se pudo mirar. **`SIN DATOS` no es OK**: se dice qué sección no se pudo
  revisar.
- **Las Tareas de `tareasSinPruebas`** no se corren. En la lista van como **«Falta escribir las pruebas»**, con
  este aviso, en criollo: *«La #‹número› todavía no tiene sus pruebas en la suite. Lo que hay que probar ya está
  en la tarjeta, en "Tests a escribir PRIMERO": falta pasarlo a código, en `tests/`, con `#‹número›` en el
  título. ¿Las escribo ahora a partir de la tarjeta?»* Con alguna, **se muestra la lista con esa pregunta y se
  termina el turno**, sin correr nada. Con varias, **una sola pregunta que nombra cada Tarea**; **la respuesta
  vale sólo para las que nombra**: un «sí» sin nombrar ninguna, con varias pendientes, no alcanza.
  - **Las que se nombran con «sí»:** se sigue con [[escribir-pruebas-punta-a-punta]], **una Tarea por vez**, cada
    una con su cierre y su «sí» para subirlas. Cuando quedan subidas, se vuelve acá. Cada una quedó en su rama
    (`task/<N>-…`): esa Tarea se corre desde su rama (`git switch` con el árbol limpio) y las demás desde la
    principal.
  - **Las que quedan con «no»:** se sigue con las demás; ésas quedan como «Falta escribir las pruebas» en el cierre.
  **Nunca se escriben sin ese «sí».** Lo mismo `estados.pantallas` en `FALTA`: una pantalla del front sin su
  clase en `src/paginas/`, que se avisa.
- **`selectoresRotos`** es un HALLAZGO (esa prueba va a fallar porque el front ya no tiene ese elemento);
  **`selectoresDudosos`** es un AVISO. Se muestran, sin frenar.

Se muestra la lista antes de correr: Tarea, título, asignada a, estado y cantidad de pruebas.

## 3. Chequeo previo (informa; pregunta sólo si algo ya está prendido)

- `node_modules` en la suite. Si falta, `npm ci` (con la persona) y después lo que pida su `README.md` (por
  ejemplo, `npx playwright install ffmpeg`: sin eso no se graba el video).
- Si `E2E_CANAL=chromium`, que esté instalado. Que el motor de IA elegido esté instalado (`claude` o `gemini` en
  el PATH). En local, las dependencias del front, en la carpeta de `E2E_RUTA_FRONT` si el `.env` la trae.
- **En local, `node scripts/entorno-local.mjs estado`.** Devuelve, para el back y el front, si el puerto está
  `ocupado` y si `responde`, y en `levantadoPorEsteScript` lo que lanzó el script y **sigue vivo**.
  - Puertos libres y `levantadoPorEsteScript` vacío: se sigue.
  - **Un puerto ocupado que no figura en `levantadoPorEsteScript`** lo prendió otro (la persona a mano, otra
    sesión u otra corrida). Se pregunta en criollo, y se termina el turno: *«El back (o el front) ya está
    prendido, y no lo prendí yo. ¿Lo prendiste vos a mano, o es otra corrida que está andando?»* **A mano:** se
    reutiliza (`levantar` lo toma sin anotarlo, así que `bajar` no lo toca). **Otra corrida:** se espera a que
    termine; **nunca dos corridas en paralelo**.
  - **`levantadoPorEsteScript` trae algo:** es un back o un front **vivo** que lanzó este script, y puede estar
    compilando todavía con el puerto libre. **Nunca se sigue de largo:** se hace la misma pregunta. Lo dejó una
    corrida tuya que ya terminó: se reutiliza, y `bajar` lo baja al final (por eso se usan `levantar` y `bajar`
    **aunque sea una sola corrida**). Otra corrida: se espera.
