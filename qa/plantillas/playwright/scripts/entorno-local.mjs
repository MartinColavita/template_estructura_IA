// Levanta, consulta y baja el back y el front locales para correr varias Tareas seguidas sin
// esperar el arranque en cada una. Sin netstat: los puertos se miran intentando conectarse (es lo
// confiable en Windows), y se baja SOLO lo que este script levantó.
//
// Uso:
//   node scripts/entorno-local.mjs estado     ¿están arriba el back y el front? (puertos y salud del .env)
//   node scripts/entorno-local.mjs levantar   levanta lo que falte y espera a que responda (hasta 5 min)
//   node scripts/entorno-local.mjs bajar      baja lo que levantó este script y confirma que se liberaron
//
// Las piezas y sus puertos salen del .env (E2E_COMANDO_BACK / E2E_COMANDO_FRONT, E2E_PUERTO_BACK / E2E_PUERTO_FRONT,
// E2E_SALUD_BACK): una pieza sin comando no se levanta ni se baja. Cómo se arma cada comando: README, § «Qué levanta en local».
//
// Devuelve un JSON. Lo que ya estaba levantado antes NO se toca: se reutiliza y no se baja.
// Los registros quedan en .back-local/entorno-*.log y lo levantado en .back-local/entorno.json.
//
// Cada proceso se anota con su número y su hora de inicio. Antes de bajarlo se verifica que siga
// siendo el mismo: si Windows le dio ese número a otro programa, no se toca.

import { spawn, spawnSync } from 'node:child_process';
import fs from 'node:fs';
import http from 'node:http';
import https from 'node:https';
import net from 'node:net';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { cargarEnv, piezaDelEnv } from './servidor-local.mjs';

const raiz = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const carpeta = path.join(raiz, '.back-local');
const archivoPids = path.join(carpeta, 'entorno.json');

// El .env se carga ANTES de leer cualquier E2E_…: si no, E2E_ESPERA_BACK_S del .env no se vería.
cargarEnv();
const TIEMPO_MAXIMO_MS = (Number.parseInt(process.env.E2E_ESPERA_BACK_S ?? '', 10) || 300) * 1000;
const accion = process.argv[2];

// `puertos`: todos tienen que estar ocupados para dar la pieza por arriba (si el back atiende en un puerto y da su
// salud en otro, por E2E_SALUD_BACK: si otro programa ocupa el de la salud, la salud sola no alcanza).
// `bajar` no necesita los comandos del .env (baja lo que anotó este script, no lo levanta): con él se consideran las dos
// piezas aunque no tengan comando, para que salga con 0 y diga qué se bajó o que no había nada, no con 2.
const armarPiezas = (todas = false) => {
  const piezas = {};
  const back = piezaDelEnv('back');
  if (back.comando !== '' || todas) {
    const salud = back.salud || `http://localhost:${back.puerto}/`;
    const puertoSalud = Number.parseInt(new URL(salud).port, 10);
    const puertos = [...new Set([back.puerto, ...(Number.isInteger(puertoSalud) ? [puertoSalud] : [])])];
    piezas.back = { script: 'levantar-back.mjs', puerto: back.puerto, puertos, salud };
  }
  const front = piezaDelEnv('front');
  if (front.comando !== '' || todas) {
    piezas.front = { script: 'levantar-front.mjs', puerto: front.puerto, puertos: [front.puerto], salud: `http://localhost:${front.puerto}/` };
  }
  return piezas;
};
const PIEZAS = armarPiezas(accion === 'bajar');
if (Object.keys(PIEZAS).length === 0) {
  process.stdout.write(
    `${JSON.stringify({ estado: 'SIN DATOS', motivo: 'El .env no tiene E2E_COMANDO_BACK ni E2E_COMANDO_FRONT: no hay nada que levantar. Ver .env.example.' }, null, 2)}\n`
  );
  process.exit(2);
}

const salir = (objeto, codigo = 0) => {
  process.stdout.write(`${JSON.stringify(objeto, null, 2)}\n`);
  process.exit(codigo);
};

/** ¿Hay algo escuchando en el puerto? Prueba IPv4 y IPv6 (Vite suele escuchar solo en ::1). */
const puertoOcupado = (puerto) =>
  Promise.all(
    ['127.0.0.1', '::1'].map(
      (host) =>
        new Promise((resolver) => {
          const s = net.connect({ port: puerto, host });
          s.setTimeout(1500);
          s.on('connect', () => {
            s.destroy();
            resolver(true);
          });
          s.on('timeout', () => {
            s.destroy();
            resolver(false);
          });
          s.on('error', () => resolver(false));
        })
    )
  ).then((r) => r.some(Boolean));

