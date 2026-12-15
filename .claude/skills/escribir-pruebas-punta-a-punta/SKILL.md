---
name: escribir-pruebas-punta-a-punta
description: >-
  Escribir en la suite de punta a punta del proyecto (qa/e2e/, Playwright) las pruebas DE DESARROLLO de UNA Tarea del
  tablero, a partir de su tarjeta, sólo cuando un dev lo pide. NO es para las pruebas de un equipo de QA propio.
  Antes de escribir arma una tabla por ítem de «Tests a escribir PRIMERO» con acción, dato de prueba y esperado, cada
  uno con su cita textual de la tarjeta o «FALTA»; con algún FALTA frena la Tarea entera y lista qué completar. El
  esperado sale SÓLO de la tarjeta (nunca del front ni de la app) y, con back y front juntos, la prueba verifica que
  el dato llegó del back. Las audita un agente distinto, en sólo lectura; si una falla, el esperado NO se cambia.
  Escribe en la rama de la Tarea (task/<N>-…) y, con un «sí», la sube. No deja evidencia (probar-punta-a-punta) ni
  escribe en el tablero. Usar cuando se pida «escribí las pruebas de punta a punta de la #NNNN», «pasá a Playwright
  los tests de la #NNNN», «/escribir-pruebas-punta-a-punta». Español (Argentina), sin PHI.
metadata:
  seccion: desarrollo
---

# Escribir las pruebas de punta a punta (de desarrollo)

Toma **una** Tarea del tablero y escribe sus pruebas en la suite, tal como las pide la tarjeta. Es el paso entre
la tarjeta ([[redactar-prueba-punta-a-punta]]) y [[probar-punta-a-punta]]: aquella corre lo que ya está escrito y
deja la evidencia; ésta lo escribe. **No escribe en el tablero** y no carga ninguna evidencia.

**De dónde sale:** las pruebas de punta a punta se escriben con Playwright (u otro motor que fije `DEC-003`) en la
suite del proyecto, que vive en este repositorio, en `qa/e2e/` (o `qa/<app>-e2e/` con varias aplicaciones; si QA
tiene su propio repositorio, el de `E2E_PROYECTO`): `python bin/repo-e2e.py` da la carpeta. Las de **desarrollo**
las escribe y las corre el dev con la IA, sólo cuando lo pide; las automatizadas de **un equipo de QA propio**
(otra herramienta, otro repositorio) no las toca (`DEC-011`).

El riesgo no es una tarjeta mal escrita: es **una prueba que pasa sin probar lo que pide la tarjeta**. Un
esperado sacado de la app, una prueba que da verde con el back apagado o un esperado ajustado para que pase se
ven igual de bien en el informe que una prueba correcta. Por eso tiene cuatro barreras duras: el esperado sale
sólo de la tarjeta, con cita (paso 3); sin dobles (paso 4); lo audita un agente distinto, en sólo lectura de
verdad (paso 6); y nunca se cambia un esperado porque la app muestra otra cosa (paso 7).

## La suite, en lo mínimo

| Qué | Dónde |
|---|---|
| Carpeta | La de `python bin/repo-e2e.py`. Los comandos de la tabla se corren **con la suite como directorio de trabajo**, en la misma llamada (`cd "<suite>" && …`); los de `bin/`, desde la raíz del repositorio |
| Ramas | Una por Tarea: `task/<N>-pruebas-<flujo>` (el `<flujo>` del título «Prueba de punta a punta: ‹flujo›», en minúsculas, con guiones y sin acentos; convención: [ramas-y-commits.md](../../skills/desarrollo/references/metodo/ramas-y-commits.md)). Sale de la rama base **que la persona confirma** y entra por un Merge Request |
| Reglas para escribir | El `README.md` de la suite y las de abajo. **Se leen antes de escribir**; si contradicen a esta skill en lo técnico, ganan ellas y se avisa |
| Pruebas | `tests/<funcionalidad>/<flujo>.spec.ts`: una carpeta por funcionalidad, un archivo por flujo |
| Pantallas | `src/paginas/<pantalla>.page.ts`: lo que hace la pantalla va acá; la prueba sólo dice qué se prueba |
| Datos de prueba | `src/datos/`: los **ficticios** de la ficha [[arquitectura/datos-de-prueba]] (cada uno con su `CLI-nnn`); tienen que coincidir con ella: `python bin/verificar-datos-de-prueba.py`, antes de escribir |
| Cobertura | `node scripts/cobertura.mjs --json --tareas <N>`: qué pruebas ya tiene la Tarea y los selectores que el front ya no tiene (`selectoresRotos`) |
| Compilar | `npm run tipos` |
| Correr | `node scripts/evidencia.mjs <N> --sin-pantalla` (o `--rapido`/`--lento` con pantalla), **dentro de la tanda de preguntas de [[probar-punta-a-punta]]**: la guardia (un hook `PreToolUse` del `settings.json` de Claude Code, en la carpeta `.claude/` del repositorio) frena toda corrida de la suite sin la marca que esa skill escribe, y la marca no se escribe a mano para destrabar |

