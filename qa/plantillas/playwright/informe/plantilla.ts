import type { Adjunto, DatosInforme, Diagnostico, ErrorInforme, PasoInforme, PruebaInforme } from './modelo';

/**
 * El informe HTML, en castellano, autocontenido en su estilo. Las capturas y el video son adjuntos de la carpeta del
 * informe (adjuntos/NNNN.ext); la evidencia de una historia los incrusta (ver evidencia.ts).
 */

const esc = (texto: string | undefined): string =>
  (texto ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');

const segundos = (ms: number): string => `${(ms / 1000).toFixed(1).replace('.', ',')} s`;

const ESTADO_GENERAL: Record<DatosInforme['estadoGeneral'], string> = {
  passed: 'Aprobada',
  failed: 'Con fallas',
  timedout: 'Se cortó por tiempo',
  interrupted: 'Interrumpida'
};

const ESTILO = `
body{font-family:system-ui,Segoe UI,Arial,sans-serif;margin:0;background:#f4f5f7;color:#1d2330;line-height:1.45}
header{background:#1d2330;color:#fff;padding:20px 28px}
header h1{margin:0 0 4px;font-size:22px} header p{margin:0;opacity:.8;font-size:14px}
main{padding:20px 28px;max-width:1200px}
.externo{background:#b42318;color:#fff;padding:12px 28px;font-weight:600}
.local{background:#e7f6ec;color:#11582b;padding:8px 28px;font-size:14px}
.tarjetas{display:flex;gap:12px;flex-wrap:wrap;margin:16px 0}
.tarjeta{background:#fff;border-radius:8px;padding:12px 16px;min-width:130px;box-shadow:0 1px 2px rgba(0,0,0,.08)}
.tarjeta b{display:block;font-size:24px} .tarjeta span{font-size:13px;color:#5b6475}
.bloque{background:#fff;border-radius:8px;padding:14px 18px;margin:14px 0;box-shadow:0 1px 2px rgba(0,0,0,.08)}
.bloque h2{font-size:16px;margin:0 0 8px}
table{border-collapse:collapse;width:100%;font-size:14px} td,th{text-align:left;padding:5px 8px;border-bottom:1px solid #e6e8ee;vertical-align:top}
details{background:#fff;border-radius:8px;margin:10px 0;box-shadow:0 1px 2px rgba(0,0,0,.08)}
details>summary{padding:12px 16px;cursor:pointer;font-weight:600;display:flex;gap:10px;align-items:center}
details>div{padding:0 16px 14px}
.chip{font-size:12px;padding:2px 8px;border-radius:10px;font-weight:600}
.aprobado{background:#e7f6ec;color:#11582b} .fallido{background:#fdecea;color:#b42318}
.pendiente,.omitido{background:#fff4e0;color:#8a5a00} .interrumpido{background:#e8ebf2;color:#3c4658}
.paso{border-left:3px solid #c9ced9;padding:6px 10px;margin:8px 0}
.paso.error{border-color:#b42318}
.paso img{max-width:100%;border:1px solid #d9dde6;border-radius:6px;margin-top:6px}
pre{background:#f1f3f7;padding:10px;border-radius:6px;overflow:auto;font-size:12px;white-space:pre-wrap}
.diag{background:#fff8e6;border-left:3px solid #d99a00;padding:10px 14px;border-radius:6px}
video{max-width:100%;margin-top:6px} small{color:#5b6475}
`;

const chip = (estado: string, texto: string): string => `<span class="chip ${esc(estado)}">${esc(texto)}</span>`;

const capturas = (lista: Adjunto[]): string =>
  lista.map((c) => `<img src="${esc(c.ruta)}" alt="${esc(c.nombre)}" loading="lazy">`).join('');

const pasoHtml = (paso: PasoInforme): string => `
  <div class="paso${paso.error ? ' error' : ''}">
    <b>${esc(paso.titulo)}</b> <small>${segundos(paso.duracionMs)}</small>
    ${paso.error ? `<pre>${esc(paso.error)}</pre>` : ''}
    ${capturas(paso.capturas)}
    ${paso.acciones.length ? `<small>${paso.acciones.map((a) => esc(a.titulo)).join(' · ')}</small>` : ''}
  </div>`;

const errorHtml = (e: ErrorInforme): string =>
  `<pre>${esc(e.mensaje)}${e.ubicacion ? `\n\nUbicación: ${esc(e.ubicacion)}` : ''}${e.fragmento ? `\n\n${esc(e.fragmento)}` : ''}</pre>`;

const diagnosticoHtml = (d: Diagnostico): string => `
  <div class="diag">
    <b>Diagnóstico por reglas:</b> ${esc(d.resumen)}
    <p><b>Dónde está el problema:</b> ${esc(d.lado)} · <b>Confianza:</b> ${esc(d.confianza)}</p>
    <p><b>Causa probable:</b> ${esc(d.causa)}</p>
    <p><b>Cómo solucionarlo:</b></p><ol>${d.solucion.map((s) => `<li>${esc(s)}</li>`).join('')}</ol>
    <p><b>Qué mirar para confirmarlo:</b> ${d.verificar.map(esc).join(' · ')}</p>
  </div>`;

const pruebaHtml = (p: PruebaInforme): string => {
  const etiquetas = [...p.historias.map((h) => `Historia #${h}`), ...p.etiquetas].map(esc).join(' · ');
  return `
  <details${p.estado === 'fallido' ? ' open' : ''}>
    <summary>${esc(p.id)} ${esc(p.titulo)} ${chip(p.estado, p.estadoTexto)} <small>${segundos(p.duracionMs)}</small></summary>
    <div>
      <p><small>${esc(p.archivo)}:${p.linea}${etiquetas ? ` · ${etiquetas}` : ''}</small></p>
      ${p.motivoPendiente ? `<p><b>Pendiente:</b> ${esc(p.motivoPendiente)}</p>` : ''}
      ${p.diagnostico ? diagnosticoHtml(p.diagnostico) : ''}
      ${p.errores.map(errorHtml).join('')}
      ${p.pasos.map(pasoHtml).join('')}
      ${p.capturasSueltas.length ? `<p><b>Capturas sueltas</b></p>${capturas(p.capturasSueltas)}` : ''}
      ${p.video ? `<p><b>Video</b></p><video controls preload="metadata" src="${esc(p.video.ruta)}"></video>` : ''}
      ${p.registro && (p.registro.red.length || p.registro.consola.length) ? `<p><b>Red y consola</b></p><pre>${esc(JSON.stringify(p.registro, null, 2))}</pre>` : ''}
      ${p.codigoTest ? `<p><b>Código alrededor del fallo</b></p><pre>${esc(p.codigoTest)}</pre>` : ''}
      ${p.contextoPantalla ? `<p><b>Pantalla al fallar (árbol de accesibilidad)</b></p><pre>${esc(p.contextoPantalla)}</pre>` : ''}
      ${p.traza ? `<p><small>Traza técnica: ${esc(p.traza.ruta)}</small></p>` : ''}
    </div>
  </details>`;
};

export const generarHtml = (datos: DatosInforme): string => {
  const pruebas = datos.pruebas;
  const cuenta = (e: PruebaInforme['estado']): number => pruebas.filter((p) => p.estado === e).length;
  const veredicto = pruebas.length === 0 ? 'Sin pruebas' : ESTADO_GENERAL[datos.estadoGeneral];
  const externo = datos.ambiente?.clave === 'externo';
  const resumen = datos.resumen;
  return `<!doctype html>
<html lang="es-AR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>${esc(datos.titulo)}</title>
<style>${ESTILO}</style>
</head>
<body>
${externo ? `<div class="externo">AMBIENTE EXTERNO: ${esc(datos.ambiente?.nombre)}. Los datos pueden ser reales: no es una corrida de prueba local.</div>` : ''}
<header>
  <h1>${esc(datos.titulo)}</h1>
  <p>${esc(datos.proyecto)} · ${esc(datos.inicio.toLocaleString('es-AR'))} · duración ${segundos(datos.duracionMs)} · Veredicto: ${esc(veredicto)}</p>
</header>
<main>
  ${datos.ambiente && !externo ? `<div class="local">Ambiente: ${esc(datos.ambiente.nombre)}. Datos de prueba.</div>` : ''}
  <div class="tarjetas">
    <div class="tarjeta"><b>${pruebas.length}</b><span>ejecutadas</span></div>
    <div class="tarjeta"><b>${cuenta('aprobado')}</b><span>aprobadas</span></div>
    <div class="tarjeta"><b>${cuenta('fallido')}</b><span>fallidas</span></div>
    <div class="tarjeta"><b>${cuenta('pendiente')}</b><span>pendientes</span></div>
    <div class="tarjeta"><b>${cuenta('omitido')}</b><span>omitidas</span></div>
  </div>
  ${resumen ? `<div class="bloque"><h2>Resumen</h2><p>${esc(resumen.texto)}</p>${resumen.proximos.length ? `<p><b>Próximos pasos</b></p><ul>${resumen.proximos.map((x) => `<li>${esc(x)}</li>`).join('')}</ul>` : ''}</div>` : ''}
  ${datos.erroresGlobales.length ? `<div class="bloque"><h2>Errores de la corrida</h2>${datos.erroresGlobales.map(errorHtml).join('')}</div>` : ''}
  <div class="bloque"><h2>Contexto</h2><table>${Object.entries(datos.contexto)
    .filter(([, v]) => v !== '')
    .map(([k, v]) => `<tr><th>${esc(k)}</th><td>${esc(v)}</td></tr>`)
    .join('')}</table></div>
  <h2>Pruebas</h2>
  ${pruebas.length ? pruebas.map(pruebaHtml).join('') : '<p>No se ejecutó ninguna prueba.</p>'}
</main>
</body>
</html>
`;
};
