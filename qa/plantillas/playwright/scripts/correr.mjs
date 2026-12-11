// Corre las pruebas con los atajos de scripts/opciones-corrida.mjs (--lento, --rapido, --sin-pantalla).
// Uso: npm run test:lento   o   node scripts/correr.mjs --lento tests/humo.spec.ts

import { spawn } from 'node:child_process';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { separarAtajos } from './opciones-corrida.mjs';

const raiz = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const { env, resto } = separarAtajos(process.argv.slice(2));
const cli = path.join(raiz, 'node_modules', '@playwright', 'test', 'cli.js');

const hijo = spawn(process.execPath, [cli, 'test', ...resto], { cwd: raiz, env: { ...process.env, ...env }, stdio: 'inherit' });
hijo.on('exit', (codigo, senal) => process.exit(codigo ?? (senal ? 1 : 0)));
// En Windows, Ctrl+C ya le llega a Playwright por la consola: reenviarlo lo mataría de golpe, sin dejar el informe.
// En Linux/Mac se reenvía para que cierre ordenado.
for (const senal of ['SIGINT', 'SIGTERM']) process.on(senal, () => process.platform !== 'win32' && hijo.kill(senal));
