// Tablero visual (M-096). La pantalla solo ayuda: las barreras las aplica el servidor (bin/tablero-visual.py).
// Todo dato se pone con textContent o con nodos armados a mano (md.js), nunca como HTML.
"use strict";

const TERMINALES = ["Resolved", "Closed"];
const PESTANA = Math.random().toString(36).slice(2) + Date.now().toString(36);
const APAGADO = "El servidor se apagó: volvé a correr  python -I bin/tablero-visual.py --abrir";
const PHI = "No subas datos reales de personas (PHI): capturas con nombres, documentos o teléfonos, tapalos antes. ¿Adjunto el archivo?";
const SVG = "http://www.w3.org/2000/svg";
const $ = (id) => document.getElementById(id);
const PAGINA = /^\/tarjeta\/(\d+)$/.exec(location.pathname);
let estado = { datos: null, vista: "tablero", abierta: null, persona: "", sprints: [] };

async function api(ruta, cuerpo) {
  const init = cuerpo === undefined ? {} : { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(cuerpo) };
  let r;
  try {
    r = await fetch(ruta, init);
  } catch (e) {
    avisar(APAGADO);
    return { ok: false, status: 0, d: { error: APAGADO } };
  }
  let d = {};
  try { d = await r.json(); } catch (e) { d = { error: "respuesta inválida" }; }
  return { ok: r.ok, status: r.status, d };
}

function el(tag, clase, texto) {
  const e = document.createElement(tag);
  if (clase) e.className = clase;
  if (texto !== undefined) e.textContent = texto;
  return e;
}

function avisar(texto) {
  // Con el panel abierto, el aviso va adentro: el de la pagina queda tapado.
  const a = $("panel").open ? $("panel-aviso") : $("aviso");
  a.hidden = !texto;
  a.textContent = texto || "";
}

// ---- iconos de tipo, avatares
const FORMAS = {
  Tarea: ["#4BADE8", "M4.5 8.2l2.3 2.3 4.7-5", true], Task: ["#4BADE8", "M4.5 8.2l2.3 2.3 4.7-5", true],
  Bug: ["#E5493A", "M8 4.8a3.2 3.2 0 1 0 0.01 0z", false],
  Historia: ["#63BA3C", "M5.5 4h5v8.2L8 10.2l-2.5 2z", false], "User Story": ["#63BA3C", "M5.5 4h5v8.2L8 10.2l-2.5 2z", false],
  Feature: ["#FF991F", "M8 3.6l4.4 4.4L8 12.4 3.6 8z", false],
  Epica: ["#904EE2", "M9.2 3.2L4.8 9h3l-1 3.8L11.2 7h-3z", false], Epic: ["#904EE2", "M9.2 3.2L4.8 9h3l-1 3.8L11.2 7h-3z", false],
  Habilitador: ["#8590A2", "M4.5 4.5h7v7h-7z", false],
};
function icono(tipo) {
  const [color, d, trazo] = FORMAS[tipo] || ["#8590A2", "M4.5 4.5h7v7h-7z", false];
  const s = document.createElementNS(SVG, "svg");
  s.setAttribute("viewBox", "0 0 16 16");
  s.setAttribute("aria-hidden", "true");
  const r = document.createElementNS(SVG, "rect");
  for (const [k, v] of [["width", 16], ["height", 16], ["rx", 3], ["fill", color]]) r.setAttribute(k, v);
  const p = document.createElementNS(SVG, "path");
  p.setAttribute("d", d);
  if (trazo) for (const [k, v] of [["stroke", "#fff"], ["stroke-width", 1.8], ["fill", "none"], ["stroke-linecap", "round"]]) p.setAttribute(k, v);
  else p.setAttribute("fill", "#fff");
  s.append(r, p);
  const span = el("span", "tipo");
  span.title = tipo;
  span.append(s);
  return span;
}
const iniciales = (n) => (n || "").trim().split(/[\s._@-]+/).filter(Boolean).slice(0, 2).map((x) => x[0].toUpperCase()).join("") || "?";
function avatar(nombre) {
  const a = el("span", "avatar" + (nombre ? "" : " sin"), nombre ? iniciales(nombre) : "–");
  a.title = nombre || "Sin asignar";
  if (nombre) {
    let h = 0;
    for (const c of nombre) h = (h * 31 + c.charCodeAt(0)) % 360;
    a.style.background = "hsl(" + h + " 55% 42%)";   // CSSOM: no lo frena la CSP
  }
  return a;
}
const etiquetas = (t) => String(t || "").split(/[,;]/).map((x) => x.trim()).filter(Boolean);
const bloqueada = (c) => c.bloqueada || etiquetas(c.etiqueta).some((x) => /bloque/i.test(x));