/** ¿Responde la URL de salud con 2xx/3xx? */
const responde = (url) =>
  new Promise((resolver) => {
    // Sólo la salud de esta máquina (localhost, 127.0.0.1, ::1) acepta un certificado que no se puede verificar: es el
    // certificado propio de un back local. Una URL de otro host se verifica siempre.
    const local = ['localhost', '127.0.0.1', '[::1]', '::1'].includes(new URL(url).hostname.toLowerCase());
    const pedido = (url.startsWith('https:') ? https : http).get(url, { timeout: 3000, rejectUnauthorized: !local }, (r) => {
      r.resume();
      resolver(r.statusCode !== undefined && r.statusCode < 400);
    });
    pedido.on('timeout', () => {
      pedido.destroy();
      resolver(false);
    });
    pedido.on('error', () => resolver(false));
  });

/** La pieza está arriba: su salud responde y todos sus puertos están ocupados. */
const arriba = async (p) => (await responde(p.salud)) && (await Promise.all(p.puertos.map(puertoOcupado))).every(Boolean);

const esperar = (ms) => new Promise((r) => setTimeout(r, ms));

/** Hora de inicio del proceso según el sistema, o null si no existe. Sirve de "huella": un número
 *  de proceso reciclado por otro programa tiene otra hora de inicio. */
const inicioDe = (pid) => {
  if (!Number.isInteger(pid) || pid <= 0) return null;
  const r =
    process.platform === 'win32'
      ? spawnSync(
          'powershell',
          ['-NoProfile', '-NonInteractive', '-Command', `$p = Get-Process -Id ${pid} -ErrorAction SilentlyContinue; if ($p) { $p.StartTime.ToUniversalTime().ToString('o') }`],
          { encoding: 'utf8', windowsHide: true }
        )
      : spawnSync('ps', ['-o', 'lstart=', '-p', String(pid)], { encoding: 'utf8' });
  const salida = (r.stdout ?? '').trim();
  return salida === '' ? null : salida;
};

/** ¿El proceso anotado sigue vivo y es el mismo que se anotó? */
const sigueSiendoElMismo = (registro) =>
  typeof registro === 'object' && registro !== null && registro.inicio !== undefined && inicioDe(registro.pid) === registro.inicio;

const leerPids = () => {
  try {
    const leido = JSON.parse(fs.readFileSync(archivoPids, 'utf8'));
    return typeof leido === 'object' && leido !== null ? leido : {};
  } catch {
    return {};
  }
};

const guardarPids = (pids) => {
  if (Object.keys(pids).length === 0) fs.rmSync(archivoPids, { force: true });
  else fs.writeFileSync(archivoPids, JSON.stringify(pids, null, 2), 'utf8');
};

/** Lo anotado que sigue vivo y es lo mismo; lo demás (muerto o número reciclado) se olvida. */
const pidsVigentes = () => {
  const pids = leerPids();
  const vigentes = {};
  for (const [nombre, registro] of Object.entries(pids)) if (sigueSiendoElMismo(registro)) vigentes[nombre] = registro;
  if (Object.keys(vigentes).length !== Object.keys(pids).length) guardarPids(vigentes);
  return vigentes;
};

/** Mata el proceso y todos sus hijos (el shell, y lo que éste lanzó: java, node, dotnet…). */
const matarArbol = (pid) => {
  if (process.platform === 'win32') {
    spawnSync('taskkill', ['/PID', String(pid), '/T', '/F'], { stdio: 'ignore', windowsHide: true });
  } else {
    try {
      process.kill(-pid, 'SIGKILL');
    } catch {
      try {
        process.kill(pid, 'SIGKILL');
      } catch {
        // Ya no existe.
      }
    }
  }
};

const estado = async () => {
  const resultado = {};
  for (const [nombre, p] of Object.entries(PIEZAS)) {
    resultado[nombre] = { puerto: p.puerto, ocupado: await puertoOcupado(p.puerto), responde: await arriba(p) };
  }
  return resultado;
};

if (accion === 'estado') {
  salir({ accion, ...(await estado()), levantadoPorEsteScript: pidsVigentes() });
}

