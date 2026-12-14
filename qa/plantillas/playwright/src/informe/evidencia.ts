import fs from 'node:fs';
import path from 'node:path';
import { generarHtml } from './plantilla';
import type { DatosInforme } from './modelo';
import { resumenPorReglas } from './resumen';

/**
 * Evidencia de UNA Tarea del tablero: un HTML autocontenido (capturas y videos incrustados, para
 * poder adjuntarlo a la tarjeta tal cual) y un JSON con el resumen, que es lo que lee la IA
 * para publicar el resultado en el tablero de DEC-006 (con un «sí» sobre lo que se muestra).
 *
 *   evidencias/<tarea>/<tarea>_<AAAA-MM-DD_HH-MM-SS>_<ambiente>.html
 *   evidencias/<tarea>/<tarea>_<AAAA-MM-DD_HH-MM-SS>_<ambiente>.json
 *
 * Se genera a pedido (npm run evidencia -- <tarea>), no en cada corrida. Queda SOLO en local (no se
 * versiona): el archivo histórico es la tarjeta del tablero, donde la IA la adjunta.
 */

/**
 * Versión del formato del JSON de la evidencia. Las skills la validan: si cambia algo que ellas leen
 * (campos, valores de `resultado` o de `ambienteClave`), se sube este número y se avisa.
 *   1 = el formato viejo, sin este campo (sin ambiente en el nombre ni `ambienteClave`).
 *   2 = el actual.
 */
export const FORMATO_EVIDENCIA = 2;

export interface ResumenEvidencia {
  /** Versión del formato (ver FORMATO_EVIDENCIA). Sin este campo, es el formato viejo. */
  formato: number;
  tarea: string;
  fecha: string;
  /**
   * aprobada: todas las pruebas ejecutadas pasaron y no quedó ninguna pendiente.
   * con-pendientes: ninguna falló, pero alguna quedó sin ejecutar (test.fixme / test.skip).
   * fallida: alguna falló, o la corrida no arrancó, se cortó o terminó con errores.
   * sin-ejecutar: no se ejecutó ninguna prueba de la Tarea.
   */
  resultado: 'aprobada' | 'con-pendientes' | 'fallida' | 'sin-ejecutar';
  /** Solo si la corrida tuvo errores que no son de una prueba (el back no arrancó, un spec no compila…). */
  errores?: string[];
  /** Avisos para quien carga la evidencia (por ejemplo, un HTML muy pesado para adjuntar). */
  advertencias?: string[];
  ambiente: string;
  /** "local", "desa"…: para decidir si la corrida vale para cerrar una Tarea que pide un ambiente. */
  ambienteClave: string;
  pruebas: { total: number; aprobadas: number; fallidas: number; pendientes: number };
  /** Una línea por prueba: título, resultado y, si falló, el diagnóstico resumido. */
  detalle: {
    prueba: string;
    resultado: string;
    /** Solo si la prueba falló: el diagnóstico completo, para el comentario en el tablero. */
    diagnostico?: string;
    donde?: string;
    confianza?: string;
    causa?: string;
    solucion?: string[];
    verificar?: string[];
    /** Quién diagnosticó: "Claude (haiku)", "Gemini (…)" o "reglas". */
    origenDiagnostico?: string;
    /** Solo si quedó pendiente u omitida: por qué no se ejecutó (agregado en el formato 2, opcional). */
    motivo?: string;
  }[];
  /** Nombre del HTML (en la misma carpeta) para adjuntar a la tarjeta. */
  informe: string;
  bytesInforme: number;
}

const TIPOS: Record<string, string> = {
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.webm': 'video/webm',
  '.json': 'application/json',
  '.md': 'text/markdown',
  '.txt': 'text/plain'
};

/**
 * Reemplaza cada "adjuntos/NNNN.ext" del HTML por el archivo incrustado (data URI).
 * Antes saca lo que repetiría un archivo: el link de cada miniatura, el de descarga del video y la
 * portada del video. Los navegadores además bloquean abrir un data URI en otra pestaña, así que
 * esos links no servirían. Queda una sola copia de cada imagen y de cada video.
 */
const incrustarAdjuntos = (html: string, carpetaCorrida: string): string =>
  html
    .replace(/<a href="adjuntos\/[^"]+" target="_blank" rel="noopener">(<img [^>]+>)<\/a>/g, '$1')
    .replace(/<p class="nota"><a href="adjuntos\/[^"]+" download>Descargar el video<\/a><\/p>/g, '')
    .replace(/ poster="adjuntos\/[^"]+"/g, '')
    .replace(/adjuntos\/[0-9]+\.[a-z0-9]+/g, (ruta) => {
    const archivo = path.join(carpetaCorrida, ruta);
    if (!fs.existsSync(archivo)) return ruta;
    const tipo = TIPOS[path.extname(archivo)] ?? 'application/octet-stream';
    return `data:${tipo};base64,${fs.readFileSync(archivo).toString('base64')}`;
  });

/** A partir de este tamaño se avisa: los adjuntos de un tablero tienen un límite (según la plataforma). */
const LIMITE_AVISO_BYTES = 40 * 1024 * 1024;

