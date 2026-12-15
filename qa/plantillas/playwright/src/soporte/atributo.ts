/**
 * Atributo de identificación estable de la aplicación: el que pone el front en cada elemento que la prueba
 * busca (getByTestId). Lo fija DEC-003 («atributo de identificación estable»). Al armar la suite con
 * bin/armar-suite-e2e.py, si DEC-003 ya lo tiene decidido, ese script reemplaza el valor de abajo.
 *
 * Se puede pisar sin tocar este archivo con E2E_ATRIBUTO_ID en el .env (gana la variable).
 * Lo leen playwright.config.ts (testIdAttribute), scripts/cobertura.mjs y scripts/grabar.mjs.
 */
export const ATRIBUTO_POR_DEFECTO = 'data-testid';

export const ATRIBUTO_ID: string = process.env.E2E_ATRIBUTO_ID?.trim() || ATRIBUTO_POR_DEFECTO;
