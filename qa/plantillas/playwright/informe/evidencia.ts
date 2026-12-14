import fs from 'node:fs';
import path from 'node:path';
import { generarHtml } from './plantilla';
import type { DatosInforme, PruebaInforme } from './modelo';
import { resumenPorReglas } from './resumen';

/**
 * Evidencia de UNA historia: un HTML autocontenido (capturas y videos incrustados, para adjuntarlo tal cual) y un
 * JSON con el resumen, que lee quien carga el resultado en el tablero.
 *
 *   borrador/e2e/<id>/<id>_<AAAA-MM-DD_HH-MM-SS>_<ambiente>.html
 *   borrador/e2e/<id>/<id>_<AAAA-MM-DD_HH-MM-SS>_<ambiente>.json
 *
 * Se genera a pedido (npm run evidencia -- <id>), no en cada corrida. Va a borrador/: NUNCA se versiona. Publicarla
 * en la tarjeta es una fase posterior y pide un «sí» aparte (regla G4 de AGENTS.md).
 */

/** Versión del formato del JSON. Si cambia algo que lee quien carga la evidencia, se sube este número. */
export const FORMATO_EVIDENCIA = 1;

export interface ResumenEvidencia {
  formato: number;
  historia: string;
  fecha: string;
  /**
   * aprobada: todas las pruebas ejecutadas pasaron y no quedó ninguna pendiente.
   * con-pendientes: ninguna falló, pero alguna quedó sin ejecutar (test.fixme / test.skip).
   * fallida: alguna falló, o la corrida no arrancó, se cortó o terminó con errores.
   * sin-ejecutar: no se ejecutó ninguna prueba de la historia.
   */
  resultado: 'aprobada' | 'con-pendientes' | 'fallida' | 'sin-ejecutar';
  errores?: string[];
  advertencias?: string[];
  ambiente: string;
  ambienteClave: string;
  pruebas: { total: number; aprobadas: number; fallidas: number; pendientes: number };
  detalle: {
    prueba: string;
    resultado: string;
    diagnostico?: string;
    donde?: string;
    confianza?: string;
    causa?: string;
    solucion?: string[];
    verificar?: string[];
    motivo?: string;
  }[];
  informe: string;
  bytesInforme: number;
}

const TIPOS: Record<string, string> = {
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.webm': 'video/webm',
  '.json': 'application/json',
  '.txt': 'text/plain'
};

/**
 * Reemplaza cada «adjuntos/NNNN.ext» del HTML por el archivo incrustado (data URI). Así queda una sola copia de cada
 * imagen y de cada video, y el informe se abre solo.
 */
const incrustarAdjuntos = (html: string, carpetaCorrida: string): string =>
  html.replace(/adjuntos\/[0-9]+\.[a-z0-9]+/g, (ruta) => {
    const archivo = path.join(carpetaCorrida, ruta);
    if (!fs.existsSync(archivo)) return ruta;
    const tipo = TIPOS[path.extname(archivo)] ?? 'application/octet-stream';
    return `data:${tipo};base64,${fs.readFileSync(archivo).toString('base64')}`;
  });

/** A partir de este tamaño se avisa: los adjuntos de muchos tableros tienen un límite (unos 60 MB por defecto). */
const LIMITE_AVISO_BYTES = 40 * 1024 * 1024;

const resultadoDe = (datos: DatosInforme, aprobadas: number, fallidas: number, pendientes: number): ResumenEvidencia['resultado'] => {
  if (fallidas > 0 || datos.erroresGlobales.length > 0 || datos.estadoGeneral !== 'passed') return 'fallida';
  if (aprobadas === 0) return 'sin-ejecutar';
  if (pendientes > 0) return 'con-pendientes';
  return 'aprobada';
};

/** Las pruebas de esa historia (las que la nombran en su traza). */
const delaHistoria = (pruebas: PruebaInforme[], historia: string): PruebaInforme[] =>
  pruebas.filter((p) => p.historias.includes(historia)).map((p) => ({ ...p, traza: undefined }));

export const guardarEvidencia = (
  datos: DatosInforme,
  historia: string,
  carpetaBorrador: string,
  carpetaCorrida: string,
  sello: string
): ResumenEvidencia | null => {
  const pruebas = delaHistoria(datos.pruebas, historia);
  // Si la corrida no arrancó, igual se deja evidencia con los errores: así se sabe que falló y no que no hay nada.
  if (pruebas.length === 0 && datos.erroresGlobales.length === 0) return null;

  const aprobadas = pruebas.filter((p) => p.estado === 'aprobado').length;
  const fallidas = pruebas.filter((p) => p.estado === 'fallido').length;
  const pendientes = pruebas.length - aprobadas - fallidas;

  const datosHistoria: DatosInforme = {
    ...datos,
    titulo: `Evidencia de la Historia #${historia}${datos.ambiente ? ` · ${datos.ambiente.clave}` : ''}`,
    pruebas,
    totalPlanificados: pruebas.length
  };
  if (datos.resumen && pruebas.length !== datos.pruebas.length) {
    datosHistoria.resumen = resumenPorReglas({ ...datosHistoria, resumen: undefined });
  }

  const claveAmbiente = (datos.ambiente?.clave ?? 'sin-ambiente').toLowerCase();
  const base = `${historia}_${sello}_${claveAmbiente}`;
  const carpeta = path.join(carpetaBorrador, historia);
  fs.mkdirSync(carpeta, { recursive: true });

  const html = incrustarAdjuntos(generarHtml(datosHistoria), carpetaCorrida);
  fs.writeFileSync(path.join(carpeta, `${base}.html`), html, 'utf8');

  const resumen: ResumenEvidencia = {
    formato: FORMATO_EVIDENCIA,
    historia,
    fecha: datos.inicio.toISOString(),
    resultado: resultadoDe(datos, aprobadas, fallidas, pendientes),
    ...(datos.erroresGlobales.length > 0 ? { errores: datos.erroresGlobales.map((e) => e.mensaje.split(/\r?\n/)[0]) } : {}),
    ambiente: datos.ambiente?.nombre ?? '',
    ambienteClave: claveAmbiente,
    pruebas: { total: pruebas.length, aprobadas, fallidas, pendientes },
    detalle: pruebas.map((p) => ({
      prueba: p.titulo,
      resultado: p.estadoTexto,
      ...(p.diagnostico
        ? {
            diagnostico: p.diagnostico.resumen,
            donde: p.diagnostico.lado,
            confianza: p.diagnostico.confianza,
            causa: p.diagnostico.causa,
            solucion: p.diagnostico.solucion,
            verificar: p.diagnostico.verificar
          }
        : {}),
      ...(p.motivoPendiente ? { motivo: p.motivoPendiente } : {})
    })),
    informe: `${base}.html`,
    bytesInforme: Buffer.byteLength(html, 'utf8')
  };
  if (resumen.bytesInforme > LIMITE_AVISO_BYTES) {
    resumen.advertencias = [
      `El HTML pesa ${(resumen.bytesInforme / 1024 / 1024).toFixed(1)} MB: puede ser demasiado para adjuntarlo. Conviene correr sin velocidad lenta (los videos son más cortos).`
    ];
  }
  fs.writeFileSync(path.join(carpeta, `${base}.json`), `${JSON.stringify(resumen, null, 2)}\n`, 'utf8');
  return resumen;
};