// ---- tablero
function filtradas() {
  const t = $("filtro").value.trim().toLowerCase();
  const tipo = $("filtro-tipo").value;
  return (estado.datos?.tarjetas || []).filter((c) =>
    (!tipo || c.tipo === tipo) &&
    (!estado.persona || c.asignado === estado.persona) &&
    (!t || ("#" + c.id + " " + c.titulo + " " + (c.asignado || "") + " " + (c.etiqueta || "")).toLowerCase().includes(t)));
}

const local = () => estado.datos && estado.datos.modo !== "azure";

function enlaceId(id) {
  if (!local()) return el("span", "id", "#" + id);
  const a = el("a", "id", "#" + id);
  a.href = "/tarjeta/" + id;
  a.target = "_blank";
  a.rel = "noopener noreferrer";
  a.addEventListener("click", (ev) => {
    if (ev.button !== 0 || ev.ctrlKey || ev.metaKey || ev.shiftKey) return;   // ctrl/cmd/shift: la pestana nueva
    ev.preventDefault();
    ev.stopPropagation();
    abrir(id).catch(() => avisar(APAGADO));
  });
  return a;
}

function tarjeta(c, escribe) {
  const e = el("article", "tarjeta");
  e.dataset.id = c.id;
  e.tabIndex = 0;
  e.draggable = !!escribe && !c.congelada;
  e.append(el("p", "titulo", c.titulo));
  const padre = c.padre && (estado.datos.tarjetas || []).find((x) => x.id === c.padre);
  if (c.padre) e.append(el("span", "padre", "#" + c.padre + (padre ? " " + padre.titulo : "")));
  const et = etiquetas(c.etiqueta);
  if (et.length) {
    const box = el("div", "etiquetas");
    for (const x of et) box.append(el("span", "", x));
    e.append(box);
  }
  if (c.congelada) e.append(el("span", "congelada", "Congelada: solo comentario"));
  else if (bloqueada(c)) e.append(el("span", "bloqueo", "Bloqueada"));
  const pie = el("footer");
  pie.append(icono(c.tipo), enlaceId(c.id));
  if (c.puntos) pie.append(el("span", "estimacion", c.puntos));
  if (c.en_sprint && !c.congelada) pie.append(el("span", "estimacion", "sprint"));
  pie.append(avatar(c.asignado));
  e.append(pie);
  if (escribe && !local()) {
    const b = el("button", "", "Comentar");
    b.type = "button";
    b.addEventListener("click", () => comentarRapido(c).catch(() => avisar(APAGADO)));
    e.append(b);
  }
  if (local()) {
    // clic en cualquier parte (salvo un boton o un enlace) abre el panel; soltar un arrastre no dispara click
    e.addEventListener("click", (ev) => { if (!ev.target.closest("button, a")) abrir(c.id).catch(() => avisar(APAGADO)); });
    e.addEventListener("keydown", (ev) => { if (ev.key === "Enter") abrir(c.id).catch(() => avisar(APAGADO)); });
  }
  e.addEventListener("dragstart", (ev) => { ev.dataTransfer.setData("text/plain", String(c.id)); e.classList.add("arrastrando"); });
  e.addEventListener("dragend", () => e.classList.remove("arrastrando"));
  return e;
}

