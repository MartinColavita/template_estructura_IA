import type { DatosInforme, ResumenCorrida, TestInforme } from './modelo';

/**
 * El resumen general de la corrida, sin IA: siempre da lo mismo para la misma corrida. Es el que
 * queda cuando la IA está apagada (fuera de local, E2E_IA=no), no responde, o la corrida no terminó
 * normalmente (cortada o con el tiempo total agotado).
 *
 * Las pruebas se nombran por su número en la tabla del informe (la columna #), que es único aunque
 * haya varios archivos de pruebas.
 */

const cantidad = (n: number, singular: string, plural: string): string => `${n} ${n === 1 ? singular : plural}`;

/** "Paso 2: Buscar la credencial" → "Buscar la credencial". */
export const nombrePaso = (titulo: string): string => /^Paso \d+: (.*)$/.exec(titulo)?.[1] ?? titulo;

/** Para seguir una oración después de dos puntos: "El campo…" → "el campo…" (sin tocar siglas). */
export const seguido = (t: string): string =>
  (/^[A-ZÁÉÍÓÚÑ][a-záéíóúñ]/.test(t) ? t.charAt(0).toLowerCase() + t.slice(1) : t).replace(/\.$/, '');

/** Una prueba que quedó cortada por la interrupción de la corrida: no es una falla de la prueba. */
export const esInterrumpida = (t: TestInforme): boolean => t.estadoTexto === 'Interrumpido';

const MAX_PROXIMOS = 5;

export const resumenPorReglas = (datos: DatosInforme): ResumenCorrida => {
  const tests = datos.tests;
  const numero = (t: TestInforme): number => tests.indexOf(t) + 1;
  const aprobadas = tests.filter((t) => t.estado === 'aprobado');
  const interrumpidas = tests.filter(esInterrumpida);
  const fallidas = tests.filter((t) => t.estado === 'fallido' && !esInterrumpida(t));
  const pendientes = tests.filter((t) => t.estado === 'pendiente');
  const omitidas = tests.filter((t) => t.estado === 'omitido');
  const ejecutadas = aprobadas.length + fallidas.length;
  const tareas = [...new Set(tests.flatMap((t) => t.tareas ?? []))];
  const donde = datos.ambiente ? ` en ${datos.ambiente.clave.toUpperCase()}` : '';
  const deQue =
    tareas.length === 1 ? ` de la Tarea #${tareas[0]}` : tareas.length > 1 ? ` de las Tareas ${tareas.map((t) => `#${t}`).join(', ')}` : '';
  const terminoNormal = datos.estadoGeneral === 'passed' || datos.estadoGeneral === 'failed';

  const oraciones: string[] = [];
  const proximos: string[] = [];

  // Cómo terminó la corrida, primero: tiene que coincidir con el veredicto de arriba.
  if (datos.estadoGeneral === 'interrupted') {
    oraciones.push(`La corrida${donde} se interrumpió antes de terminar.`);
    proximos.push('Volver a correr las pruebas completas: esta corrida no sirve como evidencia.');
  } else if (datos.estadoGeneral === 'timedout') {
    oraciones.push(`La corrida${donde} se cortó porque se agotó el tiempo total.`);
    proximos.push('Revisar qué prueba demoró y volver a correr.');
  }

  if (tests.length === 0) {
    oraciones.push(
      datos.erroresGlobales.length > 0
        ? `No se ejecutó ninguna prueba${deQue}: hubo errores en la corrida (ver «Errores de la corrida»).`
        : `La corrida${donde} no tuvo pruebas.`
    );
    if (datos.erroresGlobales.length > 0) proximos.push('Resolver los errores de la corrida y volver a correr.');
    return { origen: 'reglas', texto: oraciones.join(' '), proximos: proximos.slice(0, MAX_PROXIMOS), verifica: {} };
  }

  const previstas = Math.max(datos.totalPrevistos, tests.length);
  oraciones.push(
    `Se ${ejecutadas === 1 ? 'ejecutó' : 'ejecutaron'} ${ejecutadas} de ${cantidad(previstas, 'prueba', 'pruebas')}${deQue}${terminoNormal ? donde : ''}` +
      (ejecutadas === 0
        ? '.'
        : fallidas.length === 0
          ? `: ${ejecutadas === 1 ? 'aprobó' : `las ${ejecutadas} aprobaron`}.`
          : `: ${cantidad(aprobadas.length, 'aprobó', 'aprobaron')} y ${cantidad(fallidas.length, 'falló', 'fallaron')}.`)
  );

  for (const t of fallidas) {
    const paso = t.pasos.find((p) => p.error);
    oraciones.push(
      `La prueba ${numero(t)} falló${paso ? ` en el paso «${nombrePaso(paso.titulo)}»` : ''}${t.diagnostico ? `: ${seguido(t.diagnostico.resumen)}` : ''}.`
    );
    proximos.push(`Revisar el diagnóstico de la prueba ${numero(t)} antes de cargar un Bug.`);
  }
  if (interrumpidas.length > 0) {
    oraciones.push(
      `${interrumpidas.length === 1 ? `La prueba ${numero(interrumpidas[0])} quedó cortada` : `Las pruebas ${interrumpidas.map(numero).join(', ')} quedaron cortadas`} por la interrupción.`
    );
  }
  for (const t of pendientes) {
    oraciones.push(
      `La prueba ${numero(t)} quedó pendiente (no se ejecutó)${t.motivoPendiente ? `: ${seguido(t.motivoPendiente)}` : ', sin el motivo escrito en el test'}.`
    );
    proximos.push(
      t.motivoPendiente
        ? `Completar la prueba ${numero(t)} y sacarle la marca de pendiente.`
        : `Escribir en el test por qué la prueba ${numero(t)} quedó pendiente, y completarla.`
    );
  }
  // Omitida = test.skip: puede ser a propósito (por ejemplo, el login con una sesión vigente). Se
  // informa, pero no se propone "completarla".
  for (const t of omitidas) {
    oraciones.push(`La prueba ${numero(t)} se omitió${t.motivoPendiente ? `: ${seguido(t.motivoPendiente)}` : ''}.`);
  }
  if (datos.erroresGlobales.length > 0) {
    oraciones.push('Además hubo errores fuera de las pruebas (ver «Errores de la corrida»).');
    proximos.push('Resolver los errores de la corrida.');
  }
  if (
    terminoNormal &&
    datos.ambiente?.clave === 'local' &&
    fallidas.length === 0 &&
    pendientes.length === 0 &&
    datos.erroresGlobales.length === 0 &&
    ejecutadas > 0
  ) {
    proximos.push('Si la Tarea pide la prueba en un ambiente, correrla también ahí: local no la reemplaza.');
  }

  return { origen: 'reglas', texto: oraciones.join(' '), proximos: proximos.slice(0, MAX_PROXIMOS), verifica: {} };
};
