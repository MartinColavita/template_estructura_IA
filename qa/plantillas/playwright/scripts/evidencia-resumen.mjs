// Resumen de la evidencia de una Tarea, listo para que la IA lo use sin interpretar nada a mano.
// Sin IA: siempre da lo mismo. Lo lee la skill que corre las pruebas y publica el resultado (y anda igual en Claude y en
// Gemini: se lee por la terminal, aunque la carpeta evidencias/ esté ignorada por git).
//
// Uso:
//   node scripts/evidencia-resumen.mjs <tarea> --desde <fecha ISO UTC>   la evidencia de ESTA corrida
//   node scripts/evidencia-resumen.mjs <tarea> --archivo <nombre.json>   una evidencia puntual
//   node scripts/evidencia-resumen.mjs <tarea>                           la más nueva, y la lista de todas
// Opciones:
//   --sin-adjunto    el comentario no menciona un archivo adjunto
//   --sin-detalle    comentario reducido: sin adjunto, sin el detalle de las fallas, sin los motivos
//                    de las pendientes y sin el texto de los errores (todo eso puede citar datos de la
//                    pantalla). Quedan el ambiente, la fecha, las cifras, el nombre y el resultado de
//                    cada prueba, y el nombre del informe, que queda sólo en la máquina de quien corrió.
//                    Es lo que sale por defecto fuera de local (ver abajo); en local se puede pedir.
//   --datos-de-prueba  sólo para una corrida en DESA pedida con datos de prueba (no los reales del ambiente), y
//                    confirmada así por la persona: el comentario sale completo y se puede adjuntar.
//
// Fuera de local el comentario sale REDUCIDO por defecto: en DESA las pruebas usan los datos de la
// base del ambiente, y las capturas, los videos y los textos de la pantalla pueden traerlos (regla 2 de
// «Redacción y carga de tickets» del AGENTS.md del repositorio: sin PHI en el tablero). DESA sale completo sólo con
// --datos-de-prueba; una corrida externa o de ambiente desconocido, nunca.
//   --pide-desa      se acepta por compatibilidad, sin efecto: el cierre se propone sólo en DESA.
//
// Criterio de ambiente: en local se puede adjuntar y el comentario termina con «a la espera de la
// prueba en el ambiente desplegado (DESA)»; el cierre se propone sólo con una corrida en DESA.
//
// Devuelve un JSON con:
//   estado: OK | SIN DATOS (y motivo)
//   evidencia: la del .json, más formato (1 = viejo), resultadoEfectivo, titulo, archivoHtml (ruta
//              absoluta), fechaArgentina y bytes
//   propuestaDeCierre: { permitida, motivos[] }  (lo que sale de la evidencia; las Tareas de desarrollo,
//              sus MR y sus pendientes los mira la skill)
//   adjuntarRecomendado: false si la corrida no arrancó, si el HTML no está o si el comentario es reducido
//   comentarioReducido: true fuera de local (salvo DESA con --datos-de-prueba) o con --sin-detalle
//   comentarioHtml / comentarioMarkdown: el mismo comentario para la tarjeta, con todo escapado, en el formato que
//              muestra el tablero de DEC-006 (HTML o Markdown: el que corresponda lo elige quien publica)
//   candidatos: todas las evidencias de la Tarea, de la más nueva a la más vieja
// Sale con 0 aunque no encuentre nada (es un informe, no un test); con 2 si el uso es inválido
// (también si --desde o --archivo vienen sin valor). Con varias evidencias posteriores a --desde,
// toma la más nueva. La carpeta de las evidencias es E2E_CARPETA_EVIDENCIAS (por defecto, evidencias/).

