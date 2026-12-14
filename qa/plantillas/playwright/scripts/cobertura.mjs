// Cobertura de las pruebas de punta a punta: qué hay, qué falta y qué se va a romper. Sin IA:
// cuenta y compara, así que siempre da lo mismo y no gasta tokens.
//
// Uso:
//   npm run cobertura                                  informe en pantalla
//   npm run cobertura -- --tareas 12,15                además, qué Tareas de esa lista no tienen pruebas
//   npm run cobertura -- --json                        el mismo resultado en JSON (para las skills)
//
// Mira:
//   1. Tareas con pruebas: los "#<id>" de los títulos de tests/ (pruebas, pendientes, archivo). Una pendiente es un
//      test.fixme('título', …) o un test con test.fixme(true, …) en el cuerpo (el esqueleto de bin/armar-e2e.py).
//   2. Tareas sin pruebas: de la lista --tareas (la arma la IA leyendo el tablero de DEC-006), las que no
//      aparecen en ningún test.
//   3. Selectores rotos: el identificador (el atributo de DEC-003, o id) que usan src/paginas/ y tests/ y que el
//      front ya no tiene. Es lo único que se marca como HALLAZGO: esa prueba va a fallar.
//   4. Pantallas sin página: rutas del front (el archivo routes.ts, o el que diga E2E_ARCHIVO_RUTAS) sin clase en src/paginas/.
//   5. Identificadores del front que ninguna prueba usa (informativo: lo que quedó afuera).
//
// Lee el front de la copia local (E2E_RUTA_FRONT, y dentro de ella la carpeta E2E_FUENTES_FRONT, por defecto src):
// la rama que tengas bajada. Sale siempre con 0: es un informe, no un test.
//
// Esto cuenta Tareas (el "#<id>" del describe), no Escenarios: la cobertura de Escenarios de cada Historia, con su
// traza "// Historia #<id> · Escenario: <título>", la cuenta bin/cobertura-e2e.py del repositorio.

import dotenv from 'dotenv';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const raiz = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
dotenv.config({ path: path.join(raiz, '.env'), quiet: true });

/** El atributo de identificación de la aplicación (DEC-003): E2E_ATRIBUTO_ID o el de src/soporte/atributo.ts. */
const atributoDeArchivo = () => {
  try {
    return /ATRIBUTO_POR_DEFECTO\s*=\s*'([^']+)'/.exec(fs.readFileSync(path.join(raiz, 'src', 'soporte', 'atributo.ts'), 'utf8'))?.[1];
  } catch {
    return undefined;
  }
};
const atributo = (process.env.E2E_ATRIBUTO_ID ?? '').trim() || atributoDeArchivo() || 'data-testid';
const escaparRegexAtributo = atributo.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');