Si falta instalarlo (`node_modules`), se remite a la «Instalación» del `README.md` de la suite: instalar es **con
la persona**. Si un script de la tabla no está en la suite, es **SIN DATOS** y se dice: no se lo reemplaza a mano.

**La traza.** El `describe` lleva `#<N>` de la Tarea (uno solo: la Historia no va en un título) y cada test, la
regla que verifica al final del título (`[RN-<MOD>-<nnn>]`). Encima de cada test va la traza de
`bin/cobertura-e2e.py`, en una línea: `// Historia #<id> · Escenario: <título textual del Escenario>`. Conviven. En un
`test.fixme`, la traza va **antes** del motivo y **separada por una línea en blanco**: el informe toma como motivo todo el
`//` pegado arriba del test.

## Barreras

- **Sólo pruebas de punta a punta de DESARROLLO**, en la suite, y sólo cuando un dev lo pide. **Nunca toca
  pruebas de un equipo de QA propio.** Si el pedido o la tarjeta son de ese equipo, piden otra herramienta, o no
  se sabe de quién son, **frena sin escribir** y lo dice; ante la duda, se pregunta. Se reconoce porque nombra
  QA, «regresión» o «casos de prueba de QA», otra herramienta, está asignada a ese equipo, o no tiene la forma de
  una Tarea de punta a punta de desarrollo (paso 2).
- **El esperado sale SÓLO de la tarjeta** (la Tarea o los Escenarios de su Historia), **con cita textual**. Nunca
  del código del front ni de lo que muestra la app: la prueba verificaría lo que la app ya hace, aunque esté
  mal. Lo que no tiene cita **no se escribe**: es FALTA (paso 3).
- **Sin dobles:** si la tarjeta pide back y front juntos, la prueba verifica que el dato llegó del back. Lo que no
  vale es un **front** que no le pide el dato al back (paso 4).
- **Si una prueba falla, el esperado no se cambia.** Lo que la app muestra distinto es un **hallazgo** (paso 7).
- **Sólo lectura en el tablero.** Las tarjetas no se tocan: lo que les falta se lista para que lo complete una
  persona. Sin acceso al tablero, **SIN DATOS**, y frena.
- **Sólo toca la suite:** `tests/`, `src/paginas/`, `src/datos/` con datos que ya están en la ficha, y del
  `README.md` de la suite la «Estructura», los «Pendientes» y las «Tarjetas que cubre». Nunca el back, el front,
  el `.env`, la configuración del motor ni los scripts de la suite.
- **Sin PHI**; **selectores** por el atributo de identificación que fija `DEC-003` (`getByTestId`), por `id`, o por
  rol y nombre (`getByRole`): **nunca** por clase CSS, XPath ni posición. **Sin esperas fijas** (`waitForTimeout`)
  ni reintentos para tapar un test inestable; el navegador se ve por defecto (sin pantalla es sólo una opción de
  cada corrida); nunca agregar ambientes reales ni commitear `.env` o `.auth/`; un test que todavía no se puede
  escribir va como `test.fixme` con el motivo, no se borra ni se da por cubierto.
- **Nunca a la rama principal.** Las pruebas se escriben en la **rama de la Tarea** y entran por un Merge Request.
  Si hace falta un worktree, rige el **GATE de WORKTREE** de [[AGENTS]]: la base se propone y se espera el «sí».
- **Commit y push de la rama, sólo con un «sí»** sobre el cierre ya mostrado (G4; `DEC-005`, si está confirmada,
  lo cita): con la autoría de la persona, y en el commit van **sólo los archivos que se escribieron**.
- **Las preguntas y el cierre, en criollo**: entendibles para quien completa la tarjeta.

## Flujo

1. **La suite y la rama de la Tarea.** Se ubica la suite. `git status`: **con cambios sin commitear, se frena y
   se pregunta** qué son. `git fetch`, y se busca si ya hay una rama `task/<N>-…`: si no hay, **se propone la base
   con su porqué y se espera el «sí»** (nunca se infiere) y se crea la rama; si ya hay, se sigue en ésa y se
   avisa (si está abierta en otro worktree, se frena y se dice en cuál). Se leen el `README.md` de la suite, sus
   Page Objects y sus datos: lo que ya existe se reutiliza.