import dotenv from 'dotenv';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const FORMATO_CONOCIDO = 2;
const raiz = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
dotenv.config({ path: path.join(raiz, '.env'), quiet: true });
const args = process.argv.slice(2);
const tarea = (args[0] ?? '').replace(/^#/, '').trim();
const salir = (objeto, codigo = 0) => {
  process.stdout.write(`${JSON.stringify(objeto, null, 2)}\n`);
  process.exit(codigo);
};

// Una opción que pide valor y no lo trae es un error, no "sin filtro": si la fecha llegó vacía
// (una variable de la terminal que se perdió), tomar la más nueva cargaría una evidencia vieja
// como si fuera de esta corrida.
const opcion = (nombre) => {
  const i = args.indexOf(nombre);
  if (i === -1) return undefined;
  const valor = args[i + 1];
  if (valor === undefined || valor.trim() === '' || valor.startsWith('--')) {
    salir({ estado: 'ERROR', motivo: `${nombre} va seguido de un valor y vino vacío. Pegá el valor literal, no una variable.` }, 2);
  }
  return valor;
};
const desde = opcion('--desde');
const archivoPedido = opcion('--archivo');
const pideDesa = args.includes('--pide-desa');
const sinDetallePedido = args.includes('--sin-detalle');
const conDatosPrueba = args.includes('--datos-de-prueba');
const sinAdjuntoPedido = args.includes('--sin-adjunto');

if (!/^\d{1,7}$/.test(tarea)) salir({ estado: 'ERROR', motivo: 'Uso: node scripts/evidencia-resumen.mjs <tarea> [--desde <ISO>] [--archivo <x.json>] [--pide-desa]' }, 2);
const desdeMs = desde === undefined ? undefined : Date.parse(desde);
if (desde !== undefined && Number.isNaN(desdeMs)) salir({ estado: 'ERROR', motivo: `--desde no es una fecha válida: "${desde}"` }, 2);

// ---------------------------------------------------------------- Las evidencias de la Tarea
const carpetaEvidencias = (process.env.E2E_CARPETA_EVIDENCIAS ?? '').trim() || 'evidencias';
const carpeta = path.join(raiz, carpetaEvidencias, tarea);
const leerEvidencia = (nombre) => {
  try {
    const json = JSON.parse(fs.readFileSync(path.join(carpeta, nombre), 'utf8'));
    return { nombre, json, fechaMs: Date.parse(json.fecha ?? '') };
  } catch {
    return null;
  }
};
const todas = (fs.existsSync(carpeta) ? fs.readdirSync(carpeta) : [])
  .filter((n) => n.endsWith('.json'))
  .map(leerEvidencia)
  .filter((e) => e !== null && !Number.isNaN(e.fechaMs))
  .sort((a, b) => b.fechaMs - a.fechaMs);

const formatoDe = (json) => (typeof json.formato === 'number' ? json.formato : 1);
const candidatos = todas.map(({ nombre, json }) => ({
  archivo: nombre,
  fecha: json.fecha,
  fechaArgentina: aHoraArgentina(json.fecha),
  formato: formatoDe(json),
  ambienteClave: json.ambienteClave ?? 'SIN DATOS',
  resultado: resultadoEfectivoDe(json),
  informe: json.informe
}));

let elegida;
if (archivoPedido) elegida = todas.find((e) => e.nombre === archivoPedido);
else if (desdeMs !== undefined) elegida = todas.find((e) => e.fechaMs > desdeMs);
else elegida = todas[0];

if (!elegida) {
  salir({
    estado: 'SIN DATOS',
    motivo: archivoPedido
      ? `No existe ${carpetaEvidencias}/${tarea}/${archivoPedido}.`
      : desdeMs !== undefined
        ? `No hay ninguna evidencia de la Tarea #${tarea} posterior a ${desde}: la corrida no dejó evidencia.`
        : `No hay evidencias de la Tarea #${tarea}.`,
    candidatos
  });
}

// ---------------------------------------------------------------- Lo que sale de la evidencia
const json = elegida.json;
const formato = formatoDe(json);
if (formato > FORMATO_CONOCIDO) {
  salir({
    estado: 'ERROR',
    motivo: `La evidencia tiene formato ${formato} y este script conoce hasta el ${FORMATO_CONOCIDO}: hay que actualizar el script y la skill.`
  }, 0);
}

const pruebas = json.pruebas ?? { total: 0, aprobadas: 0, fallidas: 0, pendientes: 0 };
const errores = Array.isArray(json.errores) ? json.errores : [];
const resultado = resultadoEfectivoDe(json);
// El ambiente se toma si la evidencia lo trae (aunque sea anterior al número de formato); si no, SIN DATOS.
const ambienteClave = json.ambienteClave ? json.ambienteClave : 'SIN DATOS';
// Completo sólo en local, o en DESA con --datos-de-prueba. Todo lo demás (DESA con los datos de su
// base, externo, sin-ambiente, SIN DATOS) sale reducido y sin adjunto: la barrera no depende de la skill.
const completoPermitido = ambienteClave === 'local' || (ambienteClave === 'desa' && conDatosPrueba);
const sinDetalle = sinDetallePedido || !completoPermitido;
const sinAdjunto = sinAdjuntoPedido || sinDetalle;
const noArranco = errores.length > 0 && pruebas.total === 0;
const titulo =
  resultado === 'aprobada' ? 'En verde'
  : resultado === 'con-pendientes' ? 'Con pendientes'
  : resultado === 'sin-ejecutar' ? 'Sin ejecutar'
  : noArranco ? 'No arrancó'
  : 'Con fallas';

const motivos = [];
if (formato < 2) motivos.push('Es una evidencia anterior al formato actual: su resultado se recalculó con las cifras. Para proponer un cierre, generá una nueva.');
if (ambienteClave === 'SIN DATOS') motivos.push('No se sabe en qué ambiente se corrió.');
if (resultado !== 'aprobada') motivos.push(`El resultado es "${titulo}", no "En verde".`);
if (errores.length > 0) motivos.push('La corrida tuvo errores fuera de las pruebas.');
if (ambienteClave === 'externo') motivos.push('La corrida fue externa (contra una URL de otra máquina).');
// El cierre se propone solo con la prueba en el ambiente desplegado (DESA): local prueba el
// comportamiento con datos de prueba, no reemplaza la prueba en el ambiente. (--pide-desa se sigue
// aceptando, pero ya no cambia nada: vale para todas las Tareas.)
if (ambienteClave === 'local') motivos.push('La corrida fue en local: el cierre se propone solo con la prueba en el ambiente desplegado (DESA).');
if (!['local', 'desa', 'externo', 'SIN DATOS'].includes(ambienteClave)) motivos.push('El ambiente no es local ni desa.');

const archivoHtml = path.join(carpeta, json.informe ?? '');
const bytes = fs.existsSync(archivoHtml) ? fs.statSync(archivoHtml).size : 0;

// ---------------------------------------------------------------- El comentario
const esc = (t) => String(t ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
const sinPuntoFinal = (t) => String(t ?? '').trim().replace(/\.$/, '');
/** Para seguir después de dos puntos: "El campo…" → "el campo…" (sin tocar siglas). */
const seguido = (t) => {
  const s = sinPuntoFinal(t);
  return /^[A-ZÁÉÍÓÚÑ][a-záéíóúñ]/.test(s) ? s.charAt(0).toLowerCase() + s.slice(1) : s;
};
const cantidad = (n, singular, plural) => `${n} ${n === 1 ? singular : plural}`;
const etiquetaAmbiente = ambienteClave === 'SIN DATOS' ? 'SIN DATOS (evidencia sin ambiente)' : ambienteClave.toUpperCase();

const partes = [];
partes.push(`<p><b>Evidencia de las pruebas de punta a punta</b> · Tarea #${esc(tarea)} · ${esc(titulo)}</p>`);
partes.push('<ul>');
if (!sinAdjunto && !noArranco) {
  partes.push(`<li><b>Archivo adjunto:</b> ${esc(json.informe)}, el informe con el paso a paso, las capturas y el video de cada prueba</li>`);
}
if (sinDetalle) {
  partes.push(`<li><b>Evidencia:</b> ${esc(json.informe ?? elegida.nombre)}, que queda sólo en la máquina de quien corrió (no se adjunta)</li>`);
}
const detalleAmbiente = json.ambiente && json.ambiente.trim().toUpperCase() !== etiquetaAmbiente ? ` · ${esc(json.ambiente)}` : '';
partes.push(`<li><b>Probado en:</b> ${esc(etiquetaAmbiente)}${detalleAmbiente}</li>`);
partes.push(`<li><b>Fecha:</b> ${esc(aHoraArgentina(json.fecha))}, hora de Argentina</li>`);
if (pruebas.total > 0) {
  partes.push(
    `<li><b>Cifras:</b> ${cantidad(pruebas.aprobadas, 'aprobada', 'aprobadas')} · ${cantidad(pruebas.fallidas, 'fallida', 'fallidas')} · ` +
      `${cantidad(pruebas.pendientes, 'pendiente', 'pendientes')}, de ${pruebas.total}</li>`
  );
}
partes.push('</ul>');

if (errores.length > 0) {
  partes.push('<hr>');
  partes.push(`<h3>${noArranco ? 'La corrida no arrancó' : 'La corrida tuvo errores fuera de las pruebas'}</h3>`);
  if (sinDetalle) partes.push('<p>El detalle queda en la evidencia local.</p>');
  else partes.push(`<ul>${errores.map((e) => `<li>${esc(e)}</li>`).join('')}</ul>`);
}

const detalle = Array.isArray(json.detalle) ? json.detalle : [];
if (detalle.length > 0) {
  partes.push('<hr>', '<h3>Pruebas</h3>');
  partes.push('<table><tr><th>Prueba</th><th>Resultado</th></tr>');
  for (const d of detalle) {
    const motivo = d.motivo && !sinDetalle ? `: ${esc(seguido(d.motivo))}` : '';
    partes.push(`<tr><td>${esc(d.prueba)}</td><td>${esc(d.resultado)}${motivo}</td></tr>`);
  }
  partes.push('</table>');
}

const fallas = detalle.filter((d) => d.diagnostico);
if (fallas.length > 0 && sinDetalle) {
  partes.push('<p>El detalle de las fallas, las capturas y los videos quedan sólo en la evidencia local: fuera de local pueden traer datos reales.</p>');
} else if (fallas.length > 0) {
  partes.push('<hr>', '<h3>Qué falló y cómo solucionarlo</h3>');
  for (const f of fallas) {
    partes.push(`<p><b>${esc(f.prueba)}</b></p><ul>`);
    partes.push(`<li><b>Qué pasó:</b> ${esc(sinPuntoFinal(f.diagnostico))}</li>`);
    if (f.donde) partes.push(`<li><b>Dónde está el problema:</b> ${esc(f.donde)}${f.confianza ? ` (confianza ${esc(f.confianza)})` : ''}</li>`);
    if (f.causa) partes.push(`<li><b>Causa probable:</b> ${esc(f.causa)}</li>`);
    if (Array.isArray(f.solucion) && f.solucion.length > 0) {
      partes.push(`<li><b>Cómo solucionarlo:</b><ol>${f.solucion.map((s) => `<li>${esc(s)}</li>`).join('')}</ol></li>`);
    }
    if (Array.isArray(f.verificar) && f.verificar.length > 0) {
      partes.push(`<li><b>Para confirmarlo:</b><ul>${f.verificar.map((v) => `<li>${esc(v)}</li>`).join('')}</ul></li>`);
    }
    if (f.origenDiagnostico) partes.push(`<li><b>Diagnóstico:</b> ${esc(f.origenDiagnostico)}, orientativo</li>`);
    partes.push('</ul>');
  }
}

partes.push('<p>Esta evidencia no cambia el Estado de la tarjeta.</p>');
// Último párrafo, a propósito: es lo que tiene que quedar a la vista en la tarjeta.
if (ambienteClave !== 'desa') {
  const donde = ambienteClave === 'SIN DATOS' ? 'un ambiente desconocido' : ambienteClave.toUpperCase();
  partes.push(`<p><b>Probado en ${esc(donde)}: a la espera de la prueba en el ambiente desplegado (DESA).</b></p>`);
}

// El mismo comentario en Markdown, para un tablero de DEC-006 que muestra Markdown (el HTML de arriba es el del
// origen, tal cual). Texto crudo → Markdown, escapado lo mínimo para que un dato de la pantalla no arme formato; lo
// marcado con **así** sale en negrita.
const negrita = (t) => String(t ?? '').split(/\*\*/).map((x, i) => (i % 2 === 1 ? { b: x } : { t: x }));
const escMd = (t) => String(t ?? '').replace(/[\\`*[\]<>|]/g, '\\$&').replace(/\r?\n/g, ' ');
const enMd = (t) => negrita(t).map((x) => (x.b !== undefined ? `**${escMd(x.b)}**` : escMd(x.t))).join('');

const bloques = [];
const p = (texto) => bloques.push({ tipo: 'p', texto });
const titulo3 = (texto) => bloques.push({ tipo: 'h3', texto });
const linea = () => bloques.push({ tipo: 'hr' });
/** items: texto, o { texto, ordenada: [texto…] } / { texto, lista: [texto…] } para una sublista. */
const lista = (items) => bloques.push({ tipo: 'ul', items });
const tabla = (cabecera, filas) => bloques.push({ tipo: 'tabla', cabecera, filas });

p(`**Evidencia de las pruebas de punta a punta** · Tarea #${tarea} · ${titulo}`);
const datosGenerales = [];
if (!sinAdjunto && !noArranco) {
  datosGenerales.push(`**Archivo adjunto:** ${json.informe}, el informe con el paso a paso, las capturas y el video de cada prueba`);
}
if (sinDetalle) {
  datosGenerales.push(`**Evidencia:** ${json.informe ?? elegida.nombre}, que queda sólo en la máquina de quien corrió (no se adjunta)`);
}
const detalleAmbienteMd = json.ambiente && json.ambiente.trim().toUpperCase() !== etiquetaAmbiente ? ` · ${json.ambiente}` : '';
datosGenerales.push(`**Probado en:** ${etiquetaAmbiente}${detalleAmbienteMd}`);
datosGenerales.push(`**Fecha:** ${aHoraArgentina(json.fecha)}, hora de Argentina`);
if (pruebas.total > 0) {
  datosGenerales.push(
    `**Cifras:** ${cantidad(pruebas.aprobadas, 'aprobada', 'aprobadas')} · ${cantidad(pruebas.fallidas, 'fallida', 'fallidas')} · ` +
      `${cantidad(pruebas.pendientes, 'pendiente', 'pendientes')}, de ${pruebas.total}`
  );
}
lista(datosGenerales);

if (errores.length > 0) {
  linea();
  titulo3(noArranco ? 'La corrida no arrancó' : 'La corrida tuvo errores fuera de las pruebas');
  if (sinDetalle) p('El detalle queda en la evidencia local.');
  else lista(errores);
}

if (detalle.length > 0) {
  linea();
  titulo3('Pruebas');
  tabla(
    ['Prueba', 'Resultado'],
    detalle.map((d) => [d.prueba, `${d.resultado}${d.motivo && !sinDetalle ? `: ${seguido(d.motivo)}` : ''}`])
  );
}

if (fallas.length > 0 && sinDetalle) {
  p('El detalle de las fallas, las capturas y los videos quedan sólo en la evidencia local: fuera de local pueden traer datos reales.');
} else if (fallas.length > 0) {
  linea();
  titulo3('Qué falló y cómo solucionarlo');
  for (const f of fallas) {
    p(`**${f.prueba}**`);
    const items = [`**Qué pasó:** ${sinPuntoFinal(f.diagnostico)}`];
    if (f.donde) items.push(`**Dónde está el problema:** ${f.donde}${f.confianza ? ` (confianza ${f.confianza})` : ''}`);
    if (f.causa) items.push(`**Causa probable:** ${f.causa}`);
    if (Array.isArray(f.solucion) && f.solucion.length > 0) items.push({ texto: '**Cómo solucionarlo:**', ordenada: f.solucion });
    if (Array.isArray(f.verificar) && f.verificar.length > 0) items.push({ texto: '**Para confirmarlo:**', lista: f.verificar });
    if (f.origenDiagnostico) items.push(`**Diagnóstico:** ${f.origenDiagnostico}, orientativo`);
    lista(items);
  }
}

p('Esta evidencia no cambia el Estado de la tarjeta.');
// Último párrafo, a propósito: es lo que tiene que quedar a la vista en la tarjeta.
if (ambienteClave !== 'desa') {
  const dondeMd = ambienteClave === 'SIN DATOS' ? 'un ambiente desconocido' : ambienteClave.toUpperCase();
  p(`**Probado en ${dondeMd}: a la espera de la prueba en el ambiente desplegado (DESA).**`);
}

const dibujarMd = (b) => {
  if (b.tipo === 'p') return `${enMd(b.texto)}\n`;
  if (b.tipo === 'h3') return `### ${escMd(b.texto)}\n`;
  if (b.tipo === 'hr') return '---\n';
  if (b.tipo === 'tabla') {
    return `| ${b.cabecera.map(escMd).join(' | ')} |\n| ${b.cabecera.map(() => '---').join(' | ')} |\n${b.filas
      .map((f) => `| ${f.map(escMd).join(' | ')} |`)
      .join('\n')}\n`;
  }
  const item = (i) =>
    typeof i === 'string'
      ? `- ${enMd(i)}`
      : [`- ${enMd(i.texto)}`, ...(i.ordenada ?? []).map((x, n) => `  ${n + 1}. ${escMd(x)}`), ...(i.lista ?? []).map((x) => `  - ${escMd(x)}`)].join('\n');
  return `${b.items.map(item).join('\n')}\n`;
};

const comentarioMarkdown = bloques.map(dibujarMd).join('\n');

salir({
  estado: 'OK',
  evidencia: {
    ...json,
    formato,
    resultadoEfectivo: resultado,
    ambienteClave,
    titulo,
    archivo: elegida.nombre,
    archivoHtml,
    bytes,
    fechaArgentina: aHoraArgentina(json.fecha)
  },
  propuestaDeCierre: { permitida: motivos.length === 0, motivos },
  adjuntarRecomendado: !noArranco && bytes > 0 && !sinDetalle,
  comentarioReducido: sinDetalle,
  comentarioHtml: partes.join('\n'),
  comentarioMarkdown,
  candidatos
});

// ---------------------------------------------------------------- Ayudas (declaradas como function para usarlas arriba)
function aHoraArgentina(fechaIso) {
  const ms = Date.parse(fechaIso ?? '');
  if (Number.isNaN(ms)) return 'SIN DATOS';
  // Argentina: UTC-3, sin horario de verano.
  const d = new Date(ms - 3 * 60 * 60 * 1000);
  const dos = (n) => String(n).padStart(2, '0');
  return `${d.getUTCFullYear()}-${dos(d.getUTCMonth() + 1)}-${dos(d.getUTCDate())} ${dos(d.getUTCHours())}:${dos(d.getUTCMinutes())}`;
}

/** El resultado: el del .json en el formato actual; recalculado con las cifras en el formato viejo
 *  (ahí "aprobada" podía tener pruebas pendientes). */
function resultadoEfectivoDe(j) {
  if (typeof j.formato === 'number' && j.formato >= 2) return j.resultado;
  const p = j.pruebas ?? { total: 0, aprobadas: 0, fallidas: 0, pendientes: 0 };
  if (p.fallidas > 0 || (Array.isArray(j.errores) && j.errores.length > 0) || j.resultado === 'fallida') return 'fallida';
  if (p.aprobadas === 0) return 'sin-ejecutar';
  if (p.pendientes > 0) return 'con-pendientes';
  return 'aprobada';
}
