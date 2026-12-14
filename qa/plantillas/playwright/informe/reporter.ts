import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { exec } from 'node:child_process';
import type { FullConfig, FullResult, Reporter, Suite, TestCase, TestError, TestResult, TestStep } from '@playwright/test/reporter';
import { generarHtml } from './plantilla';
import { diagnosticarPorReglas } from './diagnostico';
import { resumenPorReglas } from './resumen';
import { guardarEvidencia } from './evidencia';
import type { Adjunto, DatosInforme, ErrorInforme, EstadoPrueba, PasoInforme, PruebaInforme, RegistroNavegador } from './modelo';

/**
 * Reporter propio (M-108): un informe HTML en castellano con cada paso, su captura, el video y el error completo.
 * Cada corrida queda en resultados/informes/<fecha-hora>/index.html (no se pisan), con un acceso directo a la última
 * en resultados/informes/ultimo.html. La evidencia de una historia (npm run evidencia -- <id>) va a borrador/e2e/<id>/.
 */

interface OpcionesInforme {
  /** Carpeta base de los informes, relativa a la carpeta del config. */
  carpeta?: string;
  /** Abrir el informe en el navegador al terminar. */
  abrir?: boolean;
  /** Datos de contexto que se muestran en la cabecera. */
  contexto?: Record<string, string>;
  /** Dónde se prueba: local o externo, con la URL. */
  ambiente?: { clave: string; nombre: string; url: string };
  /** Guardar la evidencia de una historia (la pide scripts/evidencia.mjs con E2E_EVIDENCIA_HISTORIA). */
  evidencia?: { historia: string; carpeta?: string };
}

