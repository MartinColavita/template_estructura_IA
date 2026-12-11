import { test as base, expect } from '@playwright/test';
import { ritmoDeLaCorrida } from './velocidad';

/**
 * Lo que las pruebas importan: `test` (con `paso` y el registro del navegador) y `expect`.
 * Todas las pruebas de qa/ importan de acá, nunca de @playwright/test, para que cada paso quede con nombre,
 * captura y registro. El esqueleto de bin/armar-e2e.py ya lo hace.
 */

/** Pausa al terminar cada paso (solo en velocidad lenta y con pantalla). */
const pausaPorPaso = ritmoDeLaCorrida().porPaso;

/**
 * Un paso del test, con nombre en castellano y captura de pantalla al terminar. Si el paso falla, la captura
 * muestra cómo quedó la pantalla en ese momento. El informe muestra cada paso con su captura.
 */
export type Paso = <T>(nombre: string, accion: () => Promise<T>) => Promise<T>;

/** Lo que pasó en el navegador durante el test: errores de consola y pedidos que fallaron. */
export interface RegistroNavegador {
  consola: string[];
  red: { metodo: string; url: string; estado: number | string }[];
}

/** Nombre del adjunto con el registro del navegador (lo lee el informe). */
export const ADJUNTO_REGISTRO = 'registro-navegador';

/** Un ruido de red que no es una falla de la aplicación (el favicon que falta). */
const ES_RUIDO = (url: string): boolean => /favicon/i.test(url);

export const test = base.extend<{ paso: Paso; registroNavegador: void }>({
  paso: async ({ page }, use, testInfo) => {
    let numero = 0;

    const capturar = async (nombre: string): Promise<void> => {
      if (page.isClosed()) return;
      try {
        const imagen = await page.screenshot({ fullPage: false, timeout: 5_000 });
        await testInfo.attach(nombre, { body: imagen, contentType: 'image/png' });
      } catch {
        // Sin captura no se frena la prueba: el error real es el del paso.
      }
    };

    const paso: Paso = async (nombre, accion) => {
      numero += 1;
      const titulo = `Paso ${numero}: ${nombre}`;
      const resultado = await base.step(titulo, async () => {
        try {
          const valor = await accion();
          await capturar(`captura | ${titulo}`);
          return valor;
        } catch (error) {
          await capturar(`captura del error | ${titulo}`);
          throw error;
        }
      });
      // Velocidad lenta: la pantalla queda quieta un momento para que se vea el resultado del paso. Va fuera del
      // paso para no inflar su duración en el informe. Es sólo para la vista: no reemplaza a las aserciones.
      if (pausaPorPaso > 0 && !page.isClosed()) await page.waitForTimeout(pausaPorPaso);
      return resultado;
    };

    await use(paso);
  },

  // Corre en todas las pruebas: junta los errores de consola y los pedidos que fallaron, para que el
  // diagnóstico del informe sepa si el problema vino de la aplicación o de la red.
  registroNavegador: [
    async ({ page }, use, testInfo) => {
      const registro: RegistroNavegador = { consola: [], red: [] };

      page.on('console', (mensaje) => {
        if (mensaje.type() !== 'error' || ES_RUIDO(mensaje.location().url ?? '')) return;
        // El 404 de un recurso ya queda en «red»: no se duplica como error de consola.
        if (/Failed to load resource/i.test(mensaje.text())) return;
        registro.consola.push(mensaje.text().slice(0, 400));
      });
      page.on('pageerror', (error) => registro.consola.push(`Error de la página: ${error.message.slice(0, 400)}`));
      page.on('response', (respuesta) => {
        if (respuesta.status() >= 400 && !ES_RUIDO(respuesta.url())) {
          registro.red.push({ metodo: respuesta.request().method(), url: respuesta.url(), estado: respuesta.status() });
        }
      });
      page.on('requestfailed', (pedido) => {
        const motivo = pedido.failure()?.errorText ?? 'falló';
        // ERR_ABORTED es un pedido cancelado por la propia página (navegó o lo reemplazó): no es una falla.
        if (/ERR_ABORTED/i.test(motivo) || ES_RUIDO(pedido.url())) return;
        registro.red.push({ metodo: pedido.method(), url: pedido.url(), estado: motivo });
      });

      await use();

      if (registro.consola.length > 0 || registro.red.length > 0) {
        await testInfo.attach(ADJUNTO_REGISTRO, { body: JSON.stringify(registro, null, 2), contentType: 'application/json' });
      }
    },
    { auto: true }
  ]
});

export { expect };
