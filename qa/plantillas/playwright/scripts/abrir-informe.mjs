// Abre el último informe (resultados/informes/ultimo.html) en el navegador, en Windows, Mac o Linux.
// Uso: npm run informe

import { exec } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const raiz = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const archivo = path.join(raiz, 'resultados', 'informes', 'ultimo.html');

if (!fs.existsSync(archivo)) {
  console.error('Todavía no hay informe: corré las pruebas primero (npm test).');
  process.exit(1);
}

const comando =
  process.platform === 'win32' ? `start "" "${archivo}"` : process.platform === 'darwin' ? `open "${archivo}"` : `xdg-open "${archivo}"`;
exec(comando, () => undefined);
