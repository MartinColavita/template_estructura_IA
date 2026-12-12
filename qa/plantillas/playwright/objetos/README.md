# objetos/ — una clase por pantalla

Acá van los **objetos de página**: una clase por pantalla o flujo de la aplicación, con sus localizadores y sus
acciones con nombre de negocio. Así las pruebas se leen como el Gherkin de la Historia y, si cambia la pantalla, se
arregla un solo lugar.

```ts
// objetos/reservas.page.ts  (ejemplo: no es parte de la aplicación)
import type { Page } from '@playwright/test';
import { expect } from '../soporte/fixtures';

export class ReservasPage {
  constructor(private readonly page: Page) {}

  /** Abre la pantalla de reservas. La ruta sale de las Notas para QA de la Historia. */
  async abrir(ruta: string): Promise<void> {
    await this.page.goto(ruta);
  }

  /** Cancela una reserva por su nombre en la lista (acción de negocio, no un clic suelto). */
  async cancelar(nombre: string): Promise<void> {
    await this.page.getByRole('row', { name: nombre }).getByRole('button', { name: 'Cancelar' }).click();
    await this.page.getByRole('button', { name: 'Confirmar' }).click();
  }

  async verEstado(nombre: string, estado: string): Promise<void> {
    await expect(this.page.getByRole('row', { name: nombre })).toContainText(estado);
  }
}
```

Reglas:

- **Buscar como una persona**: `getByRole`, `getByLabel`, `getByText`. `getByTestId(...)` sólo donde el front
  expone el atributo de identificación de DEC-003 (`soporte/atributo.ts`).
- **Sin `waitForTimeout`**: las aserciones esperan solas.
- **Sin datos de personas** en los objetos ni en los textos: los datos de prueba van en `datos/`.
- Las pruebas importan `test` y `expect` de `../soporte/fixtures`, no de `@playwright/test`, para que cada paso tenga
  nombre, captura y registro.
