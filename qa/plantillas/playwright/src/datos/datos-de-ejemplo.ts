/**
 * Datos de prueba de EJEMPLO. Son FICTICIOS: no son de ninguna persona real y no salen de ningún ambiente.
 * Coinciden, a propósito, con las filas de molde de la ficha de datos de prueba del Cerebro
 * (`cerebro-digital/<modulo>/arquitectura/datos-de-prueba.md`: CLI-001, CLI-002, CLI-099, RES-001, CB-001), para que
 * `python bin/verificar-datos-de-prueba.py` dé OK en un proyecto recién armado. Se reemplazan por los de la aplicación
 * (los de las Notas para QA de la Historia, o los que el back carga en el ambiente de prueba) y se actualizan junto con
 * la ficha: la ficha manda, porque es la que cita una Tarea de punta a punta.
 *
 * Reglas de este archivo:
 * - Nunca datos reales de una persona (PHI): ni un nombre, ni un documento, ni un teléfono, ni una dirección.
 *   En una tarjeta, en un comentario o en un informe se escriben los marcadores `<persona>`, `<documento>`,
 *   `<identificador>`, `<telefono>`, `<direccion>` o `<dato-sensible>`.
 * - Un dato que cambia entre corridas (una fecha, un número de orden) se genera en la prueba, no se fija acá.
 * - Una clave o un token no va acá: va en el .env (E2E_USUARIO, E2E_CLAVE).
 */

export type Estado = 'activo' | 'baja';

export interface RegistroDePrueba {
  /** El identificador del dato en la ficha de datos de prueba (CLI-001…). */
  identificador: string;
  nombre: string;
  estado: Estado;
  /** Una observación libre, para probar campos de texto. */
  nota: string;
}

export const REGISTROS_DE_PRUEBA = {
  /** CLI-001: un cliente ficticio, activo. */
  activo: {
    identificador: 'CLI-001',
    nombre: 'PRUEBA, CLIENTE UNO',
    estado: 'activo',
    nota: 'Registro ficticio de ejemplo'
  },
  /** CLI-002: un cliente ficticio, dado de baja. */
  baja: {
    identificador: 'CLI-002',
    nombre: 'PRUEBA, CLIENTE DOS',
    estado: 'baja',
    nota: 'Registro ficticio de ejemplo'
  }
} as const satisfies Record<string, RegistroDePrueba>;

/** RES-001: un responsable ficticio (quien tiene a cargo la carga base). */
export const RESPONSABLE_DE_PRUEBA = {
  identificador: 'RES-001',
  nombre: 'PRUEBA, RESPONSABLE UNO'
} as const;

/** CLI-099: un identificador con formato válido que no existe en los datos de prueba (no se carga en ningún ambiente). */
export const IDENTIFICADOR_INEXISTENTE = 'CLI-099';

/** CB-001: la carga base común, una reserva libre el lunes a las 10:00 a cargo de RES-001. */
export const CARGA_BASE = {
  identificador: 'CB-001',
  responsable: RESPONSABLE_DE_PRUEBA.identificador,
  dia: 'lunes',
  hora: '10:00'
} as const;

/** Cómo nombra el ejemplo cada estado en pantalla (el texto exacto sale de la tarjeta, no del front). */
export const NOMBRES_DE_LOS_ESTADOS: Readonly<Record<Estado, string>> = {
  activo: 'Activo',
  baja: 'De baja'
};