function pintarTablero() {
  const cont = $("tablero");
  cont.replaceChildren();
  const d = estado.datos;
  const lista = filtradas();
  for (const col of d.columnas || []) {
    const c = el("section", "columna");
    const cab = el("header");
    const de = lista.filter((x) => x.estado === col);
    cab.append(el("h2", "", col), el("span", "cuenta", String(de.length)));
    const cuerpo = el("div", "lista");
    for (const t of de) cuerpo.append(tarjeta(t, d.escribe));
    c.append(cab, cuerpo);
    if (d.escribe) {
      c.addEventListener("dragover", (ev) => { ev.preventDefault(); c.classList.add("sobre"); });
      c.addEventListener("dragleave", (ev) => { if (!c.contains(ev.relatedTarget)) c.classList.remove("sobre"); });
      c.addEventListener("drop", (ev) => {
        ev.preventDefault();
        c.classList.remove("sobre");
        const id = Number(ev.dataTransfer.getData("text/plain"));
        const t = (d.tarjetas || []).find((x) => x.id === id);
        if (t && t.estado !== col) mover(t, col).catch(() => avisar(APAGADO));
      });
    }
    cont.append(c);
  }
}

function pintarArbol() {
  const cont = $("arbol");
  cont.replaceChildren();
  const lista = filtradas();
  const ids = new Set(lista.map((x) => x.id));
  const hijos = new Map();
  for (const t of lista) {
    const p = t.padre && ids.has(t.padre) ? t.padre : 0;
    if (!hijos.has(p)) hijos.set(p, []);
    hijos.get(p).push(t);
  }
  const rama = (p) => {
    const ul = el("ul");
    for (const t of hijos.get(p) || []) {
      const li = el("li");
      const item = el("span", local() ? "abrible" : "", " " + t.tipo + " #" + t.id + " " + t.titulo);
      if (local()) item.addEventListener("click", () => abrir(t.id).catch(() => avisar(APAGADO)));
      li.append(icono(t.tipo), item, el("span", "estado", t.estado + (t.congelada ? " · congelada" : "")));
      li.firstChild.style.display = "inline-block";
      li.firstChild.style.verticalAlign = "middle";
      if (hijos.has(t.id)) li.append(rama(t.id));
      ul.append(li);
    }
    return ul;
  };
  cont.append(rama(0));
}

function pintarPersonas() {
  const cont = $("personas");
  cont.replaceChildren();
  const nombres = [...new Set((estado.datos.tarjetas || []).map((t) => t.asignado).filter(Boolean))].sort();
  if (estado.persona && !nombres.includes(estado.persona)) estado.persona = "";
  for (const n of nombres) {
    const b = el("button", "persona" + (estado.persona === n ? " activa" : ""));
    b.type = "button";
    b.title = n;
    b.append(avatar(n));
    b.addEventListener("click", () => { estado.persona = estado.persona === n ? "" : n; pintar(); });
    cont.append(b);
  }
}

function pintar() {
  const d = estado.datos;
  if (!d) return;
  $("modo").textContent = { local: "tablero local", azure: "Azure DevOps", sin_asignar: "sin asignar (solo lectura)", no_soportado: "no soportado" }[d.modo] || d.modo;
  if (!$("panel").open) avisar(d.sin_datos ? "SIN DATOS: " + d.motivo : d.aviso);
  $("nueva").hidden = !(d.escribe && d.modo === "local");
  const tipos = [...new Set((d.tarjetas || []).map((t) => t.tipo))].sort();
  const sel = $("filtro-tipo");
  const previo = sel.value;
  sel.replaceChildren(el("option", "", "Todos los tipos"));
  sel.firstChild.value = "";
  for (const t of tipos) sel.append(el("option", "", t));
  sel.value = tipos.includes(previo) ? previo : "";
  const vacio = !(d.tarjetas || []).length;
  $("vacio").hidden = !vacio;
  $("vacio").textContent = vacio ? d.vacio : "";
  $("tablero").hidden = estado.vista !== "tablero";
  $("arbol").hidden = estado.vista !== "arbol";
  const sp = estado.sprints.find((s) => s.id === $("sprint").value);
  const f = (x) => (x ? new Date(x).toLocaleDateString("es-AR", { day: "2-digit", month: "2-digit" }) : "");
  $("fechas").textContent = sp && (sp.inicio || sp.fin) ? f(sp.inicio) + " – " + f(sp.fin) : "";
  pintarPersonas();
  pintarTablero();
  pintarArbol();
}

