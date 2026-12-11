/** Lo que el reporter junta de cada corrida y la plantilla dibuja. Sin datos de ninguna aplicación real. */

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

/** El diagnóstico de una prueba que falló (fase 1: solo por reglas, ver diagnostico.ts). */
export interface Diagnostico {
  origen: 'reglas';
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

/** Lo que el navegador registró durante la prueba (ver soporte/fixtures.ts). */
export interface RegistroNavegador {
  consola: string[];
  red: { metodo: string; url: string; estado: number | string }[];
}

export type EstadoPrueba = 'aprobado' | 'fallido' | 'omitido' | 'pendiente';

export interface PruebaInforme {
  /** Identificador estable dentro de la corrida (p1, p2…). */
  id: string;
  titulo: string;
  grupo: string;
  archivo: string;
  linea: number;
  estado: EstadoPrueba;
  estadoTexto: string;
  duracionMs: number;
  inicio: Date;
  intento: number;
  errores: ErrorInforme[];
  pasos: PasoInforme[];
  capturasSueltas: Adjunto[];
  video?: Adjunto;
  traza?: Adjunto;
  /** Números de Historia de la traza `Historia #<id> · Escenario: …` (en el título o en el describe). */
  historias: string[];
  /** Etiquetas de la prueba (por ejemplo `@tarea-<id>`, opcional). */
  etiquetas: string[];
  /** Solo en las pendientes u omitidas: por qué no se ejecutó (el comentario escrito arriba del test.fixme). */
  motivoPendiente?: string;
  /** Solo en las fallidas. */
  registro?: RegistroNavegador;
  contextoPantalla?: string;
  codigoTest?: string;
  diagnostico?: Diagnostico;
}

export interface ResumenCorrida {
  /** De 1 a 4 oraciones: qué se probó y cómo salió. */
  texto: string;
  /** Qué conviene hacer ahora (vacío si no hay nada pendiente). */
  proximos: string[];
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
  totalPlanificados: number;
  pruebas: PruebaInforme[];
  /** Errores que no son de una prueba: un servidor no arrancó, un spec no compila… */
  erroresGlobales: ErrorInforme[];
  resumen?: ResumenCorrida;
}
