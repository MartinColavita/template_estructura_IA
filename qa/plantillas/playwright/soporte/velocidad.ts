/**
 * Velocidad de la corrida a la vista, para seguir con los ojos lo que hace la máquina.
 *
 *   E2E_VELOCIDAD=rapida (default)  0,4 s entre acciones
 *   E2E_VELOCIDAD=lenta             1 s entre acciones y 1,5 s quieta al terminar cada paso
 *
 * E2E_LENTITUD (ms entre acciones) y E2E_PAUSA_PASO (ms al terminar cada paso) pisan los valores de la
 * velocidad elegida. Sin pantalla (E2E_SIN_PANTALLA=1) no hay pausas: no hay nadie mirando.
 *
 * Lo leen playwright.config.ts (pausa entre acciones) y soporte/fixtures.ts (pausa por paso): los dos
 * leen lo mismo, así nunca quedan distintos. Los atajos de scripts/opciones-corrida.mjs usan estos mismos valores.
 */

export type Velocidad = 'rapida' | 'lenta';

export interface Ritmo {
  velocidad: Velocidad;
  /** Milisegundos entre una acción y la siguiente (slowMo de Playwright). */
  entreAcciones: number;
  /** Milisegundos que la pantalla queda quieta al terminar cada paso. */
  porPaso: number;
}

const PRESETS: Record<Velocidad, Omit<Ritmo, 'velocidad'>> = {
  rapida: { entreAcciones: 400, porPaso: 0 },
  lenta: { entreAcciones: 1000, porPaso: 1500 }
};

const entero = (variable: string): number | undefined => {
  const valor = Number.parseInt(process.env[variable] ?? '', 10);
  return Number.isFinite(valor) && valor >= 0 ? valor : undefined;
};

export const ritmoDeLaCorrida = (): Ritmo => {
  const pedida = (process.env.E2E_VELOCIDAD ?? '').trim().toLowerCase();
  const velocidad: Velocidad = pedida === 'lenta' ? 'lenta' : 'rapida';
  if (process.env.E2E_SIN_PANTALLA === '1') return { velocidad, entreAcciones: 0, porPaso: 0 };
  return {
    velocidad,
    entreAcciones: entero('E2E_LENTITUD') ?? PRESETS[velocidad].entreAcciones,
    porPaso: entero('E2E_PAUSA_PASO') ?? PRESETS[velocidad].porPaso
  };
};
