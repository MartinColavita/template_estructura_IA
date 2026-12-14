# qa — las pruebas de aceptación de la aplicación

Acá viven las **pruebas de punta a punta** del proyecto, en `qa/e2e/` (o `qa/<app>-e2e/` con varias aplicaciones,
`armar-e2e.py --salida`), **versionadas en este repositorio**
(decisión del dueño, M-045): prueban la aplicación de punta a punta, **en local por defecto** (back y front levantados en la máquina de
quien prueba) y, si hay uno autorizado, en el ambiente desplegado de pruebas. No hace falta esperar un repo: [[disenar-pruebas]] arma el plan desde el Gherkin de cada Historia y
[[automatizar-e2e]] escribe las pruebas con el motor que fija `DEC-003` según el tipo de aplicación (Playwright para
web; WebDriver para escritorio; Appium o Maestro para móvil; proceso para línea de comandos; HTTP para API).
`bin/armar-e2e.py` arma el esqueleto de cada Historia y `bin/cobertura-e2e.py` dice qué Escenarios quedaron sin prueba.


## No es redundante con los tests del código

| Capa | Dónde vive | Qué prueba | Quién la escribe | Cuándo corre |
|---|---|---|---|---|
| **Unitaria y de contrato** | `back/`, `front/` (con `guiar-tdd`) | Que cada módulo haga lo que la Tarea dice: cada `[RN-…]`, cada código del contrato, cada Escenario mapeado en la SDD | El worker que programa, test primero | En cada commit y en el Merge Request |
| **De integración** | `back/`, `front/` (sólo si la Tarea lo declara) | Que una dependencia externa real responda como el contrato dice | Idem | En el Merge Request |
| **De aceptación (punta a punta)** | **`qa/`**, versionadas acá | Que **la aplicación levantada** (en local o en el ambiente desplegado de pruebas) cumpla los **Escenarios de la Historia**, de afuera, como la usa una persona: pantalla, API y datos juntos | Las de desarrollo, el dev con la IA, a partir de su Tarea de prueba de punta a punta y del Gherkin de la Historia (`DEC-011`); las de un equipo de QA propio, ese equipo | A mano y a pedido, en local y en el ambiente desplegado de pruebas; ningún pipeline las corre, así que no frenan la entrega (`DEC-011`); antes de cortar a producción en una migración |

Las dos primeras prueban **piezas**; la tercera prueba **el sistema**. Un Escenario puede estar
verde en el back y en el front por separado (cada uno simula al otro) y fallar cuando se juntan:
esa costura sólo la ve la capa de aceptación. Por eso el cierre BDD↔TDD de `verificar-tdd` no
reemplaza a QA: lo alimenta.

## El molde de Playwright (M-108)

El molde vive en `qa/plantillas/playwright/` y es una **copia fiel de la suite de Playwright que se usa en un proyecto real,
sin nada de su negocio**: misma estructura (`src/auth`, `config`, `datos`, `informe`, `paginas`, `soporte`; `scripts/`;
`tests/`), mismos comandos (`npm test`, `test:lento`, `evidencia`, `cobertura`, `test:ui`, `test:debug`, `local:back`,
`local:front`, `listar`, `informe`, `reporte-tecnico`, `grabar`, `auth:login`, `tipos`) y el mismo informe HTML. No lleva datos
de ninguna aplicación: la URL, el atributo de identificación, el navegador, los comandos para levantar el back y el front y el
login van por variables del `.env` (`.env.example` las documenta, todas comentadas). `python bin/armar-suite-e2e.py` lo copia a
`qa/e2e/` de un proyecto sin pisar nada; fija el atributo que `DEC-003` ya decidió (si no, deja `data-testid` y avisa) y se
niega a copiar un molde con URLs, correos, IPs o palabras prohibidas. Después, `bin/armar-e2e.py` arma el esqueleto de cada
Historia con `paso()` de `src/soporte/fixtures`.

| Trae | Para qué |
|---|---|
| Informe HTML en castellano (`resultados/informes/<fecha>/index.html` y `ultimo.html`) | Veredicto, pasos con captura, video, red y consola, resumen de la corrida y diagnóstico de los fallos |
| Diagnóstico por reglas y **con IA** (Claude Code o Gemini CLI) | Causa probable de cada fallo y resumen de la corrida; aislado, sin herramientas, y sólo en local por defecto |
| `npm run evidencia -- <Tarea>` y `scripts/evidencia-resumen.mjs` | La evidencia de una Tarea (HTML autocontenido + JSON) en `evidencias/<Tarea>/`, y su resumen para publicarla (comentario en HTML y en Markdown) |
| `npm run cobertura` | Tareas con pruebas y sin pruebas, selectores que el front ya no tiene, pantallas sin página |
| `scripts/entorno-local.mjs` y `local:back` / `local:front` | Levantar, consultar y bajar el back y el front locales (sólo lo que levantó él, verificando número y hora de inicio del proceso) |
| Login (`ninguno`, `oidc-manual`, `oidc-usuario`: cualquier login web, no sólo OIDC) | Sesión guardada una vez, con la marca de «app cargada» obligatoria y el aviso de `sessionStorage` |
| `README.md`, `MANUAL.html`, `AGENTS.md`, `CLAUDE.md`, `GEMINI.md` | De la instalación a los reportes; las reglas de escribir pruebas |
| Un Page Object, datos y una prueba de **ejemplo** (`test.fixme`) | Se copian y se reemplazan por los de la aplicación |

