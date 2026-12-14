# Playwright — web, Electron y el front de una app con webview

> Referencia de [[automatizar-e2e]]. Lo que es común a toda prueba de aceptación (traza, datos, ambiente)
> está en la skill; acá va lo propio del motor.

## El molde: no se escribe el config de cero

El molde vive en `qa/plantillas/playwright/` (M-108) y es una **copia fiel de una suite de Playwright que se usa en un
proyecto real, sin nada de su negocio**: la URL, el atributo de identificación, el navegador, los comandos para levantar el
back y el front y el login van por variables del `.env`. Se copia con:

```bash
python bin/armar-suite-e2e.py        # copia el molde a qa/e2e/ sin pisar nada y fija el atributo de DEC-003
```

Trae `playwright.config.ts`, `src/soporte/fixtures.ts` (el `test` con `paso()`), `src/config/ambientes.ts` (`local`, `desa` o
`externo`), `src/auth/` (el login OIDC por proyecto de setup), `src/informe/` (el reporter en castellano, el diagnóstico por
reglas y con IA, el resumen y la evidencia), `scripts/` (`evidencia`, `cobertura`, `entorno-local`, `levantar-back`,
`levantar-front`), `src/paginas/` y `src/datos/` con un ejemplo, `tests/humo.spec.ts` y un ejemplo pendiente, un `MANUAL.html`
y un `README.md` que va de la instalación al informe, y las reglas para escribir pruebas (`AGENTS.md`, `CLAUDE.md`, `GEMINI.md`).
Los comandos son los mismos del origen: `npm test`, `test:lento`, `evidencia`, `cobertura`, `test:ui`, `test:debug`, `local:back`,
`local:front`, `listar`, `informe`, `reporte-tecnico`, `grabar`, `auth:login` y `tipos`. Lo que sigue explica el porqué de cada
parte, para leer el molde o cambiarlo sin romper la traza.

## Instalar, por proyecto y con la persona

```bash
cd qa/e2e
cp .env.example .env                         # completar la URL de la aplicación
npm.cmd install                              # las versiones van fijadas en package.json (sin ^)
npx.cmd playwright install chromium          # o E2E_CANAL=msedge con el Edge ya instalado (más: npx playwright install ffmpeg)
```

Instalar es decisión de la persona, no de la IA: la compilación de TypeScript (`npm run tipos`) queda SIN DATOS hasta
que se haga. El molde no trae `package-lock.json` (lo genera el primer `npm install`) y sus versiones van fijadas, sin `^`.

## El atributo de identificación

El front pone un atributo estable en cada elemento que la prueba busca (`getByTestId`). Lo fija `DEC-003`: el molde
trae `data-testid` por defecto (`src/soporte/atributo.ts`); `bin/armar-suite-e2e.py` lo cambia si DEC-003 ya lo decidió
(`data-testid` o `automation-id`), y `E2E_ATRIBUTO_ID` lo pisa en el `.env`. Un selector por clase de estilo o por
posición **no** se usa nunca (ver «Lo que frena»).

## Cómo se escribe cada Escenario

- **Cada paso con nombre**: `await paso('Abrir la pantalla de altas', async () => { … })`, con `paso` de la prueba
  (`test` de `src/soporte/fixtures`). El informe muestra cada paso con su captura, y si falla, la captura del error.
  Las pruebas importan `test` y `expect` de `src/soporte/fixtures`, **nunca** de `@playwright/test`: si no, el paso no
  queda con nombre ni con registro de red y consola.
- **Buscar como una persona**: `getByRole('button', { name: 'Reservar' })`, `getByLabel`, `getByText`; y
  `getByTestId('lista-reservas')` sólo donde el front expone el identificador estable.
- **Esperar estados, no segundos**: `await expect(locator).toBeVisible()`, `toHaveAttribute('data-estado', 'cancelada')`;
  nunca `waitForTimeout`.
- **Un Escenario, una prueba, un resultado observable** (el `Entonces`). El `Dado` se arma con la siembra de datos o
  con la API de prueba del ambiente, no clicando veinte pantallas.
- **Dos trazas que conviven**: la de la **Tarea** (`#<id>` del tablero al principio del `describe`, y la regla de negocio
  `[RN-<MOD>-<nnn>]` al final del título de cada test) la leen `npm run evidencia` y `npm run cobertura`; la de la
  **Historia** va en un **comentario** sobre cada test, `// Historia #<id> · Escenario: <título textual>`, y es la que lee
  `bin/cobertura-e2e.py`. La Historia **nunca** va en un título: cada `#<número>` de un título cuenta como una Tarea.
  `bin/armar-e2e.py <Historia> --tarea <id>` arma el esqueleto con las dos.
- **Objetos de página** en `src/paginas/`: uno por pantalla, con sus localizadores y acciones con nombre de negocio
  (`reservar()`, `cancelar(id)`); las pruebas leen como el Gherkin. Los datos de prueba, en `src/datos/`.
- **Sin dobles**: si la Tarea pide back y front juntos, la prueba espera la respuesta del back con `page.waitForResponse`
  (el ejemplo de `tests/ejemplo.spec.ts` lo muestra); si el front todavía lee de una copia en memoria, queda `test.fixme`.

## Login por proyecto de setup

No se usa `globalSetup`. El molde trae un proyecto `login-oidc` (`src/auth/oidc.setup.ts`) que corre antes que las
pruebas, sólo si `E2E_AUTH` no es `ninguno`. Los modos se llaman `oidc-*` por el origen, pero sirven para cualquier login
web (un formulario propio, un SSO u OIDC):

