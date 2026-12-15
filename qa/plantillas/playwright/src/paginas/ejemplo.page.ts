import type { Locator, Page, Response } from '@playwright/test';
import { expect } from '../soporte/fixtures';
import type { RegistroDePrueba } from '../datos/datos-de-ejemplo';

/**
 * Page Object de EJEMPLO: una clase por pantalla, con sus localizadores y sus acciones con nombre de negocio.
 * Se copia y se renombra por cada pantalla de la aplicación (`reservas.page.ts`, `pedidos.page.ts`…); este archivo
 * no es parte de la aplicación y los identificadores de abajo son inventados.
 *
 * - Los elementos se buscan por el atributo de identificación de DEC-003 (`getByTestId`); si el front puso el
 *   identificador en el atributo `id`, `page.locator` con el selector `#<id>`; si no hay ninguno, por rol y nombre (`getByRole`).
 *   Nunca por clase CSS, XPath ni posición. Si falta el identificador, se le pide al front.
 * - Sin `waitForTimeout`: las aserciones de Playwright ya esperan.
 * - Sin datos de personas: los datos de prueba van en `src/datos/`.
 */

/** La ruta de la pantalla (sale de las Notas para QA de la Historia). */
export const RUTA_EJEMPLO = '/registros/nuevo';

/** El endpoint del contrato al que la pantalla le guarda el registro: la prueba espera su respuesta (regla 5c). */
export const ENDPOINT_EJEMPLO = '/api/registros';

export class EjemploPage {
  readonly nombre: Locator;
  readonly nota: Locator;
  readonly guardar: Locator;
  readonly aviso: Locator;

  constructor(private readonly page: Page) {
    this.nombre = page.getByTestId('input-registro-nombre');
    this.nota = page.getByTestId('input-registro-nota');
    this.guardar = page.getByTestId('btn-registro-guardar');
    this.aviso = page.getByTestId('txt-registro-aviso');
  }

  /** Abre la pantalla. */
  async abrir(): Promise<void> {
    await this.page.goto(RUTA_EJEMPLO);
    await expect(this.guardar).toBeVisible();
  }

  /** Completa el formulario con un registro de prueba (acción de negocio, no clics sueltos). */
  async completar(registro: Pick<RegistroDePrueba, 'nombre' | 'nota'>): Promise<void> {
    await this.nombre.fill(registro.nombre);
    await this.nota.fill(registro.nota);
  }

  /**
   * Guarda y devuelve la respuesta del back: así la prueba verifica que el dato llegó al back y no que el front
   * lo muestra desde una copia en memoria.
   */
  async guardarYEsperarAlBack(): Promise<Response> {
    const respuesta = this.page.waitForResponse(
      (r) => r.url().includes(ENDPOINT_EJEMPLO) && r.request().method() === 'POST'
    );
    await this.guardar.click();
    return respuesta;
  }
}