- **Dos trazas que conviven.** La de la **Tarea** (`#<id>` del tablero al principio del `describe`, y `[RN-<MOD>-<nnn>]` al final
  del título de cada test) la leen `npm run evidencia` y `npm run cobertura`. La de la **Historia**
  (`// Historia #<id> · Escenario: <título textual>`) va en un **comentario** sobre cada test y la lee `bin/cobertura-e2e.py`. La
  Historia nunca va en un título: cada `#<número>` de un título cuenta como una Tarea.
- La evidencia (`evidencias/<Tarea>/`) y todo lo que genera una corrida (`resultados/`, `.auth/`, `.back-local/`,
  `node_modules/`) y el `.env` **nunca se versionan**. Publicar la evidencia en el tablero de `DEC-006` lo hace la IA, con un
  «sí» sobre lo que se publica (G4): ningún script del molde escribe en el tablero.
- Un ambiente con una URL que no es de esta máquina se presenta como **externo** en el informe y en la evidencia, y el
  diagnóstico con IA queda apagado. Un ambiente que no es de esta máquina se corre **sólo si figura en el inventario autorizado**
  (`bin/activo-autorizado.py`); el molde no lo reemplaza. **Sin ambiente desplegado autorizado se prueba en local, y lo decide el dev
  en el momento** (`DEC-011`): la guardia (`bin/guardia-punta-a-punta.py`) guarda el ambiente en su marca, exige el OK del inventario
  para la URL de `E2E_URL_DESA` y frena las formas conocidas de correr con `AMBIENTE=desa`, o `npm run auth:login`, sin esa marca (una red, no una cerradura: sus límites están en su encabezado).
- Primera instalación: `npm install` (genera `package-lock.json`, que se versiona en el proyecto) y después `npm ci`. El README del molde
  dice qué lee `npm run cobertura` del front y que su página de ejemplo da HALLAZGO hasta que se reemplaza.
- Fuera del molde: las pruebas de escritorio y móvil (otros motores, ver [[automatizar-e2e]]) y la instalación desde la IA: no
  se instala nada solo, la compilación queda SIN DATOS hasta que la persona instale.
- **Antecedente (la fase 1, ya reemplazada; no es el estado vigente):** el primer molde de M-108 era más simple, y de ahí a este las carpetas pasaron a `src/` (`soporte/` por `src/soporte/`, `informe/` por `src/informe/`,
  `objetos/` por `src/paginas/`, `datos/` por `src/datos/`), `E2E_AMBIENTE` pasó a `AMBIENTE` (`local` o `desa`), los servidores
  (`E2E_SERVIDOR_*`) a `E2E_COMANDO_BACK` y `E2E_COMANDO_FRONT`, y la evidencia de `borrador/e2e/` a `evidencias/`. Un
  proyecto que ya copió la fase 1 recibe un HALLAZGO por archivo (no se pisa nada): se migra a mano o se vuelve a armar.

## Cómo se ata a las Historias

- Cada prueba de aceptación **nombra la Historia** (`#ID`) y el **Escenario** del Gherkin que
  automatiza, con el título textual. Así el Doctor y `consultar-backlog` pueden decir qué
  Escenarios tienen prueba de punta a punta y cuáles no.
- El Gherkin de la Historia es la **fuente**; la prueba no inventa pasos. Si al automatizar
  aparece un hueco, vuelve como pregunta a la Historia (`comentar-tarea`), no se tapa en la prueba.
- Los datos son **sin PHI**: fábricas y marcadores, nunca un registro real de una persona.
- El front expone lo que la prueba necesita para no ser frágil: identificadores estables por
  función (no por apariencia), nombres accesibles y estado de carga como atributo. Es la misma
  inversión que la accesibilidad: `desarrollo/references/metodo/pruebas-de-aceptacion.md`.

## Qué decide el equipo (`DEC-003`)

- La herramienta de punta a punta y el ambiente contra el que corren.
- Cuántas: **pocas y de los flujos que dan plata**. Una suite de punta a punta que tarda una hora
  deja de correrse.

Mientras no esté decidido, la capa de aceptación es `SIN DATOS` en los veredictos de entrega: no
es que la aplicación esté probada de punta a punta, es que nadie lo verificó.

## Si QA ya tiene su repositorio

Se absorbe como cualquier aplicación existente (`absorber-aplicacion`): se inventaría, se lee qué
Historias cubre, se ata cada prueba a su `#ID` y su Escenario, y lo que no cubre queda como
pendiente. No se reescribe lo que ya funciona.

Si ya existe un repositorio de pruebas de aceptación, sus pruebas se **copian** a `qa/` sin su carpeta `.git` (con
ella, git lo tomaría como un repositorio adentro de otro y no versionaría su contenido).