2. **Leer la tarjeta** (sólo lectura, tablero de `DEC-006`): la Tarea («Tests a escribir PRIMERO», «⚠ Datos a
   confirmar», Definición de terminado, dependencias, material de apoyo), la Historia padre (sus Escenarios) y
   cada fuente que la tarjeta nombre; y cada `[RN-…]` citada, buscada en `cerebro-digital/`: una que no existe no
   se cita en un título, se lista para corregir la tarjeta. **Sólo se escribe si cumple el criterio único**
   (etiqueta `punta-a-punta` y título «Prueba de punta a punta: ‹flujo›»); una Tarea de `api`, `application` o `domain`,
   con tests unitarios, **no es para esta skill**. Sin acceso al tablero: **SIN DATOS**, y se frena (una tarjeta
   pegada en el chat vale como leída).
3. **La tabla de completitud: ¿alcanza la tarjeta?** Primero el script (`python bin/auditar-tarea.py … --titulo
   … --etiquetas punta-a-punta --formato <html|markdown> --json`, con el formato del tablero de `DEC-006`: HTML en Azure,
   Markdown en el local, GitLab y los que lo muestran; sin ese formato el script lo detecta y, si es ambiguo, da SIN DATOS) y después una tabla por ítem con la cita textual o «FALTA». **Con algún FALTA
   se frena la Tarea entera**: no se escribe nada y se entrega la lista de qué completar, lista para pegar.
   El método, las excepciones y el formato: [references/tabla-de-completitud.md](references/tabla-de-completitud.md).
4. **Antes de escribir:** lo que ya hay (`cobertura.mjs`: se completan las pruebas que faltan, no se duplican), el
   front al día (comparar su commit con el de la rama de integración antes de marcar un `fixme` por un
   identificador que falta) y **sin dobles**: cada prueba que verifica un dato del back espera la respuesta del
   endpoint del contrato (`page.waitForResponse`) y verifica que respondió bien; si el front lee ese dato de una
   copia en memoria, la prueba queda `test.fixme` con ese motivo: **nunca da verde**.
5. **Escribir**, con las convenciones del `README.md` de la suite: carpeta por funcionalidad y archivo por flujo;
   `test.describe('#<N> <título>')`; títulos `'<número>. <qué se prueba> [RN-…]'`; `test` y `expect` de
   `src/soporte/fixtures`; cada acción con sentido en `paso('…', …)`; lo que hace la pantalla en su Page Object;
   sólo datos de `src/datos/` con los valores citados; cada prueba termina en un `expect` del esperado citado,
   con el mismo valor; cada `test.fixme` lleva su motivo **completo** en un `//` pegado arriba; el `README.md` de
   la suite, al día.
6. **Auditoría, apenas se escribe**, por un agente **distinto** (quien escribe no certifica), en sólo lectura de
   verdad, y **compilar y correr** (`npm run tipos`; una corrida con las barreras de [[probar-punta-a-punta]]):
   [references/auditoria-y-cierre.md](references/auditoria-y-cierre.md).
7. **Regla dura: si una prueba falla, NO se cambia el valor esperado para que pase.** Lo que la app muestra
   distinto es un **hallazgo** y va al cierre con el diagnóstico del informe. Lo único que se corrige es un error
   **de la prueba** (un paso mal escrito, un selector equivocado), se dice qué y por qué, y se vuelve a auditar.
8. **El cierre (uno solo)** y se termina el turno: la tabla de completitud, el diff, la tabla prueba ↔ ítem ↔
   resultado, lo que encontró la auditoría, lo pendiente y lo que hay que pedir, y la pregunta *«¿Lo subo? Va un
   commit a la rama `task/‹N›-…`, con tu autoría.»* Con el «sí», `git add` uno por uno (nunca `-A`), el mensaje en
   español **sin** `Fixes` ni `Closes`, y `git push -u origin <rama>`: **la rama, nunca la principal**. Una prueba
   que falla es un hallazgo y se sube igual; si la corrida no arrancó, no se sube. El Merge Request lo abre
   **una persona** (`DEC-011`; `DEC-005` no lo autoriza para estas pruebas): se le deja el título y la descripción listos.

Si se llegó desde [[probar-punta-a-punta]], después del push se vuelve a ella para correr la Tarea y dejar su
evidencia **desde esta rama**; esa skill no propone el cierre de la Tarea hasta que las pruebas se mergeen.
