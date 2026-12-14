/**
 * Dónde corre la prueba y cómo se presenta en el informe y en la evidencia.
 *
 *   local    la URL es de esta máquina (localhost, 127.0.0.1 o ::1): datos de prueba, se presenta como «Local».
 *   externo  cualquier otra URL, o E2E_AMBIENTE=externo: se presenta como «EXTERNO» en el informe, la cabecera y la
 *            evidencia, porque la pantalla podría tener datos reales.
 *
 * La clasificación sale de la URL, no de una etiqueta: una corrida «local» que apunta a otro host es externa.
 * Fase 1 (M-108): la corrida no se frena por ser externa; el gate de inventario de los ambientes autorizados
 * (bin/activo-autorizado.py) llega en la fase 2. Hasta entonces, la marca es el único aviso.
 */

export type Ambiente = 'local' | 'externo';

const ES_DE_ESTA_MAQUINA = /^https?:\/\/(localhost|127\.0\.0\.1|\[::1\])(:\d+)?(\/|$)/i;

/** La URL base de la aplicación: E2E_BASE_URL, o el puerto local por defecto. Sin barra final. */
export const urlBase = (): string => (process.env.E2E_BASE_URL?.trim() || 'http://localhost:3000').replace(/\/+$/, '');

export interface Presentacion {
  ambiente: Ambiente;
  /** Texto para el informe: qué es el ambiente y dónde apunta. */
  nombre: string;
  /** Solo en local: los datos son de prueba. Fuera de local, la pantalla podría tener datos reales. */
  esDePrueba: boolean;
}

export const presentacionDe = (url: string = urlBase()): Presentacion => {
  const declarado = (process.env.E2E_AMBIENTE ?? 'local').trim().toLowerCase();
  const local = ES_DE_ESTA_MAQUINA.test(url);
  if (declarado === 'externo' || !local) {
    return {
      ambiente: 'externo',
      nombre: `EXTERNO: la URL ${url} no es de esta máquina`,
      esDePrueba: false
    };
  }
  return { ambiente: 'local', nombre: `Local (${url})`, esDePrueba: true };
};
