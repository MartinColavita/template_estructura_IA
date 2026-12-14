# datos/ — datos de prueba

Acá van los **datos iniciales** que una prueba necesita: nombres inventados, números de prueba, fechas fijas. Son
**datos de mentira**: nunca datos reales de una persona, ni copiados de un ambiente compartido.

- Un archivo por tema (`reservas.ts`, `usuarios-de-prueba.ts`), con una función o constante por caso.
- Los datos que dependen de la base de la aplicación (un registro que tiene que existir) se **siembran** o se piden
  a la API de prueba del ambiente. No se asume que estén.
- Un dato que cambia entre corridas (una fecha, un número de orden) se genera en la prueba, no se fija acá.
- Los **datos iniciales** de cada Historia están en sus **Notas para QA** (pantalla, rol, datos, identificadores,
  ambiente). Si faltan, la prueba se pide a la Historia; no se inventan.
- Nada de esto va al repositorio con credenciales: las claves de un usuario de prueba van en el `.env` de cada persona
  (`E2E_USUARIO`, `E2E_CLAVE`).