const SIN_COLOR = /\u001b\[[0-9;]*m/g;
const limpiar = (texto: string | undefined): string => (texto ?? '').replace(SIN_COLOR, '');

/** Las acciones de Playwright, traducidas para el informe. */
const TRADUCCIONES: [RegExp, string][] = [
  [/^Navigate to /i, 'Navegar a '],
  [/^Navigate$/i, 'Navegar a la pantalla'],
  [/^Click\b ?/i, 'Clic en '],
  [/^Double click\b ?/i, 'Doble clic en '],
  [/^Fill\b ?/i, 'Completar '],
  [/^Press\b ?/i, 'Presionar '],
  [/^Type\b ?/i, 'Escribir '],
  [/^Check\b ?/i, 'Marcar '],
  [/^Uncheck\b ?/i, 'Desmarcar '],
  [/^Select option /i, 'Elegir opción '],
  [/^Hover\b ?/i, 'Pasar el cursor sobre '],
  [/^Expect /i, 'Verificar '],
  [/^Wait for /i, 'Esperar '],
  [/^Go back/i, 'Volver atrás']
];

/** Los matchers de expect, en castellano. */
const MATCHERS: Record<string, string> = {
  toBeVisible: 'que sea visible',
  toBeHidden: 'que no se vea',
  toBeEnabled: 'que esté habilitado',
  toBeDisabled: 'que esté deshabilitado',
  toBeChecked: 'que esté marcado',
  toHaveText: 'el texto exacto',
  toContainText: 'que contenga el texto',
  toHaveValue: 'el valor del campo',
  toHaveAttribute: 'el atributo',
  toHaveCount: 'la cantidad de elementos',
  toHaveURL: 'la dirección de la página',
  toHaveTitle: 'el título de la página',
  toHaveClass: 'la clase'
};

const traducir = (titulo: string): string => {
  const matcher = /^Expect "(\w+)"(.*)$/i.exec(titulo);
  if (matcher) return `Verificar ${MATCHERS[matcher[1]] ?? matcher[1]}${matcher[2]}`;
  for (const [patron, reemplazo] of TRADUCCIONES) {
    if (patron.test(titulo)) return titulo.replace(patron, reemplazo);
  }
  return titulo;
};

/** Acciones internas que no aportan al lector (la captura del propio paso, adjuntos). */
const esRuido = (paso: TestStep): boolean => paso.category === 'attach' || paso.category === 'fixture' || /screenshot/i.test(paso.title);

const ESTADOS: Record<TestResult['status'], string> = {
  passed: 'Aprobado',
  failed: 'Falló',
  timedOut: 'Tiempo agotado',
  skipped: 'Omitido',
  interrupted: 'Interrumpido'
};

const estadoVisual = (estado: TestResult['status']): EstadoPrueba => {
  if (estado === 'passed') return 'aprobado';
  if (estado === 'skipped') return 'omitido';
  return 'fallido';
};

/** Números de historia de la traza («Historia #7 · …») en el título o en el describe. */
const historiasDe = (titulo: string): string[] => [...new Set([...titulo.matchAll(/Historia #(\d+)\b/g)].map((m) => m[1]))];

export default class InformeReporter implements Reporter {
  private readonly opciones: OpcionesInforme;
  private carpetaCorrida = '';
  private carpetaAdjuntos = '';
  private inicio = new Date();
  private config?: FullConfig;
  private suite?: Suite;
  private readonly pruebas: PruebaInforme[] = [];
  /** Posición de cada prueba en `pruebas`, para que un reintento reemplace al intento anterior. */
  private readonly posicionPorPrueba = new Map<string, number>();
  /** Errores que no son de una prueba (un servidor que no arrancó, un spec que no compila…). */
  private readonly erroresGlobales: ErrorInforme[] = [];
  private contadorAdjuntos = 0;
  private raiz = process.cwd();
  /** Con --list no se ejecuta nada: no hay informe que armar. */
  private readonly soloListado = process.argv.includes('--list');

  constructor(opciones: OpcionesInforme = {}) {
    this.opciones = opciones;
  }

  printsToStdio(): boolean {
    return false;
  }

  onConfigure(config: FullConfig): void {
    this.config = config;
    this.raiz = config.configFile ? path.dirname(config.configFile) : process.cwd();
  }

  onBegin(config: FullConfig, suite: Suite): void {
    this.config = config;
    this.suite = suite;
    if (this.soloListado) return;
    this.prepararCarpeta();
  }

  onError(error: TestError): void {
    if (this.soloListado) return;
    this.erroresGlobales.push(convertirError(error));
  }

  /** Crea la carpeta de esta corrida (una sola vez). No pisa otra corrida del mismo segundo. */
  private prepararCarpeta(): void {
    if (this.carpetaCorrida) return;
    this.inicio = new Date();
    const base = path.resolve(this.raiz, this.opciones.carpeta ?? 'resultados/informes');
    let carpeta = path.join(base, sello(this.inicio));
    // Dos corridas en el mismo segundo: la segunda lleva una letra pegada a la hora, y ordena después.
    for (let n = 0; fs.existsSync(carpeta); n += 1) carpeta = path.join(base, `${sello(this.inicio)}${String.fromCharCode(98 + n)}`);
    this.carpetaCorrida = carpeta;
    this.carpetaAdjuntos = path.join(carpeta, 'adjuntos');
    fs.mkdirSync(this.carpetaAdjuntos, { recursive: true });
  }

  onTestEnd(test: TestCase, result: TestResult): void {
    if (this.soloListado) return;
    this.prepararCarpeta();
    const adjuntos = result.attachments.map((adjunto) => this.copiarAdjunto(adjunto)).filter((a): a is Adjunto => a !== null);
    const usados = new Set<string>();
    const pasos = this.armarPasos(result.steps, adjuntos, usados);

    const video = adjuntos.find((a) => a.tipo.startsWith('video/'));
    const traza = adjuntos.find((a) => a.nombre === 'trace');
    const capturasSueltas = adjuntos.filter((a) => a.tipo.startsWith('image/') && !usados.has(a.ruta));

    const pendiente = result.status === 'skipped' && test.annotations.some((a) => a.type === 'fixme');
    const motivoPendiente =
      result.status === 'skipped'
        ? test.annotations.find((a) => (a.type === 'fixme' || a.type === 'skip') && a.description)?.description ||
          comentarioArriba(test.location.file, test.location.line)
        : undefined;

    const titulo = test.titlePath().join(' ');
    const posicionPrevia = this.posicionPorPrueba.get(test.id);
    const inestable = posicionPrevia !== undefined && result.status === 'passed';

    const informe: PruebaInforme = {
      id: posicionPrevia !== undefined ? this.pruebas[posicionPrevia].id : `p${this.pruebas.length + 1}`,
      titulo: test.title,
      grupo: test.titlePath().slice(3, -1).join(' › '),
      archivo: path.relative(this.raiz, test.location.file).replace(/\\/g, '/'),
      linea: test.location.line,
      estado: pendiente ? 'pendiente' : estadoVisual(result.status),
      estadoTexto: pendiente ? 'Pendiente' : inestable ? `Aprobado en el intento ${result.retry + 1} (inestable)` : ESTADOS[result.status],
      duracionMs: result.duration,
      inicio: result.startTime,
      intento: result.retry + 1,
      errores: result.errors.map(convertirError),
      pasos,
      capturasSueltas,
      video,
      traza,
      historias: historiasDe(titulo),
      etiquetas: [...test.tags],
      ...(motivoPendiente ? { motivoPendiente } : {})
    };

    if (estadoVisual(result.status) === 'fallido') {
      const registro = this.leerAdjunto(adjuntos, 'registro-navegador');
      if (registro) {
        try {
          informe.registro = JSON.parse(registro) as RegistroNavegador;
        } catch {
          // Registro ilegible: el diagnóstico sigue sin él.
        }
      }
      informe.contextoPantalla = this.leerAdjunto(adjuntos, 'error-context');
      const ubicacion = result.errors[0]?.location;
      informe.codigoTest = ubicacion ? codigoAlrededor(ubicacion.file, ubicacion.line) : codigoAlrededor(test.location.file, test.location.line);
      informe.diagnostico = diagnosticarPorReglas(informe);
    }

    if (posicionPrevia !== undefined) {
      this.pruebas[posicionPrevia] = informe;
    } else {
      this.posicionPorPrueba.set(test.id, this.pruebas.length);
      this.pruebas.push(informe);
    }
  }

  async onEnd(resultado: FullResult): Promise<void> {
    if (this.soloListado) return;
    this.prepararCarpeta();
    const fin = new Date();
    const datos: DatosInforme = {
      titulo: 'Informe de pruebas de punta a punta',
      proyecto: process.env.E2E_PROYECTO?.trim() || 'Aplicación',
      estadoGeneral: resultado.status,
      inicio: this.inicio,
      fin,
      duracionMs: fin.getTime() - this.inicio.getTime(),
      contexto: {
        ...this.opciones.contexto,
        Playwright: this.config?.version ?? '',
        Node: process.version,
        Equipo: `${os.hostname()} (${os.type()} ${os.release()})`
      },
      ambiente: this.opciones.ambiente,
      totalPlanificados: this.suite?.allTests().length ?? 0,
      pruebas: this.pruebas,
      erroresGlobales: this.erroresGlobales
    };
    datos.resumen = resumenPorReglas(datos);

    const archivo = path.join(this.carpetaCorrida, 'index.html');
    fs.writeFileSync(archivo, generarHtml(datos), 'utf8');

    const ultimo = path.join(path.dirname(this.carpetaCorrida), 'ultimo.html');
    const relativo = `${path.basename(this.carpetaCorrida)}/index.html`;
    fs.writeFileSync(ultimo, `<!doctype html><meta charset="utf-8"><meta http-equiv="refresh" content="0; url=${relativo}"><a href="${relativo}">Abrir el último informe</a>`, 'utf8');

    console.log(`\n  Informe: ${archivo}\n`);

    const historia = this.opciones.evidencia?.historia;
    if (historia) {
      const carpetaBorrador = this.opciones.evidencia?.carpeta
        ? path.resolve(this.raiz, this.opciones.evidencia.carpeta)
        : path.resolve(this.raiz, '..', '..', 'borrador', 'e2e');
      const resumen = guardarEvidencia(datos, historia, carpetaBorrador, this.carpetaCorrida, path.basename(this.carpetaCorrida));
      if (resumen) {
        console.log(`  Evidencia de la Historia #${historia} (${resumen.resultado}): ${path.join(carpetaBorrador, historia, resumen.informe)}\n`);
      } else {
        console.log(`  No hubo pruebas de la Historia #${historia}: no se guardó evidencia. ¿La traza lleva "Historia #${historia}"?\n`);
      }
    }

    if (this.opciones.abrir && resultado.status !== 'interrupted') abrirEnNavegador(archivo);
  }

  /** Un adjunto ya copiado al informe: su contenido de texto. */
  private leerAdjunto(adjuntos: Adjunto[], nombre: string): string | undefined {
    const adjunto = adjuntos.find((a) => a.nombre === nombre);
    if (!adjunto) return undefined;
    try {
      return fs.readFileSync(path.join(this.carpetaCorrida, adjunto.ruta), 'utf8');
    } catch {
      return undefined;
    }
  }

  /** Copia un adjunto a la carpeta del informe y devuelve su ruta relativa. */
  private copiarAdjunto(adjunto: TestResult['attachments'][number]): Adjunto | null {
    const extension = extensionDe(adjunto.contentType, adjunto.path);
    this.contadorAdjuntos += 1;
    const nombreArchivo = `${String(this.contadorAdjuntos).padStart(4, '0')}${extension}`;
    const destino = path.join(this.carpetaAdjuntos, nombreArchivo);
    try {
      if (adjunto.path && fs.existsSync(adjunto.path)) fs.copyFileSync(adjunto.path, destino);
      else if (adjunto.body) fs.writeFileSync(destino, adjunto.body);
      else return null;
    } catch {
      return null;
    }
    return { nombre: adjunto.name, tipo: adjunto.contentType, ruta: `adjuntos/${nombreArchivo}` };
  }

  /** Los pasos de la prueba: los «Paso N» del fixture, con sus acciones adentro y su captura. */
  private armarPasos(pasos: TestStep[], adjuntos: Adjunto[], usados: Set<string>): PasoInforme[] {
    const salida: PasoInforme[] = [];
    const recorrer = (lista: TestStep[]): void => {
      for (const paso of lista) {
        if (paso.category === 'test.step' && /^Paso \d+:/.test(paso.title)) {
          const capturas = adjuntos.filter((a) => a.tipo.startsWith('image/') && a.nombre.endsWith(`| ${paso.title}`));
          capturas.forEach((c) => usados.add(c.ruta));
          salida.push({
            titulo: paso.title,
            duracionMs: paso.duration,
            error: paso.error ? limpiar(paso.error.message).split('\n')[0] : undefined,
            capturas,
            acciones: aplanarAcciones(paso.steps)
          });
        } else {
          recorrer(paso.steps);
        }
      }
    };
    recorrer(pasos);
    return salida;
  }
}

/** Las acciones de Playwright dentro de un paso, en una lista plana y legible. */
const aplanarAcciones = (pasos: TestStep[]): PasoInforme['acciones'] => {
  const acciones: PasoInforme['acciones'] = [];
  const recorrer = (lista: TestStep[]): void => {
    for (const paso of lista) {
      if (esRuido(paso)) continue;
      if (paso.category === 'pw:api' || paso.category === 'expect') {
        acciones.push({
          titulo: traducir(paso.title),
          duracionMs: paso.duration,
          error: paso.error ? limpiar(paso.error.message).split('\n')[0] : undefined
        });
      }
      recorrer(paso.steps);
    }
  };
  recorrer(pasos);
  return acciones;
};

/**
 * Por qué quedó pendiente una prueba declarada con `test.fixme(` o `test.skip(` en su propia línea: el comentario
 * de línea pegado justo arriba. Solo eso: un encabezado de sección o un separador no cuentan como motivo.
 */
const comentarioArriba = (archivo: string, linea: number): string | undefined => {
  try {
    const lineas = fs.readFileSync(archivo, 'utf8').split(/\r?\n/);
    if (!/\.(fixme|skip)\s*\(/.test(lineas[linea - 1] ?? '')) return undefined;
    const partes: string[] = [];
    for (let i = linea - 2; i >= 0; i -= 1) {
      const texto = lineas[i].trim();
      if (!texto.startsWith('//')) break;
      const contenido = texto.replace(/^\/\/+/, '').trim();
      if (/^(eslint|prettier|@ts-|istanbul|#region|#endregion)/i.test(contenido)) continue;
      if (/^[-=_*#]{3,}/.test(contenido) || !/[A-Za-zÁÉÍÓÚÑáéíóúñ0-9]/.test(contenido)) break;
      partes.unshift(contenido.trim());
    }
    const motivo = partes.filter(Boolean).join(' ').replace(/\s+/g, ' ').trim();
    return motivo || undefined;
  } catch {
    return undefined;
  }
};

/** El código de la prueba alrededor de la línea que falló, numerado. */
const codigoAlrededor = (archivo: string, linea: number): string | undefined => {
  try {
    const lineas = fs.readFileSync(archivo, 'utf8').split(/\r?\n/);
    const desde = Math.max(0, linea - 15);
    const hasta = Math.min(lineas.length, linea + 5);
    return lineas
      .slice(desde, hasta)
      .map((texto, i) => `${desde + i + 1 === linea ? '>' : ' '} ${String(desde + i + 1).padStart(3)} | ${texto}`)
      .join('\n');
  } catch {
    return undefined;
  }
};

const convertirError = (error: TestError): ErrorInforme => ({
  mensaje: limpiar(error.message),
  fragmento: limpiar(error.snippet),
  pila: limpiar(error.stack),
  ubicacion: error.location ? `${error.location.file.replace(/\\/g, '/')}:${error.location.line}` : undefined
});

const extensionDe = (tipo: string, ruta?: string): string => {
  if (ruta) {
    const ext = path.extname(ruta);
    if (ext) return ext;
  }
  if (tipo === 'image/png') return '.png';
  if (tipo === 'image/jpeg') return '.jpg';
  if (tipo === 'video/webm') return '.webm';
  if (tipo === 'application/zip') return '.zip';
  if (tipo === 'application/json') return '.json';
  if (tipo.startsWith('text/')) return '.txt';
  return '.bin';
};

const dosDigitos = (n: number): string => String(n).padStart(2, '0');

const sello = (fecha: Date): string =>
  `${fecha.getFullYear()}-${dosDigitos(fecha.getMonth() + 1)}-${dosDigitos(fecha.getDate())}_` +
  `${dosDigitos(fecha.getHours())}-${dosDigitos(fecha.getMinutes())}-${dosDigitos(fecha.getSeconds())}`;

const abrirEnNavegador = (archivo: string): void => {
  const comando =
    process.platform === 'win32' ? `start "" "${archivo}"` : process.platform === 'darwin' ? `open "${archivo}"` : `xdg-open "${archivo}"`;
  exec(comando, () => undefined);
};
