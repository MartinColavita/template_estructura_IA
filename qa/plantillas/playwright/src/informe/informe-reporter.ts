import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { exec } from 'node:child_process';
import type {
  FullConfig,
  FullResult,
  Reporter,
  Suite,
  TestCase,
  TestError,
  TestResult,
  TestStep
} from '@playwright/test/reporter';
import { generarHtml } from './plantilla';
import { diagnosticarPorReglas } from './diagnostico-reglas';
import { diagnosticarConIa, etiquetaMotor, resumirConIa } from './diagnostico-ia';
import { resumenPorReglas } from './resumen';
import { guardarEvidencia } from './evidencia';
import type { Adjunto, DatosInforme, ErrorInforme, PasoInforme, RegistroNavegador, ResumenCorrida, TestInforme } from './modelo';

/**
 * Reporter propio: arma un informe HTML en castellano, con cada paso del test,
 * su captura de pantalla, el video y el error completo si algo falló.
 *
 * Deja cada corrida en resultados/informes/<fecha-hora>/index.html (no se pisan)
 * y un acceso directo a la última en resultados/informes/ultimo.html.
 */

interface OpcionesInforme {
  /** Carpeta base de los informes. */
  carpeta?: string;
  /** Abrir el informe en el navegador al terminar. */
  abrir?: boolean;
  /** Datos de contexto que se muestran en la cabecera (ambiente, URL, navegador…). */
  contexto?: Record<string, string>;
  /** Nombre de la aplicación: se muestra arriba del informe (E2E_NOMBRE_APP). */
  proyecto?: string;
  /** Una frase sobre la aplicación, para el contexto de la IA (E2E_DESCRIPCION_APP). */
  descripcionApp?: string;
  /** Dónde se prueba (local, desa…): se muestra en grande arriba del informe. */
  ambiente?: { clave: string; nombre: string; url: string };
  /** Análisis con IA de las pruebas que fallan. Sin esto, solo diagnóstico por reglas. */
  ia?: { motor: 'claude' | 'gemini' | 'no'; modelo?: string; timeoutMs: number };
  /** Resumen general con la misma IA (false con E2E_IA_RESUMEN=0). Sin IA queda el resumen por reglas. */
  resumenIa?: boolean;
  /** Log del back local, para sumar sus errores al diagnóstico. */
  logBack?: string;
  /** Guardar la evidencia de una Tarea (lo prende scripts/evidencia.mjs con E2E_EVIDENCIA_TAREA). */
  evidencia?: { tarea: string; carpeta: string };
}

