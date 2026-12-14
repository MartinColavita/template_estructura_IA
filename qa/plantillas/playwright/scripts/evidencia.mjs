// Corre las pruebas de UNA Tarea del tablero y guarda su evidencia en evidencias/<tarea>/:
//   <tarea>_<AAAA-MM-DD_HH-MM-SS>_<ambiente>.html  informe autocontenido (capturas y videos adentro), para adjuntar
//   <tarea>_<AAAA-MM-DD_HH-MM-SS>_<ambiente>.json  resumen (resultado, cifras, diagnóstico) que lee el orquestador
//
// Uso: npm run evidencia -- 12            (atajos: --lento, --rapido, --sin-pantalla)
// Las pruebas de la Tarea son las que llevan "#12" en el describe o en el título.
// Sale con el mismo código que Playwright: 0 si todo pasó, 1 si algo falló.

import { spawn } from 'node:child_process';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { separarAtajos } from './opciones-corrida.mjs';

const raiz = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const tarea = (process.argv[2] ?? '').replace(/^#/, '').trim();

if (!/^\d{1,7}$/.test(tarea)) {
  console.error('Uso: npm run evidencia -- <número de Tarea>   (por ejemplo: npm run evidencia -- 12)');
  process.exit(2);
}

// Atajos: --lento, --rapido, --sin-pantalla (ver scripts/opciones-corrida.mjs).
const { env: envAtajos, resto } = separarAtajos(process.argv.slice(3));

const cli = path.join(raiz, 'node_modules', '@playwright', 'test', 'cli.js');
const hijo = spawn(process.execPath, [cli, 'test', '--grep', `#${tarea}\\b`, ...resto], {
  cwd: raiz,
  env: { ...process.env, ...envAtajos, E2E_EVIDENCIA_TAREA: tarea },
  stdio: 'inherit'
});
hijo.on('exit', (codigo, senal) => process.exit(codigo ?? (senal ? 1 : 0)));
// En Windows, Ctrl+C ya le llega a Playwright por la consola: reenviarlo lo mataría de golpe, sin
// dejar el informe. En Linux/Mac se reenvía para que cierre ordenado.
for (const senal of ['SIGINT', 'SIGTERM']) process.on(senal, () => process.platform !== 'win32' && hijo.kill(senal));