if (accion === 'levantar') {
  fs.mkdirSync(carpeta, { recursive: true });
  const pids = pidsVigentes();
  const informe = {};
  const lanzados = {};
  for (const [nombre, p] of Object.entries(PIEZAS)) {
    if (pids[nombre]) {
      // Lo levantó una corrida anterior de este script y sigue vivo (puede estar compilando todavía):
      // NO se lanza otro, se espera a ese.
      informe[nombre] = { estado: 'ya lo había levantado este script', seReutiliza: true, seBajaAlFinal: true, pid: pids[nombre].pid };
      continue;
    }
    if (await puertoOcupado(p.puerto)) {
      // Ya estaba (lo levantó otra persona u otra corrida): se reutiliza y NO se baja después.
      informe[nombre] = { estado: 'ya estaba levantado', seReutiliza: true, seBajaAlFinal: false };
      continue;
    }
    const log = fs.openSync(path.join(carpeta, `entorno-${nombre}.log`), 'w');
    const hijo = spawn(process.execPath, [path.join(raiz, 'scripts', p.script)], {
      cwd: raiz,
      detached: true,
      stdio: ['ignore', log, log],
      windowsHide: true
    });
    hijo.unref();
    const inicio = inicioDe(hijo.pid);
    if (inicio === null) {
      informe[nombre] = { estado: 'no se pudo lanzar', registro: path.join(carpeta, `entorno-${nombre}.log`) };
      guardarPids(pids);
      salir({ accion, ok: false, ...informe, sugerencia: 'Revisar el registro; después: node scripts/entorno-local.mjs bajar' }, 1);
    }
    pids[nombre] = { pid: hijo.pid, inicio };
    lanzados[nombre] = true;
    informe[nombre] = { estado: 'levantando', pid: hijo.pid, seBajaAlFinal: true };
    // Se anota enseguida: si la terminal corta a este script, el proceso igual queda registrado.
    guardarPids(pids);
  }

  const comienzo = Date.now();
  for (const [nombre, p] of Object.entries(PIEZAS)) {
    while (!(await arriba(p))) {
      // Si el proceso que se está esperando murió (no compiló, el puerto lo tomó otro), no tiene
      // sentido seguir esperando: se avisa ya.
      if (pids[nombre] && !sigueSiendoElMismo(pids[nombre])) {
        delete pids[nombre];
        guardarPids(pids);
        informe[nombre].estado = 'se cayó al arrancar';
        informe[nombre].seBajaAlFinal = false;
        informe[nombre].registro = path.join(carpeta, `entorno-${nombre}.log`);
        salir({ accion, ok: false, ...informe, sugerencia: 'Revisar el registro; después: node scripts/entorno-local.mjs bajar' }, 1);
      }
      if (Date.now() - comienzo > TIEMPO_MAXIMO_MS) {
        informe[nombre].estado = 'no respondió en el tiempo máximo (E2E_ESPERA_BACK_S)';
        informe[nombre].registro = path.join(carpeta, `entorno-${nombre}.log`);
        salir({ accion, ok: false, ...informe, sugerencia: 'Revisar el registro; después: node scripts/entorno-local.mjs bajar' }, 1);
      }
      await esperar(3000);
    }
    // Responde, pero ¿responde el que se lanzó? Si murió, lo que contesta es otro programa.
    if (lanzados[nombre] && !sigueSiendoElMismo(pids[nombre])) {
      delete pids[nombre];
      guardarPids(pids);
      informe[nombre] = {
        estado: 'responde otro programa: el que se lanzó se cayó',
        seBajaAlFinal: false,
        registro: path.join(carpeta, `entorno-${nombre}.log`)
      };
      salir({ accion, ok: false, ...informe, sugerencia: 'Revisar el registro y quién ocupa el puerto' }, 1);
    }
    informe[nombre].estado = informe[nombre].seReutiliza ? informe[nombre].estado : 'arriba';
  }
  salir({ accion, ok: true, segundos: Math.round((Date.now() - comienzo) / 1000), ...informe });
}

if (accion === 'bajar') {
  const pids = leerPids();
  const quedan = {};
  const informe = {};
  for (const [nombre, p] of Object.entries(PIEZAS)) {
    const registro = pids[nombre];
    if (!registro) {
      informe[nombre] = { estado: 'no lo levantó este script: no se toca' };
      continue;
    }
    if (!sigueSiendoElMismo(registro)) {
      // Murió solo, o es un registro de una versión vieja sin huella, o el número lo tiene otro
      // programa: en ningún caso se mata nada.
      informe[nombre] = {
        estado: 'ya no estaba: no se tocó nada',
        pid: typeof registro === 'object' ? registro.pid : registro,
        puertoLibre: !(await puertoOcupado(p.puerto))
      };
      continue;
    }
    matarArbol(registro.pid);
    let libre = false;
    for (let i = 0; i < 10 && !libre; i += 1) {
      libre = !(await puertoOcupado(p.puerto));
      if (!libre) await esperar(1000);
    }
    if (!libre && sigueSiendoElMismo(registro)) quedan[nombre] = registro; // no murió: se conserva para el próximo `bajar`
    informe[nombre] = { estado: libre ? 'bajado' : 'el puerto sigue ocupado', pid: registro.pid, puertoLibre: libre };
  }
  guardarPids(quedan);
  salir({ accion, ok: Object.values(informe).every((i) => i.estado !== 'el puerto sigue ocupado'), ...informe });
}

salir({ estado: 'ERROR', motivo: 'Uso: node scripts/entorno-local.mjs estado|levantar|bajar' }, 2);
