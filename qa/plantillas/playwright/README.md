# Molde de pruebas de punta a punta (Playwright)

Molde genérico de las pruebas de aceptación de **una aplicación web** (fase 1 de M-108). Lo copia
`bin/armar-suite-e2e.py` a `qa/e2e/` de un proyecto; después, `bin/armar-e2e.py` arma el esqueleto de cada Historia
dentro de `qa/e2e/tests/`. **No lleva datos de ningún cliente**: todo se configura por variables de entorno.

> Lo que este molde NO trae en fase 1: publicar la evidencia en la tarjeta, el gate de inventario para URLs externas
> (`bin/activo-autorizado.py`), el diagnóstico con IA y las pruebas de escritorio o móvil. Ver M-108 en
> `cerebro-digital/configuracion-ia/mejoras.md`.

## Qué trae

| Carpeta o archivo | Para qué |
|---|---|
| `playwright.config.ts` | Todo por variables: URL, atributo de identificación, navegador, servidores opcionales, login, informe. |
| `soporte/fixtures.ts` | `test` con `paso(nombre, acción)` (captura al terminar y al fallar) y el registro de consola y de red. |
| `soporte/atributo.ts` | El atributo de identificación estable (`data-testid` por defecto; lo fija DEC-003 al armar). |
| `soporte/ambiente.ts` | `local` o `externo`, según la URL. Lo externo se marca en el informe y en la evidencia. |
| `soporte/velocidad.ts` | Velocidad de la corrida a la vista (`rapida` o `lenta`). |
| `soporte/auth/` | Login por proyecto de setup (`sesion`), con tres modos: `ninguno`, `manual`, `automatico`. |
| `informe/` | Reporter propio en castellano, diagnóstico por reglas, resumen y evidencia a `borrador/e2e/<id>/`. |
| `scripts/correr.mjs` | Corre las pruebas con `--lento` o `--sin-pantalla`. |
| `scripts/evidencia.mjs` | Corre las pruebas de una historia y deja su evidencia en `borrador/e2e/<id>/`. |
| `tests/humo.spec.ts` | Prueba de humo: la aplicación responde. Correrla primero. |
| `objetos/`, `datos/` | Convenciones de objetos de página y de datos de prueba (cada una con su README). |
| `.env.example` | Todas las variables, comentadas. Se copia a `.env` (que git ignora). |

## Cómo se arma (en un proyecto)

```bash
python bin/armar-suite-e2e.py                      # copia el molde a qa/e2e/ y fija el atributo de DEC-003
cd qa/e2e
cp .env.example .env                               # completar la URL y lo que haga falta
npm.cmd install                                    # en Windows: npm.cmd y npx.cmd
npx.cmd playwright install chromium                # sólo si E2E_CANAL es chromium (default)
npm.cmd run test                                   # corre todo
```

`bin/armar-suite-e2e.py` **no pisa nada**: un archivo que ya existe queda como está y se lo informa. Si ya existe y
difiere del molde, sale con HALLAZGO y no lo cambia. Ver `bin/README.md`.

Las versiones de las dependencias están **fijadas** en `package.json` (sin `^`). No hay `package-lock.json` en el
molde: el primer `npm install` lo genera en el proyecto, a la vista de la persona que lo instala. Instalar las
dependencias es **por proyecto y con la persona**, como dice `automatizar-e2e`; la compilación TypeScript (`npm run tipos`)
queda sin datos hasta que eso se haga.

## La traza: lo que lee `bin/cobertura-e2e.py`

Cada Escenario de una Historia es una prueba cuyo **describe** o **título** lleva la traza fija:

```ts
test.describe('Historia #7 · Cancelar una reserva', () => {
  test('Escenario: Cancelar una reserva activa', { tag: '@tarea-1234' }, async ({ page, paso }) => {
    // …
  });
});
```

- `Historia #<id> · Escenario: <título textual>` es la traza. `bin/cobertura-e2e.py` la busca tal cual.
- `tag: '@tarea-<id>'` es **opcional**: une la prueba con una Tarea del tablero. No reemplaza a la traza.
- Una prueba con `test.fixme` o `test.skip` es **esqueleto**, no prueba: `bin/cobertura-e2e.py` lo cuenta aparte.

## Ambiente

- **Local** (default): la URL es de esta máquina (`localhost`, `127.0.0.1` o `::1`). Datos de prueba.
- **Externo**: cualquier otra URL, o `E2E_AMBIENTE=externo`. El informe y la evidencia lo muestran en rojo arriba, con
  la URL. Una corrida externa **no se frena** en fase 1: el gate de los ambientes autorizados llega en la fase 2
  (`bin/activo-autorizado.py`). Hasta entonces, la marca es el único aviso: no corras contra un ambiente con datos
  reales sin que la Historia lo pida.

Los servidores (back, front) los levanta Playwright sólo si pusiste su `E2E_SERVIDOR_*_COMANDO` en el `.env`. Si ya
están arriba, los reutiliza.

## Login (opcional)

`E2E_AUTH` elige el modo: `ninguno` (default, sin proyecto de setup), `manual` (se abre el navegador, la persona
inicia sesión y la sesión se guarda en `.auth/`) o `automatico` (usuario y clave de **prueba**; los selectores se
completan en `soporte/auth/sesion.setup.ts`, hasta entonces falla con un mensaje). `npm run auth:login` fuerza un
login nuevo. Las pruebas nunca automatizan el login.

**⚠ sessionStorage.** `storageState` guarda cookies y localStorage, **no** sessionStorage. Si la librería de login
guarda el token en sessionStorage, la sesión guardada no alcanza. Ver `soporte/auth/config.ts`.

## Informe y evidencia

- `npm run test` deja un informe en `resultados/informes/<fecha-hora>/index.html` (y `ultimo.html`), con el veredicto,
  cada paso con su captura, el video, el registro de red y consola, y un diagnóstico **por reglas** de lo que falló.
- `npm run evidencia -- 7` corre sólo la Historia 7 y deja la evidencia en `borrador/e2e/7/` (en la raíz del proyecto):
  un HTML con todo incrustado y un JSON con el resultado. **`borrador/` no se versiona**. Publicar la evidencia en la
  tarjeta pide un «sí» aparte (regla G4), y es fase 2.
- `resultados/` y `evidencias/` no se versionan (`.gitignore`).

## Lo que frena

| Freno | Por qué |
|---|---|
| Un selector por clase de estilo o por posición | Se rompe con cada cambio visual: pedir el atributo de identificación al front |
| `waitForTimeout` | Una prueba que duerme es lenta cuando pasa y frágil cuando falla |
| Un paso que el Gherkin no dice | Es un hueco de la Historia: se pregunta, no se inventa |
| Datos reales de personas en `datos/`, capturas o textos | Quedan en el repositorio para siempre |
| Una URL de un ambiente real escrita en el molde | El molde es genérico: va en el `.env` de cada persona |
| Un token, clave o cookie en el repositorio | Va en el `.env` (ignorado) o en `.auth/` (ignorado) |

## En Windows

Usar `npm.cmd` y `npx.cmd` si el PATH tiene espacios (`"C:\Program" no se reconoce`). Para una sola prueba:
`npx.cmd playwright test -g "<título>"`.
