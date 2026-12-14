# Auditoría, corrida, cierre y casos que no son el feliz

Pasos 6 a 8 de [escribir-pruebas-punta-a-punta](../SKILL.md).

## Auditoría, apenas se escriben

La hace un agente **distinto** del que escribió (quien escribe no certifica), en **sólo lectura de verdad**.
Quién audita lo fija `DEC-006`: en modo solo, otro agente del mismo motor (un sub-agente nuevo, **sin Write ni
Edit**, como `Explore`); en modo equipo, el otro motor, con su política de sólo lectura
(`bin/gemini-verificador-solo-lectura.toml`, si el otro motor es Gemini CLI). Antes de lanzarlo se anuncia
trabajo, modelo y esfuerzo ([[CLAUDE]], «Modelos por tipo de trabajo»). Si no hay otro agente ni sesión nueva, la
auditoría queda **«sin auditoría independiente» (SIN DATOS)**, nunca «auditada».

**La tarjeta, tal cual, en un archivo.** Antes de llamarlo se escribe la tarjeta como se leyó (no un resumen: la
Tarea, los Escenarios de la Historia y cada fuente citada en la tabla del paso 3), más la tabla, en
`borrador/pruebas-punta-a-punta/<N>/tarjeta.md`. El auditor la lee de ahí.

**La misión** nombra el archivo de la tarjeta, las rutas de lo escrito (`git diff` y los archivos nuevos) y este
checklist:

1. Todos los ítems de «Tests a escribir PRIMERO» tienen su prueba (escrita o `test.fixme`).
2. **Cada esperado es igual a su cita de la tarjeta**, palabra por palabra: nada sacado del front ni de la app,
   nada inventado.
3. Cada prueba escrita tiene al menos una verificación concreta del esperado.
4. **Sin dobles:** si la tarjeta pide back y front juntos, cada prueba que verifica un dato del back espera la
   respuesta de su endpoint; y si el front lee ese dato de memoria, la prueba es `test.fixme`, no una que da
   verde.
5. Los selectores son por el atributo de identificación, `id` o rol: ninguno por clase, XPath ni posición.
6. **Cada `test.fixme` tiene su motivo completo** en un `//` pegado arriba (todos sus FALTA, el `⚠` o lo que
   falta en el front), y adentro sólo los pasos de la tarjeta, en su orden.
7. Las convenciones del `README.md` de la suite (títulos, `paso`, Page Objects, datos, sin esperas fijas, sin
   PHI, la traza `// Historia #<id> · Escenario: …`) y el `README.md` de la suite al día.

Lo que marque **se corrige antes de seguir**, y se vuelve a pedir la auditoría de lo corregido. **Lo que se
corrija después de la corrida también se vuelve a auditar.** Si el auditor no se pudo correr, la auditoría es
**SIN DATOS** y se dice en el cierre: no es OK.

## Compilar y correr

1. `npm run tipos`: tiene que salir sin errores.
2. `node scripts/cobertura.mjs --json --tareas <N>`: la Tarea ya tiene pruebas, y en `selectoresRotos` no hay
   **ninguno de los de esta Tarea** (los de otras Tareas se mencionan, pero no son de este cambio).
3. Una corrida: `node scripts/evidencia.mjs <N> --sin-pantalla` (o con pantalla, si la persona quiere verla), en
   local y con las mismas barreras de [[probar-punta-a-punta]] (una corrida por vez, puertos ocupados, la guardia
   de las corridas). **Toda corrida de la suite entra por la tanda de preguntas de [[probar-punta-a-punta]]**, que es la que
   escribe la marca de la guardia: sin ella el hook frena `evidencia.mjs`, `correr.mjs` y el motor, y la marca no se escribe
   a mano para destrabar un comando. La evidencia queda en la máquina; **no se publica en la tarjeta** desde acá (G4).
4. Se lee con `node scripts/evidencia-resumen.mjs <N> --desde <inicio de la corrida, UTC>`.

## El cierre (uno solo)

