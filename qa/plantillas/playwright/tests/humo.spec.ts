import { test, expect } from '../src/soporte/fixtures';
import { RUTA_INICIAL } from '../src/config/ambientes';

/**
 * Prueba de humo: la aplicación levanta en el ambiente elegido y su pantalla inicial carga. Es lo primero que
 * conviene correr para saber si el problema es la prueba o el ambiente. No lleva traza de Tarea a propósito.
 */
test('la pantalla inicial de la aplicación carga', async ({ page, paso }) => {
  await paso('Abrir la pantalla inicial', async () => {
    await page.goto(RUTA_INICIAL);
  });

  await paso('Verificar que la página carga con un título', async () => {
    await expect(page).toHaveTitle(/.+/);
  });
});
