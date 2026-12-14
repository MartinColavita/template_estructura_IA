import type { Adjunto, DatosInforme, Diagnostico, ErrorInforme, Lado, PasoInforme, RegistroNavegador, TestInforme } from './modelo';
import { esInterrumpida, nombrePaso, seguido } from './resumen';

/** El HTML del informe: un solo archivo, sin dependencias externas, listo para imprimir. */

const esc = (texto: string | number | undefined): string =>
  String(texto ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');

const duracion = (ms: number): string => {
  if (ms < 1000) return `${ms} ms`;
  const s = ms / 1000;
  if (s < 60) return `${s.toFixed(1).replace('.', ',')} s`;
  const total = Math.round(s);
  return `${Math.floor(total / 60)} min ${total % 60} s`;
};

const fechaHora = (fecha: Date): string =>
  fecha.toLocaleString('es-AR', { dateStyle: 'long', timeStyle: 'medium', timeZone: 'America/Argentina/Buenos_Aires' });

const hora = (fecha: Date): string =>
  fecha.toLocaleTimeString('es-AR', { timeStyle: 'medium', timeZone: 'America/Argentina/Buenos_Aires' });

const ICONOS = {
  aprobado: '<svg viewBox="0 0 20 20" aria-hidden="true"><path d="M8.2 13.6 4.6 10l-1.2 1.2 4.8 4.8 9-9-1.2-1.2z"/></svg>',
  fallido:
    '<svg viewBox="0 0 20 20" aria-hidden="true"><path d="m11.2 10 4.4-4.4-1.2-1.2L10 8.8 5.6 4.4 4.4 5.6 8.8 10l-4.4 4.4 1.2 1.2 4.4-4.4 4.4 4.4 1.2-1.2z"/></svg>',
  omitido: '<svg viewBox="0 0 20 20" aria-hidden="true"><path d="M4 9.2h12v1.6H4z"/></svg>',
  pendiente:
    '<svg viewBox="0 0 20 20" aria-hidden="true"><path d="M10 2a8 8 0 1 0 0 16 8 8 0 0 0 0-16zm0 14.4a6.4 6.4 0 1 1 0-12.8 6.4 6.4 0 0 1 0 12.8zM10.8 6H9.2v4.8l4 2.4.8-1.3-3.2-1.9z"/></svg>'
} as const;

const insignia = (estado: TestInforme['estado'], texto: string): string =>
  `<span class="insignia insignia--${estado}">${ICONOS[estado]}${esc(texto)}</span>`;

const bloqueError = (error: ErrorInforme, indice: number): string => `
  <div class="error">
    <div class="error__titulo">Error${indice > 0 ? ` ${indice + 1}` : ''}${error.ubicacion ? ` <span class="error__donde">en ${esc(error.ubicacion)}</span>` : ''}</div>
    <pre class="error__mensaje">${esc(error.mensaje)}</pre>
    ${error.fragmento ? `<div class="error__subtitulo">Línea donde falló</div><pre class="codigo">${esc(error.fragmento)}</pre>` : ''}
    ${error.pila ? `<details class="error__pila"><summary>Detalle técnico (pila completa)</summary><pre class="codigo">${esc(error.pila)}</pre></details>` : ''}
  </div>`;

const miniaturas = (capturas: Adjunto[], titulo = ''): string =>
  capturas.length === 0
    ? ''
    : `<div class="capturas">${capturas
        .map((c) => {
          const esError = c.nombre.startsWith('captura del error');
          const leyenda = esError ? 'Pantalla al fallar' : c.nombre === 'screenshot' ? 'Pantalla final' : 'Pantalla al terminar el paso';
          const rotulo = titulo ? `${titulo} · ${leyenda}` : leyenda;
          return `<figure class="captura${esError ? ' captura--error' : ''}"><a href="${esc(c.ruta)}" target="_blank" rel="noopener"><img src="${esc(c.ruta)}" alt="${esc(leyenda)}" data-titulo="${esc(rotulo)}" title="Clic para ampliar"></a><figcaption>${esc(leyenda)}</figcaption></figure>`;
        })
        .join('')}</div>`;

const bloquePaso = (paso: PasoInforme): string => {
  const estado = paso.error ? 'fallido' : 'aprobado';
  const [, numero = '', nombre = paso.titulo] = /^Paso (\d+): (.*)$/.exec(paso.titulo) ?? [];
  return `
  <li class="paso paso--${estado}">
    <div class="paso__marca">${numero}</div>
    <div class="paso__cuerpo">
      <div class="paso__cabecera">
        <span class="paso__titulo">${esc(nombre)}</span>
        <span class="paso__duracion">${duracion(paso.duracionMs)}</span>
      </div>
      ${paso.error ? `<div class="paso__error">${esc(paso.error)}</div>` : ''}
      ${
        paso.acciones.length > 0
          ? `<details class="acciones"><summary>${paso.acciones.length} ${paso.acciones.length === 1 ? 'acción' : 'acciones'} del navegador</summary><ol>${paso.acciones
              .map(
                (a) =>
                  `<li class="${a.error ? 'accion--error' : ''}"><span>${esc(a.titulo)}</span><span class="accion__duracion">${duracion(a.duracionMs)}</span>${a.error ? `<div class="accion__error">${esc(a.error)}</div>` : ''}</li>`
              )
              .join('')}</ol></details>`
          : ''
      }
      ${miniaturas(paso.capturas, `Paso ${numero}: ${nombre}`)}
    </div>
  </li>`;
};

/** La última captura del test, como portada del video (si no, el reproductor se ve negro). */
const portada = (test: TestInforme): string => {
  const ultima = [...test.pasos.flatMap((p) => p.capturas), ...test.capturasSueltas].pop();
  return ultima ? ` poster="${esc(ultima.ruta)}"` : '';
};

const LADOS: { clave: Lado; nombre: string }[] = [
  { clave: 'test', nombre: 'El test' },
  { clave: 'front', nombre: 'El front' },
  { clave: 'back', nombre: 'El back' },
  { clave: 'datos', nombre: 'Los datos' },
  { clave: 'ambiente', nombre: 'El ambiente' }
];

const nombreLado = (lado: Lado): string => LADOS.find((l) => l.clave === lado)?.nombre ?? 'Sin determinar';

const ICONO_IA =
  '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2.5l1.9 5.1 5.1 1.9-5.1 1.9L12 16.5l-1.9-5.1L5 9.5l5.1-1.9zM18.5 14l.9 2.4 2.4.9-2.4.9-.9 2.4-.9-2.4-2.4-.9 2.4-.9zM6 15.5l.7 1.8 1.8.7-1.8.7L6 20.5l-.7-1.8-1.8-.7 1.8-.7z"/></svg>';
const ICONO_REGLAS =
  '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M19.4 13a7.6 7.6 0 0 0 0-2l2.1-1.6-2-3.5-2.5 1a7.4 7.4 0 0 0-1.7-1L15 3.3h-4l-.4 2.6a7.4 7.4 0 0 0-1.7 1l-2.5-1-2 3.5L6.6 11a7.6 7.6 0 0 0 0 2l-2.2 1.6 2 3.5 2.5-1a7.4 7.4 0 0 0 1.7 1l.4 2.6h4l.4-2.6a7.4 7.4 0 0 0 1.7-1l2.5 1 2-3.5zM13 15.5a3.5 3.5 0 1 1 0-7 3.5 3.5 0 0 1 0 7z"/></svg>';

const chipLado = (lado: Lado): string => `<span class="chip-lado chip-lado--${lado}">${esc(nombreLado(lado))}</span>`;
const chipConfianza = (c: Diagnostico['confianza']): string => `<span class="confianza confianza--${c}">Confianza ${c}</span>`;

const tarjetaDiagnostico = (d: Diagnostico): string => {
  const esIa = d.origen === 'ia';
  return `
  <section class="diag diag--${d.origen}">
    <header class="diag__cabecera">
      <span class="diag__icono">${esIa ? ICONO_IA : ICONO_REGLAS}</span>
      <div class="diag__textos">
        <div class="diag__etiqueta">${esIa ? `Diagnóstico de IA · ${esc(d.modelo)}` : 'Diagnóstico automático (sin IA)'}</div>
        <div class="diag__resumen">${esc(d.resumen)}</div>
      </div>
      ${chipConfianza(d.confianza)}
    </header>
    <div class="lados" aria-label="Dónde está el problema">
      <span class="lados__titulo">Dónde está el problema</span>
      ${LADOS.map((l) => `<span class="lado${l.clave === d.lado ? ' lado--activo' : ''}">${esc(l.nombre)}</span>`).join('')}
      ${d.lado === 'desconocido' ? '<span class="lado lado--activo lado--desconocido">Sin determinar</span>' : ''}
    </div>
    <div class="diag__grilla">
      <div class="diag__bloque">
        <h4>Causa probable</h4>
        <p>${esc(d.causa)}</p>
      </div>
      <div class="diag__bloque">
        <h4>Cómo solucionarlo</h4>
        <ol class="solucion">${d.solucion.map((s) => `<li>${esc(s)}</li>`).join('')}</ol>
      </div>
    </div>
    ${d.verificar.length > 0 ? `<div class="diag__verificar"><h4>Para confirmarlo</h4><ul>${d.verificar.map((v) => `<li>${esc(v)}</li>`).join('')}</ul></div>` : ''}
    <p class="diag__nota">${esIa ? 'Diagnóstico orientativo generado por IA a partir del error, la pantalla, la red y el log del back. Confirmalo antes de cargar un Bug.' : 'Diagnóstico por reglas, a partir del tipo de error. Confirmalo antes de cargar un Bug.'}</p>
  </section>`;
};

const bloqueRegistro = (r: RegistroNavegador): string => `
  <section>
    <h3>Red y consola del navegador</h3>
    ${
      r.red.length > 0
        ? `<table class="tabla-red"><thead><tr><th>Método</th><th>URL</th><th class="num">Estado</th></tr></thead><tbody>${r.red
            .map(
              (p) =>
                `<tr><td><code>${esc(p.metodo)}</code></td><td class="url">${esc(p.url)}</td><td class="num"><span class="estado-red">${esc(p.estado)}</span></td></tr>`
            )
            .join('')}</tbody></table>`
        : '<p class="nota">Ningún pedido falló.</p>'
    }
    ${r.consola.length > 0 ? `<ul class="consola">${r.consola.map((c) => `<li>${esc(c)}</li>`).join('')}</ul>` : ''}
  </section>`;

const tarjetaTest = (test: TestInforme, indice: number): string => {
  const abierto = test.estado === 'fallido' ? ' open' : '';
  const motivo = test.motivoPendiente ?? test.anotaciones.find((a) => a.tipo === 'fixme' || a.tipo === 'skip')?.descripcion;
  return `
  <details class="test test--${test.estado}" id="test-${indice + 1}"${abierto}>
    <summary class="test__resumen">
      <span class="test__numero">${indice + 1}</span>
      <span class="test__nombres">
        ${test.grupo ? `<span class="test__grupo">${esc(test.grupo)}</span>` : ''}
        <span class="test__titulo">${esc(test.titulo)}</span>
      </span>
      <span class="test__lado">${insignia(test.estado, test.estadoTexto)}<span class="test__duracion">${duracion(test.duracionMs)}</span></span>
    </summary>
    <div class="test__detalle">
      <dl class="ficha">
        <div><dt>Archivo</dt><dd><code>${esc(test.archivo)}:${test.linea}</code></dd></div>
        <div><dt>Inicio</dt><dd>${hora(test.inicio)}</dd></div>
        <div><dt>Duración</dt><dd>${duracion(test.duracionMs)}</dd></div>
        <div><dt>Intento</dt><dd>${test.intento}</dd></div>
      </dl>
      ${test.estado === 'pendiente' ? `<div class="aviso">Test marcado como pendiente: no se ejecutó.${motivo ? ` <b>Motivo:</b> ${esc(motivo)}` : ' No tiene el motivo escrito en el test.'}</div>` : ''}
      ${test.diagnostico ? tarjetaDiagnostico(test.diagnostico) : ''}
      ${test.errores.length > 0 ? `<section><h3>Qué falló (detalle técnico)</h3>${test.errores.map(bloqueError).join('')}</section>` : ''}
      ${test.registro ? bloqueRegistro(test.registro) : ''}
      ${
        test.pasos.length > 0
          ? `<section><h3>Paso a paso</h3><ol class="pasos">${test.pasos.map(bloquePaso).join('')}</ol></section>`
          : test.estado === 'pendiente' || test.estado === 'omitido'
            ? ''
            : '<section><h3>Paso a paso</h3><p class="vacio">El test no registró pasos.</p></section>'
      }
      ${test.capturasSueltas.length > 0 ? `<section><h3>Capturas</h3>${miniaturas(test.capturasSueltas, test.titulo)}</section>` : ''}
      ${
        test.video
          ? `<section><h3>Video de la ejecución</h3><video class="video" controls preload="metadata"${portada(test)} src="${esc(test.video.ruta)}"></video><p class="nota"><a href="${esc(test.video.ruta)}" download>Descargar el video</a></p></section>`
          : ''
      }
      ${
        test.traza
          ? `<section><h3>Traza técnica</h3><p class="nota">Para revisar cada acción con el DOM, la red y la consola: <code>npx playwright show-trace "${esc(test.traza.ruta)}"</code> (desde la carpeta de este informe). <a href="${esc(test.traza.ruta)}" download>Descargar la traza</a></p></section>`
          : ''
      }
    </div>
  </details>`;
};

/**
 * La franja de arriba de todo: dónde se probó, bien grande. Una corrida en local (datos de prueba,
 * base en memoria) no vale como prueba en un ambiente, y eso tiene que verse sin leer nada más.
 * Una corrida EXTERNA va en rojo: la pantalla podría tener datos reales de personas, así que el informe
 * y sus capturas no se comparten ni se adjuntan a una tarjeta sin revisarlos.
 */
const franjaAmbiente = (datos: DatosInforme): string => {
  const a = datos.ambiente;
  if (!a) return '';
  const estilo = a.clave === 'externo' ? 'externo' : a.clave === 'local' ? 'local' : 'ambiente';
  const detalle =
    a.clave === 'local'
      ? 'Back y front levantados en esta máquina, con datos de prueba. Sirve para verificar el comportamiento; no reemplaza la prueba en un ambiente.'
      : a.clave === 'externo'
        ? 'Corrida desde esta máquina contra una URL externa (E2E_BASE_URL o E2E_API_URL): no son los datos de prueba locales ni la prueba formal en un ambiente. Los datos pueden ser reales: este informe y sus capturas no se comparten ni se adjuntan a una tarjeta. El diagnóstico con IA queda apagado.'
        : 'Back y front desplegados en el ambiente.';
  return `
    <section class="franja-ambiente franja-ambiente--${estilo}" aria-label="Dónde se probó">
      <div class="franja-ambiente__etiqueta">Probado en</div>
      <div class="franja-ambiente__nombre">${esc(a.clave.toUpperCase())}</div>
      <div class="franja-ambiente__detalle"><b>${esc(a.nombre)}</b> · <code>${esc(a.url)}</code><br>${esc(detalle)}</div>
    </section>`;
};

/** Arriba de todo, si hubo fallos: una línea por fallo con su diagnóstico. */
const panelDiagnosticos = (datos: DatosInforme): string => {
  const fallidos = datos.tests.map((t, i) => ({ t, i })).filter(({ t }) => t.estado === 'fallido' && t.diagnostico);
  if (fallidos.length === 0) return '';
  const ia = datos.analisisIa;
  return `
    <section class="panel panel--diag">
      <div class="panel__titulo-diag">
        <span class="diag__icono">${ia?.estado === 'hecho' ? ICONO_IA : ICONO_REGLAS}</span>
        <div>
          <h2>Diagnóstico de los fallos</h2>
          ${ia ? `<p class="nota nota--${ia.estado}">${esc(ia.detalle)}</p>` : ''}
        </div>
      </div>
      <table>
        <thead><tr><th class="num">#</th><th>Prueba</th><th>Qué pasó</th><th>Dónde</th><th>Confianza</th></tr></thead>
        <tbody>${fallidos
          .map(
            ({ t, i }) =>
              `<tr><td class="num">${i + 1}</td><td><a href="#test-${i + 1}">${esc(t.titulo)}</a></td><td>${esc(t.diagnostico!.resumen)}</td><td>${chipLado(t.diagnostico!.lado)}</td><td>${chipConfianza(t.diagnostico!.confianza)}</td></tr>`
          )
          .join('')}</tbody>
      </table>
    </section>`;
};

/**
 * Visor de capturas: un clic en una miniatura la abre en grande sobre la página; otro clic la
 * muestra en tamaño real (con desplazamiento), Esc cierra y las flechas pasan a la captura
 * anterior o siguiente de la misma prueba. Sin dependencias: anda igual en el informe y en la
 * evidencia autocontenida (ahí las imágenes van incrustadas y el visor reusa la misma, no la copia).
 */
const SVG_CERRAR = '<svg viewBox="0 0 20 20" aria-hidden="true"><path d="m11.2 10 4.4-4.4-1.2-1.2L10 8.8 5.6 4.4 4.4 5.6 8.8 10l-4.4 4.4 1.2 1.2 4.4-4.4 4.4 4.4 1.2-1.2z"/></svg>';
const SVG_ANTERIOR = '<svg viewBox="0 0 20 20" aria-hidden="true"><path d="M12.6 4.4 7 10l5.6 5.6 1.2-1.2L9.4 10l4.4-4.4z"/></svg>';
const SVG_SIGUIENTE = '<svg viewBox="0 0 20 20" aria-hidden="true"><path d="M7.4 4.4 13 10l-5.6 5.6-1.2-1.2 4.4-4.4-4.4-4.4z"/></svg>';
const VISOR = `
  <div class="visor" id="visor" hidden role="dialog" aria-modal="true" aria-label="Captura ampliada">
    <div class="visor__barra">
      <span class="visor__titulo"></span>
      <span class="visor__ayuda">Clic en la imagen: tamaño real · Esc: cerrar · flechas: otra captura</span>
      <span class="visor__contador"></span>
      <button type="button" class="visor__boton" data-accion="anterior" aria-label="Captura anterior">${SVG_ANTERIOR}</button>
      <button type="button" class="visor__boton" data-accion="siguiente" aria-label="Captura siguiente">${SVG_SIGUIENTE}</button>
      <button type="button" class="visor__boton" data-accion="cerrar" aria-label="Cerrar">${SVG_CERRAR}</button>
    </div>
    <div class="visor__lienzo"><img alt=""></div>
  </div>
  <script>
  (function () {
    var visor = document.getElementById('visor');
    if (!visor) return;
    var imagen = visor.querySelector('.visor__lienzo img');
    var titulo = visor.querySelector('.visor__titulo');
    var contador = visor.querySelector('.visor__contador');
    var lista = [], posicion = 0, origen = null;
    // En la evidencia autocontenida las miniaturas no tienen link: se las hace alcanzables con Tab.
    Array.prototype.forEach.call(document.querySelectorAll('.captura img'), function (img) {
      if (!img.closest('a')) { img.tabIndex = 0; img.setAttribute('role', 'button'); }
    });
    function mostrar(i) {
      posicion = (i + lista.length) % lista.length;
      var o = lista[posicion];
      imagen.src = o.currentSrc || o.src;
      imagen.alt = o.alt;
      titulo.textContent = o.getAttribute('data-titulo') || o.alt;
      contador.textContent = lista.length > 1 ? (posicion + 1) + ' de ' + lista.length : '';
      visor.classList.remove('visor--real');
    }
    function abrir(o) {
      var prueba = o.closest('.test') || document;
      lista = Array.prototype.slice.call(prueba.querySelectorAll('.captura img'));
      origen = o.closest('a') || o;
      visor.classList.toggle('visor--una', lista.length < 2);
      mostrar(Math.max(0, lista.indexOf(o)));
      visor.hidden = false;
      document.body.style.overflow = 'hidden';
      visor.querySelector('[data-accion="cerrar"]').focus();
    }
    function cerrar() {
      visor.hidden = true;
      imagen.removeAttribute('src');
      document.body.style.overflow = '';
      if (origen && origen.focus) origen.focus();
    }
    /** La miniatura de un clic o de un Enter: sobre la imagen o sobre su link. */
    function miniaturaDe(objetivo) {
      var figura = objetivo && objetivo.closest ? objetivo.closest('.captura') : null;
      return figura && !visor.contains(figura) ? figura.querySelector('img') : null;
    }
    document.addEventListener('click', function (e) {
      var o = miniaturaDe(e.target);
      if (!o) return;
      e.preventDefault();
      abrir(o);
    });
    visor.addEventListener('click', function (e) {
      var boton = e.target.closest('[data-accion]');
      if (boton) {
        var accion = boton.getAttribute('data-accion');
        if (accion === 'cerrar') cerrar();
        else mostrar(posicion + (accion === 'siguiente' ? 1 : -1));
        return;
      }
      if (e.target === imagen) visor.classList.toggle('visor--real');
      else if (!e.target.closest('.visor__barra')) cerrar();
    });
    document.addEventListener('keydown', function (e) {
      if (visor.hidden) {
        // Enter o espacio sobre una miniatura enfocada (en la evidencia, la imagen misma).
        if ((e.key === 'Enter' || e.key === ' ') && e.target.matches && e.target.matches('.captura img')) {
          e.preventDefault();
          abrir(e.target);
        }
        return;
      }
      if (e.key === 'Escape') cerrar();
      else if (e.key === 'ArrowRight') mostrar(posicion + 1);
      else if (e.key === 'ArrowLeft') mostrar(posicion - 1);
      else if (e.key === 'Tab') {
        // El foco no sale del visor mientras está abierto.
        var botones = Array.prototype.filter.call(visor.querySelectorAll('button'), function (b) { return b.offsetParent !== null; });
        if (botones.length === 0) return;
        var actual = botones.indexOf(document.activeElement);
        var siguiente = e.shiftKey ? (actual <= 0 ? botones.length - 1 : actual - 1) : (actual === botones.length - 1 ? 0 : actual + 1);
        e.preventDefault();
        botones[siguiente].focus();
      }
    });
  })();
  </script>`;

/** La tarjeta de arriba: qué se probó, cómo salió y qué falta. Con IA si respondió; si no, por reglas. */
const panelResumen = (datos: DatosInforme): string => {
  const r = datos.resumen;
  if (!r) return '';
  const esIa = r.origen === 'ia';
  return `
    <section class="panel panel--resumen panel--resumen-${r.origen}">
      <div class="panel__titulo-diag">
        <span class="diag__icono">${esIa ? ICONO_IA : ICONO_REGLAS}</span>
        <div>
          <h2>Resumen de la corrida</h2>
          <p class="nota">${esc(r.nota ?? (esIa ? `Escrito por ${r.modelo ?? 'IA'}.` : 'Resumen automático, sin IA.'))}${esIa ? ' Orientativo: el detalle de cada prueba está más abajo.' : ''}</p>
        </div>
      </div>
      <p class="resumen__texto">${esc(r.texto)}</p>
      ${
        r.proximos.length > 0
          ? `<div class="resumen__proximos"><h4>Qué conviene hacer ahora</h4><ol class="solucion">${r.proximos.map((p) => `<li>${esc(p)}</li>`).join('')}</ol></div>`
          : ''
      }
    </section>`;
};

/** La celda de detalle de cada prueba en la tabla del resumen. */
const detallePrueba = (t: TestInforme, verifica: string | undefined): string => {
  const partes: string[] = [];
  if (verifica) partes.push(`<div class="detalle__verifica">${esc(verifica)}</div>`);
  if (esInterrumpida(t)) {
    partes.push('<div class="detalle__estado detalle__estado--pendiente">Quedó cortada por la interrupción de la corrida</div>');
  } else if (t.estado === 'fallido') {
    const paso = t.pasos.find((p) => p.error);
    partes.push(
      `<div class="detalle__estado detalle__estado--fallido">Falló${paso ? ` en «${esc(nombrePaso(paso.titulo))}»` : ''}${t.diagnostico ? `: ${esc(seguido(t.diagnostico.resumen))}` : ''}</div>`
    );
  } else if (t.estado === 'pendiente') {
    partes.push(
      `<div class="detalle__estado detalle__estado--pendiente">No se ejecutó: ${esc(t.motivoPendiente ? seguido(t.motivoPendiente) : 'no tiene el motivo escrito en el test')}</div>`
    );
  } else if (t.estado === 'omitido') {
    // test.skip: puede ser a propósito (por ejemplo, el login con una sesión vigente).
    partes.push(`<div class="detalle__estado detalle__estado--omitido">Se omitió${t.motivoPendiente ? `: ${esc(seguido(t.motivoPendiente))}` : ''}</div>`);
  }
  if (t.pasos.length > 0) {
    partes.push(
      `<div class="detalle__pasos">${t.pasos.map((p) => `<span${p.error ? ' class="detalle__paso--fallido"' : ''}>${esc(nombrePaso(p.titulo))}</span>`).join('')}</div>`
    );
  }
  return partes.join('');
};

export const generarHtml = (datos: DatosInforme): string => {
  const cuenta = (estado: TestInforme['estado']): number => datos.tests.filter((t) => t.estado === estado).length;
  const aprobados = cuenta('aprobado');
  const fallidos = cuenta('fallido');
  const pendientes = cuenta('pendiente') + cuenta('omitido');
  const ejecutados = aprobados + fallidos;
  const porcentaje = ejecutados === 0 ? 0 : Math.round((aprobados / ejecutados) * 100);

  // El veredicto mira también el estado general: una corrida puede fallar sin que falle ninguna prueba
  // (el back no arrancó, un spec no compila, se agotó el tiempo total).
  const veredicto =
    datos.estadoGeneral === 'interrupted'
      ? { clase: 'fallido', texto: 'La corrida se interrumpió antes de terminar' }
      : fallidos > 0
        ? { clase: 'fallido', texto: `${fallidos} ${fallidos === 1 ? 'prueba falló' : 'pruebas fallaron'}` }
        : datos.erroresGlobales.length > 0 || datos.estadoGeneral !== 'passed'
          ? { clase: 'fallido', texto: ejecutados === 0 ? 'La corrida no pudo arrancar' : 'La corrida terminó con errores' }
          : ejecutados === 0
            ? { clase: 'omitido', texto: 'No se ejecutó ninguna prueba' }
            : { clase: 'aprobado', texto: 'Todas las pruebas ejecutadas aprobaron' };

  const panelErroresGlobales =
    datos.erroresGlobales.length > 0
      ? `<section class="panel panel--errores"><h2>Errores de la corrida</h2><p class="nota">No son de una prueba en particular: por ejemplo, el back o el front no arrancaron, o un archivo de pruebas no compila. Hasta resolverlos, las pruebas no se pueden ejecutar.</p>${datos.erroresGlobales.map(bloqueError).join('')}</section>`
      : '';

  const filasContexto = Object.entries(datos.contexto)
    .map(([clave, valor]) => `<div><dt>${esc(clave)}</dt><dd>${esc(valor)}</dd></div>`)
    .join('');

  const indice = datos.tests
    .map(
      (t, i) =>
        `<tr><td class="num">${i + 1}</td><td><a href="#test-${i + 1}">${esc(t.titulo)}</a>${t.grupo ? `<div class="sub">${esc(t.grupo)}</div>` : ''}</td><td class="detalle">${detallePrueba(t, datos.resumen?.verifica[t.id])}</td><td>${insignia(t.estado, t.estadoTexto)}</td><td class="num">${duracion(t.duracionMs)}</td></tr>`
    )
    .join('');

  return `<!doctype html>
<html lang="es-AR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>${esc(datos.titulo)} — ${esc(datos.proyecto)} — ${esc(fechaHora(datos.inicio))}</title>
<style>
  :root {
    --tinta: #1f2937; --tinta-suave: #4b5563; --tinta-tenue: #6b7280;
    --fondo: #f4f6f9; --papel: #ffffff; --borde: #e2e6ec; --borde-fuerte: #cfd5de;
    --marca: #1e3a8a; --marca-suave: #e8edf8;
    --ok: #15803d; --ok-fondo: #e9f6ee;
    --mal: #b91c1c; --mal-fondo: #fdeeee;
    --pend: #a16207; --pend-fondo: #fdf6e3;
    --omit: #6b7280; --omit-fondo: #f1f3f5;
    --radio: 10px; --sombra: 0 1px 2px rgba(16,24,40,.06), 0 1px 3px rgba(16,24,40,.08);
    --mono: ui-monospace, "Cascadia Code", Consolas, monospace;
  }
  * { box-sizing: border-box; }
  body { margin: 0; font: 15px/1.5 "Segoe UI", system-ui, -apple-system, Roboto, sans-serif; color: var(--tinta); background: var(--fondo); }
  a { color: var(--marca); }
  code { font-family: var(--mono); font-size: .9em; background: var(--omit-fondo); padding: .1em .35em; border-radius: 4px; }
  .contenedor { max-width: 1180px; margin: 0 auto; padding: 0 24px 48px; }

  .cabecera { background: var(--marca); color: #fff; padding: 28px 0 72px; }
  .cabecera .contenedor { padding-bottom: 0; }
  .cabecera__proyecto { font-size: 13px; letter-spacing: .08em; text-transform: uppercase; opacity: .8; margin: 0 0 6px; }
  .cabecera h1 { margin: 0; font-size: 26px; font-weight: 600; }
  .cabecera__fecha { margin: 6px 0 0; opacity: .85; }

  .tablero { margin-top: -48px; display: grid; gap: 16px; grid-template-columns: minmax(0, 1fr); }
  .tablero > * { min-width: 0; }
  .panel { background: var(--papel); border: 1px solid var(--borde); border-radius: var(--radio); box-shadow: var(--sombra); padding: 20px 24px; }
  .veredicto { display: flex; align-items: center; gap: 14px; font-size: 18px; font-weight: 600; }
  .veredicto__icono { width: 40px; height: 40px; border-radius: 50%; display: grid; place-items: center; flex: none; }
  .veredicto__icono svg { width: 22px; height: 22px; fill: #fff; }
  .veredicto--aprobado .veredicto__icono { background: var(--ok); }
  .veredicto--fallido .veredicto__icono { background: var(--mal); }
  .veredicto--omitido .veredicto__icono { background: var(--omit); }
  .veredicto__detalle { font-size: 14px; font-weight: 400; color: var(--tinta-suave); }

  .cifras { display: grid; grid-template-columns: repeat(5, 1fr); gap: 12px; margin-top: 18px; }
  .cifra { border: 1px solid var(--borde); border-radius: 8px; padding: 12px 14px; }
  .cifra__valor { font-size: 26px; font-weight: 600; line-height: 1.1; }
  .cifra__nombre { font-size: 12px; text-transform: uppercase; letter-spacing: .06em; color: var(--tinta-tenue); }
  .cifra--ok .cifra__valor { color: var(--ok); } .cifra--mal .cifra__valor { color: var(--mal); } .cifra--pend .cifra__valor { color: var(--pend); }
  .barra { height: 8px; background: var(--omit-fondo); border-radius: 99px; overflow: hidden; margin-top: 16px; display: flex; }
  .barra span { display: block; height: 100%; }

  h2 { font-size: 17px; margin: 0 0 14px; }
  h3 { font-size: 14px; text-transform: uppercase; letter-spacing: .06em; color: var(--tinta-suave); margin: 22px 0 10px; }
  .ficha { display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 10px 24px; margin: 0; }
  .ficha dt { font-size: 12px; text-transform: uppercase; letter-spacing: .05em; color: var(--tinta-tenue); }
  .ficha dd { margin: 2px 0 0; word-break: break-word; }

  table { width: 100%; border-collapse: collapse; }
  th, td { text-align: left; padding: 10px 12px; border-bottom: 1px solid var(--borde); vertical-align: top; }
  th { font-size: 12px; text-transform: uppercase; letter-spacing: .05em; color: var(--tinta-tenue); font-weight: 600; }
  td.num, th.num { text-align: right; white-space: nowrap; }
  tr:last-child td { border-bottom: 0; }
  .sub { font-size: 13px; color: var(--tinta-tenue); }

  .insignia { display: inline-flex; align-items: center; gap: 4px; font-size: 12.5px; font-weight: 600; padding: 3px 10px 3px 6px; border-radius: 99px; white-space: nowrap; }
  .insignia svg { width: 15px; height: 15px; fill: currentColor; }
  .insignia--aprobado { color: var(--ok); background: var(--ok-fondo); }
  .insignia--fallido { color: var(--mal); background: var(--mal-fondo); }
  .insignia--pendiente { color: var(--pend); background: var(--pend-fondo); }
  .insignia--omitido { color: var(--omit); background: var(--omit-fondo); }

  .test { background: var(--papel); border: 1px solid var(--borde); border-left: 4px solid var(--borde-fuerte); border-radius: var(--radio); box-shadow: var(--sombra); margin-top: 14px; }
  .test--aprobado { border-left-color: var(--ok); } .test--fallido { border-left-color: var(--mal); }
  .test--pendiente { border-left-color: var(--pend); } .test--omitido { border-left-color: var(--omit); }
  .test__resumen { list-style: none; cursor: pointer; display: flex; align-items: center; gap: 14px; padding: 16px 20px; }
  .test__resumen::-webkit-details-marker { display: none; }
  .test__numero { width: 30px; height: 30px; border-radius: 50%; background: var(--marca-suave); color: var(--marca); font-weight: 600; display: grid; place-items: center; flex: none; font-size: 14px; }
  .test__nombres { flex: 1; min-width: 0; }
  .test__grupo { display: block; font-size: 12.5px; color: var(--tinta-tenue); }
  .test__titulo { font-weight: 600; }
  .test__lado { display: flex; align-items: center; gap: 12px; flex: none; }
  .test__duracion { font-size: 13px; color: var(--tinta-tenue); min-width: 56px; text-align: right; }
  .test__detalle { border-top: 1px solid var(--borde); padding: 18px 24px 24px; }

  .pasos { list-style: none; margin: 0; padding: 0; }
  .paso { display: flex; gap: 14px; position: relative; padding-bottom: 18px; }
  .paso:not(:last-child)::before { content: ""; position: absolute; left: 14px; top: 32px; bottom: 0; width: 2px; background: var(--borde); }
  .paso__marca { width: 30px; height: 30px; border-radius: 50%; display: grid; place-items: center; font-size: 13px; font-weight: 700; color: #fff; flex: none; position: relative; }
  .paso--aprobado .paso__marca { background: var(--ok); } .paso--fallido .paso__marca { background: var(--mal); }
  .paso__cuerpo { flex: 1; min-width: 0; border: 1px solid var(--borde); border-radius: 8px; padding: 10px 14px; }
  .paso--fallido .paso__cuerpo { border-color: #f1b8b8; background: #fffafa; }
  .paso__cabecera { display: flex; justify-content: space-between; gap: 12px; }
  .paso__titulo { font-weight: 600; }
  .paso__duracion { font-size: 13px; color: var(--tinta-tenue); white-space: nowrap; }
  .paso__error { margin-top: 6px; color: var(--mal); font-size: 14px; }
  .acciones { margin-top: 8px; font-size: 13.5px; }
  .acciones summary { cursor: pointer; color: var(--tinta-suave); }
  .acciones ol { margin: 8px 0 0; padding-left: 22px; }
  .acciones li { padding: 3px 0; display: flex; flex-wrap: wrap; justify-content: space-between; gap: 10px; font-family: var(--mono); font-size: 12.5px; }
  .accion__duracion { color: var(--tinta-tenue); }
  .accion--error { color: var(--mal); }
  .accion__error { width: 100%; }

  .capturas { display: grid; grid-template-columns: repeat(auto-fill, minmax(260px, 1fr)); gap: 12px; margin-top: 10px; }
  .captura { margin: 0; border: 1px solid var(--borde); border-radius: 8px; overflow: hidden; background: var(--omit-fondo); }
  .captura img { display: block; width: 100%; height: auto; transition: opacity .15s; }
  .captura a:hover img { opacity: .85; }
  .captura figcaption { font-size: 12.5px; padding: 6px 10px; color: var(--tinta-suave); background: var(--papel); border-top: 1px solid var(--borde); }
  .captura--error { border-color: var(--mal); }
  .captura--error figcaption { color: var(--mal); font-weight: 600; }

  .error { border: 1px solid #f1b8b8; background: var(--mal-fondo); border-radius: 8px; padding: 14px 16px; margin-bottom: 12px; }
  .error__titulo { font-weight: 700; color: var(--mal); }
  .error__donde { font-weight: 400; color: var(--tinta-suave); font-size: 13px; }
  .error__subtitulo { font-size: 12px; text-transform: uppercase; letter-spacing: .05em; color: var(--tinta-suave); margin: 12px 0 4px; }
  .error__mensaje { white-space: pre-wrap; word-break: break-word; font-family: var(--mono); font-size: 13px; margin: 8px 0 0; color: #7f1d1d; }
  .error__pila { margin-top: 10px; } .error__pila summary { cursor: pointer; font-size: 13px; color: var(--tinta-suave); }
  .codigo { background: #111827; color: #e5e7eb; padding: 12px 14px; border-radius: 6px; overflow-x: auto; font-family: var(--mono); font-size: 12.5px; margin: 6px 0 0; white-space: pre; }

  .video { width: 100%; max-width: 900px; border-radius: 8px; border: 1px solid var(--borde); background: #000; }
  .nota { font-size: 13.5px; color: var(--tinta-suave); }
  .aviso { background: var(--pend-fondo); color: var(--pend); border-radius: 8px; padding: 10px 14px; margin-top: 14px; font-size: 14px; }
  .vacio { color: var(--tinta-tenue); }
  .pie { text-align: center; font-size: 12.5px; color: var(--tinta-tenue); margin-top: 32px; }

  /* Diagnóstico */
  :root { --ia: #5b3fc4; --ia-suave: #f3f0fd; --ia-borde: #d9d0f7; --reglas: #475569; --reglas-suave: #f1f5f9; --reglas-borde: #d5dde7; }
  .diag { border-radius: 10px; padding: 18px 20px; margin: 18px 0 6px; border: 1px solid; }
  .diag--ia { background: linear-gradient(180deg, var(--ia-suave), #fff 70%); border-color: var(--ia-borde); }
  .diag--reglas { background: linear-gradient(180deg, var(--reglas-suave), #fff 70%); border-color: var(--reglas-borde); }
  .diag__cabecera { display: flex; align-items: flex-start; gap: 14px; }
  .diag__icono { width: 38px; height: 38px; border-radius: 10px; display: grid; place-items: center; flex: none; }
  .diag__icono svg { width: 22px; height: 22px; fill: #fff; }
  .diag--ia .diag__icono, .panel--diag .diag__icono { background: var(--ia); }
  .diag--reglas .diag__icono { background: var(--reglas); }
  .diag__textos { flex: 1; min-width: 0; }
  .diag__etiqueta { font-size: 12px; text-transform: uppercase; letter-spacing: .07em; font-weight: 700; }
  .diag--ia .diag__etiqueta { color: var(--ia); } .diag--reglas .diag__etiqueta { color: var(--reglas); }
  .diag__resumen { font-size: 17px; font-weight: 600; margin-top: 2px; line-height: 1.35; }
  .confianza { font-size: 12px; font-weight: 700; padding: 4px 10px; border-radius: 99px; white-space: nowrap; }
  .confianza--alta { background: var(--ok-fondo); color: var(--ok); }
  .confianza--media { background: var(--pend-fondo); color: var(--pend); }
  .confianza--baja { background: var(--omit-fondo); color: var(--omit); }
  .lados { display: flex; flex-wrap: wrap; align-items: center; gap: 6px; margin: 14px 0 4px; }
  .lados__titulo { font-size: 12px; text-transform: uppercase; letter-spacing: .06em; color: var(--tinta-tenue); margin-right: 6px; }
  .lado { font-size: 13px; padding: 4px 12px; border-radius: 99px; border: 1px dashed var(--borde-fuerte); color: var(--tinta-tenue); background: #fff; }
  .lado--activo { border: 1px solid var(--mal); background: var(--mal); color: #fff; font-weight: 600; }
  .lado--desconocido { border-color: var(--omit); background: var(--omit); }
  .diag__grilla { display: grid; grid-template-columns: 1fr 1.2fr; gap: 14px; margin-top: 12px; }
  .diag__bloque { background: #fff; border: 1px solid var(--borde); border-radius: 8px; padding: 12px 16px; }
  .diag h4 { margin: 0 0 8px; font-size: 12px; text-transform: uppercase; letter-spacing: .06em; color: var(--tinta-suave); }
  .diag__bloque p { margin: 0; }
  .solucion { margin: 0; padding: 0; list-style: none; counter-reset: sol; }
  .solucion li { counter-increment: sol; position: relative; padding: 4px 0 4px 34px; }
  .solucion li::before { content: counter(sol); position: absolute; left: 0; top: 3px; width: 24px; height: 24px; border-radius: 50%; background: var(--marca); color: #fff; font-size: 12.5px; font-weight: 700; display: grid; place-items: center; }
  .diag__verificar { margin-top: 12px; background: #fff; border: 1px solid var(--borde); border-radius: 8px; padding: 12px 16px; }
  .diag__verificar ul { margin: 0; padding-left: 20px; }
  .diag__nota { margin: 12px 0 0; font-size: 12.5px; color: var(--tinta-tenue); font-style: italic; }
  .panel--diag { border-top: 4px solid var(--ia); }
  .panel--errores { border-top: 4px solid var(--mal); }
  .franja-ambiente { display: grid; grid-template-columns: auto auto 1fr; align-items: center; gap: 4px 20px; border-radius: var(--radio); padding: 16px 24px; border: 2px solid; background: var(--papel); }
  .franja-ambiente__etiqueta { font-size: 12px; text-transform: uppercase; letter-spacing: .08em; font-weight: 700; }
  .franja-ambiente__nombre { font-size: 34px; font-weight: 800; letter-spacing: .04em; line-height: 1; }
  .franja-ambiente__detalle { font-size: 13.5px; color: var(--tinta-suave); border-left: 1px solid var(--borde); padding-left: 20px; }
  .franja-ambiente--local { border-color: #e0b84a; background: var(--pend-fondo); }
  .franja-ambiente--local .franja-ambiente__etiqueta, .franja-ambiente--local .franja-ambiente__nombre { color: var(--pend); }
  .franja-ambiente--ambiente { border-color: var(--marca); background: var(--marca-suave); }
  .franja-ambiente--ambiente .franja-ambiente__etiqueta, .franja-ambiente--ambiente .franja-ambiente__nombre { color: var(--marca); }
  .franja-ambiente--externo { border-color: var(--mal); background: var(--mal-fondo); }
  .franja-ambiente--externo .franja-ambiente__etiqueta, .franja-ambiente--externo .franja-ambiente__nombre { color: var(--mal); }
  @media (max-width: 760px) { .franja-ambiente { grid-template-columns: 1fr; } .franja-ambiente__detalle { border-left: 0; padding-left: 0; } }
  .panel__titulo-diag { display: flex; gap: 14px; align-items: center; margin-bottom: 10px; }
  .panel__titulo-diag h2 { margin: 0; }
  .panel__titulo-diag .nota { margin: 2px 0 0; }
  .nota--fallo { color: var(--pend); }
  .chip-lado { font-size: 12.5px; font-weight: 600; padding: 3px 10px; border-radius: 99px; background: var(--mal-fondo); color: var(--mal); white-space: nowrap; }
  .chip-lado--desconocido { background: var(--omit-fondo); color: var(--omit); }
  .tabla-red td, .tabla-red th { padding: 6px 10px; font-size: 13px; }
  .tabla-red .url { font-family: var(--mono); font-size: 12px; word-break: break-all; }
  .estado-red { color: var(--mal); font-weight: 700; font-family: var(--mono); }
  .consola { font-family: var(--mono); font-size: 12px; color: var(--mal); padding-left: 20px; margin: 8px 0 0; }
  @media (max-width: 760px) { .diag__grilla { grid-template-columns: 1fr; } }

  /* Resumen de la corrida y detalle por prueba */
  .panel--resumen-ia { border-top: 4px solid var(--ia); }
  .panel--resumen-reglas { border-top: 4px solid var(--reglas); }
  .panel--resumen-ia .diag__icono { background: var(--ia); }
  .panel--resumen-reglas .diag__icono { background: var(--reglas); }
  .resumen__texto { font-size: 15.5px; line-height: 1.6; margin: 4px 0 0; }
  .resumen__proximos { margin-top: 14px; background: var(--fondo); border: 1px solid var(--borde); border-radius: 8px; padding: 12px 16px; }
  .resumen__proximos h4 { margin: 0 0 8px; font-size: 12px; text-transform: uppercase; letter-spacing: .06em; color: var(--tinta-suave); }
  td.detalle { font-size: 13.5px; }
  .detalle__verifica { color: var(--tinta); }
  .detalle__estado { margin-top: 4px; font-weight: 600; }
  .detalle__estado--fallido { color: var(--mal); }
  .detalle__estado--pendiente { color: var(--pend); }
  .detalle__estado--omitido { color: var(--omit); }
  .detalle__pasos { display: flex; flex-wrap: wrap; gap: 4px 6px; margin-top: 6px; }
  .detalle__pasos span { font-size: 12px; color: var(--tinta-suave); background: var(--omit-fondo); border-radius: 99px; padding: 2px 9px; }
  .detalle__pasos .detalle__paso--fallido { color: var(--mal); background: var(--mal-fondo); font-weight: 600; }

  /* Visor de capturas: clic en una miniatura para verla en grande */
  .captura img { cursor: zoom-in; }
  .visor { position: fixed; inset: 0; z-index: 50; background: rgba(15, 23, 42, .93); display: flex; flex-direction: column; }
  .visor[hidden] { display: none; }
  .visor__barra { display: flex; align-items: center; gap: 10px; padding: 10px 16px; color: #fff; font-size: 14px; }
  .visor__titulo { flex: 1; min-width: 0; font-weight: 600; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .visor__contador, .visor__ayuda { font-size: 12.5px; opacity: .8; white-space: nowrap; }
  .visor__boton { background: rgba(255, 255, 255, .12); color: #fff; border: 1px solid rgba(255, 255, 255, .3); border-radius: 99px; width: 36px; height: 36px; display: grid; place-items: center; cursor: pointer; padding: 0; flex: none; }
  .visor__boton:hover, .visor__boton:focus-visible { background: rgba(255, 255, 255, .25); outline: none; }
  .visor__boton svg { width: 18px; height: 18px; fill: currentColor; }
  .visor__lienzo { flex: 1; overflow: auto; display: flex; padding: 0 16px 16px; }
  .visor__lienzo img { margin: auto; max-width: 100%; max-height: calc(100vh - 76px); background: #fff; border-radius: 6px; cursor: zoom-in; }
  .visor--real .visor__lienzo img { max-width: none; max-height: none; cursor: zoom-out; }
  .visor--una [data-accion="anterior"], .visor--una [data-accion="siguiente"] { display: none; }
  .captura img:focus-visible { outline: 3px solid var(--marca); outline-offset: -3px; }

  @media (max-width: 760px) { .cifras { grid-template-columns: repeat(2, 1fr); } .test__lado .test__duracion { display: none; } .visor__ayuda { display: none; } }
  @media print {
    body { background: #fff; } .cabecera { padding-bottom: 24px; } .tablero { margin-top: 16px; }
    .panel, .test { box-shadow: none; break-inside: avoid-page; } details { display: block; } details > summary { list-style: none; }
    .video, .error__pila, .visor { display: none !important; }
  }
</style>
</head>
<body>
  <header class="cabecera">
    <div class="contenedor">
      <p class="cabecera__proyecto">${esc(datos.proyecto)}</p>
      <h1>${esc(datos.titulo)}</h1>
      <p class="cabecera__fecha">${esc(fechaHora(datos.inicio))} · duración de las pruebas ${duracion(datos.duracionMs)} (sin contar el arranque del back y el front)</p>
    </div>
  </header>

  <main class="contenedor tablero">
    ${franjaAmbiente(datos)}
    <section class="panel">
      <div class="veredicto veredicto--${veredicto.clase}">
        <span class="veredicto__icono">${ICONOS[veredicto.clase as keyof typeof ICONOS]}</span>
        <span>${esc(veredicto.texto)}<div class="veredicto__detalle">${aprobados} de ${ejecutados} ${ejecutados === 1 ? 'prueba ejecutada aprobó' : 'pruebas ejecutadas aprobaron'} (${porcentaje}%)${pendientes > 0 ? ` · ${pendientes} sin ejecutar` : ''}</div></span>
      </div>
      <div class="cifras">
        <div class="cifra"><div class="cifra__valor">${datos.tests.length}</div><div class="cifra__nombre">Pruebas</div></div>
        <div class="cifra cifra--ok"><div class="cifra__valor">${aprobados}</div><div class="cifra__nombre">Aprobadas</div></div>
        <div class="cifra cifra--mal"><div class="cifra__valor">${fallidos}</div><div class="cifra__nombre">Fallidas</div></div>
        <div class="cifra cifra--pend"><div class="cifra__valor">${pendientes}</div><div class="cifra__nombre">Pendientes / omitidas</div></div>
        <div class="cifra"><div class="cifra__valor">${duracion(datos.duracionMs)}</div><div class="cifra__nombre">Duración</div></div>
      </div>
      <div class="barra" role="img" aria-label="${aprobados} aprobadas, ${fallidos} fallidas, ${pendientes} pendientes">
        <span style="width:${(aprobados / Math.max(datos.tests.length, 1)) * 100}%;background:var(--ok)"></span>
        <span style="width:${(fallidos / Math.max(datos.tests.length, 1)) * 100}%;background:var(--mal)"></span>
        <span style="width:${(pendientes / Math.max(datos.tests.length, 1)) * 100}%;background:#e3c46f"></span>
      </div>
    </section>

    ${panelResumen(datos)}
    ${panelErroresGlobales}
    ${panelDiagnosticos(datos)}

    <section class="panel">
      <h2>Datos de la corrida</h2>
      <dl class="ficha">
        <div><dt>Inicio</dt><dd>${esc(fechaHora(datos.inicio))}</dd></div>
        <div><dt>Fin</dt><dd>${esc(fechaHora(datos.fin))}</dd></div>
        ${filasContexto}
      </dl>
    </section>

    <section class="panel">
      <h2>Resumen de las pruebas</h2>
      <table>
        <thead><tr><th class="num">#</th><th>Prueba</th><th>Qué verifica y cómo salió</th><th>Resultado</th><th class="num">Duración</th></tr></thead>
        <tbody>${indice || '<tr><td colspan="5" class="vacio">No hubo pruebas en esta corrida.</td></tr>'}</tbody>
      </table>
    </section>

    <section>
      <h2 style="margin-top:12px">Detalle de cada prueba</h2>
      ${datos.tests.map(tarjetaTest).join('')}
    </section>

    ${
      datos.logBack
        ? `<section class="panel"><h2>Log del back: líneas de error de esta corrida</h2><p class="nota">Del back levantado en local (scripts/levantar-back.mjs). Solo las líneas con ERROR o excepciones.</p><pre class="codigo">${esc(datos.logBack)}</pre></section>`
        : ''
    }

    <p class="pie">Generado automáticamente por la suite de pruebas de punta a punta (Playwright ${esc(datos.contexto.Playwright ?? '')}). Clic en una captura para verla en grande.</p>
  </main>
  ${VISOR}
</body>
</html>`;
};
