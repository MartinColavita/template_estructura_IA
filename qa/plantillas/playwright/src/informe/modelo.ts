/** Lo que el reporter junta de cada corrida y la plantilla dibuja. */

export interface Adjunto {
  nombre: string;
  tipo: string;
  /** Ruta relativa al index.html del informe. */
  ruta: string;
}

export interface AccionInforme {
  titulo: string;
  duracionMs: number;
  error?: string;
}

export interface PasoInforme {
  titulo: string;
  duracionMs: number;
  error?: string;
  capturas: Adjunto[];
  acciones: AccionInforme[];
}

export interface ErrorInforme {
  mensaje: string;
  fragmento: string;
  pila: string;
  ubicacion?: string;
}

/** De qué lado está el problema. */
export type Lado = 'test' | 'front' | 'back' | 'datos' | 'ambiente' | 'desconocido';

/** El diagnóstico de una prueba que falló: por reglas (siempre) o por IA (si respondió). */
export interface Diagnostico {
  origen: 'ia' | 'reglas';
  /** Solo si origen = 'ia': el modelo que lo hizo. */
  modelo?: string;
  /** Una frase: qué pasó. */
  resumen: string;
  lado: Lado;
  confianza: 'alta' | 'media' | 'baja';
  /** Por qué se cree que pasó. */
  causa: string;
  /** Cómo solucionarlo, en pasos. */
  solucion: string[];
  /** Qué mirar para confirmarlo. */
  verificar: string[];
}

/** Lo que el navegador registró durante la prueba (ver src/soporte/fixtures.ts). */
export interface RegistroNavegador {
  consola: string[];
  red: { metodo: string; url: string; estado: number | string }[];
}

export interface TestInforme {
  /** Identificador estable dentro de la corrida (t1, t2…), para cruzar con la IA. */
  id: string;
  titulo: string;
  grupo: string;
  archivo: string;
  linea: number;
  estado: 'aprobado' | 'fallido' | 'omitido' | 'pendiente';
  estadoTexto: string;
  duracionMs: number;
  inicio: Date;
  intento: number;
  errores: ErrorInforme[];
  pasos: PasoInforme[];
  capturasSueltas: Adjunto[];
  video?: Adjunto;
  traza?: Adjunto;
  anotaciones: { tipo: string; descripcion: string }[];
  /** Solo en las pendientes u omitidas: por qué no se ejecutó (la descripción de la anotación, o el
   *  comentario escrito arriba del test.fixme / test.skip en el archivo). */
  motivoPendiente?: string;
  /** Número de Tarea del tablero: el primer "#<id>" de los títulos (sin el "#"). Para mostrar. */
  tarea?: string;
  /** Todos los "#NNNNNN" de los títulos: la prueba cuenta para cada una (igual que el --grep). */
  tareas?: string[];
  /** Solo en las fallidas. */
  registro?: RegistroNavegador;
  /** Solo en las fallidas: cómo estaba la pantalla al fallar (árbol de accesibilidad de Playwright). */
  contextoPantalla?: string;
  /** Solo en las fallidas: el código del test alrededor de la línea que falló. */
  codigoTest?: string;
  diagnostico?: Diagnostico;
}

export interface DatosInforme {
  titulo: string;
  proyecto: string;
  estadoGeneral: 'passed' | 'failed' | 'timedout' | 'interrupted';
  inicio: Date;
  fin: Date;
  duracionMs: number;
  contexto: Record<string, string>;
  /** Dónde se probó: va en grande arriba del informe y en el nombre de la evidencia. */
  ambiente?: { clave: string; nombre: string; url: string };
  totalPrevistos: number;
  tests: TestInforme[];
  /** Errores que no son de una prueba: el back o el front no arrancaron, un spec no compila… */
  erroresGlobales: ErrorInforme[];
  /** Las líneas de error del log del back (solo si hubo fallos y el back corrió en local). */
  logBack?: string;
  /** Cómo salió el análisis con IA, para mostrarlo en la cabecera del diagnóstico. */
  analisisIa?: { estado: 'hecho' | 'apagado' | 'fallo'; detalle: string; duracionMs?: number };
  /** El resumen general de arriba del informe: con IA si respondió; si no, por reglas. */
  resumen?: ResumenCorrida;
}

/** El resumen general de la corrida (la tarjeta de arriba del informe). */
export interface ResumenCorrida {
  origen: 'ia' | 'reglas';
  /** Solo si origen = 'ia': el modelo que lo hizo. */
  modelo?: string;
  /** De 2 a 4 oraciones: qué se probó y cómo salió. */
  texto: string;
  /** Qué conviene hacer ahora (vacío si no hay nada pendiente). */
  proximos: string[];
  /** Por prueba (id → una frase): qué verifica, dicho para alguien que no leyó el código. Solo con IA. */
  verifica: Record<string, string>;
  /** Cómo salió el intento con IA, cuando quedó el de reglas (apagada, no respondió…). */
  nota?: string;
}
