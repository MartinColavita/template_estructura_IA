// Markdown minimo -> nodos del DOM (M-096). Sin dependencias y SIN innerHTML: cada texto del usuario entra con
// textContent / createTextNode, y solo se crean etiquetas de esta lista. Enlaces: http(s) o rutas del propio servidor,
// con rel="noopener noreferrer". Imagenes: SOLO adjuntos de esta tarjeta (adjuntos/<id>/<archivo>); el resto queda como
// texto. La CSP del servidor (default-src 'self') frena igual cualquier recurso externo.
"use strict";

(function (raiz) {
  const ADJ = /^\/?adjuntos\/(\d+)\/([A-Za-z0-9][A-Za-z0-9._-]{0,120})$/;
  const INLINE = /(`[^`\n]{1,500}`)|(!\[[^\]\n]{0,200}\]\([^)\s]{1,500}\))|(\[[^\]\n]{1,200}\]\([^)\s]{1,500}\))|(\*\*[^*\n]{1,500}\*\*)|(\*[^*\s][^*\n]{0,500}\*)|(_[^_\s][^_\n]{0,500}_)/;

  function enlaceSeguro(href) {
    if (href.includes("\\")) return null;                          // el navegador toma "\" como "/": /\evil.com
    if (/^https?:\/\/[^\s]+$/i.test(href)) return href;
    if (/^\/(?![\/\\])[^\s]*$/.test(href)) return href;            // del propio servidor, absoluta
    if (/^[A-Za-z0-9._-][^\s:]*$/.test(href) && !href.includes("..")) return "/" + href;   // relativa, sin esquema
    return null;
  }

  function imagenSegura(src, id) {
    const m = ADJ.exec(src);
    if (!m || String(m[1]) !== String(id) || m[2].includes("..")) return null;
    return "/adjuntos/" + m[1] + "/" + m[2];
  }

  let sinImagenes = false;   // modo compartir: los adjuntos no se sirven, la imagen queda como texto

  // Saca los encabezados del principio que repiten lo que ya se ve arriba: el titulo (`# #5 Titulo` o `# Titulo`)
  // y el «## Descripción» de la plantilla (la seccion ya se llama asi).
  function sinEncabezadoTitulo(texto, titulo) {
    const lineas = String(texto || "").replace(/\r\n?/g, "\n").split("\n");
    const repetidos = [String(titulo || "").trim().toLowerCase(), "descripción", "descripcion"];
    let k = 0;
    for (;;) {
      while (k < lineas.length && !lineas[k].trim()) k++;
      const m = k < lineas.length ? /^#{1,6}\s+(?:#\d+\s+)?(.*?)\s*$/.exec(lineas[k]) : null;
      if (!m || !repetidos.includes(m[1].trim().toLowerCase())) break;
      k++;
    }
    return lineas.slice(k).join("\n");
  }

  function inline(doc, padre, texto, id) {
    let resto = texto;
    while (resto) {
      const m = INLINE.exec(resto);
      if (!m) { padre.appendChild(doc.createTextNode(resto)); break; }
      if (m.index) padre.appendChild(doc.createTextNode(resto.slice(0, m.index)));
      const t = m[0];
      if (m[1]) {
        const c = doc.createElement("code"); c.textContent = t.slice(1, -1); padre.appendChild(c);
      } else if (m[2]) {
        const mm = /^!\[([^\]]{0,200})\]\(([^)\s]{1,500})\)$/.exec(t);
        const src = sinImagenes ? null : imagenSegura(mm[2], id);
        if (sinImagenes) {
          padre.appendChild(doc.createTextNode("[imagen no incluida: " + mm[1] + "]"));
        } else if (src) {
          const img = doc.createElement("img");
          img.setAttribute("src", src); img.setAttribute("alt", mm[1]); img.setAttribute("loading", "lazy");
          padre.appendChild(img);
        } else {
          padre.appendChild(doc.createTextNode("[imagen no permitida: " + mm[1] + "]"));
        }
      } else if (m[3]) {
        const mm = /^\[([^\]]{1,200})\]\(([^)\s]{1,500})\)$/.exec(t);
        const href = enlaceSeguro(mm[2]);
        if (href) {
          const a = doc.createElement("a");
          a.setAttribute("href", href); a.setAttribute("rel", "noopener noreferrer"); a.setAttribute("target", "_blank");
          a.textContent = mm[1];
          padre.appendChild(a);
        } else {
          padre.appendChild(doc.createTextNode(mm[1] + " (" + mm[2] + ")"));
        }
      } else if (m[4]) {
        const s = doc.createElement("strong"); inline(doc, s, t.slice(2, -2), id); padre.appendChild(s);
      } else {
        const e = doc.createElement("em"); inline(doc, e, t.slice(1, -1), id); padre.appendChild(e);
      }
      resto = resto.slice(m.index + t.length);
    }
  }

  const celdas = (l) => l.trim().replace(/^\|/, "").replace(/\|$/, "").split("|").map((c) => c.trim());

  function renderMarkdown(texto, doc, id, opciones) {
    sinImagenes = !!(opciones && opciones.sinImagenes);
    const raizDiv = doc.createElement("div");
    const lineas = String(texto || "").replace(/\r\n?/g, "\n").split("\n");
    let i = 0;
    let parrafo = [];
    const cerrarParrafo = () => {
      if (!parrafo.length) return;
      const p = doc.createElement("p");
      inline(doc, p, parrafo.join(" "), id);
      raizDiv.appendChild(p);
      parrafo = [];
    };
    while (i < lineas.length) {
      const l = lineas[i];
      if (/^```/.test(l)) {
        cerrarParrafo();
        const cod = [];
        i++;
        while (i < lineas.length && !/^```/.test(lineas[i])) cod.push(lineas[i++]);
        i++;
        const pre = doc.createElement("pre"); const c = doc.createElement("code");
        c.textContent = cod.join("\n"); pre.appendChild(c); raizDiv.appendChild(pre);
        continue;
      }
      let m = /^(#{1,6})\s+(.*)$/.exec(l);
      if (m) {
        cerrarParrafo();
        const h = doc.createElement("h" + m[1].length); inline(doc, h, m[2], id); raizDiv.appendChild(h);
        i++; continue;
      }
      if (/^\s*(---+|\*\*\*+)\s*$/.test(l)) { cerrarParrafo(); raizDiv.appendChild(doc.createElement("hr")); i++; continue; }
      if (/^\s*\|.*\|\s*$/.test(l) && i + 1 < lineas.length && /^\s*\|?\s*:?-{2,}/.test(lineas[i + 1])) {
        cerrarParrafo();
        const tabla = doc.createElement("table"); const th = doc.createElement("thead"); const tr = doc.createElement("tr");
        for (const c of celdas(l)) { const e = doc.createElement("th"); inline(doc, e, c, id); tr.appendChild(e); }
        th.appendChild(tr); tabla.appendChild(th);
        const tb = doc.createElement("tbody");
        i += 2;
        while (i < lineas.length && /^\s*\|.*\|\s*$/.test(lineas[i])) {
          const fila = doc.createElement("tr");
          for (const c of celdas(lineas[i])) { const e = doc.createElement("td"); inline(doc, e, c, id); fila.appendChild(e); }
          tb.appendChild(fila); i++;
        }
        tabla.appendChild(tb); raizDiv.appendChild(tabla);
        continue;
      }
      m = /^\s*([-*]|\d+\.)\s+(.*)$/.exec(l);
      if (m) {
        cerrarParrafo();
        const ordenada = /\d/.test(m[1]);
        const lista = doc.createElement(ordenada ? "ol" : "ul");
        while (i < lineas.length && (m = /^\s*([-*]|\d+\.)\s+(.*)$/.exec(lineas[i])) && /\d/.test(m[1]) === ordenada) {
          const li = doc.createElement("li"); inline(doc, li, m[2], id); lista.appendChild(li); i++;
        }
        raizDiv.appendChild(lista);
        continue;
      }
      if (/^>\s?/.test(l)) {
        cerrarParrafo();
        const bq = doc.createElement("blockquote");
        const cita = [];
        while (i < lineas.length && /^>\s?/.test(lineas[i])) cita.push(lineas[i++].replace(/^>\s?/, ""));
        inline(doc, bq, cita.join(" "), id);
        raizDiv.appendChild(bq);
        continue;
      }
      if (!l.trim()) { cerrarParrafo(); i++; continue; }
      parrafo.push(l.trim());
      i++;
    }
    cerrarParrafo();
    return raizDiv;
  }

  if (typeof module !== "undefined" && module.exports) module.exports = { renderMarkdown, sinEncabezadoTitulo };
  else { raiz.renderMarkdown = renderMarkdown; raiz.sinEncabezadoTitulo = sinEncabezadoTitulo; }
})(typeof window !== "undefined" ? window : this);
