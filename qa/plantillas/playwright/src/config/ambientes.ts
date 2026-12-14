/**
 * Ambientes contra los que corren las pruebas.
 *
 * Solo hay ambientes bajos (local y desa) a propósito: varias pruebas escriben datos en la
 * base. No agregar test, preprod ni prod sin una barrera que impida escribir ahí. Un ambiente
 * que no es de esta máquina se corre sólo si figura en el inventario autorizado
 * (bin/activo-autorizado.py del repositorio del proyecto).
 *
 * Las direcciones no se escriben acá: van en el .env de cada persona.
 *   local  E2E_PUERTO_FRONT y E2E_PUERTO_BACK (o E2E_SALUD_BACK) dicen dónde levantan el front y el back.
 *   desa   E2E_URL_DESA: la URL del front del primer ambiente desplegado (el de desarrollo).
 */

export type ClaveAmbiente = 'local' | 'desa';

export interface Ambiente {
  clave: ClaveAmbiente;
  nombre: string;
  /** URL del front. El front llama al back con el API_URL de su propio ambiente. */
  urlFront: string;
  /** Solo local: la URL que dice si el back terminó de arrancar (E2E_SALUD_BACK). Sin ella, se mira el puerto. */
  urlSaludBack?: string;
  /** Solo local: el puerto del back, cuando no hay URL de salud. */
  puertoBack: number;
}

const entero = (variable: string, porDefecto: number): number => {
  const valor = Number.parseInt(process.env[variable] ?? '', 10);
  return Number.isFinite(valor) && valor > 0 ? valor : porDefecto;
};

/** Los puertos locales: los mismos que usan scripts/levantar-*.mjs y scripts/entorno-local.mjs. */
export const puertoFront = (): number => entero('E2E_PUERTO_FRONT', 5173);
export const puertoBack = (): number => entero('E2E_PUERTO_BACK', 8080);

const AMBIENTES = (): Record<ClaveAmbiente, Ambiente> => ({
  local: {
    clave: 'local',
    nombre: 'Local (back y front de esta máquina)',
    urlFront: `http://localhost:${puertoFront()}`,
    urlSaludBack: process.env.E2E_SALUD_BACK?.trim() || undefined,
    puertoBack: puertoBack()
  },
  desa: {
    clave: 'desa',
    nombre: 'DESA',
    // La URL no se escribe en el molde: sale del .env (E2E_URL_DESA).
    urlFront: (process.env.E2E_URL_DESA ?? '').trim().replace(/\/+$/, ''),
    puertoBack: puertoBack()
  }
});

const esClave = (valor: string): valor is ClaveAmbiente => valor === 'local' || valor === 'desa';

/** El ambiente elegido con AMBIENTE (default: local). E2E_BASE_URL pisa la URL. */
export const ambienteActivo = (): Ambiente => {
  const clave = (process.env.AMBIENTE ?? 'local').trim().toLowerCase();
  if (!esClave(clave)) {
    throw new Error(`AMBIENTE="${clave}" no existe. Valores posibles: local, desa.`);
  }
  const ambiente = AMBIENTES()[clave];
  if (clave === 'desa' && ambiente.urlFront === '') {
    throw new Error('AMBIENTE=desa necesita la URL del front en E2E_URL_DESA, en el .env.');
  }
  const url = process.env.E2E_BASE_URL?.trim();
  return url ? { ...ambiente, urlFront: url.replace(/\/+$/, '') } : ambiente;
};

const esDeEstaMaquina = (url: string): boolean => /^https?:\/\/(localhost|127\.0\.0\.1|\[::1\])(:\d+)?(\/|$)/i.test(url);

/**
 * Cómo se presenta la corrida en el informe, la evidencia y la IA. Una corrida "local" que en
 * realidad apunta a otro lado (E2E_BASE_URL a otra máquina, o el front local contra un back remoto
 * por E2E_API_URL) NO es local: se llama "externo", no lleva la franja de "datos de prueba" y la IA
 * queda apagada, porque la pantalla podría tener datos reales.
 */
export const presentacionDe = (ambiente: Ambiente): { clave: string; nombre: string; esLocalDePrueba: boolean } => {
  if (ambiente.clave !== 'local') {
    // Un ambiente con la URL pisada (E2E_BASE_URL) por otra que no es la suya tampoco es ese ambiente:
    // si se eligió DESA pero la URL apunta a otro lado, la evidencia NO puede decir "desa".
    const propia = AMBIENTES()[ambiente.clave].urlFront.replace(/\/+$/, '');
    if (ambiente.urlFront.replace(/\/+$/, '') !== propia) {
      return { clave: 'externo', nombre: `${ambiente.nombre} con URL externa (${ambiente.urlFront})`, esLocalDePrueba: false };
    }
    return { clave: ambiente.clave, nombre: ambiente.nombre, esLocalDePrueba: false };
  }
  const apiUrl = process.env.E2E_API_URL?.trim();
  const externo = !esDeEstaMaquina(ambiente.urlFront) || (apiUrl !== undefined && apiUrl !== '' && !esDeEstaMaquina(apiUrl));
  return externo
    ? { clave: 'externo', nombre: `Local con URL externa (front ${ambiente.urlFront}${apiUrl ? `, back ${apiUrl}` : ''})`, esLocalDePrueba: false }
    : { clave: 'local', nombre: ambiente.nombre, esLocalDePrueba: true };
};

/** La pantalla que abre la prueba de humo: la inicial de la aplicación (E2E_RUTA_INICIAL, por defecto «/»). */
export const RUTA_INICIAL: string = process.env.E2E_RUTA_INICIAL?.trim() || '/';