const args = process.argv.slice(2);
const comoJson = args.includes('--json');
const posTareas = args.indexOf('--tareas');
// --tareas acepta "12,15", "12, 15" o "12 15": toma todo lo que sigue hasta
// la próxima opción (--algo), así un espacio después de la coma no descarta Tareas en silencio.
const valoresTareas = [];
if (posTareas !== -1) {
  for (const valor of args.slice(posTareas + 1)) {
    if (valor.startsWith('--')) break;
    valoresTareas.push(valor);
  }
}
const tareasPedidas = valoresTareas
  .join(',')
  .split(/[,\s]+/)
  .map((t) => t.replace(/^#/, '').trim())
  .filter((t) => /^\d{1,7}$/.test(t));

// Sin E2E_RUTA_FRONT no hay front que leer: las secciones 3 a 5 quedan SIN DATOS (no se inventa una ruta).
const rutaFront = path.resolve(raiz, (process.env.E2E_RUTA_FRONT ?? '').trim() || '.sin-front');
const srcFront = path.join(rutaFront, (process.env.E2E_FUENTES_FRONT ?? '').trim() || 'src');

/** Todos los archivos de una carpeta que cumplen el filtro (sin node_modules). */
const archivos = (carpeta, filtro) => {
  if (!fs.existsSync(carpeta)) return [];
  const salida = [];
  for (const entrada of fs.readdirSync(carpeta, { withFileTypes: true })) {
    if (entrada.name === 'node_modules' || entrada.name.startsWith('.')) continue;
    const ruta = path.join(carpeta, entrada.name);
    if (entrada.isDirectory()) salida.push(...archivos(ruta, filtro));
    else if (filtro(entrada.name)) salida.push(ruta);
  }
  return salida;
};

const relativo = (ruta, base = raiz) => path.relative(base, ruta).split(path.sep).join('/');
const leer = (ruta) => fs.readFileSync(ruta, 'utf8');

// ---------------------------------------------------------------- 1. Pruebas por Tarea
const specs = archivos(path.join(raiz, 'tests'), (n) => n.endsWith('.spec.ts'));
const porTarea = new Map();
const generales = [];

for (const archivo of specs) {
  const texto = leer(archivo);
  // El número de Tarea sale SOLO de los títulos (describe y tests), igual que en el informe: un
  // "#<id>" en un comentario (por ejemplo, la traza de la Historia) no cuenta.
  const titulos = [
    ...texto.matchAll(/\btest(?:\.describe(?:\.(?:serial|parallel|only|skip|fixme))?|\.fixme|\.skip|\.only)?\(\s*(['"`])((?:(?!\1).)*)\1/g)
  ].map((m) => m[2]);
  const tareasDelArchivo = [...new Set(titulos.flatMap((t) => [...t.matchAll(/#(\d{1,7})\b/g)].map((m) => m[1])))];
  // El título termina en la MISMA comilla con que empieza: así un 'título con "comillas" adentro'
  // no se corta en la primera comilla doble.
  const pruebas = [...texto.matchAll(/\btest(?:\.fixme|\.skip|\.only)?\(\s*(['"`])((?:(?!\1).)+)\1/g)].map((m) => m[2]);
  // Pendiente: un test declarado con test.fixme('título', …) o, como deja el esqueleto de bin/armar-e2e.py, un test con
  // test.fixme(true, '…') en el cuerpo (cuenta el título del test que lo contiene).
  const pendientes = [...texto.matchAll(/\btest\.fixme\(\s*(['"`])((?:(?!\1).)+)\1/g)].map((m) => m[2]);
  const declaraciones = [
    ...texto.matchAll(/\btest(?:\.describe(?:\.(?:serial|parallel|only|skip|fixme))?|\.fixme|\.skip|\.only)?\(\s*(['"`])((?:(?!\1).)+)\1/g)
  ].map((m) => ({ posicion: m.index, titulo: m[2] }));
  for (const m of texto.matchAll(/\btest\.fixme\(\s*true\b/g)) {
    const contenedora = declaraciones.filter((d) => d.posicion < m.index).pop();
    if (contenedora && !pendientes.includes(contenedora.titulo)) pendientes.push(contenedora.titulo);
  }
  const resumen = { archivo: relativo(archivo), pruebas: pruebas.length, pendientes };
  if (tareasDelArchivo.length === 0) generales.push(resumen);
  for (const tarea of tareasDelArchivo) {
    const previo = porTarea.get(tarea) ?? { tarea, archivos: [], pruebas: 0, pendientes: [] };
    previo.archivos.push(resumen.archivo);
    previo.pruebas += resumen.pruebas;
    previo.pendientes.push(...pendientes);
    porTarea.set(tarea, previo);
  }
}

// ---------------------------------------------------------------- 2. Tareas sin pruebas
const sinPruebas = tareasPedidas.filter((t) => !porTarea.has(t));

// ---------------------------------------------------------------- 3. Selectores de las pruebas contra el front
const fuentesFront = archivos(srcFront, (n) => /\.(tsx?|jsx?)$/.test(n) && !/\.(test|spec)\./.test(n));
const textoFront = fuentesFront.map(leer).join('\n');

/** Un template del front (`btn-${ID}-dia-${dia}`) como expresión regular. */
const patronDeTemplate = (template) =>
  new RegExp(`^${template.split(/\$\{[^}]+\}/).map((t) => t.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('.+')}$`);

// Prefijo con que el front nombra cada tipo de elemento (btn-guardar, input-nombre…). Si usa otros, E2E_PREFIJOS_ID
// (separados por coma). Sirve para reconocer un id que el front arma con un template (`input-${id}`).
const PREFIJOS = (process.env.E2E_PREFIJOS_ID ?? '').split(',').map((p) => p.trim()).filter(Boolean);
const PREFIJO_ELEMENTO = new RegExp(`^(${(PREFIJOS.length > 0 ? PREFIJOS : ['btn', 'input', 'select', 'check', 'img', 'link', 'txt']).join('|')})-`);

/** Lo fijo de un template sin el prefijo del elemento: en `input-${id}` no queda nada. */
const parteFija = (template) => template.replace(/\$\{[^}]+\}/g, '').replace(PREFIJO_ELEMENTO, '').replace(/-/g, '');

const idsFront = new Set();
const patronesFront = [];
for (const m of textoFront.matchAll(new RegExp(`(?:${escaparRegexAtributo}|\\bid)=(?:'([^']+)'|"([^"]+)"|\\{\`([^\`]+)\`\\})`, 'g'))) {
  if (m[1] || m[2]) idsFront.add(m[1] ?? m[2]);
  else if (m[3] && !m[3].includes('${')) idsFront.add(m[3]);
  // Un template genérico (`input-${id}`) aceptaría cualquier cosa: solo se usan los que tienen
  // algo fijo además del prefijo (`btn-${ID}-dia-${dia}`).
  else if (m[3] && parteFija(m[3]).length >= 3) patronesFront.push(patronDeTemplate(m[3]));
}

const escaparRegex = (texto) => texto.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');

/**
 * Cómo está un id de las pruebas en el front:
 *   'exacto'  -> está tal cual como identificador/id literal, o coincide con un template específico.
 *   'parcial' -> solo aparece su nombre sin el prefijo como texto entre comillas (el componente padre
 *                se lo pasa a un template genérico como `input-${id}`): probable, pero no seguro (AVISO).
 *   'no'      -> no está: la prueba va a fallar (HALLAZGO).
 * Nunca se acepta por "aparece en algún lado del texto": un pedazo de otro id no cuenta.
 */
const estadoEnFront = (id) => {
  if (id.includes('${')) {
    // Id armado en la prueba (`img-…-${marca}`): el front tiene que armarlo igual (`img-…-${…}`).
    const fijo = id.split('${')[0];
    return textoFront.includes('`' + fijo + '${') ? 'exacto' : 'no';
  }
  if (idsFront.has(id) || patronesFront.some((p) => p.test(id))) return 'exacto';
  const sinPrefijo = id.replace(PREFIJO_ELEMENTO, '');
  if (sinPrefijo !== id && new RegExp(`['"\`]${escaparRegex(sinPrefijo)}['"\`]`).test(textoFront)) return 'parcial';
  return 'no';
};

const fuentesE2e = [...archivos(path.join(raiz, 'src', 'paginas'), (n) => n.endsWith('.ts')), ...specs];
const usados = [];
for (const archivo of fuentesE2e) {
  const texto = leer(archivo);
  for (const m of texto.matchAll(/getByTestId\(\s*(['"`])([^'"`]+)\1/g)) usados.push({ id: m[2], archivo: relativo(archivo) });
  for (const m of texto.matchAll(/locator\(\s*(['"`])#([^'"`\s]+)\1/g)) usados.push({ id: m[2], archivo: relativo(archivo) });
}

const rotos = [];
const dudosos = [];
const verificados = new Set();
for (const { id, archivo } of usados) {
  const estado = fuentesFront.length === 0 ? 'sin-datos' : estadoEnFront(id);
  const fijo = id.includes('${') ? id.split('${')[0] : id;
  if (estado === 'exacto') verificados.add(fijo);
  else if (estado === 'parcial') {
    verificados.add(fijo);
    dudosos.push({ id, archivo });
  } else if (estado === 'no') rotos.push({ id, archivo });
}

// ---------------------------------------------------------------- 4. Pantallas sin página
const nombreArchivoRutas = (process.env.E2E_ARCHIVO_RUTAS ?? '').trim() || 'routes.ts';
const archivoRutas = archivos(srcFront, (n) => n === nombreArchivoRutas)[0];
const rutasFront = archivoRutas
  ? [...leer(archivoRutas).matchAll(/export const (\w+)\s*=\s*['"]([^'"]+)['"]/g)].map((m) => ({ nombre: m[1], ruta: m[2] }))
  : [];
const textoPaginas = archivos(path.join(raiz, 'src', 'paginas'), (n) => n.endsWith('.ts')).map(leer).join('\n');
const pantallasSinPagina = rutasFront.filter((r) => r.ruta !== '/' && !textoPaginas.includes(`'${r.ruta}'`) && !textoPaginas.includes(`"${r.ruta}"`));

// ---------------------------------------------------------------- 5. Identificadores del front sin prueba
const idsAutomation = new Set(
  [...textoFront.matchAll(new RegExp(`${escaparRegexAtributo}=(?:'([^']+)'|"([^"]+)")`, 'g'))].map((m) => m[1] ?? m[2])
);
const sinUsar = [...idsAutomation].filter((id) => ![...verificados].some((v) => id === v || id.startsWith(v))).sort();

// ---------------------------------------------------------------- Resultado
// Estado de cada sección, para que una skill no confunda "no encontré nada" con "no pude mirar".
const estados = {
  tareasSinPruebas: tareasPedidas.length === 0 ? 'SIN DATOS' : sinPruebas.length > 0 ? 'FALTA' : 'OK',
  selectores: fuentesFront.length === 0 ? 'SIN DATOS' : rotos.length > 0 ? 'HALLAZGO' : dudosos.length > 0 ? 'AVISO' : 'OK',
  pantallas: rutasFront.length === 0 ? 'SIN DATOS' : pantallasSinPagina.length > 0 ? 'FALTA' : 'OK'
};

const resultado = {
  fecha: new Date().toISOString(),
  estados,
  front: { ruta: relativo(rutaFront), archivosLeidos: fuentesFront.length },
  tareasConPruebas: [...porTarea.values()].sort((a, b) => a.tarea.localeCompare(b.tarea)),
  pruebasGenerales: generales,
  tareasSinPruebas: sinPruebas,
  selectoresRotos: rotos,
  selectoresDudosos: dudosos,
  pantallasSinPagina,
  automationIdsSinPrueba: sinUsar
};

if (comoJson) {
  process.stdout.write(`${JSON.stringify(resultado, null, 2)}\n`);
  process.exit(0);
}

const linea = (texto = '') => console.log(texto);
linea(`\nCobertura de las pruebas de punta a punta — front leído: ${resultado.front.ruta} (${fuentesFront.length} archivos)\n`);

if (fuentesFront.length === 0) linea(`AVISO  No encontré el código del front en ${rutaFront} (¿E2E_RUTA_FRONT en el .env?): las verificaciones 3 a 5 quedan SIN DATOS.\n`);

linea('1. Tareas con pruebas');
if (resultado.tareasConPruebas.length === 0) linea('   (ninguna)');
for (const t of resultado.tareasConPruebas) {
  linea(`   #${t.tarea}: ${t.pruebas} prueba(s) en ${t.archivos.join(', ')}${t.pendientes.length ? ` — ${t.pendientes.length} pendiente(s)` : ''}`);
  for (const p of t.pendientes) linea(`      pendiente: ${p}`);
}
for (const g of generales) linea(`   (general) ${g.archivo}: ${g.pruebas} prueba(s)`);

linea('\n2. Tareas sin pruebas');
if (tareasPedidas.length === 0) linea('   SIN DATOS: pasá la lista con --tareas 12,15 (la arma la IA desde el tablero).');
else if (sinPruebas.length === 0) linea(`   OK: las ${tareasPedidas.length} Tareas pedidas tienen pruebas.`);
else for (const t of sinPruebas) linea(`   FALTA  #${t}: no hay ninguna prueba con ese número.`);

linea('\n3. Selectores que el front ya no tiene');
if (fuentesFront.length === 0) linea('   SIN DATOS');
else if (rotos.length === 0) linea(`   OK: los ${usados.length} selectores usados existen en el front.`);
else {
  for (const r of rotos) linea(`   HALLAZGO  "${r.id}" (en ${r.archivo}): no está en el front. Esa prueba va a fallar.`);
  for (const d of dudosos)
    linea(`   AVISO     "${d.id}" (en ${d.archivo}): no está literal; el front lo arma con un id que le pasa otro componente. Verificarlo.`);
}

linea('\n4. Pantallas del front sin página en src/paginas/');
if (rutasFront.length === 0) linea(`   SIN DATOS: no encontré ${nombreArchivoRutas} en el front.`);
else if (pantallasSinPagina.length === 0) linea('   OK: todas las pantallas tienen su página.');
else for (const p of pantallasSinPagina) linea(`   FALTA  ${p.nombre} (${p.ruta}): no tiene clase en src/paginas/.`);

linea(`\n5. Identificadores (${atributo}) del front que ninguna prueba usa (informativo): ${sinUsar.length}`);
for (const id of sinUsar) linea(`   ${id}`);
linea();