1. **La tabla de completitud.** 2. **El diff** de lo escrito. 3. **La tabla** *prueba ↔ ítem de la tarjeta ↔
resultado*: aprobada, fallida (con el hallazgo) o pendiente (`test.fixme`, con su motivo). 4. **Lo que encontró
la auditoría** (quién auditó y con qué) y cómo se resolvió. 5. **Lo pendiente y por qué**. 6. **Lo que hay que
pedir**: al front (los identificadores, o que pida el dato al back), a la tarjeta (lo que faltaba, lo que se
contradice) y los hallazgos de la corrida. 7. La pregunta del «sí» para subir.

Con el «sí»: un commit en la rama de la Tarea con **sólo los archivos escritos**, con la autoría de la persona y
el mensaje en un archivo, en español y **sin** `Fixes` ni `Closes` (lo frena `bin/auditar-diff.py`); `git push -u
origin task/<N>-…`: **la rama, nunca la principal**. Si el push falla por la red, se dice y el commit queda local,
en la rama. **El Merge Request** lo abre **una persona** (`DEC-011`; `DEC-005` no lo autoriza para estas pruebas): se le da el título
(`test: Prueba de punta a punta: <flujo>`) y la descripción lista para pegar con la plantilla de
[merge-request.md](../../desarrollo/references/metodo/merge-request.md): la Tarea, las pruebas con su resultado,
cada `test.fixme` con su motivo y los hallazgos. Si la rama ya tenía un Merge Request abierto, el push lo actualiza.

## Casos que no son el feliz

| Si… | Se hace |
|---|---|
| El pedido o la tarjeta son de un equipo de QA propio, piden otra herramienta, o no se sabe de quién son | Se frena sin escribir y se dice; ante la duda, se pregunta de quién son |
| La Tarea no es de punta a punta (por ejemplo, de `api` o `domain`, con tests unitarios) | Se dice que no es para esta skill y se frena |
| No se encuentra la suite | SIN DATOS: se frena (`python bin/repo-e2e.py` dice cómo armarla) |
| El árbol tiene cambios sin commitear | Se frena y se pregunta qué son |
| La rama base no se puede traer al día | Se frena y se dice por qué: no se escribe sobre una base vieja |
| La Tarea ya tiene su rama `task/<N>-…` | Se sigue en ésa y se avisa; si ya se mergeó, se pregunta si se abre otra |
| La Tarea necesita algo de otra rama sin mergear | Se frena y se pregunta de qué rama sale: nunca se infiere |
| No se pudo leer la Tarea, su Historia o una fuente que nombra | SIN DATOS: se frena |
| Algún FALTA en la tabla | Se frena la Tarea entera: la tabla y qué completar, listo para pegar. No se escribe nada |
| La Tarea es vieja (plantilla general) y **ya tiene pruebas escritas** | No se tocan las pruebas que ya están. Se avisa en criollo que la tarjeta está con la plantilla vieja y conviene rehacerla con [[redactar-prueba-punta-a-punta]]; mientras tanto, sus pruebas siguen como están |
| Un `⚠` dice qué pruebas bloquea / no lo dice / ya lo cerró una DEC / bloquea toda la Tarea | `test.fixme` con el motivo / se pregunta / no bloquea, se cita la DEC / se frena y se pregunta |
| Una regla `[RN-…]` de la tarjeta no existe en el Cerebro | No se cita en el título; se lista para corregir la tarjeta |
| Falta un identificador en el front al día | `test.fixme` con el motivo; se lista para pedírselo al front |
| La tarjeta pide back y front juntos y el front lee el dato de memoria | `test.fixme` con ese motivo: nunca da verde |
| La Tarea ya tiene pruebas | Se completan las que faltan; no se duplican ni se pisan |
| La auditoría marca algo, o se corrige algo después de la corrida | Se corrige y se vuelve a auditar |
| El auditor no se pudo correr | SIN DATOS en el cierre: no es OK |
| `npm run tipos` da errores | Se corrigen antes de correr |
| Una prueba falla porque la app muestra otra cosa | Hallazgo, con el diagnóstico. El esperado no se toca, y se sube igual |
| La corrida no arranca | No se sube; se dice por qué |
| Piden subirlo directo a la rama principal | No se hace, ni con un «sí»: va por la rama y su Merge Request |
