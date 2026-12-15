import fs from 'node:fs';
import path from 'node:path';
import { test as setup, expect } from '@playwright/test';
import { MARCA_APP_CARGADA, MINUTOS_LOGIN_MANUAL, RUTA_INICIAL_LOGIN, RUTA_SESION, modoAuth, sesionVigente } from './oidc.config';

/**
 * Proyecto "login-oidc": corre antes de las pruebas solo si E2E_AUTH no es `ninguno`.
 * Inicia sesión y guarda el storage state en .auth/sesion-<ambiente>.json (uno por ambiente, AMBIENTE).
 *
 * Forzar un login nuevo: borrar .auth/sesion-<ambiente>.json, o correr `npm run auth:login` (borra todo .auth/).
 */
setup('iniciar sesión y guardar la sesión', async ({ page, baseURL }) => {
  setup.skip(sesionVigente(), 'Hay una sesión guardada vigente: se reutiliza.');

  const modo = modoAuth();
  setup.setTimeout((MINUTOS_LOGIN_MANUAL + 1) * 60_000);

  // Sin la marca no se sabe cuándo terminó el login. Si la app redirige al proveedor desde el navegador (lo habitual
  // en una SPA con una librería OIDC), al abrirla ya se está en su origen: esperar ese origen se cumple enseguida y se
  // guardaría una sesión VACÍA, que después se reutiliza E2E_AUTH_HORAS. Comprobado contra un servidor local (M-108).
  if (!MARCA_APP_CARGADA) {
    throw new Error(
      'Falta E2E_AUTH_MARCA en el .env: el identificador de un elemento que sólo aparece con la sesión iniciada. ' +
        'Sin ella se guardaría una sesión vacía (ver README § «Login OIDC»).'
    );
  }

  // Se entra a una pantalla protegida: la app redirige al proveedor de identidad.
  await page.goto(RUTA_INICIAL_LOGIN);

  if (modo === 'oidc-usuario') {
    const usuario = process.env.E2E_USUARIO;
    const clave = process.env.E2E_CLAVE;
    if (!usuario || !clave) throw new Error('oidc-usuario necesita E2E_USUARIO y E2E_CLAVE en el .env (usuario de PRUEBA).');

    // ⚠ A COMPLETAR con el login real: los selectores dependen del
    // proveedor de identidad (Keycloak, Entra ID, etc.). Grabarlos con `npm run grabar`.
    // Si el proveedor pide Kerberos con ventana nativa del sistema, este modo no
    // sirve (Playwright no tipea en ventanas nativas): usar oidc-manual.
    //
    // await page.getByLabel('Usuario').fill(usuario);
    // await page.getByLabel('Contraseña').fill(clave);
    // await page.getByRole('button', { name: 'Iniciar sesión' }).click();
    throw new Error('oidc-usuario todavía no está implementado: completar los selectores en src/auth/oidc.setup.ts.');
  }

  // oidc-manual: el navegador está visible y la persona inicia sesión como siempre.
  console.log(`\n>>> Iniciá sesión en el navegador que se abrió. Tenés ${MINUTOS_LOGIN_MANUAL} minutos.\n`);

  const origenApp = new URL(baseURL ?? page.url()).origin;
  await page.waitForURL((url) => url.origin === origenApp, { timeout: MINUTOS_LOGIN_MANUAL * 60_000 });
  await expect(page.getByTestId(MARCA_APP_CARGADA)).toBeVisible({ timeout: MINUTOS_LOGIN_MANUAL * 60_000 });

  fs.mkdirSync(path.dirname(RUTA_SESION), { recursive: true });
  await page.context().storageState({ path: RUTA_SESION });
  console.log(`>>> Sesión guardada en ${path.relative(process.cwd(), RUTA_SESION)}`);
});
