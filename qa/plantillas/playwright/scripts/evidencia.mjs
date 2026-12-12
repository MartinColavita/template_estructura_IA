// Corre las pruebas de UNA historia y guarda su evidencia en borrador/e2e/<id>/ (nunca se versiona):
//   <id>_<AAAA-MM-DD_HH-MM-SS>_<ambiente>.html  informe autocontenido (capturas y videos adentro)
//   <id>_<AAAA-MM-DD_HH-MM-SS>_<ambiente>.json  resumen (resultado, cifras, diagnóstico)
//
// Uso: npm run evidencia -- 7            (atajos: --lento, --sin-pantalla)
// Las pruebas de la historia son las que llevan «Historia #7 ·» en su título (la traza). Sale con el mismo código
// que Playwright: 0 si todo pasó, 1 si algo falló, 2 si el uso está mal.

import { spawn } from 'node:child_process';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { separarAtajos } from './opciones-corrida.mjs';

const raiz = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const historia = (process.argv[2] ?? '').replace(/^#/, '').trim();

if (!/^\d+$/.test(historia)) {
  console.error('Uso: npm run evidencia -- <número de la historia>   (por ejemplo: npm run evidencia -- 7)');
  process.exit(2);
}

const { env: envAtajos, resto } = separarAtajos(process.argv.slice(3));
const cli = path.join(raiz, 'node_modules', '@playwright', 'test', 'cli.js');
const hijo = spawn(process.execPath, [cli, 'test', '--grep', `Historia #${historia}\\b`, ...resto], {
  cwd: raiz,
  env: { ...process.env, ...envAtajos, E2E_EVIDENCIA_HISTORIA: historia },
  stdio: 'inherit'
});
hijo.on('exit', (codigo, senal) => process.exit(codigo ?? (senal ? 1 : 0)));
for (const senal of ['SIGINT', 'SIGTERM']) process.on(senal, () => process.platform !== 'win32' && hijo.kill(senal));