- **oidc-manual**: se abre el navegador, la persona inicia sesión y el setup guarda el `storageState` en `.auth/`.
- **oidc-usuario**: login con `E2E_USUARIO` y `E2E_CLAVE` de **prueba** (los selectores se completan en el setup).
- **`E2E_AUTH_MARCA` es obligatoria** (el identificador de un elemento que sólo aparece con la sesión iniciada): sin ella el
  setup frena, porque una app que redirige al proveedor desde el navegador ya está en su dirección al abrirse y se
  guardaría una sesión vacía.
- El proyecto de pruebas declara `dependencies: ['login-oidc']` y `storageState`. El login **no se graba** (ni video, ni
  capturas): la pantalla del proveedor de identidad no llega al informe.
- `npm run auth:login` borra `.auth/` y vuelve a iniciar sesión. Las credenciales salen del `.env`; el estado
  guardado **no se versiona**.

**⚠ sessionStorage.** `storageState` guarda cookies y localStorage, **no** sessionStorage. Muchas librerías de login
(oidc-client-ts, por ejemplo) guardan el token en sessionStorage por defecto: con ellas, la sesión guardada no alcanza.
Hay que reinyectar el sessionStorage en un fixture, o usar `storageState` con `indexedDB: true` si la librería lo
guarda ahí. El molde lo advierte en `src/auth/oidc.config.ts`; no se asume que la sesión guardada basta.

## Electron

Playwright lo lanza directo: `_electron.launch({ args: ['.'] })` y `app.firstWindow()`; el resto es igual
que web. La traza y la estructura no cambian.

## Escritorio con webview (Tauri, Wails)

Dos capas, con el mismo Gherkin:

1. **El front, en navegador**: se sirve la interfaz con su servidor de desarrollo y se prueba con
   Playwright; las llamadas a la API nativa (`invoke` de Tauri) se **simulan** con un doble que
   responde lo que el contrato dice. Cubre casi todos los Escenarios de pantalla.
2. **Los flujos que tocan el sistema** (archivos, audio, bandeja): con `tauri-driver` por WebDriver
   ([otros-tipos.md](otros-tipos.md)), pocos y lentos.

## Ambiente

- **Local** (default, `AMBIENTE=local`): back y front de esta máquina (el molde los levanta con `E2E_COMANDO_BACK` y
  `E2E_COMANDO_FRONT` y los baja al terminar, o `node scripts/entorno-local.mjs` para varias Tareas seguidas); datos de prueba.
- **desa** (`AMBIENTE=desa`, con `E2E_URL_DESA`): el primer ambiente desplegado.
- **Externo**: una corrida «local» con `E2E_BASE_URL` o `E2E_API_URL` a otra máquina, o `desa` con una URL que no es la suya.
  El informe y la evidencia lo marcan, con la URL, y el diagnóstico con IA queda apagado.
- Un ambiente que no es de esta máquina se corre **sólo si figura en el inventario autorizado** (`bin/activo-autorizado.py`,
  GATE de SERVIDOR) y la prueba activa nunca va contra producción: lo mira la skill antes de correr; el molde no lo reemplaza.

## Informe y evidencia

- `npm run test` deja el informe HTML en castellano (`resultados/informes/<fecha>/index.html` y `ultimo.html`): veredicto, pasos
  con captura, video, red y consola, el resumen de la corrida y el diagnóstico de lo que falló, **por reglas** y con **IA**
  (Claude Code o Gemini CLI, `E2E_IA`; sólo en local, a menos que se prenda `E2E_IA_FUERA_DE_LOCAL=1`).
- `npm run evidencia -- <id de la Tarea>` corre sólo las pruebas de esa Tarea y deja la evidencia en `evidencias/<id>/` (dentro
  de la suite), que **nunca se versiona**. `node scripts/evidencia-resumen.mjs <id>` la resume para la IA, con el comentario
  en HTML y en Markdown según el tablero de `DEC-006`. Publicarla en la tarjeta pide un «sí» aparte (G4).
- `npm run cobertura` cuenta Tareas con pruebas y selectores rotos; `bin/cobertura-e2e.py`, Escenarios.

## Windows con Git Bash

`npx` y `npm test -- …` pueden fallar con *«"C:\Program" no se reconoce»* cuando el PATH tiene espacios:
usar `npm.cmd` / `npx.cmd`, y para un solo test `npx.cmd playwright test -g "<título>"`. **Con Claude Code, correr la suite
(`evidencia.mjs`, `correr.mjs`, `npm test`, `npx playwright test`) está frenado por la guardia hasta que [[probar-punta-a-punta]]
haga su tanda de preguntas y escriba la marca** (`bin/guardia-punta-a-punta.sh`); listar (`--list`), `npm run tipos` y los
scripts que no corren Playwright no se frenan. La marca no se escribe a mano para destrabar un comando.

## Lo que frena

| Freno | Por qué |
|---|---|
| Selector por clase de estilo o por posición en el árbol | Se rompe con cada cambio visual; pedir el identificador estable al front |
| `waitForTimeout` | Una prueba que duerme es lenta cuando pasa y frágil cuando falla |
| Un paso que el Gherkin no dice | Es un hueco de la Historia: pregunta, no invento |
| Datos de personas en fixtures o capturas | Quedan en el repositorio para siempre |
| Una URL de un ambiente real, o una credencial, escrita en el molde o en el repositorio | El molde es genérico: la URL y las claves van en el `.env` de cada persona, y `bin/armar-suite-e2e.py` rechaza un molde que las traiga |
| Importar `test` de `@playwright/test` en una prueba | Se pierden `paso()`, la captura por paso y el registro de red y consola |