async function cargar() {
  const sprintSel = $("sprint");
  const q = sprintSel.value ? "?sprint=" + encodeURIComponent(sprintSel.value) : "";
  const r = await api("/api/tablero" + q);
  if (!r.ok) return avisar(r.d.error || "error " + r.status);
  estado.datos = r.d;
  if (r.d.modo === "azure" && !sprintSel.options.length) {
    const s = await api("/api/sprints");
    if (s.d.sin_datos) { estado.datos.sin_datos = true; estado.datos.motivo = s.d.motivo; }
    estado.sprints = s.d.sprints || [];
    for (const sp of estado.sprints) {
      const o = el("option", "", sp.nombre);
      o.value = sp.id;
      if (sp.momento === "current") o.selected = true;
      sprintSel.append(o);
    }
    sprintSel.hidden = !sprintSel.options.length;
    if (sprintSel.value) return cargar();
  }
  $("actualizado").textContent = "Actualizado " + new Date().toLocaleTimeString("es-AR", { hour: "2-digit", minute: "2-digit" });
  pintar();
}

// ---- dialogos
function preguntar(dialogo, al) {
  return new Promise((res) => {
    const d = $(dialogo);
    al();
    d.returnValue = "";
    d.addEventListener("close", () => res(d.returnValue === "si"), { once: true });
    d.showModal();
  });
}
const confirmar = (texto, si) => preguntar("dialogo", () => { $("dialogo-texto").textContent = texto; $("dialogo-si").textContent = si || "Sí, cerrar"; });
const confirmarAntesDespues = (texto, antes, despues) => preguntar("antes-despues", () => {
  $("ad-texto").textContent = texto;
  $("ad-antes").textContent = antes || "(vacío)";
  $("ad-despues").textContent = despues || "(vacío)";
});

async function mover(t, col) {
  const cuerpo = { id: t.id, estado: col };
  if (TERMINALES.includes(col)) {
    if (!(await confirmar("¿Cerrar #" + t.id + " \"" + t.titulo + "\"? (pasa a " + col + ")"))) return false;
    cuerpo.confirmado = true;
  }
  const tarj = document.querySelector('.tarjeta[data-id="' + t.id + '"]');
  if (tarj) tarj.classList.add("guardando");
  const r = await api("/api/mover", cuerpo);
  if (!r.ok) avisar(r.d.error || "error " + r.status);
  if (!PAGINA) await cargar();
  return r.ok;
}

async function comentarRapido(t) {
  const texto = window.prompt("Comentario para #" + t.id + " \"" + t.titulo + "\"");
  if (!texto || !texto.trim()) return;
  const r = await api("/api/comentar", { id: t.id, texto });
  avisar(r.ok ? "Comentado #" + t.id : (r.d.error || "error " + r.status));
}

// ---- panel de la tarjeta (tablero local): contenido a la izquierda, campos a la derecha
function botones(cont, items) {
  cont.replaceChildren();
  if (!items.length) cont.append(el("span", "", "—"));
  for (const x of items) {
    const b = el("button", "", "#" + x.id + " " + x.titulo + " (" + x.estado + ")");
    b.type = "button";
    b.addEventListener("click", () => abrir(x.id).catch(() => avisar(APAGADO)));
    cont.append(b);
  }
}

function pintarDescripcion() {
  const d = estado.abierta;
  $("p-desc-vista").replaceChildren(d.descripcion.trim() ? window.renderMarkdown(d.descripcion, document, d.campos.id) : el("p", "vacio", "Sin descripción. Doble clic o «Editar» para escribirla."));
}

