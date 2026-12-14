// Tablero visual (M-096, rediseño M-098, compartir M-099). La pantalla solo ayuda: las barreras las aplica el
// servidor (bin/tablero-visual.py). Todo dato se pone con textContent o con nodos armados a mano (md.js), nunca como HTML.
"use strict";

// M-100: las columnas y su grupo vienen del servidor (backlog/tablero.json); la pantalla mira el grupo, nunca el nombre.
const grupoDe = (col) => (estado.datos && estado.datos.grupos && estado.datos.grupos[col]) || "";
const pideMotivo = (col) => !!(estado.datos && (estado.datos.piden_motivo || []).includes(col));
const nombreTablero = () => (estado.datos && estado.datos.nombre) || "Tablero";
function marcarEstado(nodo, valor) {
  nodo.dataset.estado = valor;
  nodo.dataset.grupo = grupoDe(valor);
  nodo.classList.toggle("con-motivo", pideMotivo(valor));
}
const PESTANA = Math.random().toString(36).slice(2) + Date.now().toString(36);
const APAGADO = "El servidor se apagó: volvé a correr  python -I bin/tablero-visual.py --abrir";
const PHI = "No subas datos reales de personas (PHI): capturas con nombres, documentos o teléfonos, tapalos antes. ¿Adjunto el archivo?";
const PHI_FOTO = "La foto lleva el texto de todas las tarjetas. Revisá que no haya datos de personas antes de mandarla.";
const SVG = "http://www.w3.org/2000/svg";
const $ = (id) => document.getElementById(id);
const PAGINA = /^\/tarjeta\/(\d+)$/.exec(location.pathname);
let estado = { datos: null, vista: "tablero", abierta: null, persona: "", sprints: [] };

// ---- clave del modo compartir (M-099): llega en ?k= la primera vez; despues va en un header (y en la cookie)
const CLAVE = (() => {
  let k = "";
  try {
    const u = new URL(location.href);
    k = u.searchParams.get("k") || "";
    if (k) {
      try { sessionStorage.setItem("tablero-k", k); } catch (e) { /* sin almacenamiento: alcanza la cookie */ }
      u.searchParams.delete("k");
      history.replaceState(null, "", u.pathname + u.search + u.hash);
    } else {
      try { k = sessionStorage.getItem("tablero-k") || ""; } catch (e) { k = ""; }
    }
  } catch (e) { k = ""; }
  return k;
})();
const cabeceras = (extra) => Object.assign(CLAVE ? { "X-Tablero-Clave": CLAVE } : {}, extra || {});

// ---- tema claro / oscuro: por defecto el del sistema; la eleccion se recuerda en este navegador
const OSCURO = window.matchMedia ? window.matchMedia("(prefers-color-scheme: dark)") : null;
function temaGuardado() { try { return localStorage.getItem("tablero-tema") || ""; } catch (e) { return ""; } }
function temaActual() { return document.documentElement.dataset.theme || (OSCURO && OSCURO.matches ? "dark" : "light"); }
function pintarTema() {
  const oscuro = temaActual() === "dark";
  $("tema").replaceChildren(iconoSvg(oscuro ? "sol" : "luna"));
  $("tema").setAttribute("aria-label", oscuro ? "Cambiar a tema claro" : "Cambiar a tema oscuro");
  $("tema").title = oscuro ? "Tema claro" : "Tema oscuro";
}
function aplicarTema(t) {
  if (t === "light" || t === "dark") document.documentElement.dataset.theme = t;
  else delete document.documentElement.dataset.theme;
}

async function api(ruta, cuerpo) {
  const init = cuerpo === undefined ? { headers: cabeceras() }
    : { method: "POST", headers: cabeceras({ "Content-Type": "application/json" }), body: JSON.stringify(cuerpo) };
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

// ---- iconos (SVG armado a mano), tipos y avatares
const TRAZOS = {
  persona: "M8 8a2.6 2.6 0 1 0 0-5.2A2.6 2.6 0 0 0 8 8zm-4.6 5.2c.4-2.3 2.3-3.7 4.6-3.7s4.2 1.4 4.6 3.7",
  clip: "M10.5 5.5l-4.4 4.4a1.3 1.3 0 0 0 1.9 1.9l4.6-4.6a2.6 2.6 0 0 0-3.7-3.7L4.3 8.1a3.9 3.9 0 0 0 5.5 5.5l3.4-3.4",
  comentario: "M3 3.5h10v7H7.5L4.5 13v-2.5H3z",
  hijos: "M4 3v9h4M4 7.5h4M10 6h3M10 11.5h3",
  sol: "M8 5a3 3 0 1 0 0 6 3 3 0 0 0 0-6zM8 1v1.5M8 13.5V15M1 8h1.5M13.5 8H15M3 3l1 1M12 12l1 1M3 13l1-1M12 4l1-1",
  luna: "M13 9.5A5.5 5.5 0 0 1 6.5 3a5.5 5.5 0 1 0 6.5 6.5z",
  robot: "M4 6h8v6.5H4zM8 6V3.5M8 3.2a.6.6 0 1 0 0 .01M6.2 8.6v.6M9.8 8.6v.6M6.3 10.8h3.4M2.5 8.5v2M13.5 8.5v2",
  enlace: "M7 9a2.5 2.5 0 0 0 3.5 0l2-2A2.5 2.5 0 0 0 9 3.5l-.8.8M9 7a2.5 2.5 0 0 0-3.5 0l-2 2A2.5 2.5 0 0 0 7 12.5l.8-.8",
};
// M-103 A: quien lo hace. El tipo (persona o agente) lo manda el servidor por el prefijo del id.
// B6: un ejecuta que no es de la lista (escrito a mano) es «desconocido»: ni persona ni agente, con aviso.
function chipEjecuta(id, tipo, rotulo) {
  if (tipo !== "agente" && tipo !== "persona") {
    const s = el("span", "ejecuta ejecuta-desconocido", "? " + id);
    s.title = "«" + id + "» no es de la lista de ejecutores: corregilo en Detalles";
    return s;
  }
  const s = el("span", "ejecuta " + (tipo === "agente" ? "ejecuta-agente" : "ejecuta-persona"));
  s.title = (tipo === "agente" ? "Lo hace un agente: " : "Lo hace una persona: ") + (rotulo || id);
  s.append(iconoSvg(tipo === "agente" ? "robot" : "persona"), document.createTextNode(rotulo || id));
  return s;
}
function iconoSvg(nombre) {
  const s = document.createElementNS(SVG, "svg");
  s.setAttribute("viewBox", "0 0 16 16");
  s.setAttribute("aria-hidden", "true");
  s.setAttribute("class", "ico");
  const p = document.createElementNS(SVG, "path");
  p.setAttribute("d", TRAZOS[nombre]);
  for (const [k, v] of [["stroke", "currentColor"], ["stroke-width", 1.4], ["fill", "none"], ["stroke-linecap", "round"], ["stroke-linejoin", "round"]]) p.setAttribute(k, v);
  s.append(p);
  return s;
}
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
  const a = el("span", "avatar" + (nombre ? "" : " sin"), nombre ? iniciales(nombre) : undefined);
  a.title = nombre || "Sin asignar";
  if (nombre) {
    let h = 0;
    for (const c of nombre) h = (h * 31 + c.charCodeAt(0)) % 360;
    a.style.background = "hsl(" + h + " 55% 42%)";   // CSSOM: no lo frena la CSP
  } else {
    a.append(iconoSvg("persona"));
  }
  return a;
}
function contador(icono_, texto, titulo) {
  const s = el("span", "contador");
  s.title = titulo;
  s.append(iconoSvg(icono_), document.createTextNode(texto));
  return s;
}
// M-103: el color de un proyecto es un NOMBRE de esta paleta; se traduce a una clase CSS (styles.css trae su valor en
// cada tema). Cualquier otra cosa que venga del servidor cae en gris: nunca se usa como valor de estilo.
const PALETA = ["azul", "verde", "naranja", "violeta", "rojo", "turquesa", "rosa", "amarillo", "gris"];
const claseColor = (c) => "proyecto-c-" + (PALETA.includes(c) ? c : "gris");
function chipProyecto(nombre, color) {
  const s = el("span", "chip-proyecto " + claseColor(color), nombre);
  s.title = "Proyecto: " + nombre;
  return s;
}
const etiquetas = (t) => String(t || "").split(/[,;]/).map((x) => x.trim()).filter(Boolean);
const bloqueada = (c) => c.bloqueada || etiquetas(c.etiqueta).some((x) => /bloque/i.test(x));
const compartido = () => !!(estado.datos && estado.datos.compartido);

