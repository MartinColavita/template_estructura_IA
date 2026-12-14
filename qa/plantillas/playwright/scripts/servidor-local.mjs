// Levanta UNA pieza del entorno local (el back o el front) con el comando que dice el .env, en la carpeta que dice el .env.
// Lo usan scripts/levantar-back.mjs y scripts/levantar-front.mjs (que Playwright lanza solo en local, y que también se
// pueden correr sueltos: npm run local:back / npm run local:front) y, de ahí, scripts/entorno-local.mjs.
//
// No toca el repositorio de la pieza: la corre tal cual, con las variables de entorno que le pone el .env.
//   E2E_RUTA_<PIEZA>        carpeta de la pieza, relativa a esta carpeta (o absoluta)
//   E2E_COMANDO_<PIEZA>     el comando que la levanta (se corre con el shell, en esa carpeta)
//   E2E_<PIEZA>_ENV_<NOMBRE>=valor   variables de entorno que se le pasan al comando (se saca el prefijo)
// y, sólo para el front, E2E_API_URL (a qué back apunta) que se le pasa en la variable que diga E2E_FRONT_VARIABLE_API
// (por defecto API_URL). Las recetas por stack (Maven, Node, .NET) están en el README, § «Qué levanta en local».

import { spawn, spawnSync } from 'node:child_process';
import dotenv from 'dotenv';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

export const raiz = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');

/** Lee el .env de esta carpeta también cuando el script se corre suelto (no sólo desde Playwright). */
export const cargarEnv = () => dotenv.config({ path: path.join(raiz, '.env'), quiet: true });

const entero = (variable, porDefecto) => {
  const valor = Number.parseInt(process.env[variable] ?? '', 10);
  return Number.isFinite(valor) && valor > 0 ? valor : porDefecto;
};

/** Los datos de una pieza, leídos del .env. `pieza` es 'back' o 'front'. */
export const piezaDelEnv = (pieza) => {
  const sufijo = pieza.toUpperCase();
  const comando = (process.env[`E2E_COMANDO_${sufijo}`] ?? '').trim();
  const ruta = (process.env[`E2E_RUTA_${sufijo}`] ?? '').trim();
  const puerto = entero(`E2E_PUERTO_${sufijo}`, pieza === 'back' ? 8080 : 5173);
  const salud = pieza === 'back' ? (process.env.E2E_SALUD_BACK ?? '').trim() : '';
  return { pieza, comando, ruta: ruta ? path.resolve(raiz, ruta) : '', puerto, salud };
};

/** Las variables E2E_<PIEZA>_ENV_<NOMBRE>, sin el prefijo. */
const variablesDe = (pieza) => {
  const prefijo = `E2E_${pieza.toUpperCase()}_ENV_`;
  const salida = {};
  for (const [clave, valor] of Object.entries(process.env)) {
    if (clave.startsWith(prefijo) && valor !== undefined) salida[clave.slice(prefijo.length)] = valor;
  }
  return salida;
};

/** Mata el proceso y todos sus hijos (en Windows, kill() sólo mata el shell). */
const matarArbol = (pid) => {
  if (!pid) return;
  if (process.platform === 'win32') spawnSync('taskkill', ['/PID', String(pid), '/T', '/F'], { stdio: 'ignore', windowsHide: true });
  else {
    try {
      process.kill(pid, 'SIGTERM');
    } catch {
      // Ya no existe.
    }
  }
};

export const levantar = (pieza) => {
  cargarEnv();
  const datos = piezaDelEnv(pieza);
  const sufijo = pieza.toUpperCase();
  if (datos.comando === '') {
    console.error(`No hay comando para levantar el ${pieza}: completá E2E_COMANDO_${sufijo} (y E2E_RUTA_${sufijo}) en el .env. Ver .env.example.`);
    process.exit(1);
  }
  if (datos.ruta === '' || !fs.existsSync(datos.ruta)) {
    console.error(`No encuentro el ${pieza} en "${datos.ruta || '(sin ruta)'}". Configurá E2E_RUTA_${sufijo} en el .env.`);
    process.exit(1);
  }

  const env = { ...process.env, ...variablesDe(pieza) };
  if (pieza === 'front') {
    const apiUrl = (process.env.E2E_API_URL ?? '').trim() || `http://localhost:${entero('E2E_PUERTO_BACK', 8080)}`;
    env[(process.env.E2E_FRONT_VARIABLE_API ?? '').trim() || 'API_URL'] = apiUrl;
    env.PORT = String(datos.puerto);
    console.log(`Levantando el front de ${datos.ruta} en http://localhost:${datos.puerto} (apunta al back en ${apiUrl})...`);
  } else {
    console.log(`Levantando el back de ${datos.ruta} en el puerto ${datos.puerto}...`);
  }

  // Todo lo que escribe la pieza va a la pantalla y a .back-local/<pieza>.log: el informe toma del log del back las
  // líneas de error para diagnosticar un fallo. Se reinicia en cada levantada.
  const carpeta = path.join(raiz, '.back-local');
  fs.mkdirSync(carpeta, { recursive: true });
  const log = fs.createWriteStream(path.join(carpeta, `${pieza}.log`), { flags: 'w' });

  // Un solo string con shell: un .cmd de Windows (npm, mvn, pnpm) no se lanza sin shell.
  const hijo = spawn(datos.comando, { cwd: datos.ruta, env, stdio: ['inherit', 'pipe', 'pipe'], shell: true });
  hijo.stdout.on('data', (d) => {
    process.stdout.write(d);
    log.write(d);
  });
  hijo.stderr.on('data', (d) => {
    process.stderr.write(d);
    log.write(d);
  });
  // Si la pieza muere por una señal (sin código), se sale con error, no con 0.
  hijo.on('exit', (codigo, senal) => process.exit(codigo ?? (senal ? 1 : 0)));
  for (const senal of ['SIGINT', 'SIGTERM']) process.on(senal, () => matarArbol(hijo.pid));
};