function modoEdicion(si) {
  $("p-desc-vista").hidden = si;
  $("p-desc-edicion").hidden = !si;
  $("p-editar").hidden = si;
  if (si) { $("p-descripcion").value = estado.abierta.descripcion; contarPendientes(); $("p-descripcion").focus(); }
}

function pintarAdjuntos(lista) {
  const ul = $("p-adjuntos");
  ul.replaceChildren();
  if (!lista.length) ul.append(el("li", "vacio", "Sin adjuntos."));
  for (const a of lista) {
    const li = el("li");
    if (a.tipo !== "pdf") {
      const img = el("img");
      img.src = "/" + a.ruta;
      img.alt = a.nombre;
      li.append(img);
    }
    const link = el("a", "", a.nombre);
    link.href = "/" + a.ruta;
    link.target = "_blank";
    link.rel = "noopener noreferrer";
    li.append(link);
    ul.append(li);
  }
}

async function abrir(id) {
  if (!estado.datos) await cargar();
  const r = await api("/api/tarjeta?id=" + id);
  if (!r.ok) {
    if (PAGINA) { document.body.classList.remove("pagina"); }
    return avisar(r.status === 404 ? "La tarjeta #" + id + " no existe." : (r.d.error || "error " + r.status));
  }
  const d = r.d;
  const c = d.campos;
  estado.abierta = d;
  const cab = $("p-cab");
  cab.replaceChildren(icono(c.tipo), el("span", "", c.tipo + " #" + c.id));
  $("p-pestana").href = "/tarjeta/" + c.id;
  $("p-titulo").value = c.titulo || "";
  $("p-tipo").textContent = c.tipo;
  for (const k of ["asignado", "etiqueta", "iteracion", "padre"]) $("p-" + k).value = c[k] || "";
  const pts = $("p-puntos");
  pts.replaceChildren(el("option", "", "—"));
  pts.firstChild.value = "";
  for (const p of d.puntos_validos) pts.append(el("option", "", p));
  pts.value = c.puntos || "";
  const est = $("p-estado");
  est.replaceChildren();
  for (const s of (estado.datos && estado.datos.columnas) || [c.estado]) est.append(el("option", "", s));
  est.value = c.estado;
  modoEdicion(false);
  pintarDescripcion();
  pintarAdjuntos(d.adjuntos || []);
  botones($("p-hijos"), d.hijos);
  botones($("p-relaciones"), d.relaciones);
  const ul = $("p-comentarios");
  ul.replaceChildren();
  if (!d.comentarios.length) ul.append(el("li", "vacio", "Sin comentarios."));
  for (const k of d.comentarios) {
    const li = el("li");
    const meta = el("div", "meta");
    meta.append(avatar(k.autor), el("strong", "", k.autor), el("span", "", k.fecha));
    li.append(meta, el("div", "", k.texto));
    ul.append(li);
  }
  $("p-fechas").textContent = "Creada " + (c.creado || "—") + " · actualizada " + (c.actualizado || "—");
  for (const e of $("panel").querySelectorAll("input, select, textarea, #p-guardar, #p-comentar, #p-vincular, #p-editar, #p-adjuntar")) e.disabled = !d.escribe;
  if (!$("panel").open) {
    $("panel-aviso").hidden = true;
    if (PAGINA) $("panel").show(); else $("panel").showModal();
  }
  document.title = "#" + c.id + " " + c.titulo;
}

