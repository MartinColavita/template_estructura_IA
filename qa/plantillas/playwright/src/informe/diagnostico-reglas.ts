import type { Diagnostico, TestInforme } from './modelo';

/**
 * Diagnóstico por reglas: reconoce los errores típicos y los explica en criollo.
 * Corre siempre, sin IA, al instante. Si la IA responde, su diagnóstico reemplaza a este.
 */

const API_BACK = /\/api\//;

/** El valor entre comillas que sigue a una etiqueta del mensaje de Playwright ("Expected: …", "Received string: …"). */
const valorDe = (texto: string, etiqueta: 'Expected' | 'Received'): string | undefined =>
  new RegExp(`${etiqueta}(?: substring| string| pattern)?:\\s*"([^"]*)"`).exec(texto)?.[1];

export const diagnosticarPorReglas = (test: TestInforme): Diagnostico => {
  const mensaje = test.errores.map((e) => e.mensaje).join('\n');
  const red = test.registro?.red ?? [];
  const consola = test.registro?.consola ?? [];
  const pedidosBack = red.filter((r) => API_BACK.test(r.url));
  const caidos = pedidosBack.filter((r) => typeof r.estado === 'string');
  const errores5xx = pedidosBack.filter((r) => typeof r.estado === 'number' && r.estado >= 500);
  const pasoFallido = test.pasos.find((p) => p.error)?.titulo.replace(/^Paso \d+: /, '');
  const enPaso = pasoFallido ? ` en el paso «${pasoFallido}»` : '';

  const base = (d: Omit<Diagnostico, 'origen'>): Diagnostico => ({ origen: 'reglas', ...d });

  // 1. No se pudo abrir la app.
  if (/ERR_CONNECTION_(REFUSED|TIMED_OUT|RESET)|ERR_NAME_NOT_RESOLVED|net::ERR_/.test(mensaje)) {
    return base({
      resumen: 'No se pudo abrir la aplicación: el front no respondió.',
      lado: 'ambiente',
      confianza: 'alta',
      causa: 'El navegador no llegó a la URL del front. El front no está levantado, la URL del .env no es la correcta o la red no llega al ambiente.',
      solucion: [
        'Con AMBIENTE=local: correr `npm run local:front` (y `npm run local:back`) y volver a probar.',
        'Revisar AMBIENTE y E2E_BASE_URL en el .env.',
        'Si es DESA: confirmar con quien administra el ambiente que está arriba y que se llega desde tu red.'
      ],
      verificar: ['Abrir la URL del front a mano en el navegador.']
    });
  }

  // 2. El back no respondió (pedido caído o CORS).
  if (caidos.length > 0 || consola.some((c) => /CORS|Failed to fetch|Network Error/i.test(c))) {
    const ejemplo = caidos[0];
    return base({
      resumen: 'El front no pudo hablar con el back.',
      lado: 'ambiente',
      confianza: 'alta',
      causa: `Un pedido al back no tuvo respuesta${ejemplo ? ` (${ejemplo.metodo} ${ejemplo.url}: ${ejemplo.estado})` : ''}. El back está caído, en otro puerto, o bloquea el pedido por CORS.`,
      solucion: [
        'Verificar que el back esté arriba: la URL de salud (E2E_SALUD_BACK) o el puerto (E2E_PUERTO_BACK) tienen que responder.',
        'Si lo levantaste a mano, hacerlo con `npm run local:back` (con el comando de E2E_COMANDO_BACK) y revisar que acepte pedidos del front local (CORS).',
        'Revisar el log del back por errores al arrancar.'
      ],
      verificar: ['La sección «Red y consola» de esta prueba.', 'El log del back al final del informe.']
    });
  }

  // 3. El back respondió con error 5xx.
  if (errores5xx.length > 0) {
    const e = errores5xx[0];
    return base({
      resumen: `El back respondió con error ${e.estado}.`,
      lado: 'back',
      confianza: 'alta',
      causa: `El pedido ${e.metodo} ${e.url} devolvió ${e.estado}: el back falló al procesarlo, y la pantalla no mostró lo esperado${enPaso}.`,
      solucion: [
        'Buscar la excepción en el log del back (al final de este informe).',
        'Reproducir el pedido a mano (con la documentación de la API del back, si tiene) con los mismos datos.',
        'Si es un error del back, cargarlo como Bug con el pedido y la excepción.'
      ],
      verificar: ['El log del back.', 'La sección «Red y consola».']
    });
  }

  // 4. El elemento está, pero no se pudo usar (deshabilitado, tapado por otro, todavía moviéndose).
  if (/locator resolved to/i.test(mensaje) && /not enabled|not visible|not stable|intercepts pointer events/i.test(mensaje)) {
    return base({
      resumen: `Un elemento está en pantalla pero no se pudo usar${enPaso}.`,
      lado: 'front',
      confianza: 'media',
      causa: 'Playwright encontró el elemento, pero estaba deshabilitado, tapado por otro (un cartel, una ventana) o no terminó de aparecer. Suele ser un estado de la pantalla que el test no esperaba.',
      solucion: [
        'Mirar la captura «Pantalla al fallar»: ¿hay una ventana o un aviso encima, o el botón está gris?',
        'Si falta completar algo antes para habilitarlo, agregar ese paso al test.',
        'Si debería estar habilitado, es un Bug del front.'
      ],
      verificar: ['La captura al fallar.', 'El video, justo antes del fallo.']
    });
  }

  // 5. El elemento no aparece.
  if (/element\(s\) not found|waiting for (getByTestId|getByRole|locator)/i.test(mensaje) && !/Received/.test(mensaje)) {
    const selector = /waiting for (.+)/.exec(mensaje)?.[1]?.split('\n')[0];
    return base({
      resumen: `Un elemento de la pantalla no apareció${enPaso}.`,
      lado: 'front',
      confianza: 'media',
      causa: `La prueba esperó ${selector ? `«${selector}»` : 'un elemento'} y no lo encontró. Puede que el front lo haya cambiado o le haya sacado el identificador, o que la pantalla no llegó a ese estado por un paso anterior.`,
      solucion: [
        'Mirar la captura «Pantalla al fallar»: ¿el elemento está y con otro nombre, o no está?',
        'Si cambió el identificador en el front, actualizar src/paginas/ (no esquivarlo con otro selector).',
        'Si el elemento no aparece porque falló algo antes, revisar el paso anterior.'
      ],
      verificar: ['La captura al fallar.', 'El identificador en el código del front.']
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
        ? 'El lugar donde debía aparecer el texto quedó vacío: probablemente el dato no llegó del back o llegó tarde.'
        : `Se esperaba «${esperado ?? '?'}» y apareció «${obtenido ?? '?'}». O cambió el texto en el front, o el test espera un texto que no corresponde.`,
      solucion: vacio
        ? ['Revisar en «Red y consola» si el pedido al back falló o tardó.', 'Probar el mismo dato a mano en la pantalla.']
        : [
            'Comparar el texto esperado con la Tarea y con el código del front.',
            'Si el front cambió el texto a propósito, actualizar el test; si no, es un Bug del front.'
          ],
      verificar: ['La captura al fallar.', 'El texto en el código del front.']
    });
  }

  // 7. Atributo o cantidad distinta.
  if (/toHaveAttribute|toHaveCount|toHaveValue/.test(mensaje)) {
    return base({
      resumen: `Un valor en pantalla no es el esperado${enPaso}.`,
      lado: 'datos',
      confianza: 'baja',
      causa: 'El elemento está, pero con otro valor (atributo, cantidad o contenido del campo). Puede venir de datos de prueba distintos en el back o de un cambio en el front.',
      solucion: [
        'Comparar los datos de prueba de src/datos/ con los que el back carga en el ambiente.',
        'Si los datos cambiaron en el back, actualizar src/datos/.'
      ],
      verificar: ['La captura al fallar.', 'Los datos de prueba del back.']
    });
  }

  // 8. Tiempo agotado (del test, de una acción o de una aserción como toBeVisible).
  if (test.estadoTexto === 'Tiempo agotado' || /Timeout \d+ms exceeded|Timeout: \d+ms|Test timeout/i.test(mensaje)) {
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
    solucion: ['Leer el mensaje de error y mirar la captura al fallar.', 'Abrir la traza técnica para ver cada acción.'],
    verificar: ['La captura al fallar.', 'La traza técnica.']
  });
};
