// Lectura y escritura de los dibujos de gfx/*.txt (sin perder nada de lo que el editor
// no entiende: comentarios, frames, capas... se conservan línea por línea).
//
// Bloques que edita:
//   b|s|y NOMBRE indice [AxH] [p=...]   (tiles.txt)  8*H filas de 8*A caracteres
//   parte NOMBRE WxH                     (enemigos.txt, ...) H filas de W caracteres
// Los píxeles son . (0), 1, 2 o 3. Un bloque con otros caracteres se deja como texto.
(function (raiz) {
  const RE_A = /^([bsy])(\s+)(\w+)(\s+)(\d+)((?:\s+\d+x\d+|\s+p=\d+)*)(\s*#.*|\s*)$/;
  const RE_B = /^parte(\s+)(\w+)(\s+)(\d+)x(\d+)(\s*#.*|\s*)$/;
  const PIX = /^[.0-4abcr]+$/;       // a, b, c = los colores del arma (línea `arma` del archivo): valores 4, 5, 6
  // valores: 0 = transparente, 1-3 = tintas, 4-6 = a b c (arma), 7 = r y 8 = 4 (pelo rojo y su sombra: en todas las piezas de yara/)
  const CAR = "0123abcr4";
  const VAL = (c) => (c === "." ? 0 : CAR.indexOf(c));

  function leer(texto, nombre) {
    const crlf = texto.indexOf("\r\n") >= 0;
    let lineas = texto.split(/\r?\n/);
    const finNL = lineas.length && lineas[lineas.length - 1] === "";
    if (finNL) lineas.pop();
    const items = [];
    let i = 0;
    while (i < lineas.length) {
      const l = lineas[i];
      let m = RE_A.exec(l), bl = null;
      if (m) {
        let a = 1, h = 1, pals = null;
        (m[6].match(/\S+/g) || []).forEach((x) => {
          if (x.startsWith("p=")) pals = x.slice(2); else { const q = x.split("x"); a = +q[0]; h = +q[1]; }
        });
        bl = { forma: "A", t: m[1], nombre: m[3], idx: +m[5], w: 8 * a, h: 8 * h, pals: pals,
               tienePals: pals !== null, com: m[7] };
      } else if ((m = RE_B.exec(l))) {
        bl = { forma: "B", t: "parte", nombre: m[2], idx: 0, w: +m[4], h: +m[5], pals: null,
               tienePals: false, com: m[6] };
      }
      if (bl) {
        const filas = lineas.slice(i + 1, i + 1 + bl.h);
        if (filas.length === bl.h && filas.every((f) => f.length === bl.w && PIX.test(f))) {
          bl.px = filas.map((f) => Array.from(f, VAL));
          bl.cab = l;                // cabecera original (se reescribe sólo si cambia)
          bl.filas = filas;          // y sus filas originales (algunos bloques usan 0 en vez de .)
          bl.cero = filas.some((f) => f.indexOf(".") >= 0) ? "." : (filas.some((f) => f.indexOf("0") >= 0) ? "0" : ".");
          bl.ceroFila = filas.map((f) => (f.indexOf("0") >= 0 ? "0" : f.indexOf(".") >= 0 ? "." : bl.cero));
          bl.cabSucio = false;
          bl.pxSucio = false;
          bl.blk = true;
          items.push(bl);
          i += 1 + bl.h;
          continue;
        }
      }
      items.push({ raw: l });
      i++;
    }
    return { nombre, crlf, finNL, items };
  }

  function cabecera(b) {
    if (b.forma === "B") return "parte " + b.nombre + " " + b.w + "x" + b.h + (b.com || "");
    const a = b.w / 8, h = b.h / 8;
    let s = b.t + " " + b.nombre + " " + b.idx;
    if (a > 1 || h > 1) s += " " + a + "x" + h;
    if (b.tienePals) s += " p=" + b.pals;
    return s + (b.com || "");
  }

  function escribir(f) {
    const out = [];
    f.items.forEach((it) => {
      if (!it.blk) { out.push(it.raw); return; }
      out.push(it.cabSucio ? cabecera(it) : it.cab);
      if (it.pxSucio || it.cabSucio) it.px.forEach((fila, y) => out.push(fila.map((v) => (v ? CAR[v] : (it.ceroFila[y] || it.cero))).join("")));
      else it.filas.forEach((fila) => out.push(fila));
    });
    return out.join(f.crlf ? "\r\n" : "\n") + (f.finNL ? (f.crlf ? "\r\n" : "\n") : "");
  }

  // ---- paletas (gfx/paletas.txt): 'fN c1 c2 c3', 'sN ...', 'fondo c'
  function leerPaletas(texto) {
    const crlf = texto.indexOf("\r\n") >= 0;
    const lineas = texto.split(/\r?\n/);
    const finNL = lineas.length && lineas[lineas.length - 1] === "";
    if (finNL) lineas.pop();
    const pal = {};
    const filas = lineas.map((l) => {
      const k = l.indexOf("#");
      const pre = k >= 0 ? l.slice(0, k) : l, com = k >= 0 ? l.slice(k) : "";
      const t = pre.trim().split(/\s+/).filter(Boolean);
      const r = { raw: l, pre, com, t };
      if (t.length && /^([fs]\d|fondo)$/.test(t[0])) {
        r.pal = t[0];
        pal[t[0]] = t.slice(1).map((c) => parseInt(c, 16));
      }
      return r;
    });
    return { crlf, finNL, filas, pal };
  }

  function escribirPaletas(p) {
    const out = p.filas.map((r) => {
      if (!r.pal) return r.raw;
      const nuevo = r.pal + " " + p.pal[r.pal].map((c) => c.toString(16).toUpperCase().padStart(3, "0")).join(" ");
      if (!r.com) return nuevo;
      return nuevo.padEnd(Math.max(r.pre.length, nuevo.length + 1), " ") + r.com;
    });
    return out.join(p.crlf ? "\r\n" : "\n") + (p.finNL ? (p.crlf ? "\r\n" : "\n") : "");
  }

  const API = { leer, escribir, cabecera, leerPaletas, escribirPaletas, CAR };
  if (typeof module !== "undefined" && module.exports) module.exports = API;
  else raiz.Formato = API;
})(typeof window !== "undefined" ? window : globalThis);