async function guardarCampos() {
  const d = estado.abierta;
  if (!d) return;
  const c = d.campos;
  const errores = [];
  const valores = { titulo: $("p-titulo").value.trim(), asignado: $("p-asignado").value.trim(), etiqueta: $("p-etiqueta").value.trim(),
                    iteracion: $("p-iteracion").value.trim(), puntos: $("p-puntos").value };
  for (const [k, v] of Object.entries(valores)) {
    if (v === String(c[k] || "")) continue;
    let r = await api("/api/editar", { id: c.id, campo: k, valor: v });
    if (r.status === 409 && r.d.requiere_confirmacion) {
      if (!(await confirmarAntesDespues(r.d.error, r.d.antes, r.d.despues))) continue;
      r = await api("/api/editar", { id: c.id, campo: k, valor: v, confirmado: true });
    }
    if (!r.ok) errores.push(r.d.error);
  }
  const padre = Number($("p-padre").value);
  if (padre > 0 && String(padre) !== String(c.padre || "")) {
    const r = await api("/api/vincular", { id: c.id, otro: padre, relacion: "Parent" });
    if (!r.ok) errores.push(r.d.error);
  }
  await abrir(c.id);
  avisar(errores.length ? errores.join("\n") : "Guardado #" + c.id);
  if (!PAGINA) await cargar();
}

async function guardarDescripcion() {
  const d = estado.abierta;
  const desc = $("p-descripcion").value;
  if (desc.trim() === d.descripcion.trim()) return modoEdicion(false);
  let r = await api("/api/cuerpo", { id: d.campos.id, cuerpo: desc });
  if (r.status === 409 && r.d.requiere_confirmacion) {
    if (!(await confirmarAntesDespues(r.d.error, r.d.antes, r.d.despues))) return;
    r = await api("/api/cuerpo", { id: d.campos.id, cuerpo: desc, confirmado: true });
  }
  if (!r.ok) return avisar(r.d.error);
  await abrir(d.campos.id);
  avisar("Descripción guardada");
}

// Marcadores <...> de la plantilla que siguen sin completar (no cuenta etiquetas HTML ni comentarios).
function contarPendientes() {
  const marcas = ($("p-descripcion").value.match(/<(?![!\/])[^<>\n]{1,80}>/g) || []);
  const p = $("p-pendientes");
  p.hidden = !marcas.length;
  const distintas = [...new Set(marcas)];
  p.textContent = marcas.length ? "Quedan " + marcas.length + " campos por completar (" + distintas.slice(0, 5).join(", ") + (distintas.length > 5 ? ", …" : "") + ")" : "";
}

function leerBase64(archivo) {
  return new Promise((res, rej) => {
    const fr = new FileReader();
    fr.onload = () => res(String(fr.result).split(",", 2)[1] || "");
    fr.onerror = () => rej(fr.error);
    fr.readAsDataURL(archivo);
  });
}

async function subir(archivo) {
  const d = estado.abierta;
  if (!d || !archivo) return;
  if (archivo.size > 5 * 1024 * 1024) return avisar("El archivo pasa de 5 MB.");
  if (!(await confirmar(PHI, "Sí, adjuntar"))) return;
  const r = await api("/api/adjuntar", { id: d.campos.id, nombre: archivo.name || "captura.png", datos: await leerBase64(archivo) });
  if (!r.ok) return avisar(r.d.error || "error " + r.status);
  if ($("p-desc-edicion").hidden) modoEdicion(true);
  const ta = $("p-descripcion");
  const i = ta.selectionStart ?? ta.value.length;
  ta.value = ta.value.slice(0, i) + "\n" + r.d.markdown + "\n" + ta.value.slice(i);
  contarPendientes();
  const t = await api("/api/tarjeta?id=" + d.campos.id);
  if (t.ok) pintarAdjuntos(t.d.adjuntos || []);
  avisar("Adjunto guardado: " + r.d.ruta + ". Guardá la descripción para que quede la referencia.");
}

