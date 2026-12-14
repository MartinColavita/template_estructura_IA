import fs from 'node:fs';
import path from 'node:path';

/**
 * Configuración del login. Por defecto NO SE USA: el default es `ninguno`. Queda listo para
 * activarlo con E2E_AUTH en el .env cuando la aplicación pida login.
 *
 * Los modos se llaman `oidc-*` por el origen, pero sirven para cualquier login web (un formulario propio,
 * un SSO, OIDC): el setup sólo abre la ruta protegida, espera la marca de «app cargada» y guarda la sesión.
 *
 * Estrategia (la misma de qa-playwright): se inicia sesión UNA vez, se guarda la
 * sesión del navegador (storage state) en .auth/ y todas las pruebas arrancan
 * con esa sesión cargada. Las pruebas nunca automatizan el login.
 */

export type ModoAuth = 'ninguno' | 'oidc-manual' | 'oidc-usuario';

const MODOS: readonly ModoAuth[] = ['ninguno', 'oidc-manual', 'oidc-usuario'];

/**
 * Archivo de la sesión guardada, uno por ambiente (la sesión de local no sirve en desa).
 * Está en .gitignore: tiene cookies vivas.
 */
export const RUTA_SESION = path.resolve(
  __dirname,
  '..',
  '..',
  '.auth',
  `sesion-${(process.env.AMBIENTE ?? 'local').trim().toLowerCase()}.json`
);

export const modoAuth = (): ModoAuth => {
  const valor = (process.env.E2E_AUTH ?? 'ninguno').trim().toLowerCase();
  if (!MODOS.includes(valor as ModoAuth)) {
    throw new Error(`E2E_AUTH="${valor}" no existe. Valores posibles: ${MODOS.join(', ')}.`);
  }
  return valor as ModoAuth;
};

export const authActiva = (): boolean => modoAuth() !== 'ninguno';

/** Horas que se reutiliza la sesión guardada antes de pedir login de nuevo. */
const horasDeSesion = (): number => Number(process.env.E2E_AUTH_HORAS ?? 8);

/** Hay una sesión guardada y todavía no venció según E2E_AUTH_HORAS. */
export const sesionVigente = (): boolean => {
  if (!fs.existsSync(RUTA_SESION)) return false;
  const edadEnHoras = (Date.now() - fs.statSync(RUTA_SESION).mtimeMs) / 3_600_000;
  return edadEnHoras < horasDeSesion();
};

/**
 * ⚠ A revisar con el login real: `storageState` guarda cookies y localStorage, pero NO
 * sessionStorage. Si la librería OIDC del front guarda el token en sessionStorage (oidc-client-ts lo
 * hace por defecto), la sesión guardada no alcanza: hay que reinyectar el sessionStorage con un fixture
 * o usar `storageState({ path, indexedDB: true })` si la guarda en IndexedDB.
 */

/** La ruta que exige login: la primera que se abre para iniciar sesión (E2E_AUTH_RUTA, por defecto «/»). */
export const RUTA_INICIAL_LOGIN: string = process.env.E2E_AUTH_RUTA?.trim() || '/';

/**
 * Lo que marca que la app terminó de cargar después del login (el login volvió a la app y no quedó en el
 * proveedor de identidad): el identificador de un elemento que sólo aparece con la sesión iniciada
 * (E2E_AUTH_MARCA). ⚠ Se completa con el login real: puede ser un elemento de la barra superior o el
 * nombre del usuario. OBLIGATORIA con el login prendido: volver al origen de la app no alcanza, porque una
 * app que redirige al proveedor desde el navegador ya está en su origen al abrirse, y se guardaría una
 * sesión vacía (oidc.setup.ts frena sin la marca).
 */
export const MARCA_APP_CARGADA: string = process.env.E2E_AUTH_MARCA?.trim() ?? '';

/** Minutos que se espera a que la persona complete el login a mano. */
export const MINUTOS_LOGIN_MANUAL = 5;
