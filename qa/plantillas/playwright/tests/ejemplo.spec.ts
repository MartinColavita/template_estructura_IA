import { test, expect } from '../src/soporte/fixtures';
import { EjemploPage } from '../src/paginas/ejemplo.page';
import { REGISTROS_DE_PRUEBA } from '../src/datos/datos-de-ejemplo';

/**
 * EJEMPLO de cómo se escribe una prueba. No corre (queda pendiente con `test.fixme`) y no es de la aplicación: se copia,
 * se le cambian los nombres, los identificadores y los datos, y se le saca el `test.fixme`.
 *
 * Qué muestra:
 * - el `describe` con el número de la Tarea del tablero (`#<id>`), uno solo;
 * - la regla de negocio al final del título del test (`[RN-<MOD>-<nnn>]`), si el Escenario verifica una;
 * - la traza de la Historia en un COMENTARIO (nunca en un título): `// Historia #<id> · Escenario: <título textual>`,
 *   que es lo que lee `bin/cobertura-e2e.py`;
 * - `paso('…', …)` para que cada acción salga en el informe con su captura;
 * - `getByTestId` (dentro del Page Object) y `page.waitForResponse` para verificar que el dato llegó del back (regla 5c);
 * - el motivo de lo pendiente escrito arriba del `test.fixme`: el informe lo toma de ahí.
 */
test.describe('#<id> Ejemplo: guardar un registro', () => {
  // Historia #<id> · Escenario: <título textual del Gherkin de la Historia>

  // Ejemplo sin automatizar: reemplazar el endpoint, los identificadores y el esperado (que sale sólo de la tarjeta).
  test.fixme('1. el registro guardado llega al back [RN-<MOD>-<nnn>]', async ({ page, paso }) => {
    const ejemplo = new EjemploPage(page);
    const registro = REGISTROS_DE_PRUEBA.activo;

    await paso('Abrir la pantalla de alta', () => ejemplo.abrir());

    await paso(`Completar el registro de ${registro.nombre}`, () => ejemplo.completar(registro));

    const respuesta = await paso('Guardar y esperar la respuesta del back', () => ejemplo.guardarYEsperarAlBack());

    await paso('Verificar que el back lo creó y que la pantalla lo avisa', async () => {
      expect(respuesta.status()).toBe(201);
      await expect(ejemplo.aviso).toBeVisible();
    });
  });
});