// ---- tablero
function filtradas() {
  const t = $("filtro").value.trim().toLowerCase();
  const tipo = $("filtro-tipo").value;
  const proy = $("filtro-proyecto").value;   // "" todos, "\u0000" sin proyecto, o el nombre
  const quien = $("filtro-quien").value;     // "" todos, @persona, @agente, @nadie, o el id de un ejecutor
  return (estado.datos?.tarjetas || []).filter((c) =>
    (!tipo || c.tipo === tipo) &&
    (!proy || (proy === "\u0000" ? !c.proyecto : c.proyecto === proy)) &&
    (!quien || (quien === "@persona" ? c.ejecuta_tipo === "persona" : quien === "@agente" ? c.ejecuta_tipo === "agente"
      : quien === "@nadie" ? !c.ejecuta : c.ejecuta === quien)) &&
    (!estado.persona || c.asignado === estado.persona) &&
    (!t || ("#" + c.id + " " + c.titulo + " " + (c.asignado || "") + " " + (c.etiqueta || "") + " " + (c.extracto || "")).toLowerCase().includes(t)));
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
  e.draggable = !!escribe && !c.congelada && c.grupo !== "desconocido";   // M2c: «Sin columna» es de solo lectura
  if (c.proyecto) e.classList.add("con-proyecto", claseColor(c.color));   // franja izquierda del color del proyecto
  e.append(el("p", "titulo", c.titulo));
  if (c.proyecto) e.append(chipProyecto(c.proyecto, c.color));
  if (c.extracto) e.append(el("p", "extracto", c.extracto));
  const et = etiquetas(c.etiqueta);
  if (et.length) {
    const box = el("div", "etiquetas");
    for (const x of et) box.append(el("span", "", x));
    e.append(box);
  }
  const padre = c.padre && (estado.datos.tarjetas || []).find((x) => x.id === c.padre);
  if (c.padre) {
    const p = el("span", "padre", "#" + c.padre + (padre ? " " + padre.titulo : ""));
    p.title = "Padre: " + p.textContent;
    e.append(p);
  }
  if (c.congelada) e.append(el("span", "congelada", "Congelada: solo comentario"));
  else if (bloqueada(c)) e.append(el("span", "bloqueo", "Bloqueada"));
  const pie = el("footer");
  pie.append(icono(c.tipo), enlaceId(c.id));
  if (c.puntos) { const p = el("span", "estimacion", c.puntos); p.title = "Puntos"; pie.append(p); }
  if (c.en_sprint && !c.congelada) pie.append(el("span", "estimacion", "sprint"));
  if (c.hijos_total) pie.append(contador("hijos", c.hijos_hechos + "/" + c.hijos_total, "Hijos hechos / total"));
  if (c.adjuntos) pie.append(contador("clip", String(c.adjuntos), "Adjuntos"));
  if (c.comentarios) pie.append(contador("comentario", String(c.comentarios), "Comentarios"));
  if (c.externos) pie.append(contador("enlace", String(c.externos), "Vinculadas en otros tableros"));
  if (c.ejecuta) pie.append(chipEjecuta(c.ejecuta, c.ejecuta_tipo, c.ejecuta_rotulo));
  if (escribe && !local()) {
    // tablero vinculado: el panel completo no esta; un comentario rapido sin abrir la tarjeta
    const b = el("button", "icono-boton boton mini");
    b.type = "button";
    b.title = "Comentar en #" + c.id + " (sin abrirla)";
    b.setAttribute("aria-label", b.title);
    b.append(iconoSvg("comentario"));
    b.addEventListener("click", () => comentarRapido(c).catch(() => avisar(APAGADO)));
    pie.append(b);
  }
  pie.append(avatar(c.asignado));
  e.append(pie);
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
    marcarEstado(c, col);
    const cab = el("header");
    const de = lista.filter((x) => (x.columna || x.estado) === col);   // la columna resuelta por el servidor
    cab.append(el("h2", "", col), el("span", "cuenta", String(de.length)));
    const cuerpo = el("div", "lista");
    for (const t of de) cuerpo.append(tarjeta(t, d.escribe));
    if (!de.length) cuerpo.append(el("p", "vacia", "Sin tarjetas"));
    c.append(cab, cuerpo);
    if (d.escribe && grupoDe(col) !== "desconocido") {
      c.addEventListener("dragover", (ev) => { ev.preventDefault(); c.classList.add("sobre"); });
      c.addEventListener("dragleave", (ev) => { if (!c.contains(ev.relatedTarget)) c.classList.remove("sobre"); });
      c.addEventListener("drop", (ev) => {
        ev.preventDefault();
        c.classList.remove("sobre");
        const id = Number(ev.dataTransfer.getData("text/plain"));
        const t = (d.tarjetas || []).find((x) => x.id === id);
        if (t && (t.columna || t.estado) !== col) mover(t, col).catch(() => avisar(APAGADO));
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
      const fila = el("div", "fila-arbol");
      const item = el("span", local() ? "abrible" : "", t.tipo + " #" + t.id + " " + t.titulo);
      if (local()) item.addEventListener("click", () => abrir(t.id).catch(() => avisar(APAGADO)));
      const est = el("span", "estado", t.estado + (t.congelada ? " · congelada" : ""));
      marcarEstado(est, t.estado);
      fila.append(icono(t.tipo), item, est);
      li.append(fila);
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
  $("modo").textContent = d.compartido ? "Vista compartida · solo lectura"
    : ({ local: "Tablero local", azure: "Azure DevOps", sin_asignar: "Sin asignar · solo lectura", no_soportado: "No soportado" }[d.modo] || d.modo);
  if (!$("panel").open) avisar(d.sin_datos ? "SIN DATOS: " + d.motivo : [d.aviso, d.aviso_config].filter(Boolean).join("\n"));
  $("crear").hidden = !(d.escribe && d.modo === "local");
  $("configuracion").hidden = !(d.escribe && (d.modo === "local" || d.modo === "azure"));
  pintarMarca();
  const tipos = [...new Set((d.tarjetas || []).map((t) => t.tipo))].sort();
  const sel = $("filtro-tipo");
  const previo = sel.value;
  sel.replaceChildren(el("option", "", "Todos los tipos"));
  sel.firstChild.value = "";
  for (const t of tipos) sel.append(el("option", "", t));
  sel.value = tipos.includes(previo) ? previo : "";
  // M-103: filtro por proyecto (los de la configuracion y los que traen las tarjetas aunque falten en ella)
  const fp = $("filtro-proyecto");
  const previoP = fp.value;
  const proys = [...new Set([...(d.proyectos || []).map((p) => p.nombre), ...(d.tarjetas || []).map((t) => t.proyecto).filter(Boolean)])];
  fp.replaceChildren(el("option", "", "Todos los proyectos"));
  fp.firstChild.value = "";
  for (const p of proys) fp.append(el("option", "", p));
  const sinP = el("option", "", "Sin proyecto");
  sinP.value = "\u0000";
  fp.append(sinP);
  fp.value = proys.includes(previoP) || previoP === "\u0000" ? previoP : "";
  fp.hidden = !proys.length;
  // M-103 A: filtro «Quién»: yo (personas) / agentes / cada ejecutor
  const fq = $("filtro-quien");
  const previoQ = fq.value;
  fq.replaceChildren();
  for (const [v, t] of [["", "Quién: todos"], ["@persona", "Yo (personas)"], ["@agente", "Agentes"], ["@nadie", "Sin decidir"]]) {
    const o = el("option", "", t); o.value = v; fq.append(o);
  }
  for (const x of d.ejecutores || []) { const o = el("option", "", x.rotulo); o.title = x.id; o.value = x.id; fq.append(o); }
  fq.value = [...fq.options].some((o) => o.value === previoQ) ? previoQ : "";
  fq.hidden = !(d.ejecutores || []).length;
  const vacio = !(d.tarjetas || []).length;
  $("vacio").hidden = !vacio;
  $("vacio").textContent = vacio ? (d.vacio || "").replace("«Nueva tarjeta» (arriba)", "«+ Crear»") : "";
  $("tablero").hidden = estado.vista !== "tablero";
  $("arbol").hidden = estado.vista !== "arbol";
  const sp = estado.sprints.find((s) => s.id === $("sprint").value);
  const f = (x) => (x ? new Date(x).toLocaleDateString("es-AR", { day: "2-digit", month: "2-digit" }) : "");
  $("fechas").textContent = sp && (sp.inicio || sp.fin) ? "· " + f(sp.inicio) + " – " + f(sp.fin) : "";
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
const confirmar = (texto, si, peligro = true) => preguntar("dialogo", () => {
  $("dialogo-texto").textContent = texto;
  $("dialogo-si").textContent = si || "Sí, cerrar";
  $("dialogo-si").className = "boton " + (peligro ? "peligro" : "primario");
});
const confirmarAntesDespues = (texto, antes, despues) => preguntar("antes-despues", () => {
  $("ad-texto").textContent = texto;
  $("ad-antes").textContent = antes || "(vacío)";
  $("ad-despues").textContent = despues || "(vacío)";
});

const pedirMotivo = (t, col) => new Promise((res) => {
  const d = $("motivo-dialogo");
  $("motivo-titulo").textContent = "Pasar " + (typeof t.id === "number" ? "#" + t.id : t.id) + " a " + col;
  $("motivo-texto").value = "";
  d.returnValue = "";
  d.addEventListener("close", () => res(d.returnValue === "si" ? $("motivo-texto").value.trim() : ""), { once: true });
  d.showModal();
});

async function mover(t, col) {
  const cuerpo = { id: t.id, estado: col };
  if (grupoDe(col) === "terminal") {
    if (!(await confirmar("¿Cerrar #" + t.id + " \"" + t.titulo + "\"? (pasa a " + col + ")"))) return false;
    cuerpo.confirmado = true;
  }
  if (pideMotivo(col)) {
    const motivo = await pedirMotivo(t, col);
    if (!motivo) { if (!PAGINA) await cargar(); return false; }
    cuerpo.motivo = motivo;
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

// ---- panel de la tarjeta (tablero local), estilo Jira
function enlaces(cont, items) {
  cont.replaceChildren();
  if (!items.length) cont.append(el("span", "nada", "—"));
  for (const x of items) {
    const b = el("button", "enlace-tarjeta");
    b.type = "button";
    const est = el("span", "estado", x.estado);
    marcarEstado(est, x.estado);
    b.append(icono(x.tipo), el("span", "id", "#" + x.id), el("span", "texto", x.titulo), est);
    b.addEventListener("click", () => abrir(x.id).catch(() => avisar(APAGADO)));
    cont.append(b);
  }
}

// M-103 B: las vinculadas en otros tableros, leidas en vivo por el servidor (solo lectura). Si no se pueden leer,
// SIN DATOS a la vista. Desvincular pide confirmacion; vincular escribe solo en esta tarjeta.
function pintarExternos(d) {
  const cont = $("p-externos");
  cont.replaceChildren();
  if (d.compartido) { cont.append(el("span", "nada", "En la vista compartida no se leen otros tableros.")); }
  else if (!(d.externos || []).length) cont.append(el("span", "nada", "—"));
  for (const x of d.externos || []) {
    const fila = el("div", "enlace-tarjeta externa");
    if (x.sin_datos) {
      fila.append(el("span", "id", x.ref), el("span", "texto sin-datos", "SIN DATOS: " + x.sin_datos));
    } else {
      const est = el("span", "estado", x.estado);
      est.dataset.grupo = x.grupo || "";
      fila.append(icono(x.tipo), el("span", "id", x.ref), el("span", "texto", x.titulo), est);
    }
    if (d.escribe) {
      const b = el("button", "boton icono-boton mini", "✕");
      b.type = "button";
      b.title = "Desvincular " + x.ref;
      b.setAttribute("aria-label", b.title);
      b.addEventListener("click", seguro(async () => {
        let r = await api("/api/desvincular-externo", { id: d.campos.id, ref: x.ref });
        if (r.status === 409 && r.d.requiere_confirmacion) {
          if (!(await confirmarAntesDespues(r.d.error, r.d.antes, r.d.despues))) return;
          r = await api("/api/desvincular-externo", { id: d.campos.id, ref: x.ref, confirmado: true });
        }
        await abrir(d.campos.id);
        avisar(r.ok ? "" : (r.d.error || "error " + r.status));
        if (!PAGINA) await cargar();
      }));
      fila.append(b);
    }
    cont.append(fila);
  }
  const sel = $("p-ext-tablero");
  sel.replaceChildren();
  for (const n of d.tableros_vinculados || []) sel.append(el("option", "", n));
  $("p-ext-form").hidden = !d.escribe || !(d.tableros_vinculados || []).length;
}

function pintarDescripcion() {
  const d = estado.abierta;
  const texto = window.sinEncabezadoTitulo(d.descripcion, d.campos.titulo).trim();
  const vista = $("p-desc-vista");
  vista.classList.toggle("editable", !!d.escribe);
  if (d.vacia || !texto) {
    vista.replaceChildren(el("p", "vacio", d.escribe ? "Agregá una descripción… (clic para escribir)" : "Sin descripción."));
    return;
  }
  vista.replaceChildren(window.renderMarkdown(texto, document, d.campos.id, { sinImagenes: !!d.compartido }));
}

function modoEdicion(si) {
  $("p-desc-vista").hidden = si;
  $("p-desc-edicion").hidden = !si;
  $("p-editar").hidden = si || !estado.abierta?.escribe;
  if (si) { $("p-descripcion").value = estado.abierta.descripcion; contarPendientes(); $("p-descripcion").focus(); }
}

function pintarAdjuntos(lista, compartida) {
  const ul = $("p-adjuntos");
  ul.replaceChildren();
  if (!lista.length) ul.append(el("li", "vacio", compartida ? "Los adjuntos no se muestran en la vista compartida." : "Sin adjuntos."));
  for (const a of lista) {
    const li = el("li");
    const link = el("a", "miniatura");
    link.href = "/" + a.ruta;
    link.target = "_blank";
    link.rel = "noopener noreferrer";
    link.title = a.nombre;
    if (a.tipo !== "pdf") {
      const img = el("img");
      img.src = "/" + a.ruta;
      img.alt = a.nombre;
      img.loading = "lazy";
      link.append(img);
    } else {
      link.append(el("span", "pdf", "PDF"));
    }
    link.append(el("span", "nombre", a.nombre));
    li.append(link);
    ul.append(li);
  }
}

// Salir de un campo guarda solo si el foco paso a otro elemento de esta pagina (no al cambiar de ventana, no al
// cerrar el panel con ✕ o Escape: eso descarta). Enter guarda siempre.
function salidaQueGuarda(ev) {
  const a = ev.relatedTarget;
  return document.hasFocus() && !!a && a !== document.body && !a.closest("#p-cerrar") && $("panel").open;
}

// Una fila de «Detalles»: etiqueta / valor; con escritura, clic en el valor lo edita en linea y se guarda al salir o Enter.
function filaDetalle(dl, etiqueta, campo, valor, opciones) {
  const d = estado.abierta;
  const dt = el("dt", "", etiqueta);
  const dd = el("dd");
  const mostrar = () => {
    dd.replaceChildren();
    if (campo === "asignado") {
      const v = el("span", "valor-persona");
      v.append(avatar(valor), el("span", valor ? "" : "nada", valor || "Sin asignar"));
      dd.append(v);
    } else if (campo === "etiqueta" && etiquetas(valor).length) {
      const box = el("span", "etiquetas");
      for (const x of etiquetas(valor)) box.append(el("span", "", x));
      dd.append(box);
    } else if (campo === "proyecto" && valor) {
      dd.append(chipProyecto(valor + (d.proyecto_desconocido ? " (desconocido)" : ""), d.color));
    } else if (campo === "ejecuta" && valor) {
      const x = (d.ejecutores || []).find((e) => e.id === valor);
      dd.append(chipEjecuta(valor, x ? x.tipo : (d.ejecuta_tipo || "desconocido"), x ? x.rotulo : valor));
    } else if (campo === "padre" && valor) {
      const p = (estado.datos?.tarjetas || []).find((x) => String(x.id) === String(valor));
      dd.append(el("span", "", "#" + valor + (p ? " " + p.titulo : "")));
    } else {
      dd.append(el("span", valor ? "" : "nada", valor || "Ninguno"));
    }
  };
  mostrar();
  if (d.escribe) {
    dd.classList.add("editable");
    dd.tabIndex = 0;
    dd.title = "Clic para editar";
    const editar = () => {
      if (dd.querySelector("input, select")) return;
      let ed;
      if (opciones) {
        ed = el("select");
        ed.append(el("option", "", "—"));
        ed.firstChild.value = "";
        for (const p of opciones) ed.append(el("option", "", p));
      } else {
        ed = el("input");
        ed.maxLength = 200;
        if (campo === "padre") { ed.type = "number"; ed.min = "1"; }
      }
      ed.value = valor || "";
      ed.setAttribute("aria-label", etiqueta);
      let hecho = false;
      const terminar = async (guardar) => {
        if (hecho) return;
        hecho = true;
        const nuevo = ed.value.trim();
        if (!guardar || nuevo === String(valor || "")) return mostrar();
        await seguro(guardarCampo)(campo, nuevo);
      };
      ed.addEventListener("keydown", (ev) => {
        if (ev.key === "Enter") { ev.preventDefault(); terminar(true); }
        if (ev.key === "Escape") { ev.preventDefault(); ev.stopPropagation(); terminar(false); }
      });
      ed.addEventListener("blur", (ev) => terminar(salidaQueGuarda(ev)));
      if (opciones) ed.addEventListener("change", () => terminar(true));
      dd.replaceChildren(ed);
      ed.focus();
    };
    dd.addEventListener("click", editar);
    dd.addEventListener("keydown", (ev) => { if (ev.key === "Enter" && ev.target === dd) editar(); });
  }
  dl.append(dt, dd);
}

async function guardarCampo(campo, valor) {
  const d = estado.abierta;
  if (!d) return;
  const id = d.campos.id;
  let r;
  if (campo === "padre") {
    const padre = Number(valor);
    if (!(padre > 0)) { await abrir(id); return avisar("Para sacar el padre, hacelo con  python -I bin/tablero-local.py  (la pantalla solo lo cambia)."); }
    if (d.campos.padre && String(d.campos.padre) !== String(padre)) {
      // pisar el padre que ya tenia: se muestra el ANTES y el DESPUES y se confirma
      const nombre = (k) => { const t = (estado.datos?.tarjetas || []).find((x) => String(x.id) === String(k)); return "#" + k + (t ? " " + t.titulo : ""); };
      if (!(await confirmarAntesDespues("Cambiar el padre de #" + id + " pisa el que tiene hoy. ¿Lo cambio?", nombre(d.campos.padre), nombre(padre)))) {
        await abrir(id);
        return;
      }
    }
    r = await api("/api/vincular", { id: Number(id), otro: padre, relacion: "Parent" });
  } else {
    r = await api("/api/editar", { id: Number(id), campo, valor });
    if (r.status === 409 && r.d.requiere_confirmacion) {
      if (!(await confirmarAntesDespues(r.d.error, r.d.antes, r.d.despues))) { await abrir(id); return; }
      r = await api("/api/editar", { id: Number(id), campo, valor, confirmado: true });
    }
  }
  await abrir(id);
  avisar(r.ok ? "" : (r.d.error || "error " + r.status));
  if (!PAGINA) await cargar();
}

function migas(c) {
  const nav = $("p-cab");
  nav.replaceChildren();
  if (c.padre) {
    const p = (estado.datos?.tarjetas || []).find((x) => String(x.id) === String(c.padre));
    const b = el("button", "miga", "#" + c.padre + (p ? " " + p.titulo : ""));
    b.type = "button";
    b.title = "Abrir el padre";
    b.addEventListener("click", () => abrir(Number(c.padre)).catch(() => avisar(APAGADO)));
    nav.append(b, el("span", "sep", "›"));
  }
  const yo = el("span", "miga actual");
  yo.append(icono(c.tipo), el("span", "", c.tipo + " #" + c.id));
  nav.append(yo);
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
  migas(c);
  $("p-pestana").href = "/tarjeta/" + c.id;
  $("p-titulo").textContent = c.titulo || "";
  $("p-titulo").classList.toggle("editable", !!d.escribe);
  $("p-titulo").hidden = false;
  $("p-titulo-input").hidden = true;
  $("p-tipo").replaceChildren(icono(c.tipo), el("span", "", " " + c.tipo));
  const est = $("p-estado");
  est.replaceChildren();
  for (const s of (estado.datos && estado.datos.columnas) || [c.estado]) est.append(el("option", "", s));
  const enTablero = (estado.datos?.tarjetas || []).find((x) => String(x.id) === String(c.id));
  est.value = (enTablero && enTablero.columna) || c.estado;   // la columna resuelta (A1b)
  marcarEstado(est, c.estado);
  const dl = $("p-detalles");
  dl.replaceChildren();
  filaDetalle(dl, "Proyecto", "proyecto", c.proyecto, (d.proyectos || []).map((p) => p.nombre));
  filaDetalle(dl, "Lo hace", "ejecuta", c.ejecuta, (d.ejecutores || []).map((x) => x.id));
  filaDetalle(dl, "Asignado", "asignado", c.asignado);
  filaDetalle(dl, "Etiquetas", "etiqueta", c.etiqueta);
  filaDetalle(dl, "Sprint", "iteracion", c.iteracion);
  filaDetalle(dl, "Puntos", "puntos", c.puntos, d.puntos_validos);
  filaDetalle(dl, "Padre", "padre", c.padre);
  modoEdicion(false);
  pintarDescripcion();
  pintarAdjuntos(d.adjuntos || [], d.compartido);
  pintarExternos(d);
  enlaces($("p-hijos"), d.hijos);
  enlaces($("p-relaciones"), d.relaciones);
  enlaces($("p-depende"), d.depende_de || []);
  const ul = $("p-comentarios");
  ul.replaceChildren();
  if (!d.comentarios.length) ul.append(el("li", "vacio", "Sin comentarios."));
  for (const k of [...d.comentarios].reverse()) {
    const li = el("li");
    const cuerpo = el("div", "comentario-cuerpo");
    const meta = el("div", "meta");
    meta.append(el("strong", "", k.autor), el("span", "", k.fecha));
    cuerpo.append(meta, el("div", "texto", k.texto));
    li.append(avatar(k.autor), cuerpo);
    ul.append(li);
  }
  $("p-fechas").textContent = "Creada " + (c.creado || "—") + " · Actualizada " + (c.actualizado || "—");
  for (const e of $("panel").querySelectorAll("#p-estado, #p-comentario, #p-relacionar, #p-comentar, #p-vincular, #p-editar, #p-adjuntar")) e.disabled = !d.escribe;
  $("p-editar").hidden = !d.escribe;
  $("p-adjuntar").hidden = !d.escribe;
  for (const e of $("panel").querySelectorAll(".nuevo-comentario, .der .acciones")) e.hidden = !d.escribe;
  if (!$("panel").open) {
    $("panel-aviso").hidden = true;
    if (PAGINA) $("panel").show(); else $("panel").showModal();
  }
  document.title = "#" + c.id + " " + c.titulo;
}

function editarTitulo() {
  const d = estado.abierta;
  if (!d || !d.escribe) return;
  const inp = $("p-titulo-input");
  inp.value = d.campos.titulo || "";
  $("p-titulo").hidden = true;
  inp.hidden = false;
  inp.focus();
  inp.select();
}
async function terminarTitulo(guardar) {
  const inp = $("p-titulo-input");
  if (inp.hidden) return;
  const d = estado.abierta;
  const nuevo = inp.value.trim();
  inp.hidden = true;
  $("p-titulo").hidden = false;
  if (guardar && d && nuevo && nuevo !== d.campos.titulo) await guardarCampo("titulo", nuevo);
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
  if (!PAGINA) await cargar();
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
  if (t.ok) pintarAdjuntos(t.d.adjuntos || [], t.d.compartido);
  avisar("Adjunto guardado: " + r.d.ruta + ". Guardá la descripción para que quede la referencia.");
}

async function compartir() {
  if (!(await confirmar(PHI_FOTO, "Descargar", false))) return;
  const q = new URLSearchParams();
  if ($("sprint").value) q.set("sprint", $("sprint").value);   // en modo compartir alcanza la cookie: la clave no va en la URL
  const a = el("a");
  a.href = "/api/exportar" + (q.toString() ? "?" + q : "");
  a.download = "";
  document.body.append(a);
  a.click();
  a.remove();
}

const seguro = (f) => (...a) => f(...a).catch(() => avisar(APAGADO));
$("p-titulo").addEventListener("click", editarTitulo);
$("p-titulo").addEventListener("keydown", (ev) => { if (ev.key === "Enter") editarTitulo(); });
$("p-titulo-input").addEventListener("keydown", (ev) => {
  if (ev.key === "Enter") { ev.preventDefault(); seguro(terminarTitulo)(true); }
  if (ev.key === "Escape") { ev.preventDefault(); ev.stopPropagation(); seguro(terminarTitulo)(false); }
});
$("p-titulo-input").addEventListener("blur", (ev) => seguro(terminarTitulo)(salidaQueGuarda(ev)));
$("p-editar").addEventListener("click", () => modoEdicion(true));
$("p-desc-vista").addEventListener("click", (ev) => {
  if (ev.target.closest("a") || !estado.abierta?.escribe || String(window.getSelection() || "")) return;
  modoEdicion(true);
});
$("p-desc-vista").addEventListener("keydown", (ev) => { if (ev.key === "Enter" && estado.abierta?.escribe) modoEdicion(true); });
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
async function comentar() {
  const texto = $("p-comentario").value;
  if (!texto.trim() || !estado.abierta) return;
  const r = await api("/api/comentar", { id: estado.abierta.campos.id, texto });
  if (!r.ok) return avisar(r.d.error);
  $("p-comentario").value = "";
  await abrir(estado.abierta.campos.id);
  if (!PAGINA) await cargar();
}
$("p-comentar").addEventListener("click", seguro(comentar));
$("p-comentario").addEventListener("keydown", (ev) => { if (ev.key === "Enter") { ev.preventDefault(); seguro(comentar)(); } });
$("p-vincular").addEventListener("click", seguro(async () => {
  const otro = Number($("p-relacionar").value);
  if (!(otro > 0) || !estado.abierta) return;
  const r = await api("/api/vincular", { id: estado.abierta.campos.id, otro, relacion: "Related" });
  if (!r.ok) return avisar(r.d.error);
  $("p-relacionar").value = "";
  await abrir(estado.abierta.campos.id);
}));
$("p-ext-vincular").addEventListener("click", seguro(async () => {
  const n = Number($("p-ext-id").value);
  if (!(n > 0) || !estado.abierta || !$("p-ext-tablero").value) return;
  const r = await api("/api/vincular-externo", { id: estado.abierta.campos.id, ref: $("p-ext-tablero").value + "#" + n });
  if (!r.ok) return avisar(r.d.error || "error " + r.status);
  $("p-ext-id").value = "";
  await abrir(estado.abierta.campos.id);
  if (!PAGINA) await cargar();
}));
$("p-copiar").addEventListener("click", async () => {
  if (!estado.abierta) return;
  const url = location.origin + "/tarjeta/" + estado.abierta.campos.id;
  try { await navigator.clipboard.writeText(url); avisar("Link copiado: " + url); } catch (e) { avisar("Copialo a mano: " + url); }
});
$("p-cerrar").addEventListener("click", () => { if (PAGINA) location.href = "/"; else $("panel").close(); });
$("panel").addEventListener("close", () => { estado.abierta = null; document.title = nombreTablero(); });

// ---- marca del tablero (M-100): el nombre y el logo reemplazan la «T» y «Tablero»; tambien en el titulo de la pestana
let logoVersion = 0;
function pintarMarca() {
  const d = estado.datos || {};
  const nombre = nombreTablero();
  $("nombre-tablero").textContent = nombre;
  $("logo-letra").textContent = (d.nombre || "T").trim().charAt(0).toUpperCase() || "T";
  const conLogo = !!d.logo && !d.compartido;   // en la vista compartida el logo no se sirve
  if (conLogo) {
    const src = "/logo?v=" + logoVersion;
    if ($("logo-img").getAttribute("src") !== src) $("logo-img").src = src;
  }
  $("logo-img").hidden = !conLogo;
  $("logo-letra").hidden = conLogo;
  if (!$("panel").open) document.title = nombre;
}

// ---- configuracion: nombre, logo y columnas. El servidor (tablero-local.py config) valida y aplica las barreras.
const GRUPOS = [["inicial", "Inicial"], ["en_curso", "En curso"], ["terminal", "Terminal"], ["eliminado", "Eliminado"]];
let conf = null;

function avisoConfig(texto) {
  $("config-aviso").hidden = !texto;
  $("config-aviso").textContent = texto || "";
}

const elegir = (texto, opciones) => new Promise((res) => {
  const d = $("elegir-dialogo");
  $("elegir-texto").textContent = texto;
  const sel = $("elegir-opciones");
  sel.replaceChildren();
  for (const o of opciones) sel.append(el("option", "", o));
  d.returnValue = "";
  d.addEventListener("close", () => res(d.returnValue === "si" ? sel.value : ""), { once: true });
  d.showModal();
});

// Una accion de configuracion; si el servidor pide confirmacion (ANTES / DESPUES), la muestra y reintenta.
async function accionConfig(cuerpo, exito) {
  let r = await api("/api/config", cuerpo);
  if (r.status === 409 && r.d.requiere_confirmacion) {
    if (!(await confirmarAntesDespues(r.d.error, r.d.antes, r.d.despues))) return abrirConfig();
    r = await api("/api/config", Object.assign({}, cuerpo, { confirmado: true }));
  }
  await cargar();
  await abrirConfig();
  avisoConfig(r.ok ? (exito || "Guardado.") : (r.d.error || "error " + r.status));
  return r.ok;
}

function filaColumna(c, i, total, escribe) {
  const li = el("li", "fila-columna");
  marcarEstado(li, c.nombre);
  const nombre = el("input");
  nombre.value = c.nombre;
  nombre.maxLength = 40;
  nombre.disabled = !escribe;
  nombre.setAttribute("aria-label", "Nombre de la columna " + c.nombre);
  const renombrar = () => {
    const nuevo = nombre.value.normalize("NFC").trim();   // NFD (macOS) -> NFC
    if (!nuevo || nuevo === c.nombre) { nombre.value = c.nombre; return; }
    seguro(accionConfig)({ accion: "columna-renombrar", nombre: c.nombre, nuevo }, "Columna renombrada; sus tarjetas fueron con ella.");
  };
  nombre.addEventListener("change", renombrar);   // Enter o salir del campo
  const grupo = el("select");
  for (const [v, t] of GRUPOS) { const o = el("option", "", t); o.value = v; grupo.append(o); }
  grupo.value = c.grupo;
  grupo.disabled = !escribe || c.grupo === "inicial";
  grupo.setAttribute("aria-label", "Grupo de " + c.nombre);
  grupo.addEventListener("change", () => seguro(accionConfig)({ accion: "columna-grupo", nombre: c.nombre, grupo: grupo.value }));
  const info = el("span", "nota", (c.tarjetas || 0) + " tarj." + (c.pide_motivo ? " · pide motivo" : "") + " · Azure: " + (c.equivalente || ""));
  li.append(nombre, grupo);
  if (escribe) {
    const boton = (texto, titulo, f, off) => {
      const b = el("button", "boton icono-boton", texto);
      b.type = "button";
      b.title = titulo;
      b.setAttribute("aria-label", titulo);
      b.disabled = !!off;
      b.addEventListener("click", seguro(f));
      li.append(b);
    };
    boton("↑", "Subir " + c.nombre, () => accionConfig({ accion: "columna-mover", nombre: c.nombre, posicion: i }), i === 0);
    boton("↓", "Bajar " + c.nombre, () => accionConfig({ accion: "columna-mover", nombre: c.nombre, posicion: i + 2 }), i === total - 1);
    boton("✕", "Sacar " + c.nombre, async () => {
      const cuerpo = { accion: "columna-sacar", nombre: c.nombre };
      if (c.tarjetas) {
        const otras = conf.columnas.filter((x) => x.nombre !== c.nombre && x.grupo !== "eliminado").map((x) => x.nombre);
        const destino = await elegir("«" + c.nombre + "» tiene " + c.tarjetas + " tarjeta(s). ¿Adónde las muevo?", otras);
        if (!destino) return;
        cuerpo.mover_a = destino;
        if (conf.columnas.some((x) => x.nombre === destino && x.pide_motivo)) {   // B4c: el destino pide motivo
          const motivo = await pedirMotivo({ id: c.tarjetas + " tarjeta(s) de «" + c.nombre + "»" }, destino);
          if (!motivo) return;
          cuerpo.motivo = motivo;
        }
      } else if (!(await confirmar("¿Saco la columna «" + c.nombre + "»? (está vacía)", "Sí, sacar"))) {
        return;
      }
      await accionConfig(cuerpo, "Columna sacada.");
    }, c.grupo === "inicial");
  }
  li.append(info);
  return li;
}

// M-103: un proyecto en la configuracion: nombre (renombrar), color de la paleta y sacar
function opcionesColor(sel, actual) {
  sel.replaceChildren();
  for (const c of PALETA) { const o = el("option", "", c); o.value = c; sel.append(o); }
  sel.value = PALETA.includes(actual) ? actual : PALETA[0];
}
function filaProyecto(p, escribe) {
  const li = el("li", "fila-proyecto " + claseColor(p.color));
  const nombre = el("input");
  nombre.value = p.nombre;
  nombre.maxLength = 40;
  nombre.disabled = !escribe;
  nombre.setAttribute("aria-label", "Nombre del proyecto " + p.nombre);
  nombre.addEventListener("change", () => {
    const nuevo = nombre.value.normalize("NFC").trim();
    if (!nuevo || nuevo === p.nombre) { nombre.value = p.nombre; return; }
    seguro(accionConfig)({ accion: "proyecto-renombrar", nombre: p.nombre, nuevo }, "Proyecto renombrado; sus tarjetas fueron con él.");
  });
  const color = el("select");
  opcionesColor(color, p.color);
  color.disabled = !escribe;
  color.setAttribute("aria-label", "Color de " + p.nombre);
  color.addEventListener("change", () => seguro(accionConfig)({ accion: "proyecto-color", nombre: p.nombre, color: color.value }, "Color guardado."));
  li.append(el("span", "muestra-color"), nombre, color);
  if (escribe) {
    const b = el("button", "boton icono-boton", "✕");
    b.type = "button";
    b.title = "Sacar " + p.nombre;
    b.setAttribute("aria-label", b.title);
    b.addEventListener("click", seguro(async () => {
      const cuerpo = { accion: "proyecto-sacar", nombre: p.nombre };
      if (p.tarjetas) {
        const SIN = "(sin proyecto)";
        const otras = (conf.proyectos || []).filter((x) => x.nombre !== p.nombre).map((x) => x.nombre);
        const destino = await elegir("«" + p.nombre + "» tiene " + p.tarjetas + " tarjeta(s). ¿A qué proyecto van?", [...otras, SIN]);
        if (!destino) return;
        if (destino === SIN) cuerpo.sin_proyecto = true; else cuerpo.mover_a = destino;
      } else if (!(await confirmar("¿Saco el proyecto «" + p.nombre + "»? (no tiene tarjetas)", "Sí, sacar"))) {
        return;
      }
      await accionConfig(cuerpo, "Proyecto sacado.");
    }));
    li.append(b);
  }
  li.append(el("span", "nota", (p.tarjetas || 0) + " tarj."));
  return li;
}

// M-103 A: un ejecutor en la configuracion: rotulo (editable) y sacar (persona no se saca)
function filaEjecutor(x, escribe) {
  const li = el("li", "fila-proyecto proyecto-c-gris");
  li.append(chipEjecuta(x.id, x.tipo, x.id));
  const rotulo = el("input");
  rotulo.value = x.rotulo;
  rotulo.maxLength = 40;
  rotulo.disabled = !escribe;
  rotulo.setAttribute("aria-label", "Rótulo de " + x.id);
  rotulo.addEventListener("change", () => {
    const nuevo = rotulo.value.normalize("NFC").trim();
    if (!nuevo || nuevo === x.rotulo) { rotulo.value = x.rotulo; return; }
    seguro(accionConfig)({ accion: "ejecutor-rotulo", id: x.id, rotulo: nuevo }, "Rótulo guardado.");
  });
  li.append(rotulo);
  if (escribe && x.id !== "persona") {
    const b = el("button", "boton icono-boton", "✕");
    b.type = "button";
    b.title = "Sacar " + x.id;
    b.setAttribute("aria-label", b.title);
    b.addEventListener("click", seguro(async () => {
      const cuerpo = { accion: "ejecutor-sacar", id: x.id };
      if (x.tarjetas) {
        const SIN = "(sin decidir)";
        const otros = (conf.ejecutores || []).filter((y) => y.id !== x.id).map((y) => y.id);
        const destino = await elegir("«" + x.id + "» tiene " + x.tarjetas + " tarjeta(s). ¿Quién las hace?", [...otros, SIN]);
        if (!destino) return;
        if (destino === SIN) cuerpo.sin_ejecutor = true; else cuerpo.mover_a = destino;
      } else if (!(await confirmar("¿Saco «" + x.id + "»? (no tiene tarjetas)", "Sí, sacar"))) {
        return;
      }
      await accionConfig(cuerpo, "Sacado.");
    }));
    li.append(b);
  }
  li.append(el("span", "nota", (x.tarjetas || 0) + " tarj."));
  return li;
}

async function abrirConfig() {
  const r = await api("/api/config");
  if (!r.ok) return avisar(r.d.error || "error " + r.status);
  conf = r.d;
  $("config-nombre").value = conf.nombre || "";
  for (const id of ["config-nombre", "config-nombre-guardar", "config-logo-subir", "config-logo-quitar"]) $(id).disabled = !conf.escribe_identidad;
  $("config-logo").hidden = !conf.logo;
  $("config-sin-logo").hidden = !!conf.logo;
  $("config-logo-quitar").disabled = !conf.escribe_identidad || !conf.logo;
  if (conf.logo) $("config-logo").src = "/logo?v=" + logoVersion;
  const lista = $("config-columnas");
  lista.replaceChildren();
  const cols = conf.columnas || [];
  cols.forEach((c, i) => lista.append(filaColumna(c, i, cols.length, conf.escribe_columnas)));
  $("config-agregar").hidden = !conf.escribe_columnas;
  $("config-columnas-nota").textContent = conf.escribe_columnas
    ? "Renombrá escribiendo sobre el nombre (Enter). Sacar una columna con tarjetas pide adónde moverlas."
    : (conf.modo === "azure" ? "Tablero vinculado: las columnas son las de la plataforma y no se cambian desde acá." : "Sólo lectura.");
  const lp = $("config-proyectos");
  lp.replaceChildren();
  for (const p of conf.proyectos || []) lp.append(filaProyecto(p, conf.escribe_proyectos));
  if (!(conf.proyectos || []).length) lp.append(el("li", "nota", "Sin proyectos."));
  $("config-agregar-proyecto").hidden = !conf.escribe_proyectos;
  $("config-proyectos-nota").textContent = conf.escribe_proyectos ? "Renombrá escribiendo sobre el nombre (Enter)."
    : (conf.modo === "azure" ? "Los proyectos son del tablero local." : "Sólo lectura.");
  if (!$("config-proy-color").options.length) opcionesColor($("config-proy-color"), "azul");
  const le = $("config-ejecutores");
  le.replaceChildren();
  for (const x of conf.ejecutores || []) le.append(filaEjecutor(x, conf.escribe_ejecutores));
  $("config-agregar-ejecutor").hidden = !conf.escribe_ejecutores;
  $("config-ejecutores-nota").textContent = conf.escribe_ejecutores ? "Cambiá el rótulo escribiendo encima (Enter)." : "Sólo lectura.";
  const g = $("config-col-grupo");
  if (!g.options.length) for (const [v, t] of GRUPOS.slice(1)) { const o = el("option", "", t); o.value = v; g.append(o); }
  avisoConfig(conf.aviso || "");
  if (!$("config-dialogo").open) $("config-dialogo").showModal();
}

$("configuracion").addEventListener("click", seguro(abrirConfig));
$("config-cerrar").addEventListener("click", () => $("config-dialogo").close());
$("config-nombre-guardar").addEventListener("click", seguro(() => accionConfig({ accion: "nombre", valor: $("config-nombre").value.trim() }, "Nombre guardado.")));
$("config-nombre").addEventListener("keydown", (ev) => { if (ev.key === "Enter") { ev.preventDefault(); $("config-nombre-guardar").click(); } });
$("config-logo-subir").addEventListener("click", () => $("config-logo-archivo").click());
$("config-logo-archivo").addEventListener("change", seguro(async () => {
  const f = $("config-logo-archivo").files[0];
  $("config-logo-archivo").value = "";
  if (!f) return;
  if (f.size > 1024 * 1024) return avisoConfig("El logo pasa de 1 MB.");
  if (!(await confirmar("El logo es la imagen del proyecto: no subas fotos de personas. Se guarda en el backlog y se versiona. ¿Lo subo?", "Sí, subir", false))) return;
  logoVersion += 1;
  await accionConfig({ accion: "logo", datos: await leerBase64(f) }, "Logo guardado.");
}));
$("config-logo-quitar").addEventListener("click", seguro(async () => {
  logoVersion += 1;
  await accionConfig({ accion: "logo-quitar" }, "Logo quitado.");
}));
$("config-agregar").addEventListener("submit", seguro(async (ev) => {
  ev.preventDefault();
  const nombre = $("config-col-nombre").value.normalize("NFC").trim();
  if (!nombre) return;
  const ok = await accionConfig({ accion: "columna-agregar", nombre, grupo: $("config-col-grupo").value, pide_motivo: $("config-col-motivo").checked }, "Columna agregada.");
  if (ok) { $("config-col-nombre").value = ""; $("config-col-motivo").checked = false; }
}));

$("config-agregar-proyecto").addEventListener("submit", seguro(async (ev) => {
  ev.preventDefault();
  const nombre = $("config-proy-nombre").value.normalize("NFC").trim();
  if (!nombre) return;
  if (await accionConfig({ accion: "proyecto-agregar", nombre, color: $("config-proy-color").value }, "Proyecto agregado.")) $("config-proy-nombre").value = "";
}));

$("config-agregar-ejecutor").addEventListener("submit", seguro(async (ev) => {
  ev.preventDefault();
  const id = $("config-ej-id").value.trim().toLowerCase();
  const rotulo = $("config-ej-rotulo").value.normalize("NFC").trim();
  if (!id || !rotulo) return;
  if (await accionConfig({ accion: "ejecutor-agregar", id, rotulo }, "Agregado.")) { $("config-ej-id").value = ""; $("config-ej-rotulo").value = ""; }
}));

// ---- crear: un boton que abre un dialogo chico
$("crear").addEventListener("click", () => { $("nueva-titulo").value = ""; $("nueva-dialogo").showModal(); $("nueva-titulo").focus(); });
$("nueva-cancelar").addEventListener("click", () => $("nueva-dialogo").close());
$("nueva").addEventListener("submit", seguro(async (ev) => {
  ev.preventDefault();
  const cuerpo = { titulo: $("nueva-titulo").value.trim(), tipo: $("nueva-tipo").value };
  if (!cuerpo.titulo) return;
  const padre = Number($("nueva-padre").value);
  if (padre > 0) cuerpo.padre = padre;
  const r = await api("/api/crear", cuerpo);
  $("nueva-dialogo").close();
  if (!r.ok) return avisar(r.d.error || "error " + r.status);
  $("nueva-titulo").value = "";
  $("nueva-padre").value = "";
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
$("filtro-proyecto").addEventListener("change", pintar);
$("filtro-quien").addEventListener("change", pintar);
$("recargar").addEventListener("click", seguro(cargar));
$("sprint").addEventListener("change", seguro(cargar));
$("compartir").addEventListener("click", seguro(compartir));
$("tema").addEventListener("click", () => {
  const nuevo = temaActual() === "dark" ? "light" : "dark";
  aplicarTema(nuevo);
  try { localStorage.setItem("tablero-tema", nuevo); } catch (e) { /* sin almacenamiento: vale para esta pestana */ }
  pintarTema();
});
if (OSCURO && OSCURO.addEventListener) OSCURO.addEventListener("change", pintarTema);
aplicarTema(temaGuardado());
pintarTema();
$("p-yo").append(iconoSvg("persona"));

// Latido: cada pestana (tambien la de una tarjeta) mantiene vivo el servidor; si no responde, se avisa.
async function latir() {
  const r = await api("/api/latido", { pestana: PESTANA });
  if (!r.ok) avisar(r.status === 0 ? APAGADO : (r.d.error || APAGADO));
}
latir();
setInterval(latir, 5000);
window.addEventListener("pagehide", () => {
  fetch("/api/adios", { method: "POST", keepalive: true, headers: cabeceras({ "Content-Type": "application/json" }), body: JSON.stringify({ pestana: PESTANA }) }).catch(() => {});
});
document.addEventListener("visibilitychange", () => { if (document.visibilityState === "visible") latir(); });

if (PAGINA) {
  document.body.classList.add("pagina");
  cargar().then(() => abrir(Number(PAGINA[1]))).catch(() => avisar(APAGADO));
} else {
  cargar().catch(() => avisar(APAGADO));
}