const seguro = (f) => (...a) => f(...a).catch(() => avisar(APAGADO));
$("p-guardar").addEventListener("click", seguro(guardarCampos));
$("p-editar").addEventListener("click", () => modoEdicion(true));
$("p-desc-vista").addEventListener("dblclick", () => { if (estado.abierta?.escribe) modoEdicion(true); });
$("p-desc-cancelar").addEventListener("click", () => modoEdicion(false));
$("p-desc-guardar").addEventListener("click", seguro(guardarDescripcion));
$("p-descripcion").addEventListener("input", contarPendientes);
$("p-adjuntar").addEventListener("click", () => $("p-archivo").click());
$("p-archivo").addEventListener("change", seguro(async () => { await subir($("p-archivo").files[0]); $("p-archivo").value = ""; }));
$("p-descripcion").addEventListener("paste", (ev) => {
  const item = [...(ev.clipboardData?.items || [])].find((x) => x.kind === "file" && x.type.startsWith("image/"));
  if (!item) return;
  ev.preventDefault();
  subir(item.getAsFile()).catch(() => avisar(APAGADO));
});
$("p-estado").addEventListener("change", seguro(async () => {
  const d = estado.abierta;
  const nuevo = $("p-estado").value;
  if (!d || nuevo === d.campos.estado) return;
  await mover({ id: Number(d.campos.id), titulo: d.campos.titulo }, nuevo);
  await abrir(d.campos.id);
}));
$("p-comentar").addEventListener("click", seguro(async () => {
  const texto = $("p-comentario").value;
  if (!texto.trim() || !estado.abierta) return;
  const r = await api("/api/comentar", { id: estado.abierta.campos.id, texto });
  if (!r.ok) return avisar(r.d.error);
  $("p-comentario").value = "";
  await abrir(estado.abierta.campos.id);
}));
$("p-vincular").addEventListener("click", seguro(async () => {
  const otro = Number($("p-relacionar").value);
  if (!(otro > 0) || !estado.abierta) return;
  const r = await api("/api/vincular", { id: estado.abierta.campos.id, otro, relacion: "Related" });
  if (!r.ok) return avisar(r.d.error);
  $("p-relacionar").value = "";
  await abrir(estado.abierta.campos.id);
}));
$("p-cerrar").addEventListener("click", () => { if (PAGINA) location.href = "/"; else $("panel").close(); });
$("panel").addEventListener("close", () => { estado.abierta = null; document.title = "Tablero visual"; });

$("nueva").addEventListener("submit", seguro(async (ev) => {
  ev.preventDefault();
  const cuerpo = { titulo: $("nueva-titulo").value.trim(), tipo: $("nueva-tipo").value };
  const padre = Number($("nueva-padre").value);
  if (padre > 0) cuerpo.padre = padre;
  const r = await api("/api/crear", cuerpo);
  if (!r.ok) return avisar(r.d.error || "error " + r.status);
  $("nueva-titulo").value = "";
  await cargar();
  await abrir(r.d.id);
}));
for (const [b, v] of [["ver-tablero", "tablero"], ["ver-arbol", "arbol"]]) {
  $(b).addEventListener("click", () => {
    estado.vista = v;
    $("ver-tablero").classList.toggle("activo", v === "tablero");
    $("ver-arbol").classList.toggle("activo", v === "arbol");
    pintar();
  });
}
$("filtro").addEventListener("input", pintar);
$("filtro-tipo").addEventListener("change", pintar);
$("recargar").addEventListener("click", seguro(cargar));
$("sprint").addEventListener("change", seguro(cargar));

// Latido: cada pestana (tambien la de una tarjeta) mantiene vivo el servidor; si no responde, se avisa.
async function latir() {
  const r = await api("/api/latido", { pestana: PESTANA });
  if (!r.ok) avisar(APAGADO);
}
latir();
setInterval(latir, 5000);
window.addEventListener("pagehide", () => {
  fetch("/api/adios", { method: "POST", keepalive: true, headers: { "Content-Type": "application/json" }, body: JSON.stringify({ pestana: PESTANA }) }).catch(() => {});
});
document.addEventListener("visibilitychange", () => { if (document.visibilityState === "visible") latir(); });

if (PAGINA) {
  document.body.classList.add("pagina");
  cargar().then(() => abrir(Number(PAGINA[1]))).catch(() => avisar(APAGADO));
} else {
  cargar().catch(() => avisar(APAGADO));
}
