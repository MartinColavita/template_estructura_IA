import type { Diagnostico, PruebaInforme } from './modelo';

/**
 * Diagnóstico por reglas (M-108, fase 1): reconoce los errores típicos y los explica en castellano. Corre siempre,
 * sin IA y al instante. La IA no entra en esta fase: si se suma después, su respuesta reemplaza a esta.
 */

/** Un pedido a la API de la aplicación (por convención, con /api/ en la ruta). */
const API = /\/api\//;

/** El valor entre comillas que sigue a una etiqueta del mensaje de Playwright («Expected: …», «Received string: …»). */
const valorDe = (texto: string, etiqueta: 'Expected' | 'Received'): string | undefined =>
  new RegExp(`${etiqueta}(?: substring| string| pattern)?:\\s*"([^"]*)"`).exec(texto)?.[1];

export const diagnosticarPorReglas = (prueba: PruebaInforme): Diagnostico => {
  const mensaje = prueba.errores.map((e) => e.mensaje).join('\n');
  const red = prueba.registro?.red ?? [];
  const consola = prueba.registro?.consola ?? [];
  const pedidosApi = red.filter((r) => API.test(r.url));
  const caidos = pedidosApi.filter((r) => typeof r.estado === 'string');
  const errores5xx = pedidosApi.filter((r) => typeof r.estado === 'number' && r.estado >= 500);
  const pasoFallido = prueba.pasos.find((p) => p.error)?.titulo.replace(/^Paso \d+: /, '');
  const enPaso = pasoFallido ? ` en el paso «${pasoFallido}»` : '';

  const base = (d: Omit<Diagnostico, 'origen'>): Diagnostico => ({ origen: 'reglas', ...d });

  // 1. No se pudo abrir la aplicación.
  if (/ERR_CONNECTION_(REFUSED|TIMED_OUT|RESET)|ERR_NAME_NOT_RESOLVED|net::ERR_/.test(mensaje)) {
    return base({
      resumen: 'No se pudo abrir la aplicación: el front no respondió.',
      lado: 'ambiente',
      confianza: 'alta',
      causa: 'El navegador no llegó a la URL de E2E_BASE_URL. La aplicación no está levantada, la URL no es la correcta o la red no llega al ambiente.',
      solucion: [
        'Si la aplicación corre en esta máquina, levantarla (o poner E2E_SERVIDOR_FRONT_COMANDO en el .env) y volver a probar.',
        'Revisar E2E_BASE_URL y E2E_AMBIENTE en el .env.',
        'Si es un ambiente compartido: confirmar que está arriba y que se llega desde la red.'
      ],
      verificar: ['Abrir la URL a mano en el navegador.']
    });
  }

  // 2. La API no respondió (pedido caído o CORS).
  if (caidos.length > 0 || consola.some((c) => /CORS|Failed to fetch|Network Error/i.test(c))) {
    const ejemplo = caidos[0];
    return base({
      resumen: 'El front no pudo hablar con la API.',
      lado: 'ambiente',
      confianza: 'alta',
      causa: `Un pedido a la API no tuvo respuesta${ejemplo ? ` (${ejemplo.metodo} ${ejemplo.url}: ${ejemplo.estado})` : ''}. La API está caída, en otro puerto, o bloquea el pedido por CORS.`,
      solucion: [
        'Verificar que la API esté arriba (E2E_SERVIDOR_BACK_SALUD, si está configurado, debe responder).',
        'Revisar el origen permitido por CORS de la API para la URL del front.',
        'Revisar el log de la API por errores al arrancar.'
      ],
      verificar: ['La sección «Red y consola» de esta prueba.']
    });
  }

  // 3. La API respondió con error 5xx.
  if (errores5xx.length > 0) {
    const e = errores5xx[0];
    return base({
      resumen: `La API respondió con error ${e.estado}.`,
      lado: 'back',
      confianza: 'alta',
      causa: `El pedido ${e.metodo} ${e.url} devolvió ${e.estado}: la API falló al procesarlo, y la pantalla no mostró lo esperado${enPaso}.`,
      solucion: [
        'Buscar la excepción en el log de la API.',
        'Reproducir el pedido a mano con los mismos datos.',
        'Si es un error de la API, cargarlo como Bug con el pedido y la excepción.'
      ],
      verificar: ['El log de la API.', 'La sección «Red y consola».']
    });
  }

  // 4. El elemento está, pero no se pudo usar (deshabilitado, tapado por otro, todavía moviéndose).
  if (/locator resolved to/i.test(mensaje) && /not enabled|not visible|not stable|intercepts pointer events/i.test(mensaje)) {
    return base({
      resumen: `Un elemento está en pantalla pero no se pudo usar${enPaso}.`,
      lado: 'front',
      confianza: 'media',
      causa: 'Playwright encontró el elemento, pero estaba deshabilitado, tapado por otro (un aviso, una ventana) o no terminó de aparecer.',
      solucion: [
        'Mirar la captura del error: ¿hay una ventana o un aviso encima, o el botón está deshabilitado?',
        'Si falta completar algo antes para habilitarlo, agregar ese paso a la prueba.',
        'Si debería estar habilitado, es un Bug del front.'
      ],
      verificar: ['La captura del error.', 'El video, justo antes del fallo.']
    });
  }

  // 5. El elemento no aparece.
  if (/element\(s\) not found|waiting for (getByTestId|getByRole|getByText|locator)/i.test(mensaje) && !/Received/.test(mensaje)) {
    const selector = /waiting for (.+)/.exec(mensaje)?.[1]?.split('\n')[0];
    return base({
      resumen: `Un elemento de la pantalla no apareció${enPaso}.`,
      lado: 'front',
      confianza: 'media',
      causa: `La prueba esperó ${selector ? `«${selector}»` : 'un elemento'} y no lo encontró. Puede que el front lo haya cambiado o le haya sacado el atributo de identificación, o que la pantalla no llegó a ese estado por un paso anterior.`,
      solucion: [
        'Mirar la captura del error: ¿el elemento está con otro nombre, o no está?',
        'Si cambió el atributo de identificación en el front, actualizar la prueba (no esquivarlo con otro selector).',
        'Si falló algo antes, revisar el paso anterior.'
      ],
      verificar: ['La captura del error.', 'El atributo de identificación en el código del front.']
    });
  }

  // 6. El texto no coincide.
  if (/toHaveText|toContainText/.test(mensaje)) {
    const esperado = valorDe(mensaje, 'Expected');
    const obtenido = valorDe(mensaje, 'Received');
    const vacio = obtenido === '';
    return base({
      resumen: vacio ? `La pantalla no mostró el texto esperado${enPaso}: el lugar quedó vacío.` : `El texto en pantalla no es el esperado${enPaso}.`,
      lado: vacio ? 'back' : 'test',
      confianza: 'media',
      causa: vacio
        ? 'El lugar donde debía aparecer el texto quedó vacío: probablemente el dato no llegó de la API o llegó tarde.'
        : `Se esperaba «${esperado ?? '?'}» y apareció «${obtenido ?? '?'}». O cambió el texto en el front, o la prueba espera un texto que no corresponde a la Historia.`,
      solucion: vacio
        ? ['Revisar en «Red y consola» si el pedido a la API falló o tardó.', 'Probar el mismo dato a mano en la pantalla.']
        : ['Comparar el texto esperado con los Criterios de la Historia.', 'Si el front cambió el texto a propósito, actualizar la prueba; si no, es un Bug del front.'],
      verificar: ['La captura del error.', 'El texto en el código del front.']
    });
  }

  // 7. Atributo o cantidad distinta.
  if (/toHaveAttribute|toHaveCount|toHaveValue/.test(mensaje)) {
    return base({
      resumen: `Un valor en pantalla no es el esperado${enPaso}.`,
      lado: 'datos',
      confianza: 'baja',
      causa: 'El elemento está, pero con otro valor (atributo, cantidad o contenido del campo). Puede venir de datos de prueba distintos o de un cambio en el front.',
      solucion: ['Comparar los datos iniciales de la prueba (datos/) con los de la aplicación.', 'Si los datos cambiaron, actualizar datos/.'],
      verificar: ['La captura del error.', 'Los datos iniciales de la prueba.']
    });
  }

  // 8. Tiempo agotado (de la prueba, de una acción o de una aserción).
  if (prueba.estadoTexto === 'Tiempo agotado' || /Timeout \d+ms exceeded|Timeout: \d+ms|Test timeout/i.test(mensaje)) {
    return base({
      resumen: `La prueba se quedó esperando y se agotó el tiempo${enPaso}.`,
      lado: 'desconocido',
      confianza: 'baja',
      causa: 'Algo no terminó a tiempo: una pantalla que no cargó, un pedido lento o un elemento que nunca apareció.',
      solucion: ['Ver el video para saber dónde se quedó.', 'Revisar «Red y consola» por pedidos lentos o caídos.'],
      verificar: ['El video.', 'La traza técnica.']
    });
  }

  return base({
    resumen: `La prueba falló${enPaso}.`,
    lado: 'desconocido',
    confianza: 'baja',
    causa: 'El error no coincide con ninguno de los casos conocidos. El detalle técnico está en «Qué falló».',
    solucion: ['Leer el mensaje de error y mirar la captura del error.', 'Abrir la traza técnica para ver cada acción.'],
    verificar: ['La captura del error.', 'La traza técnica.']
  });
};
