// Dónde está el repo de IA (el del Cerebro: el que tiene bin/ y cerebro-digital/), visto desde esta suite de pruebas.
// Sólo hace falta cuando la suite NO vive dentro de ese repo (qa/e2e/), sino en un repositorio propio de QA; dentro de
// qa/e2e/ el repo de IA es una de las carpetas que contienen a la suite, y este script lo encuentra igual.
// Es el único lugar que decide cómo se ubica: las skills de automatizar-e2e lo usan para llegar a bin/ desde la suite.
//
// Uso:
//   node scripts/repo-ia.mjs                     imprime la carpeta del repo de IA
//   node scripts/repo-ia.mjs --desde <carpeta>   como si se corriera desde esa carpeta
//
// Dónde busca, en orden: la variable de entorno REPO_IA; las carpetas que contienen a este repo;
// y las que están al lado. Desde un worktree u Orca, «este repo» es el clone principal (la
// carpeta de arriba de `git rev-parse --git-common-dir`), y después la misma carpeta. Se acepta
// sólo una carpeta con bin/auditar-tarea.py y cerebro-digital/index.md: el nombre con que se
// clonó no importa.
//
// Sale 0 con la ruta; 2 (SIN DATOS) con el motivo, si no lo encuentra.

import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const SIN_DATOS = 2;

export function esRepoIa(carpeta) {
  return (
    !!carpeta &&
    fs.existsSync(path.join(carpeta, 'bin', 'auditar-tarea.py')) &&
    fs.existsSync(path.join(carpeta, 'cerebro-digital', 'index.md'))
  );
}

export function repoPrincipal(desde) {
  try {
    const comun = execFileSync('git', ['rev-parse', '--git-common-dir'], {
      cwd: desde,
      encoding: 'utf8',
      stdio: ['ignore', 'pipe', 'ignore'],
    }).trim();
    return comun ? path.dirname(path.resolve(desde, comun)) : desde;
  } catch {
    return desde;
  }
}

function contenedoras(carpeta) {
  const lista = [];
  let d = path.dirname(carpeta);
  while (true) {
    lista.push(d);
    const arriba = path.dirname(d);
    if (arriba === d) return lista;
    d = arriba;
  }
}

function deAlLado(carpeta) {
  const padre = path.dirname(carpeta);
  try {
    return fs
      .readdirSync(padre, { withFileTypes: true })
      .filter((e) => e.isDirectory())
      .map((e) => path.join(padre, e.name));
  } catch {
    return [];
  }
}

export function repoIa(desde, entorno = process.env) {
  const candidatos = entorno.REPO_IA ? [path.resolve(entorno.REPO_IA)] : [];
  for (const base of new Set([repoPrincipal(desde), desde])) {
    candidatos.push(...contenedoras(base), ...deAlLado(base));
  }
  return candidatos.find(esRepoIa) ?? null;
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const i = process.argv.indexOf('--desde');
  const desde = path.resolve(
    i > 0 ? process.argv[i + 1] : path.join(path.dirname(fileURLToPath(import.meta.url)), '..'),
  );
  const ia = repoIa(desde);
  if (!ia) {
    console.error(
      'SIN DATOS: no encuentro el repo de IA (una carpeta con bin/auditar-tarea.py y ' +
        'cerebro-digital/index.md): ni en REPO_IA, ni en las carpetas que contienen a ' +
        `${repoPrincipal(desde)}, ni al lado.`,
    );
    process.exit(SIN_DATOS);
  }
  console.log(ia);
}
