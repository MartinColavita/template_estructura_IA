import type { DatosInforme, PruebaInforme, ResumenCorrida } from './modelo';

/**
 * El resumen general de la corrida, por reglas (sin IA): siempre da lo mismo para la misma corrida.
 * Las pruebas se nombran por su número en la tabla del informe (la columna #).
 */

const cantidad = (n: number, singular: string, plural: string): string => `${n} ${n === 1 ? singular : plural}`;

/** "Paso 2: Buscar el registro" → "Buscar el registro". */
export const nombrePaso = (titulo: string): string => /^Paso \d+: (.*)$/.exec(titulo)?.[1] ?? titulo;

/** Para seguir una oración después de dos puntos: "El campo…" → "el campo…". */
export const seguido = (t: string): string =>
  (/^[A-ZÁÉÍÓÚÑ][a-záéíóúñ]/.test(t) ? t.charAt(0).toLowerCase() + t.slice(1) : t).replace(/\.$/, '');

/** Una prueba cortada por la interrupción de la corrida no es una falla de la prueba. */
export const esInterrumpida = (p: PruebaInforme): boolean => p.estadoTexto === 'Interrumpido';

const MAX_PROXIMOS = 5;

export const resumenPorReglas = (datos: DatosInforme): ResumenCorrida => {
  const pruebas = datos.pruebas;
  const numero = (p: PruebaInforme): number => pruebas.indexOf(p) + 1;
  const aprobadas = pruebas.filter((p) => p.estado === 'aprobado');
  const interrumpidas = pruebas.filter(esInterrumpida);
  const fallidas = pruebas.filter((p) => p.estado === 'fallido' && !esInterrumpida(p));
  const pendientes = pruebas.filter((p) => p.estado === 'pendiente');
  const omitidas = pruebas.filter((p) => p.estado === 'omitido');
  const ejecutadas = aprobadas.length + fallidas.length;
  const historias = [...new Set(pruebas.flatMap((p) => p.historias))];
  const donde = datos.ambiente ? ` en ${datos.ambiente.clave === 'externo' ? 'un ambiente EXTERNO' : 'local'}` : '';
  const deQue =
    historias.length === 1 ? ` de la Historia #${historias[0]}` : historias.length > 1 ? ` de las Historias ${historias.map((h) => `#${h}`).join(', ')}` : '';
  const terminoNormal = datos.estadoGeneral === 'passed' || datos.estadoGeneral === 'failed';

  const oraciones: string[] = [];
  const proximos: string[] = [];

  if (datos.estadoGeneral === 'interrupted') {
    oraciones.push(`La corrida${donde} se interrumpió antes de terminar.`);
    proximos.push('Volver a correr las pruebas completas: esta corrida no sirve como evidencia.');
  } else if (datos.estadoGeneral === 'timedout') {
    oraciones.push(`La corrida${donde} se cortó porque se agotó el tiempo total.`);
    proximos.push('Revisar qué prueba demoró y volver a correr.');
  }

  if (pruebas.length === 0) {
    oraciones.push(
      datos.erroresGlobales.length > 0
        ? `No se ejecutó ninguna prueba${deQue}: hubo errores en la corrida (ver «Errores de la corrida»).`
        : `La corrida${donde} no tuvo pruebas.`
    );
    if (datos.erroresGlobales.length > 0) proximos.push('Resolver los errores de la corrida y volver a correr.');
    return { texto: oraciones.join(' '), proximos: proximos.slice(0, MAX_PROXIMOS) };
  }

  const planificadas = Math.max(datos.totalPlanificados, pruebas.length);
  oraciones.push(
    `Se ${ejecutadas === 1 ? 'ejecutó' : 'ejecutaron'} ${ejecutadas} de ${cantidad(planificadas, 'prueba', 'pruebas')}${deQue}${terminoNormal ? donde : ''}` +
      (ejecutadas === 0
        ? '.'
        : fallidas.length === 0
          ? `: ${ejecutadas === 1 ? 'aprobó' : `las ${ejecutadas} aprobaron`}.`
          : `: ${cantidad(aprobadas.length, 'aprobó', 'aprobaron')} y ${cantidad(fallidas.length, 'falló', 'fallaron')}.`)
  );

  for (const p of fallidas) {
    const paso = p.pasos.find((x) => x.error);
    oraciones.push(`La prueba ${numero(p)} falló${paso ? ` en el paso «${nombrePaso(paso.titulo)}»` : ''}${p.diagnostico ? `: ${seguido(p.diagnostico.resumen)}` : ''}.`);
    proximos.push(`Revisar el diagnóstico de la prueba ${numero(p)} antes de cargar un Bug.`);
  }
  if (interrumpidas.length > 0) {
    oraciones.push(
      `${interrumpidas.length === 1 ? `La prueba ${numero(interrumpidas[0])} quedó cortada` : `Las pruebas ${interrumpidas.map(numero).join(', ')} quedaron cortadas`} por la interrupción.`
    );
  }
  for (const p of pendientes) {
    oraciones.push(`La prueba ${numero(p)} quedó pendiente (no se ejecutó)${p.motivoPendiente ? `: ${seguido(p.motivoPendiente)}` : ', sin el motivo escrito en la prueba'}.`);
    proximos.push(
      p.motivoPendiente ? `Completar la prueba ${numero(p)} y sacarle la marca de pendiente.` : `Escribir en la prueba por qué quedó pendiente ${numero(p)}, y completarla.`
    );
  }
  // Omitida = test.skip: puede ser a propósito; se informa, pero no se propone «completarla».
  for (const p of omitidas) oraciones.push(`La prueba ${numero(p)} se omitió${p.motivoPendiente ? `: ${seguido(p.motivoPendiente)}` : ''}.`);
  if (datos.erroresGlobales.length > 0) {
    oraciones.push('Además hubo errores fuera de las pruebas (ver «Errores de la corrida»).');
    proximos.push('Resolver los errores de la corrida.');
  }
  if (terminoNormal && datos.ambiente?.clave === 'local' && fallidas.length === 0 && pendientes.length === 0 && datos.erroresGlobales.length === 0 && ejecutadas > 0) {
    proximos.push('Si la Historia pide la prueba en otro ambiente, correrla también ahí: local no la reemplaza.');
  }

  return { texto: oraciones.join(' '), proximos: proximos.slice(0, MAX_PROXIMOS) };
};
