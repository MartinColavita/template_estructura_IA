import fs from 'node:fs';
import path from 'node:path';

/**
 * Login de la aplicación, por proyecto de setup (M-108). Tres modos, elegidos con E2E_AUTH:
 *
 *   ninguno       sin login (default). No se crea el proyecto de setup.
 *   manual        se abre el navegador, la persona inicia sesión a mano y se guarda la sesión.
 *   automatico    login con E2E_USUARIO y E2E_CLAVE (usuario de PRUEBA). Hay que completar los selectores en
 *                 soporte/auth/sesion.setup.ts: hasta entonces falla con un mensaje que lo dice.
 *
 * La sesión queda en .auth/ (ignorada por git: tiene cookies vivas), una por ambiente. La reutiliza el
 * proyecto de pruebas mientras no venza (E2E_AUTH_HORAS). Las pruebas nunca automatizan el login.
 *
 * ⚠ sessionStorage: `storageState` guarda cookies y localStorage, pero NO sessionStorage. Muchas librerías de
 * login (oidc-client-ts, por ejemplo) guardan el token en sessionStorage por defecto: en ese caso la sesión
 * guardada no alcanza. Hay que reinyectar el sessionStorage en un fixture, o usar storageState con indexedDB
 * si la librería lo guarda ahí. Ver references/playwright.md de automatizar-e2e.
 */

export type ModoAuth = 'ninguno' | 'manual' | 'automatico';

const MODOS: readonly ModoAuth[] = ['ninguno', 'manual', 'automatico'];

export const modoAuth = (): ModoAuth => {
  const valor = (process.env.E2E_AUTH ?? 'ninguno').trim().toLowerCase();
  if (!MODOS.includes(valor as ModoAuth)) {
    throw new Error(`E2E_AUTH="${valor}" no existe. Valores posibles: ${MODOS.join(', ')}.`);
  }
  return valor as ModoAuth;
};

export const authActiva = (): boolean => modoAuth() !== 'ninguno';

/** Archivo de la sesión guardada, uno por ambiente (AMBIENTE de E2E_AMBIENTE). Está en .gitignore. */
export const RUTA_SESION = path.resolve(
  __dirname,
  '..',
  '..',
  '.auth',
  `sesion-${(process.env.E2E_AMBIENTE ?? 'local').trim().toLowerCase()}.json`
);

/** Horas que se reutiliza la sesión guardada antes de pedir login de nuevo. */
export const horasDeSesion = (): number => Number(process.env.E2E_AUTH_HORAS ?? 8);

/** Hay una sesión guardada y todavía no venció. */
export const sesionVigente = (): boolean => {
  if (!fs.existsSync(RUTA_SESION)) return false;
  const edadEnHoras = (Date.now() - fs.statSync(RUTA_SESION).mtimeMs) / 3_600_000;
  return edadEnHoras < horasDeSesion();
};

/** Ruta de la app que exige login (la primera que se abre para iniciar sesión). */
export const RUTA_PROTEGIDA = (process.env.E2E_AUTH_RUTA ?? '/').trim() || '/';

/**
 * Lo que marca que la app terminó de cargar después del login: un data-testid (el atributo de
 * soporte/atributo.ts) de un elemento que sólo se ve con sesión iniciada. Sin esto, el setup no sabe
 * cuándo guardar la sesión.
 */
export const MARCA_APP_CARGADA = (process.env.E2E_AUTH_MARCA ?? '').trim();

/** Minutos que se espera a que la persona complete el login a mano. */
export const MINUTOS_LOGIN_MANUAL = 5;
