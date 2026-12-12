import { test, expect } from '../soporte/fixtures';
import { urlBase } from '../soporte/ambiente';

/**
 * Prueba de humo: la aplicación responde en la dirección de prueba. Es lo primero que conviene correr: si esto
 * falla, el problema es el ambiente y no una prueba. No lleva traza de historia a propósito.
 */
test.describe('Humo', () => {
  test('la aplicación responde en su dirección de prueba', async ({ page, paso }) => {
    await paso(`Abrir la aplicación en ${urlBase()}`, async () => {
      await page.goto('/');
    });

    await paso('La página carga con un título', async () => {
      await expect(page).toHaveTitle(/.+/);
    });
  });
});
