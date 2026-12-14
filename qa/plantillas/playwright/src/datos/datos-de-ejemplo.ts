/**
 * Datos de prueba de EJEMPLO. Son FICTICIOS: no son de ninguna persona real y no salen de ningún ambiente.
 * Se reemplazan por los de la aplicación (los de las Notas para QA de la Historia, o los que el back carga en el
 * ambiente de prueba). Si el back cambia esos datos, se actualizan acá.
 *
 * Reglas de este archivo:
 * - Nunca datos reales de una persona (PHI): ni un nombre, ni un documento, ni un teléfono, ni una dirección.
 *   En una tarjeta, en un comentario o en un informe se escriben los marcadores `<persona>`, `<documento>`,
 *   `<identificador>`, `<telefono>`, `<direccion>` o `<dato-sensible>`.
 * - Un dato que cambia entre corridas (una fecha, un número de orden) se genera en la prueba, no se fija acá.
 * - Una clave o un token no va acá: va en el .env (E2E_USUARIO, E2E_CLAVE).
 */

export type Estado = 'activo' | 'cancelado';

export interface RegistroDePrueba {
  /** Un identificador inventado, con formato válido y sin significado. */
  identificador: string;
  nombre: string;
  estado: Estado;
  /** Una observación libre, para probar campos de texto. */
  nota: string;
}

export const REGISTROS_DE_PRUEBA = {
  /** Un registro que el ambiente de prueba tiene cargado y activo. */
  activo: {
    identificador: 'EJ-0001',
    nombre: 'Persona de Prueba Uno',
    estado: 'activo',
    nota: 'Registro ficticio de ejemplo'
  },
  /** Un registro que el ambiente de prueba tiene cargado y cancelado. */
  cancelado: {
    identificador: 'EJ-0002',
    nombre: 'Persona de Prueba Dos',
    estado: 'cancelado',
    nota: 'Registro ficticio de ejemplo'
  }
} as const satisfies Record<string, RegistroDePrueba>;

/** Un identificador con formato válido que no existe en los datos de prueba. */
export const IDENTIFICADOR_INEXISTENTE = 'EJ-9999';

/** Cómo nombra el ejemplo cada estado en pantalla (el texto exacto sale de la tarjeta, no del front). */
export const NOMBRES_DE_LOS_ESTADOS: Readonly<Record<Estado, string>> = {
  activo: 'Activo',
  cancelado: 'Cancelado'
};
