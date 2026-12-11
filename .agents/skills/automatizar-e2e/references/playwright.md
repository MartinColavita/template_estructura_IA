# Playwright — web, Electron y el front de una app con webview

> Referencia de [[automatizar-e2e]]. Lo que es común a toda prueba de aceptación (traza, datos, ambiente)
> está en la skill; acá va lo propio del motor.

## El molde: no se escribe el config de cero

El molde genérico vive en `qa/plantillas/playwright/` (M-108) y **no lleva datos de ninguna aplicación**: la URL, el
atributo de identificación, el navegador, los servidores y el login van por variables de entorno. Se copia con:

```bash
python bin/armar-suite-e2e.py        # copia el molde a qa/e2e/ sin pisar nada y fija el atributo de DEC-003
```

Trae `playwright.config.ts`, `soporte/fixtures.ts` (el `test` con `paso()`), `soporte/ambiente.ts` (local o externo),
`soporte/auth/` (el login por proyecto de setup), el reporter en castellano y `scripts/evidencia.mjs`. Lo que sigue
explica el porqué de cada parte, para leer el molde o cambiarlo sin romper la traza.

## Instalar, por proyecto y con la persona

```bash
cd qa/e2e
cp .env.example .env                         # completar la URL de la aplicación
npm.cmd install                              # las versiones van fijadas en package.json (sin ^)
npx.cmd playwright install chromium          # o E2E_CANAL=msedge con el Edge ya instalado (no baja nada)
```

Instalar es decisión de la persona, no de la IA: la compilación de TypeScript (`npm run tipos`) queda SIN DATOS hasta
que se haga.

## El atributo de identificación

El front pone un atributo estable en cada elemento que la prueba busca (`getByTestId`). Lo fija `DEC-003`: el molde
trae `data-testid` por defecto (`soporte/atributo.ts`); `bin/armar-suite-e2e.py` lo cambia si DEC-003 ya lo decidió
(`data-testid` o `automation-id`), y `E2E_ATRIBUTO_ID` lo pisa en el `.env`. Un selector por clase de estilo o por
posición **no** se usa nunca (ver «Lo que frena»).

## Cómo se escribe cada Escenario

- **Cada paso con nombre**: `await paso('Abrir la pantalla de altas', async () => { … })`, con `paso` de la prueba
  (`test` de `../soporte/fixtures`). El informe muestra cada paso con su captura, y si falla, la captura del error.
  Las pruebas importan `test` y `expect` de `soporte/fixtures`, **nunca** de `@playwright/test`: si no, el paso no
  queda con nombre ni con registro de red y consola.
- **Buscar como una persona**: `getByRole('button', { name: 'Reservar' })`, `getByLabel`, `getByText`; y
  `getByTestId('lista-reservas')` sólo donde el front expone el identificador estable.
- **Esperar estados, no segundos**: `await expect(locator).toBeVisible()`, `toHaveAttribute('data-estado', 'cancelada')`;
  nunca `waitForTimeout`.
- **Un Escenario, una prueba, un resultado observable** (el `Entonces`). El `Dado` se arma con la siembra de datos o
  con la API de prueba del ambiente, no clicando veinte pantallas.
- **La traza no cambia**: el describe lleva `Historia #<id> · …` y el test `Escenario: <título textual>`; la línea
  `// Historia #<id> · Escenario: <título>` es la que lee `bin/cobertura-e2e.py`. `tag: '@tarea-<id>'` es opcional.
- **Objetos de página** en `objetos/`: uno por pantalla, con sus localizadores y acciones con nombre de negocio
  (`reservar()`, `cancelar(id)`); las pruebas leen como el Gherkin.

## Login por proyecto de setup

No se usa `globalSetup`. El molde trae un proyecto `sesion` (`soporte/auth/sesion.setup.ts`) que corre antes que las
pruebas, sólo si `E2E_AUTH` no es `ninguno`:

- **manual**: se abre el navegador, la persona inicia sesión y el setup guarda el `storageState` en `.auth/`.
- **automatico**: login con `E2E_USUARIO` y `E2E_CLAVE` de **prueba** (los selectores se completan en el setup).
- El proyecto de pruebas declara `dependencies: ['sesion']` y `storageState`. El login **no se graba** (ni video, ni
  capturas): la pantalla del proveedor de identidad no llega al informe.
- `npm run auth:login` borra `.auth/` y vuelve a iniciar sesión. Las credenciales salen del `.env`; el estado
  guardado **no se versiona**.

**⚠ sessionStorage.** `storageState` guarda cookies y localStorage, **no** sessionStorage. Muchas librerías de login
(oidc-client-ts, por ejemplo) guardan el token en sessionStorage por defecto: con ellas, la sesión guardada no alcanza.
Hay que reinyectar el sessionStorage en un fixture, o usar `storageState` con `indexedDB: true` si la librería lo
guarda ahí. El molde lo advierte en `soporte/auth/config.ts`; no se asume que la sesión guardada basta.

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

- **Local** (default): la URL es de esta máquina (`localhost`, `127.0.0.1` o `::1`); datos de prueba.
- **Externo**: cualquier otra URL, o `E2E_AMBIENTE=externo`. El informe y la evidencia lo marcan en rojo, con la URL.
  Fase 1 no frena la corrida; el gate de los ambientes autorizados (`bin/activo-autorizado.py`) es la fase 2.

## Informe y evidencia

- `npm run test` deja el informe HTML en castellano (`resultados/informes/`): veredicto, pasos con captura, video,
  red y consola, y diagnóstico **por reglas** de lo que falló.
- `npm run evidencia -- <id>` corre sólo esa Historia y deja la evidencia en `borrador/e2e/<id>/`, que **nunca se
  versiona**. Publicarla en la tarjeta pide un «sí» aparte (G4).

## Windows con Git Bash

`npx` y `npm test -- …` pueden fallar con *«"C:\Program" no se reconoce»* cuando el PATH tiene espacios:
usar `npm.cmd` / `npx.cmd`, y para un solo test `npx.cmd playwright test -g "<título>"`.

## Lo que frena

| Freno | Por qué |
|---|---|
| Selector por clase de estilo o por posición en el árbol | Se rompe con cada cambio visual; pedir el identificador estable al front |
| `waitForTimeout` | Una prueba que duerme es lenta cuando pasa y frágil cuando falla |
| Un paso que el Gherkin no dice | Es un hueco de la Historia: pregunta, no invento |
| Datos de personas en fixtures o capturas | Quedan en el repositorio para siempre |
| Una URL de un ambiente real, o una credencial, escrita en el molde o en el repositorio | El molde es genérico: la URL y las claves van en el `.env` de cada persona, y `bin/armar-suite-e2e.py` rechaza un molde que las traiga |
| Importar `test` de `@playwright/test` en una prueba | Se pierden `paso()`, la captura por paso y el registro de red y consola |
