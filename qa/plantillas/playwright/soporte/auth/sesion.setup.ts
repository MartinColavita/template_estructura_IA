import fs from 'node:fs';
import path from 'node:path';
import { test as setup, expect } from '@playwright/test';
import { MARCA_APP_CARGADA, MINUTOS_LOGIN_MANUAL, RUTA_PROTEGIDA, RUTA_SESION, modoAuth, sesionVigente } from './config';
import { urlBase } from '../ambiente';

/**
 * Proyecto «sesion»: corre antes de las pruebas solo si E2E_AUTH no es `ninguno`. Inicia sesión una vez y
 * guarda el storage state en .auth/. Forzar un login nuevo: `npm run auth:login` (borra .auth/ y corre sólo este proyecto).
 *
 * El navegador del login no se graba: ni video, ni capturas, ni traza (la pantalla del proveedor de identidad
 * no tiene que quedar en el informe).
 */
setup('iniciar sesión y guardar la sesión', async ({ page }) => {
  setup.skip(sesionVigente(), 'Hay una sesión guardada vigente: se reutiliza.');

  const modo = modoAuth();
  setup.setTimeout((MINUTOS_LOGIN_MANUAL + 1) * 60_000);

  if (!MARCA_APP_CARGADA) {
    throw new Error('Falta E2E_AUTH_MARCA en el .env: el data-testid que sólo aparece con sesión iniciada.');
  }

  // Se entra a una pantalla protegida: la app redirige al proveedor de identidad.
  await page.goto(RUTA_PROTEGIDA);

  if (modo === 'automatico') {
    const usuario = process.env.E2E_USUARIO;
    const clave = process.env.E2E_CLAVE;
    if (!usuario || !clave) throw new Error('E2E_AUTH=automatico necesita E2E_USUARIO y E2E_CLAVE en el .env (usuario de PRUEBA).');

    // ⚠ A COMPLETAR cuando exista el login de la aplicación: los selectores dependen del proveedor de identidad.
    // Grabarlos con `npm run grabar`. Si el proveedor pide una ventana nativa del sistema (Kerberos), este modo
    // no sirve (Playwright no escribe en ventanas nativas): usar `manual`.
    //
    // await page.getByLabel('Usuario').fill(usuario);
    // await page.getByLabel('Contraseña').fill(clave);
    // await page.getByRole('button', { name: 'Iniciar sesión' }).click();
    throw new Error('E2E_AUTH=automatico todavía no está implementado: completar los selectores en soporte/auth/sesion.setup.ts.');
  }

  // manual: el navegador está visible y la persona inicia sesión como siempre.
  console.log(`\n>>> Iniciá sesión en el navegador que se abrió. Tenés ${MINUTOS_LOGIN_MANUAL} minutos.\n`);
  const origenApp = new URL(urlBase()).origin;
  await page.waitForURL((url) => url.origin === origenApp, { timeout: MINUTOS_LOGIN_MANUAL * 60_000 });
  await expect(page.getByTestId(MARCA_APP_CARGADA)).toBeVisible({ timeout: MINUTOS_LOGIN_MANUAL * 60_000 });

  fs.mkdirSync(path.dirname(RUTA_SESION), { recursive: true });
  await page.context().storageState({ path: RUTA_SESION });
  console.log(`>>> Sesión guardada en ${path.relative(process.cwd(), RUTA_SESION)}`);
});