/** El resultado de la Tarea. Conservador: ante cualquier duda, no es "aprobada". */
const resultadoDe = (
  datos: DatosInforme,
  aprobadas: number,
  fallidas: number,
  pendientes: number
): ResumenEvidencia['resultado'] => {
  if (fallidas > 0 || datos.erroresGlobales.length > 0 || datos.estadoGeneral !== 'passed') return 'fallida';
  if (aprobadas === 0) return 'sin-ejecutar';
  if (pendientes > 0) return 'con-pendientes';
  return 'aprobada';
};

export const guardarEvidencia = (
  datos: DatosInforme,
  tarea: string,
  carpetaEvidencias: string,
  carpetaCorrida: string,
  sello: string
): ResumenEvidencia | null => {
  // Solo las pruebas de esa Tarea (las que llevan su número en algún título, igual que el --grep de
  // scripts/evidencia.mjs), y sin la traza técnica (pesa y no aporta en la tarjeta).
  const tests = datos.tests.filter((t) => t.tareas?.includes(tarea)).map((t) => ({ ...t, traza: undefined }));
  // Si la corrida no arrancó (el back no levantó, un spec no compila) igual se deja evidencia, con
  // los errores: así el orquestador sabe que falló, en lugar de no encontrar nada.
  if (tests.length === 0 && datos.erroresGlobales.length === 0) return null;

  const aprobadas = tests.filter((t) => t.estado === 'aprobado').length;
  const fallidas = tests.filter((t) => t.estado === 'fallido').length;
  const pendientes = tests.length - aprobadas - fallidas;

  const datosTarea: DatosInforme = {
    ...datos,
    titulo: `Evidencia de la Tarea #${tarea}${datos.ambiente ? ` · ${datos.ambiente.clave.toUpperCase()}` : ''}`,
    tests,
    totalPrevistos: tests.length,
    // El panel de diagnóstico y el log del back solo si fallaron pruebas de ESTA Tarea.
    logBack: fallidas > 0 ? datos.logBack : undefined,
    analisisIa: fallidas > 0 ? datos.analisisIa : undefined
  };
  // Si la corrida trajo pruebas de otras Tareas, el resumen general se rehace solo con las de esta
  // (por reglas); las frases de "qué verifica" de la IA se conservan, porque son por prueba.
  if (datos.resumen && tests.length !== datos.tests.length) {
    datosTarea.resumen = {
      ...resumenPorReglas({ ...datosTarea, resumen: undefined }),
      verifica: datos.resumen.verifica,
      nota: 'Resumen automático de las pruebas de esta Tarea (la corrida incluyó otras).'
    };
  }

  // El ambiente va al final del nombre: la fecha sigue ordenando, y se ve dónde se probó sin abrirla.
  const claveAmbiente = (datos.ambiente?.clave ?? 'sin-ambiente').toLowerCase();
  const base = `${tarea}_${sello}_${claveAmbiente}`;
  const carpeta = path.join(carpetaEvidencias, tarea);
  fs.mkdirSync(carpeta, { recursive: true });

  const html = incrustarAdjuntos(generarHtml(datosTarea), carpetaCorrida);
  const archivoHtml = path.join(carpeta, `${base}.html`);
  fs.writeFileSync(archivoHtml, html, 'utf8');

  const resumen: ResumenEvidencia = {
    formato: FORMATO_EVIDENCIA,
    tarea,
    fecha: datos.inicio.toISOString(),
    resultado: resultadoDe(datos, aprobadas, fallidas, pendientes),
    ...(datos.erroresGlobales.length > 0
      ? { errores: datos.erroresGlobales.map((e) => e.mensaje.split(/\r?\n/)[0]) }
      : {}),
    ambiente: datos.contexto.Ambiente ?? '',
    ambienteClave: claveAmbiente,
    pruebas: { total: tests.length, aprobadas, fallidas, pendientes },
    detalle: tests.map((t) => ({
      prueba: t.titulo,
      resultado: t.estadoTexto,
      ...(t.diagnostico
        ? {
            diagnostico: t.diagnostico.resumen,
            donde: t.diagnostico.lado,
            confianza: t.diagnostico.confianza,
            causa: t.diagnostico.causa,
            solucion: t.diagnostico.solucion,
            verificar: t.diagnostico.verificar,
            origenDiagnostico: t.diagnostico.origen === 'ia' ? (t.diagnostico.modelo ?? 'IA') : 'reglas'
          }
        : {}),
      ...(t.motivoPendiente ? { motivo: t.motivoPendiente } : {})
    })),
    informe: `${base}.html`,
    bytesInforme: Buffer.byteLength(html, 'utf8')
  };
  if (resumen.bytesInforme > LIMITE_AVISO_BYTES) {
    resumen.advertencias = [
      `El HTML pesa ${(resumen.bytesInforme / 1024 / 1024).toFixed(1)} MB: puede superar el límite de adjuntos del tablero. ` +
        'Conviene correr sin velocidad lenta (los videos son más cortos) o adjuntar a mano.'
    ];
  }
  fs.writeFileSync(path.join(carpeta, `${base}.json`), `${JSON.stringify(resumen, null, 2)}\n`, 'utf8');
  return resumen;
};
