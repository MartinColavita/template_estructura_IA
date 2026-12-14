// Atajos de la línea de comandos para no tener que escribir variables de entorno:
//   --lento         velocidad lenta (E2E_VELOCIDAD=lenta): 1 s entre acciones y 1,5 s por paso
//   --rapido        velocidad rápida (la de siempre)
//   --sin-pantalla  sin mostrar el navegador (E2E_SIN_PANTALLA=1)
// Lo que no es un atajo se pasa tal cual a Playwright.

// Los atajos fijan también las pausas, así le ganan a un E2E_LENTITUD / E2E_PAUSA_PASO del .env.
// Los valores son los de src/config/velocidad.ts (PRESETS): si cambian allá, cambiarlos acá.
const ATAJOS = {
  '--lento': { E2E_VELOCIDAD: 'lenta', E2E_LENTITUD: '1000', E2E_PAUSA_PASO: '1500' },
  '--rapido': { E2E_VELOCIDAD: 'rapida', E2E_LENTITUD: '400', E2E_PAUSA_PASO: '0' },
  '--sin-pantalla': { E2E_SIN_PANTALLA: '1' }
};

/** Separa los atajos (que se vuelven variables de entorno) del resto de los argumentos. */
export const separarAtajos = (argumentos) => {
  const env = {};
  const resto = [];
  for (const argumento of argumentos) {
    if (ATAJOS[argumento]) Object.assign(env, ATAJOS[argumento]);
    else resto.push(argumento);
  }
  return { env, resto };
};