const SIN_COLOR = /\u001b\[[0-9;]*m/g;
const limpiar = (texto: string | undefined): string => (texto ?? '').replace(SIN_COLOR, '');

/** Las acciones de Playwright, traducidas para el informe. */
const TRADUCCIONES: [RegExp, string][] = [
  [/^Navigate to /i, 'Navegar a '],
  [/^Navigate$/i, 'Navegar a la pantalla'],
  // En Playwright 1.64 algunos títulos vienen solos ("Click") y otros con detalle ("Fill \"x\"").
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
const esRuido = (paso: TestStep): boolean =>
  paso.category === 'attach' || paso.category === 'fixture' || /screenshot/i.test(paso.title);

const ESTADOS: Record<TestResult['status'], string> = {
  passed: 'Aprobado',
  failed: 'Falló',
  timedOut: 'Tiempo agotado',
  skipped: 'Omitido',
  interrupted: 'Interrumpido'
};

export default class InformeReporter implements Reporter {
  private readonly opciones: OpcionesInforme;
  private carpetaCorrida = '';
  private carpetaAdjuntos = '';
  private inicio = new Date();
  private config?: FullConfig;
  private suite?: Suite;
  private readonly tests: TestInforme[] = [];
  /** Posición de cada test en `tests`, para que un reintento reemplace al intento anterior. */
  private readonly posicionPorTest = new Map<string, number>();
  /** Errores que no son de un test (arranque del back o del front, un spec que no compila…). */
  private readonly erroresGlobales: ErrorInforme[] = [];
  private contadorAdjuntos = 0;
  private raiz = process.cwd();
  /** Hasta dónde llegaba el log del back al empezar: solo se leen las líneas de esta corrida. */
  private offsetLogBack = 0;
  /** Con --list no se ejecuta nada: no hay informe que armar. */
  private readonly soloListado = process.argv.includes('--list');
  /** En el modo interactivo (--ui) cada corrida es corta: no se abre el informe ni se llama a la IA. */
  private readonly modoUi = process.argv.includes('--ui');

  constructor(opciones: OpcionesInforme = {}) {
    this.opciones = opciones;
  }

  printsToStdio(): boolean {
    return false;
  }

  /** Llega antes que todo, incluso si después el back o el front no arrancan. */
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
    if (this.config?.configFile) this.raiz = path.dirname(this.config.configFile);
    this.inicio = new Date();
    const base = path.resolve(this.raiz, this.opciones.carpeta ?? 'resultados/informes');
    let carpeta = path.join(base, sello(this.inicio));
    // Dos corridas en el mismo segundo: la segunda lleva una letra pegada a la hora (…_12-57-16b), que
    // ordena DESPUÉS que la primera (…_12-57-16_…), así "la de nombre más alto" sigue siendo la más nueva.
    for (let n = 0; fs.existsSync(carpeta); n += 1) carpeta = path.join(base, `${sello(this.inicio)}${String.fromCharCode(98 + n)}`);
    this.carpetaCorrida = carpeta;
    this.carpetaAdjuntos = path.join(carpeta, 'adjuntos');
    fs.mkdirSync(this.carpetaAdjuntos, { recursive: true });
    try {
      this.offsetLogBack = this.opciones.logBack && fs.existsSync(this.opciones.logBack) ? fs.statSync(this.opciones.logBack).size : 0;
    } catch {
      this.offsetLogBack = 0;
    }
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

    const anotaciones = test.annotations.map((a) => ({ tipo: a.type, descripcion: a.description ?? '' }));
    const pendiente = result.status === 'skipped' && anotaciones.some((a) => a.tipo === 'fixme');
    // Por qué no se ejecutó: la descripción de la anotación, o el comentario `//` escrito justo arriba
    // del test.fixme / test.skip (ver comentarioArriba). Si no hay ninguno, queda sin motivo.
    const motivoPendiente =
      result.status === 'skipped'
        ? anotaciones.find((a) => (a.tipo === 'fixme' || a.tipo === 'skip') && a.descripcion)?.descripcion ||
          comentarioArriba(test.location.file, test.location.line)
        : undefined;

    const fallido = estadoVisual(result.status) === 'fallido';
    const errores = result.errors.map(convertirError);

    // Un reintento reemplaza al intento anterior del mismo test. Si pasó después de fallar, es inestable.
    const posicionPrevia = this.posicionPorTest.get(test.id);
    const inestable = posicionPrevia !== undefined && result.status === 'passed';

    const informe: TestInforme = {
      id: posicionPrevia !== undefined ? this.tests[posicionPrevia].id : `t${this.tests.length + 1}`,
      titulo: test.title,
      grupo: test.titlePath().slice(3, -1).join(' › '),
      archivo: path.relative(this.raiz, test.location.file).replace(/\\/g, '/'),
      linea: test.location.line,
      estado: pendiente ? 'pendiente' : estadoVisual(result.status),
      estadoTexto: pendiente ? 'Pendiente' : inestable ? `Aprobado en el intento ${result.retry + 1} (inestable)` : ESTADOS[result.status],
      duracionMs: result.duration,
      inicio: result.startTime,
      intento: result.retry + 1,
      errores,
      pasos,
      capturasSueltas,
      video,
      traza,
      anotaciones,
      ...(motivoPendiente ? { motivoPendiente } : {}),
      tarea: test.titlePath().join(' ').match(/#(\d{1,7})\b/)?.[1],
      // Todos los números de los títulos: la prueba cuenta para cada Tarea, igual que el --grep de la evidencia.
      tareas: [...new Set([...test.titlePath().join(' ').matchAll(/#(\d{1,7})\b/g)].map((m) => m[1]))]
    };

    if (fallido) {
      const registro = this.leerAdjunto(adjuntos, 'registro-navegador');
      if (registro) {
        try {
          informe.registro = JSON.parse(registro) as RegistroNavegador;
        } catch {
          // Registro ilegible: el diagnóstico sigue sin él.
        }
      }
      informe.contextoPantalla = this.leerAdjunto(adjuntos, 'error-context');
      // El código del archivo donde ocurrió el error (puede ser una página de src/paginas/, no el spec).
      const ubicacion = result.errors[0]?.location;
      informe.codigoTest = ubicacion
        ? codigoAlrededor(ubicacion.file, ubicacion.line)
        : codigoAlrededor(test.location.file, test.location.line);
    }

    if (posicionPrevia !== undefined) {
      this.tests[posicionPrevia] = informe;
    } else {
      this.posicionPorTest.set(test.id, this.tests.length);
      this.tests.push(informe);
    }
  }

  async onEnd(resultado: FullResult): Promise<void> {
    if (this.soloListado) return;
    // Si la corrida no llegó a empezar (el back no arrancó, un spec no compila), igual hay informe.
    this.prepararCarpeta();
    const fin = new Date();
    const datos: DatosInforme = {
      titulo: 'Informe de pruebas de punta a punta',
      proyecto: this.opciones.proyecto || 'Aplicación',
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
      totalPrevistos: this.suite?.allTests().length ?? 0,
      tests: this.tests,
      erroresGlobales: this.erroresGlobales
    };

    // Cortada a mano (Ctrl+C) o en el modo interactivo: no se gasta tiempo en la IA.
    // El diagnóstico y el resumen van en paralelo: con IA, la espera es la de la llamada más larga.
    const conIa = resultado.status !== 'interrupted' && !this.modoUi;
    const [, resumenIa] = await Promise.all([this.diagnosticar(datos, conIa), this.resumir(datos, conIa)]);
    // Sin IA (o si no respondió), el resumen por reglas, armado con los diagnósticos ya definitivos.
    datos.resumen = resumenIa.resumen ?? { ...resumenPorReglas(datos), ...(resumenIa.nota ? { nota: resumenIa.nota } : {}) };

    const archivo = path.join(this.carpetaCorrida, 'index.html');
    fs.writeFileSync(archivo, generarHtml(datos), 'utf8');

    const ultimo = path.join(path.dirname(this.carpetaCorrida), 'ultimo.html');
    const relativo = `${path.basename(this.carpetaCorrida)}/index.html`;
    fs.writeFileSync(
      ultimo,
      `<!doctype html><meta charset="utf-8"><meta http-equiv="refresh" content="0; url=${relativo}"><a href="${relativo}">Abrir el último informe</a>`,
      'utf8'
    );

    console.log(`\n  Informe: ${archivo}\n`);

    // Evidencia de una Tarea (npm run evidencia -- <tarea>): HTML autocontenido + JSON para el orquestador.
    const tarea = this.opciones.evidencia?.tarea;
    if (tarea && !this.modoUi) {
      const resumen = guardarEvidencia(
        datos,
        tarea,
        path.resolve(this.raiz, this.opciones.evidencia?.carpeta ?? 'evidencias'),
        this.carpetaCorrida,
        path.basename(this.carpetaCorrida)
      );
      if (resumen) {
        console.log(
          `  Evidencia de la Tarea #${tarea} (${resumen.resultado}): evidencias/${tarea}/${resumen.informe}` +
            ` (${(resumen.bytesInforme / 1024 / 1024).toFixed(1)} MB)\n`
        );
      } else {
        console.log(`  No hubo pruebas de la Tarea #${tarea}: no se guardó evidencia. ¿El describe lleva "#${tarea}"?\n`);
      }
    }

    // No se abre en el modo interactivo ni si la corrida se cortó a mano (Ctrl+C).
    if (this.opciones.abrir && !this.modoUi && resultado.status !== 'interrupted') abrirEnNavegador(archivo);
  }

  /** Diagnóstico de las fallidas: primero por reglas (siempre), después con IA si está prendida. */
  private async diagnosticar(datos: DatosInforme, conIa: boolean): Promise<void> {
    const fallidos = datos.tests.filter((t) => t.estado === 'fallido' && t.estadoTexto !== 'Interrumpido');
    if (fallidos.length === 0) return;

    for (const t of fallidos) t.diagnostico = diagnosticarPorReglas(t);
    datos.logBack = leerErroresDelLog(this.opciones.logBack, this.offsetLogBack);

    const ia = this.opciones.ia;
    if (!ia || ia.motor === 'no' || !conIa) {
      datos.analisisIa = {
        estado: 'apagado',
        detalle: !conIa
          ? 'Sin análisis con IA (corrida interrumpida o modo interactivo): diagnóstico por reglas.'
          : 'Análisis con IA apagado (E2E_IA=no, o un ambiente distinto de local): diagnóstico por reglas.'
      };
      return;
    }

    const opcionesIa = {
      motor: ia.motor,
      modelo: ia.modelo,
      timeoutMs: ia.timeoutMs,
      descripcionApp: this.opciones.descripcionApp,
      ambienteClave: datos.ambiente?.clave
    };
    const etiqueta = etiquetaMotor(opcionesIa);
    console.log(`\n  Analizando con ${etiqueta} ${fallidos.length === 1 ? 'la prueba que falló' : `las ${fallidos.length} pruebas que fallaron`}...`);
    try {
      const resultado = await diagnosticarConIa(fallidos, datos.logBack, datos.contexto, opcionesIa);
      for (const t of fallidos) {
        const d = resultado.diagnosticos.get(t.id);
        if (d) t.diagnostico = d;
      }
      datos.analisisIa = {
        estado: 'hecho',
        detalle: `Analizado por ${etiqueta} en ${(resultado.duracionMs / 1000).toFixed(1).replace('.', ',')} s.`,
        duracionMs: resultado.duracionMs
      };
      console.log(`  Listo en ${(resultado.duracionMs / 1000).toFixed(1)} s.`);
    } catch (error) {
      const motivo = error instanceof Error ? error.message : String(error);
      datos.analisisIa = { estado: 'fallo', detalle: `${etiqueta} no pudo analizar (${motivo}): queda el diagnóstico por reglas.` };
      console.log(`  ${etiqueta} no pudo analizar (${motivo}). Queda el diagnóstico por reglas.`);
    }
  }

  /** El resumen general con IA. Devuelve el resumen, o por qué no se hizo (queda el de reglas). */
  private async resumir(datos: DatosInforme, conIa: boolean): Promise<{ resumen?: ResumenCorrida; nota?: string }> {
    if (datos.tests.length === 0) return {};
    const ia = this.opciones.ia;
    if (!ia || ia.motor === 'no') return { nota: 'Resumen automático, sin IA: la IA está apagada (E2E_IA=no, o un ambiente distinto de local).' };
    if (!conIa) return { nota: 'Resumen automático, sin IA: corrida interrumpida o modo interactivo.' };
    // Cortada por tiempo (o cualquier fin anormal): el resumen por reglas lo dice igual que el veredicto.
    if (datos.estadoGeneral !== 'passed' && datos.estadoGeneral !== 'failed') {
      return { nota: 'Resumen automático, sin IA: la corrida no terminó normalmente.' };
    }
    if (this.opciones.resumenIa === false) return { nota: 'Resumen automático, sin IA (E2E_IA_RESUMEN=0).' };

    const opcionesIa = {
      motor: ia.motor,
      modelo: ia.modelo,
      timeoutMs: ia.timeoutMs,
      descripcionApp: this.opciones.descripcionApp,
      ambienteClave: datos.ambiente?.clave
    };
    const etiqueta = etiquetaMotor(opcionesIa);
    console.log(`\n  Resumiendo la corrida con ${etiqueta}...`);
    try {
      const { duracionMs, ...resumen } = await resumirConIa(datos, opcionesIa);
      const segundos = (duracionMs / 1000).toFixed(1);
      console.log(`  Resumen listo en ${segundos} s.`);
      return { resumen: { ...resumen, nota: `Escrito por ${etiqueta} en ${segundos.replace('.', ',')} s.` } };
    } catch (error) {
      const motivo = error instanceof Error ? error.message : String(error);
      console.log(`  ${etiqueta} no pudo resumir (${motivo}). Queda el resumen automático.`);
      return { nota: `Resumen automático, sin IA: ${etiqueta} no pudo resumir (${motivo}).` };
    }
  }

  /** El contenido de texto de un adjunto ya copiado al informe. */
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

  /** Los pasos del test: los "Paso N" del fixture, con sus acciones adentro y su captura. */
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
 * Por qué quedó pendiente un test declarado con `test.fixme(` o `test.skip(` en su propia línea: el
 * comentario de línea (`// …`) pegado justo arriba, en una sola línea. Solo eso, a propósito: un
 * JSDoc o un comentario arriba de un describe hablan de otra cosa, y un `test.skip(cond)` dentro del
 * test o una prueba saltada por otra que falló no tienen un motivo escrito ahí. Se descartan los
 * separadores (`// ----`), las directivas de herramientas (`// eslint-…`, `// @ts-…`) y la traza de la Historia
 * (`// Historia #<id> · Escenario: …`), que no es un motivo.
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
      // La traza de la Historia (`// Historia #<id> · Escenario: <título>`, la que lee bin/cobertura-e2e.py) es del
      // Escenario, no el motivo de la pendiente: se salta.
      if (/^Historia\s*#\d+\s*[·|-]\s*Escenario\s*:/i.test(contenido)) continue;
      // Un separador o encabezado de sección (`// ----`, `// ==== Casos de error`) corta: es de otra cosa.
      if (/^[-=_*#]{3,}/.test(contenido) || !/[A-Za-zÁÉÍÓÚÑáéíóúñ0-9]/.test(contenido)) break;
      partes.unshift(contenido.replace(/^⚠\s*/, '').trim());
    }
    const motivo = partes.filter(Boolean).join(' ').replace(/\s+/g, ' ').trim();
    return motivo || undefined;
  } catch {
    return undefined;
  }
};

/** El código del test alrededor de la línea que falló, numerado. */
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

/** Las líneas de error del log del back escritas durante esta corrida (las últimas 40). */
const leerErroresDelLog = (archivo: string | undefined, desdeByte: number): string | undefined => {
  if (!archivo || !fs.existsSync(archivo)) return undefined;
  try {
    const contenido = fs.readFileSync(archivo);
    // Si el log es más chico que al empezar, el back se reinició durante la corrida: se lee entero.
    const nuevo = contenido.length >= desdeByte ? contenido.subarray(desdeByte) : contenido;
    const lineas = nuevo
      .toString('utf8')
      .replace(SIN_COLOR, '')
      .split(/\r?\n/)
      .filter((l) => /\b(ERROR|SEVERE)\b|Exception|Caused by|^\s+at\s+\S+\(/.test(l));
    return lineas.length > 0 ? lineas.slice(-40).join('\n') : undefined;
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

const estadoVisual = (estado: TestResult['status']): TestInforme['estado'] => {
  if (estado === 'passed') return 'aprobado';
  if (estado === 'skipped') return 'omitido';
  return 'fallido';
};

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
  if (tipo === 'text/markdown') return '.md';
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
