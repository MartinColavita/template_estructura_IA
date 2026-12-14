// Graba lo que hacés en la pantalla y lo escribe como prueba (playwright codegen), con el atributo de identificación de
// la aplicación (DEC-003), con el back y el front ya levantados (npm run local:back y npm run local:front).
//
// Uso: npm run grabar                  abre la pantalla inicial (E2E_RUTA_INICIAL) de la URL de la aplicación
//      npm run grabar -- /una/ruta     abre otra ruta
// El atributo sale de E2E_ATRIBUTO_ID o, si no está, de src/soporte/atributo.ts. La URL, de E2E_BASE_URL o del puerto local.

import { spawn } from 'node:child_process';
import dotenv from 'dotenv';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const raiz = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
dotenv.config({ path: path.join(raiz, '.env'), quiet: true });

const deArchivo = () => {
  try {
    const texto = fs.readFileSync(path.join(raiz, 'src', 'soporte', 'atributo.ts'), 'utf8');
    return /ATRIBUTO_POR_DEFECTO\s*=\s*'([^']+)'/.exec(texto)?.[1];
  } catch {
    return undefined;
  }
};
const atributo = (process.env.E2E_ATRIBUTO_ID ?? '').trim() || deArchivo() || 'data-testid';
const puerto = Number.parseInt(process.env.E2E_PUERTO_FRONT ?? '', 10) || 5173;
const base = (process.env.E2E_BASE_URL ?? '').trim().replace(/\/+$/, '') || `http://localhost:${puerto}`;
const ruta = process.argv[2] ?? ((process.env.E2E_RUTA_INICIAL ?? '').trim() || '/');
const url = base + (ruta.startsWith('/') ? ruta : `/${ruta}`);

const cli = path.join(raiz, 'node_modules', '@playwright', 'test', 'cli.js');
const hijo = spawn(process.execPath, [cli, 'codegen', `--test-id-attribute=${atributo}`, url], { cwd: raiz, stdio: 'inherit' });
hijo.on('exit', (codigo, senal) => process.exit(codigo ?? (senal ? 1 : 0)));
