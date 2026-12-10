// Editor de sprites de Obsidiana: edita los dibujos de gfx/*.txt (ver formato.js).
(function () {
  "use strict";
  const $ = (id) => document.getElementById(id);
  const F_ = window.Formato;

  // ------------------------------------------------------------------ estado
  let F = null;                 // archivo abierto (modelo de formato.js)
  let P = null;                 // paletas (gfx/paletas.txt)
  let palSucia = false;
  let sucio = false;
  let bi = -1;                  // índice del bloque abierto en F.items
  let color = 1;                // color de dibujo 0-3
  let herr = "lapiz";
  let sel = null;               // selección {x0,y0,x1,y1} (inclusive) o null
  let portapapeles = null;      // {w,h,d}
  let zoom = 16;
  let deshacerPila = [], rehacerPila = [];
  let hover = null;
  let trazo = null;             // gesto en curso (línea, rectángulo, selección)

  const HERR = [
    ["lapiz", "✎ Lápiz", "P"], ["relleno", "▨ Relleno", "F"], ["cuentagotas", "⌖ Cuentagotas", "I"],
    ["linea", "／ Línea", "L"], ["rect", "▭ Rectángulo", "R"], ["rectl", "■ Rect. lleno", "T"],
    ["seleccion", "⬚ Seleccionar", "S"], ["pegar", "⎘ Sellar", "V"], ["material", "◧ Material", "M"],
  ];

  // ------------------------------------------------------------------ utilidades
  const bloque = () => (F && bi >= 0 && F.items[bi] && F.items[bi].blk ? F.items[bi] : null);
  function estado(t, error) { const e = $("estado"); e.textContent = t || ""; e.style.color = error ? "#ff8a80" : ""; }
  function hex3(c) { return c.toString(16).toUpperCase().padStart(3, "0"); }
  function css(c) { return "rgb(" + (((c >> 8) & 15) * 17) + "," + (((c >> 4) & 15) * 17) + "," + ((c & 15) * 17) + ")"; }

  // ------------------------------------------------------------------ paletas
  function nombrePal(b, ty) {
    // paleta con la que se ve la fila de baldosas ty del bloque
    if (b.forma === "A" && b.tienePals && $("porFila").checked && b.pals && b.pals[ty] !== undefined) {
      return (b.t === "b" ? "f" : "s") + b.pals[ty];
    }
    return $("paleta").value;
  }
  // Colores del juego (archivos de gfx/objetos): cada baldosa de 8x8 tiene su paleta (material).
  function matsDe() {
    const m = {};
    if (F) F.items.forEach((it) => {
      const g = !it.blk && /^#=\s+mat\s+(\w)\s+([0-9A-Fa-f]{3})\s+([0-9A-Fa-f]{3})\s+([0-9A-Fa-f]{3})/.exec(it.raw);
      if (g) m[g[1]] = [parseInt(g[2], 16), parseInt(g[3], 16), parseInt(g[4], 16)];
    });
    return m;
  }
  function tilesDe(b) {
    if (b.tilesDe !== b.com) {
      b.tilesDe = b.com;
      const q = /#=\s*(.*)$/.exec(b.com || "");
      b.tiles = q ? q[1].split(/\s+/).filter(Boolean).map((t) => { const f = t.endsWith("!"), p = t.replace("!", "").split(","); return { x: +p[0], y: +p[1], m: p[2], f: f }; }) : [];
    }
    return b.tiles;
  }
  const hayJuego = (b) => b.forma === "B" && F && Object.keys(matsDe()).length > 0 && tilesDe(b).length > 0;
  const usaJuego = (b) => $("paleta").value === "juego" && hayJuego(b);
  // Herramienta «Material»: la baldosa de 8x8 que se pulsa pasa a pintarse con ese material (paleta).
  const MATERIALES = [["b", "bronce"], ["l", "cuero"], ["i", "hierro"], ["r", "paño"]];
  let mat = "l";
  function montaMateriales() {
    const c = $("matsel"); c.innerHTML = "";
    const mats = matsDe(), b = bloque();
    c.style.display = b && hayJuego(b) ? "" : "none";
    MATERIALES.forEach(([k, nom]) => {
      const bt = document.createElement("button");
      bt.className = k === mat ? "on" : "";
      const col = mats[k] ? css(mats[k][1]) : "#888";
      bt.innerHTML = '<span style="display:inline-block;width:10px;height:10px;background:' + col + ';margin-right:4px;border:1px solid #000"></span>' + nom;
      bt.title = "Material " + k;
      bt.onclick = () => { mat = k; herr = "material"; montaHerramientas(); montaMateriales(); redibuja(); };
      c.appendChild(bt);
    });
  }
  function ponMaterial(b, x, y) {
    if (!hayJuego(b)) { estado("Este archivo no tiene materiales (sólo gfx/objetos).", true); return; }
    const ts = tilesDe(b).map((t) => ({ x: t.x, y: t.y, m: t.m, f: t.f }));
    let t = ts.find((q) => x >= q.x && x < q.x + 8 && y >= q.y && y < q.y + 8);
    if (!t) { t = { x: x & ~7, y: y & ~7, m: mat, f: true }; ts.push(t); }
    if (t.m === mat && t.f) return;
    antes();
    t.m = mat; t.f = true;
    b.com = "  #= " + ts.map((q) => q.x + "," + q.y + "," + q.m + (q.f ? "!" : "")).join(" ");
    tocaCab(b); redibuja();
  }
  function colorJuego(b, x, y, v) {
    const mats = matsDe();
    let mat = null;
    for (const t of tilesDe(b)) if (x >= t.x && x < t.x + 8 && y >= t.y && y < t.y + 8) { mat = t.m; break; }
    if (!mat) mat = mats.l ? "l" : Object.keys(mats)[0];
    return css((mats[mat] || mats.b || [0, 0, 0])[v - 1]);
  }
  // Colores del arma (líneas «arma RGB RGB RGB» del archivo): los píxeles a, b, c (valores 4, 5, 6).
  function armaDe() {
    let r = null;
    if (F) F.items.forEach((it) => {
      const g = !it.blk && /^arma\s+([0-9A-Fa-f]{3})\s+([0-9A-Fa-f]{3})\s+([0-9A-Fa-f]{3})/.exec(it.raw);
      if (g) r = [parseInt(g[1], 16), parseInt(g[2], 16), parseInt(g[3], 16)];
    });
    return r;
  }
  function colorPx(nombre, v, fondo) {
    if (v === 0) return fondo;
    if (v === 7) return css(0xC42);
    if (v === 8) return css(0x821);
    if (v >= 4) { const a = armaDe(); return css(a ? a[v - 4] : 0xFFF); }
    const p = P && P.pal[nombre];
    return css(p && p[v - 1] !== undefined ? p[v - 1] : 0);
  }
  function fondoVista() {
    const m = $("fondoVista").value;
    if (m === "claro") return "#b8cccf";
    if (m === "oscuro") return "#10131a";
    if (m === "juego") return css(P && P.pal.fondo ? P.pal.fondo[0] : 0x011);
    return null;                // tablero
  }
  function pintaFondo(ctx, w, h, esc) {
    const f = fondoVista();
    if (f) { ctx.fillStyle = f; ctx.fillRect(0, 0, w, h); return; }
    const t = Math.max(4, esc);
    for (let y = 0; y * t < h; y++) for (let x = 0; x * t < w; x++) {
      ctx.fillStyle = (x + y) & 1 ? "#6d7178" : "#8a8e95";
      ctx.fillRect(x * t, y * t, t, t);
    }
  }

  function llenaSelectorPaleta(preferida) {
    const s = $("paleta"), antes = preferida || s.value;
    s.innerHTML = "";
    Object.keys(P.pal).filter((k) => k !== "fondo").forEach((k) => {
      const o = document.createElement("option"); o.value = k; o.textContent = k; s.appendChild(o);
    });
    if (antes && P.pal[antes]) s.value = antes;
  }
  function opcionJuego() {
    // «colores del juego»: sólo en los archivos de gfx/objetos
    const s = $("paleta"), ya = [...s.options].find((o) => o.value === "juego");
    const b = bloque();
    if (b && hayJuego(b)) {
      if (!ya) { const o = document.createElement("option"); o.value = "juego"; o.textContent = "★ colores del juego"; s.insertBefore(o, s.firstChild); }
    } else if (ya) { if (s.value === "juego") s.value = "s2"; s.removeChild(ya); }
  }

  function dibujaMuestras() {
    const cont = $("muestras"); cont.innerHTML = "";
    const nombre = $("paleta").value;
    const mj = matsDe();
    const nCol = armaDe() ? (F && /muerte\.txt$/.test(F.nombre) ? 9 : 7) : 4;
    for (let c = 0; c < nCol; c++) {
      const d = document.createElement("div");
      d.className = "muestra" + (c === color ? " sel" : "");
      const col = c === 0 ? (P.pal.fondo ? css(P.pal.fondo[0]) : "#000")
        : c >= 4 ? colorPx(nombre, c, "#000")
        : nombre === "juego" ? css((mj.l || [0, 0, 0])[c - 1]) : colorPx(nombre, c, "#000");
      d.style.background = col;
      d.innerHTML = "<span>" + (c === 0 ? "0 ∅" : c >= 4 ? "abcr4"[c - 4] : c) + "</span>";
      d.title = c === 0 ? "Transparente (el color de fondo del juego, entrada 15)" : c >= 7 ? "Pelo (" + "r4"[c - 7] + "): r = rojo, 4 = su sombra" : c >= 4 ? "Arma (" + "abc"[c - 4] + "): el color viene de la línea «arma» del archivo" : "Color " + c;
      d.onclick = () => { color = c; dibujaMuestras(); sliders(); };
      cont.appendChild(d);
    }
    sliders();
  }
  function valorColor(c) {
    const nombre = $("paleta").value === "juego" ? "s2" : $("paleta").value;
    if (c === 0) return P.pal.fondo ? P.pal.fondo[0] : 0;
    if (c === 7) return 0xC42;
    if (c === 8) return 0x821;
    if (c >= 4) { const a = armaDe(); return a ? a[c - 4] : 0; }
    return (P.pal[nombre] && P.pal[nombre][c - 1]) || 0;
  }
  function sliders() {
    const v = valorColor(color);
    $("cr").value = (v >> 8) & 15; $("cg").value = (v >> 4) & 15; $("cb").value = v & 15;
    $("vr").textContent = (v >> 8) & 15; $("vg").textContent = (v >> 4) & 15; $("vb").textContent = v & 15;
    $("hexColor").textContent = (color === 0 ? "fondo" : $("paleta").value + " color " + color) + " = " + hex3(v);
    $("guardarPal").className = palSucia ? "on" : "";
  }
  function cambiaColor() {
    const v = ($("cr").value << 8) | ($("cg").value << 4) | +$("cb").value;
    const nombre = $("paleta").value === "juego" ? "s2" : $("paleta").value;
    if (color >= 4) { estado("El color del arma se cambia en la línea «arma» del archivo, no aquí.", true); sliders(); return; }
    if (color === 0) { if (!P.pal.fondo) P.pal.fondo = [0]; P.pal.fondo[0] = v; }
    else {
      const p = P.pal[nombre];
      while (p.length < color) p.push(0);
      p[color - 1] = v;
    }
    palSucia = true;
    dibujaMuestras(); redibuja();
  }

  // ------------------------------------------------------------------ historial
  function foto() { return JSON.stringify(F.items); }
  function antes() {
    deshacerPila.push(foto()); if (deshacerPila.length > 150) deshacerPila.shift();
    rehacerPila = [];
  }
  function restaura(s) { F.items = JSON.parse(s); if (bi >= F.items.length || !F.items[bi] || !F.items[bi].blk) bi = F.items.findIndex((i) => i.blk); }
  function deshacer() {
    if (!deshacerPila.length) return;
    rehacerPila.push(foto()); restaura(deshacerPila.pop()); sucio = true; tras();
  }
  function rehacer() {
    if (!rehacerPila.length) return;
    deshacerPila.push(foto()); restaura(rehacerPila.pop()); sucio = true; tras();
  }
  function tras() { sel = null; pintaLista(); ajustaCanvas(); redibuja(); marcaSucio(); }
  function marcaSucio() { $("guardar").className = sucio ? "on" : ""; }
  function tocaPx(b) { b.pxSucio = true; sucio = true; marcaSucio(); }
  function tocaCab(b) { b.cabSucio = true; b.pxSucio = true; sucio = true; marcaSucio(); }

  // ------------------------------------------------------------------ dibujo
  const lienzo = $("lienzo"), cx = lienzo.getContext("2d");

  function ajustaCanvas() {
    const b = bloque();
    if (!b) { lienzo.width = 16; lienzo.height = 16; return; }
    lienzo.width = b.w * zoom; lienzo.height = b.h * zoom;
    for (const id of ["v1", "v3", "v3f"]) {
      const c = $(id), e = id === "v1" ? 1 : 3;
      c.width = b.w * e; c.height = b.h * e;
      if (e === 1) { c.style.width = b.w + "px"; c.style.height = b.h + "px"; }
    }
  }

  function pintaBloque(ctx, b, esc, voltea, sinFondo) {
    const w = b.w * esc, h = b.h * esc;
    if (!sinFondo) pintaFondo(ctx, w, h, esc);
    const juego = usaJuego(b);
    for (let y = 0; y < b.h; y++) {
      const nombre = juego ? null : nombrePal(b, y >> 3);
      for (let x = 0; x < b.w; x++) {
        const v = b.px[y][x];
        if (!v) continue;
        ctx.fillStyle = juego ? colorJuego(b, x, y, v) : colorPx(nombre, v, "#000");
        ctx.fillRect((voltea ? b.w - 1 - x : x) * esc, y * esc, esc, esc);
      }
    }
  }

  function redibuja() {
    const b = bloque();
    cx.clearRect(0, 0, lienzo.width, lienzo.height);
    if (!b) return;
    pintaBloque(cx, b, zoom, false);
    // vista previa de lo que se está arrastrando
    if (trazo && trazo.vista) trazo.vista(cx);
    if ($("rejilla").checked && zoom >= 8) {
      cx.lineWidth = 1;
      for (let x = 1; x < b.w; x++) {
        cx.strokeStyle = x % 8 === 0 ? "rgba(0,0,0,.55)" : "rgba(0,0,0,.16)";
        cx.beginPath(); cx.moveTo(x * zoom + .5, 0); cx.lineTo(x * zoom + .5, b.h * zoom); cx.stroke();
      }
      for (let y = 1; y < b.h; y++) {
        cx.strokeStyle = y % 8 === 0 ? "rgba(0,0,0,.55)" : "rgba(0,0,0,.16)";
        cx.beginPath(); cx.moveTo(0, y * zoom + .5); cx.lineTo(b.w * zoom, y * zoom + .5); cx.stroke();
      }
    }
    const s = rectOps();
    if (sel) {
      cx.save(); cx.setLineDash([5, 4]); cx.lineWidth = 2; cx.strokeStyle = "#ffcf5a";
      cx.strokeRect(s.x0 * zoom + 1, s.y0 * zoom + 1, (s.x1 - s.x0 + 1) * zoom - 2, (s.y1 - s.y0 + 1) * zoom - 2);
      cx.restore();
    }
    if (herr === "pegar" && portapapeles && hover) {
      cx.save(); cx.globalAlpha = .6;
      const nombre = nombrePal(b, 0);
      for (let y = 0; y < portapapeles.h; y++) for (let x = 0; x < portapapeles.w; x++) {
        const v = portapapeles.d[y][x];
        if (!v || hover.x + x >= b.w || hover.y + y >= b.h) continue;
        cx.fillStyle = usaJuego(b) ? colorJuego(b, hover.x + x, hover.y + y, v) : colorPx(nombre, v, "#000");
        cx.fillRect((hover.x + x) * zoom, (hover.y + y) * zoom, zoom, zoom);
      }
      cx.restore();
      cx.strokeStyle = "#ffcf5a"; cx.lineWidth = 1;
      cx.strokeRect(hover.x * zoom + .5, hover.y * zoom + .5, portapapeles.w * zoom, portapapeles.h * zoom);
    } else if (hover && herr !== "seleccion") {
      cx.strokeStyle = "#ffffff"; cx.lineWidth = 1;
      cx.strokeRect(hover.x * zoom + .5, hover.y * zoom + .5, zoom - 1, zoom - 1);
    }
    if (herr === "material" && hayJuego(b)) {
      cx.save(); cx.font = "bold " + Math.max(10, zoom * 0.9) + "px sans-serif"; cx.textBaseline = "top";
      tilesDe(b).forEach((t) => {
        cx.strokeStyle = t.f ? "#ffcf5a" : "#ffffff"; cx.lineWidth = t.f ? 2 : 1;
        cx.strokeRect(t.x * zoom + 1, t.y * zoom + 1, 8 * zoom - 2, 8 * zoom - 2);
        cx.fillStyle = "#fff"; cx.strokeStyle = "#000"; cx.lineWidth = 3;
        cx.strokeText(t.m, t.x * zoom + 4, t.y * zoom + 3); cx.fillText(t.m, t.x * zoom + 4, t.y * zoom + 3);
      });
      cx.restore();
    }
    pintaBloque($("v1").getContext("2d"), b, 1, false);
    pintaBloque($("v3").getContext("2d"), b, 3, false);
    pintaBloque($("v3f").getContext("2d"), b, 3, true);
    $("notaSel").textContent = sel
      ? "Selección " + (s.x1 - s.x0 + 1) + "×" + (s.y1 - s.y0 + 1) + " en (" + s.x0 + "," + s.y0 + ")"
      : "Sin selección: las transformaciones afectan a todo el bloque.";
  }

  // ------------------------------------------------------------------ edición de píxeles
  function pon(b, x, y, v) { if (x >= 0 && y >= 0 && x < b.w && y < b.h) b.px[y][x] = v; }
  function linea(x0, y0, x1, y1, f) {
    let dx = Math.abs(x1 - x0), dy = -Math.abs(y1 - y0), sx = x0 < x1 ? 1 : -1, sy = y0 < y1 ? 1 : -1, e = dx + dy;
    for (;;) {
      f(x0, y0);
      if (x0 === x1 && y0 === y1) break;
      const e2 = 2 * e;
      if (e2 >= dy) { e += dy; x0 += sx; }
      if (e2 <= dx) { e += dx; y0 += sy; }
    }
  }
  function relleno(b, x, y, v) {
    const o = b.px[y][x]; if (o === v) return;
    const pila = [[x, y]];
    while (pila.length) {
      const [px, py] = pila.pop();
      if (px < 0 || py < 0 || px >= b.w || py >= b.h || b.px[py][px] !== o) continue;
      b.px[py][px] = v;
      pila.push([px + 1, py], [px - 1, py], [px, py + 1], [px, py - 1]);
    }
  }
  function rectDe(a, b2, lleno, f) {
    const x0 = Math.min(a.x, b2.x), x1 = Math.max(a.x, b2.x), y0 = Math.min(a.y, b2.y), y1 = Math.max(a.y, b2.y);
    for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++)
      if (lleno || x === x0 || x === x1 || y === y0 || y === y1) f(x, y);
  }

  function posRaton(e) {
    const r = lienzo.getBoundingClientRect();
    const b = bloque();
    return { x: Math.max(0, Math.min(b.w - 1, Math.floor((e.clientX - r.left) / zoom))),
             y: Math.max(0, Math.min(b.h - 1, Math.floor((e.clientY - r.top) / zoom))) };
  }

  lienzo.addEventListener("contextmenu", (e) => e.preventDefault());
  lienzo.addEventListener("pointerdown", (e) => {
    const b = bloque(); if (!b) return;
    lienzo.setPointerCapture(e.pointerId);
    const p = posRaton(e);
    const v = e.button === 2 ? 0 : color;
    if (herr === "material") { ponMaterial(b, p.x, p.y); trazo = null; return; }
    if (herr === "cuentagotas") { color = b.px[p.y][p.x]; dibujaMuestras(); return; }
    if (herr === "seleccion") {
      trazo = { ini: p, vista: null, tipo: "sel" };
      sel = { x0: p.x, y0: p.y, x1: p.x, y1: p.y }; redibuja(); return;
    }
    if (herr === "pegar") {
      if (!portapapeles) { estado("No hay nada copiado (selecciona algo y pulsa Copiar).", true); return; }
      antes(); estampa(b, p.x, p.y); tocaPx(b); redibuja(); return;
    }
    antes();
    if (herr === "relleno") { relleno(b, p.x, p.y, v); tocaPx(b); redibuja(); trazo = null; return; }
    if (herr === "lapiz") {
      trazo = { tipo: "lapiz", ult: p, v, cx: e.clientX, cy: e.clientY, arrastra: false };
      pon(b, p.x, p.y, v); tocaPx(b); redibuja(); return;
    }
    // línea / rectángulos: se ven mientras se arrastra
    trazo = { tipo: herr, ini: p, v, fin: p };
    trazo.vista = (c) => {
      const f = (x, y) => { c.fillStyle = v ? (usaJuego(b) ? colorJuego(b, x, y, v) : colorPx(nombrePal(b, y >> 3), v, "#000")) : "rgba(255,255,255,.6)"; c.fillRect(x * zoom, y * zoom, zoom, zoom); };
      if (trazo.tipo === "linea") linea(trazo.ini.x, trazo.ini.y, trazo.fin.x, trazo.fin.y, f);
      else rectDe(trazo.ini, trazo.fin, trazo.tipo === "rectl", f);
    };
    redibuja();
  });
  lienzo.addEventListener("pointermove", (e) => {
    const b = bloque(); if (!b) return;
    const p = posRaton(e);
    hover = p;
    $("estado").textContent = "x " + p.x + "  y " + p.y + "  · baldosa " + (p.x >> 3) + "," + (p.y >> 3) + "  · valor " + b.px[p.y][p.x];
    $("estado").style.color = "";
    if (trazo) {
      if (trazo.tipo === "lapiz") {
        // un temblor del ratón al hacer clic no debe pintar el píxel de al lado: hasta que
        // no se mueve de verdad (6 px de pantalla) es un clic, no un arrastre
        if (!trazo.arrastra && Math.hypot(e.clientX - trazo.cx, e.clientY - trazo.cy) < 6) return;
        trazo.arrastra = true;
        linea(trazo.ult.x, trazo.ult.y, p.x, p.y, (x, y) => pon(b, x, y, trazo.v));
        trazo.ult = p; tocaPx(b);
      } else if (trazo.tipo === "sel") {
        sel = { x0: trazo.ini.x, y0: trazo.ini.y, x1: p.x, y1: p.y };
      } else trazo.fin = p;
    }
    redibuja();
  });
  lienzo.addEventListener("pointerup", (e) => {
    const b = bloque(); if (!b || !trazo) { trazo = null; return; }
    const p = posRaton(e);
    if (trazo.tipo === "linea") { linea(trazo.ini.x, trazo.ini.y, p.x, p.y, (x, y) => pon(b, x, y, trazo.v)); tocaPx(b); }
    else if (trazo.tipo === "rect" || trazo.tipo === "rectl") { rectDe(trazo.ini, p, trazo.tipo === "rectl", (x, y) => pon(b, x, y, trazo.v)); tocaPx(b); }
    else if (trazo.tipo === "sel" && trazo.ini.x === p.x && trazo.ini.y === p.y) sel = null;
    trazo = null; redibuja();
  });
  lienzo.addEventListener("pointerleave", () => { hover = null; redibuja(); });
  lienzo.addEventListener("dblclick", (e) => {
    const b = bloque(); if (!b) return;
    const p = posRaton(e);
    sel = { x0: p.x & ~7, y0: p.y & ~7, x1: Math.min(b.w - 1, (p.x & ~7) + 7), y1: Math.min(b.h - 1, (p.y & ~7) + 7) };
    redibuja();
  });

  // ------------------------------------------------------------------ selección y transformaciones
  function rectOps() {
    const b = bloque(); if (!b) return null;
    if (!sel) return { x0: 0, y0: 0, x1: b.w - 1, y1: b.h - 1 };
    return { x0: Math.min(sel.x0, sel.x1), y0: Math.min(sel.y0, sel.y1), x1: Math.max(sel.x0, sel.x1), y1: Math.max(sel.y0, sel.y1) };
  }
  function trozo(b, r) {
    const d = [];
    for (let y = r.y0; y <= r.y1; y++) d.push(b.px[y].slice(r.x0, r.x1 + 1));
    return { w: r.x1 - r.x0 + 1, h: r.y1 - r.y0 + 1, d };
  }
  function ponTrozo(b, t, x0, y0) {
    for (let y = 0; y < t.h; y++) for (let x = 0; x < t.w; x++) pon(b, x0 + x, y0 + y, t.d[y][x]);
  }
  function estampa(b, x, y) {
    // las partes transparentes (0) del sello no borran lo que hay debajo
    for (let j = 0; j < portapapeles.h; j++) for (let i = 0; i < portapapeles.w; i++) {
      const v = portapapeles.d[j][i];
      if (v) pon(b, x + i, y + j, v);
    }
  }
  const TRANSF = [
    ["Girar ↻", "cw"], ["Girar ↺", "ccw"], ["Voltear ↔", "h"], ["Voltear ↕", "v"],
    ["Mover ←", "l"], ["Mover →", "r"], ["Mover ↑", "u"], ["Mover ↓", "d"],
    ["Copiar", "copiar"], ["Cortar", "cortar"], ["Pegar aquí", "pegar"], ["Limpiar", "limpiar"],
    ["Rellenar", "rellenar"], ["Invertir 1↔3", "inv13"], ["Quitar selección", "nosel"],
  ];
  function transformar(op) {
    const b = bloque(); if (!b) return;
    const r = rectOps();
    if (op === "nosel") { sel = null; redibuja(); return; }
    if (op === "copiar") { portapapeles = trozo(b, r); estado("Copiado " + portapapeles.w + "×" + portapapeles.h + ". Pega con Ctrl+V o con «Sellar»."); return; }
    if (op === "pegar") {
      if (!portapapeles) { estado("No hay nada copiado.", true); return; }
      antes(); ponTrozo(b, portapapeles, r.x0, r.y0); tocaPx(b); redibuja(); return;
    }
    const t = trozo(b, r);
    let n = null;
    if (op === "cw" || op === "ccw") {
      if (t.w !== t.h) { estado("Para girar, la selección tiene que ser cuadrada (ahora " + t.w + "×" + t.h + ").", true); return; }
      n = { w: t.w, h: t.h, d: t.d.map((f, y) => f.map((_, x) => (op === "cw" ? t.d[t.h - 1 - x][y] : t.d[x][t.w - 1 - y]))) };
    } else if (op === "h") n = { w: t.w, h: t.h, d: t.d.map((f) => f.slice().reverse()) };
    else if (op === "v") n = { w: t.w, h: t.h, d: t.d.slice().reverse().map((f) => f.slice()) };
    else if (op === "l") n = { w: t.w, h: t.h, d: t.d.map((f) => f.slice(1).concat(f[0])) };
    else if (op === "r") n = { w: t.w, h: t.h, d: t.d.map((f) => [f[t.w - 1]].concat(f.slice(0, t.w - 1))) };
    else if (op === "u") n = { w: t.w, h: t.h, d: t.d.slice(1).concat([t.d[0]]).map((f) => f.slice()) };
    else if (op === "d") n = { w: t.w, h: t.h, d: [t.d[t.h - 1]].concat(t.d.slice(0, t.h - 1)).map((f) => f.slice()) };
    else if (op === "limpiar" || op === "cortar") {
      if (op === "cortar") portapapeles = { w: t.w, h: t.h, d: t.d.map((f) => f.slice()) };
      n = { w: t.w, h: t.h, d: t.d.map((f) => f.map(() => 0)) };
    } else if (op === "rellenar") n = { w: t.w, h: t.h, d: t.d.map((f) => f.map(() => color)) };
    else if (op === "inv13") n = { w: t.w, h: t.h, d: t.d.map((f) => f.map((v) => (v === 1 ? 3 : v === 3 ? 1 : v))) };
    antes(); ponTrozo(b, n, r.x0, r.y0); tocaPx(b); redibuja();
  }

  // ------------------------------------------------------------------ bloques
  function pintaLista() {
    const l = $("lista"); l.innerHTML = "";
    if (!F) return;
    F.items.forEach((it, i) => {
      if (!it.blk) return;
      const d = document.createElement("div");
      d.className = i === bi ? "sel" : "";
      const tam = it.forma === "A" ? (it.w / 8) + "×" + (it.h / 8) : it.w + "×" + it.h;
      d.innerHTML = "<span>" + it.nombre + "</span><small>" + (it.forma === "A" ? it.t + " " + it.idx + " · " : "") + tam + "</small>";
      d.onclick = () => abre(i);
      l.appendChild(d);
    });
    const n = F.items.filter((i) => i.blk).length;
    $("notaArchivo").textContent = n
      ? n + " bloques editables. Las líneas que no son dibujos (comentarios, frames, capas…) se conservan tal cual al guardar."
      : "Este archivo no tiene bloques que se puedan editar aquí.";
    ["duplicar", "propiedades", "borrar"].forEach((id) => ($(id).disabled = !bloque()));
  }

  function abre(i) {
    bi = i; sel = null;
    const b = bloque();
    if (b) {
      const dig = b.forma === "A" && b.pals && b.pals.length ? b.pals[0] : "0";
      const nom = b.forma === "A" ? (b.t === "b" ? "f" : "s") + dig : (F.nombre.indexOf("objetos/") === 0 ? "s2" : "s1");
      opcionJuego(); montaMateriales();
      if (hayJuego(b)) $("paleta").value = "juego";
      else if (P.pal[nom]) $("paleta").value = nom;
      $("porFila").checked = !!(b.forma === "A" && b.tienePals && b.pals && b.pals.length > 1);
      zoom = Math.max(6, Math.min(36, Math.floor(540 / Math.max(b.w, b.h))));
      $("zoom").value = zoom; $("zoomV").textContent = zoom + "×";
    }
    pintaLista(); ajustaCanvas(); dibujaMuestras(); redibuja();
  }

  // diálogo de propiedades / nuevo
  let modoDlg = null;
  function abreDlg(modo) {
    const b = bloque();
    modoDlg = modo;
    $("dlgTitulo").textContent = modo === "nuevo" ? "Bloque nuevo" : "Propiedades de " + b.nombre;
    const base = modo === "nuevo" ? { nombre: "NUEVO", t: "b", forma: "A", idx: 128, w: 8, h: 8, pals: "", tienePals: false } : b;
    $("dNombre").value = base.nombre;
    $("dTipo").value = base.forma === "B" ? "parte" : base.t;
    $("dIdx").value = base.idx;
    $("dPals").value = base.pals || "";
    ponTamDlg(base.forma === "B" ? "parte" : base.t, base.w, base.h);
    $("dTipo").onchange = () => ponTamDlg($("dTipo").value, +$("dW").value * (esParte() ? 1 : 8), +$("dH").value * (esParte() ? 1 : 8));
    $("dlg").showModal();
  }
  const esParte = () => $("dTipo").value === "parte";
  function ponTamDlg(tipo, w, h) {
    const p = tipo === "parte";
    $("dTamLabel").textContent = p ? "Tamaño en píxeles (ancho × alto)" : "Tamaño en baldosas de 8×8 (ancho × alto)";
    $("dW").value = p ? w : Math.max(1, Math.round(w / 8)); $("dH").value = p ? h : Math.max(1, Math.round(h / 8));
    $("dTamNota").textContent = p ? "(cualquier medida)" : "";
    $("dIdxFila").style.display = p ? "none" : ""; $("dPalFila").style.display = p ? "none" : "";
  }
  $("dlgForm").addEventListener("submit", (e) => {
    if (e.submitter && e.submitter.value !== "ok") return;
    const nombre = $("dNombre").value.trim();
    if (!/^\w+$/.test(nombre)) { estado("El nombre sólo puede llevar letras, cifras y _", true); return; }
    const tipo = $("dTipo").value, p = tipo === "parte";
    const w = Math.max(1, +$("dW").value) * (p ? 1 : 8), h = Math.max(1, +$("dH").value) * (p ? 1 : 8);
    const pals = p ? null : $("dPals").value.trim();
    if (pals && (!/^\d+$/.test(pals) || pals.length !== h / 8)) { estado("p= necesita " + (h / 8) + " dígitos (uno por fila de baldosas).", true); return; }
    antes();
    let b;
    if (modoDlg === "nuevo") {
      b = { blk: true, forma: p ? "B" : "A", t: p ? "parte" : tipo, nombre, idx: +$("dIdx").value || 0, w, h,
            pals: pals || null, tienePals: !!pals, com: "", px: [], cab: "", filas: [], cero: ".", ceroFila: [] };
      b.px = Array.from({ length: h }, () => new Array(w).fill(0));
      const pos = bi >= 0 ? bi + 1 : F.items.length;
      F.items.splice(pos, 0, b); bi = pos;
    } else {
      b = bloque();
      const px = Array.from({ length: h }, (_, y) => Array.from({ length: w }, (_, x) => (b.px[y] && b.px[y][x]) || 0));
      b.px = px; b.w = w; b.h = h; b.nombre = nombre; b.forma = p ? "B" : "A"; b.t = p ? "parte" : tipo;
      b.idx = p ? 0 : +$("dIdx").value || 0; b.pals = pals || null; b.tienePals = !!pals;
    }
    tocaCab(b);
    pintaLista(); sel = null; ajustaCanvas(); redibuja();
    abre(bi);
  });
  $("nuevo").onclick = () => F && abreDlg("nuevo");
  $("propiedades").onclick = () => bloque() && abreDlg("props");
  $("duplicar").onclick = () => {
    const b = bloque(); if (!b) return;
    antes();
    const c = JSON.parse(JSON.stringify(b));
    c.nombre = b.nombre + "_2"; tocaCab(c);
    F.items.splice(bi + 1, 0, c); abre(bi + 1);
  };
  $("borrar").onclick = () => {
    const b = bloque(); if (!b || !confirm("¿Borrar el bloque " + b.nombre + "?")) return;
    antes(); F.items.splice(bi, 1); sucio = true; marcaSucio();
    bi = Math.min(bi, F.items.length - 1);
    while (bi >= 0 && !F.items[bi].blk) bi--;
    if (bi < 0) bi = F.items.findIndex((i) => i.blk);
    pintaLista(); abre(bi);
  };

  // ------------------------------------------------------------------ archivos
  async function api(ruta, op) {
    const r = await fetch(ruta, op);
    if (!r.ok) throw new Error(await r.text());
    return r.text();
  }
  async function cargaArchivo(nombre) {
    F = F_.leer(await api("/api/archivo?n=" + encodeURIComponent(nombre)), nombre);
    sucio = false; deshacerPila = []; rehacerPila = []; sel = null;
    bi = F.items.findIndex((i) => i.blk);
    pintaLista(); marcaSucio();
    if (bi >= 0) abre(bi); else { ajustaCanvas(); redibuja(); }
    estado(nombre + " abierto.");
  }
  async function guardar() {
    if (!F) return;
    try {
      await api("/api/archivo?n=" + encodeURIComponent(F.nombre), { method: "PUT", body: F_.escribir(F) });
      F.items.forEach((i) => { if (i.blk) { i.cab = F_.cabecera(i); i.filas = i.px.map((f, y) => f.map((v) => (v ? F_.CAR[v] : (i.ceroFila[y] || i.cero))).join("")); i.cabSucio = false; i.pxSucio = false; } });
      sucio = false; marcaSucio(); estado("Guardado " + F.nombre + " (copia anterior en .bak).");
    } catch (e) { estado("No se pudo guardar: " + e.message, true); }
  }
  async function guardarPaletas() {
    try {
      await api("/api/archivo?n=paletas.txt", { method: "PUT", body: F_.escribirPaletas(P) });
      palSucia = false; sliders(); estado("Guardado paletas.txt (copia anterior en .bak).");
    } catch (e) { estado("No se pudo guardar las paletas: " + e.message, true); }
  }
  function exportaPng() {
    const b = bloque(); if (!b) return;
    const c = document.createElement("canvas"); c.width = b.w * 8; c.height = b.h * 8;
    pintaBloque(c.getContext("2d"), b, 8, false, true);
    c.toBlob((bl) => { const a = document.createElement("a"); a.href = URL.createObjectURL(bl); a.download = b.nombre + ".png"; a.click(); });
  }

  // ------------------------------------------------------------------ interfaz
  function montaHerramientas() {
    const cont = $("herramientas"); cont.innerHTML = "";
    HERR.forEach(([id, txt, tecla]) => {
      const bt = document.createElement("button");
      bt.textContent = txt; bt.title = "Tecla " + tecla; bt.className = id === herr ? "on" : "";
      bt.onclick = () => { herr = id; montaHerramientas(); redibuja(); };
      cont.appendChild(bt);
    });
    montaMateriales();
    const t = $("transf");
    if (!t.children.length) TRANSF.forEach(([txt, op]) => {
      const bt = document.createElement("button"); bt.textContent = txt; bt.onclick = () => transformar(op); t.appendChild(bt);
    });
  }

  document.addEventListener("keydown", (e) => {
    if (e.target.tagName === "INPUT" && e.target.type !== "range" && e.target.type !== "checkbox") return;
    if (e.target.tagName === "SELECT" || $("dlg").open) return;
    const k = e.key.toLowerCase();
    if (e.ctrlKey || e.metaKey) {
      if (k === "z") { e.preventDefault(); e.shiftKey ? rehacer() : deshacer(); }
      else if (k === "y") { e.preventDefault(); rehacer(); }
      else if (k === "s") { e.preventDefault(); guardar(); }
      else if (k === "c") { e.preventDefault(); transformar("copiar"); }
      else if (k === "x") { e.preventDefault(); transformar("cortar"); }
      else if (k === "v") { e.preventDefault(); if (portapapeles) { herr = "pegar"; montaHerramientas(); redibuja(); estado("Haz clic donde quieras pegar (Esc: dejar de pegar)."); } }
      return;
    }
    if (k >= "0" && k <= "3") { color = +k; dibujaMuestras(); return; }
    if (k >= "4" && k <= "8" && armaDe() && (k <= "6" || (F && /muerte\.txt$/.test(F.nombre)))) { color = +k; dibujaMuestras(); return; }
    if (k === "escape") { sel = null; if (herr === "pegar") herr = "lapiz"; montaHerramientas(); redibuja(); return; }
    const h = HERR.find((x) => x[2].toLowerCase() === k);
    if (h) { herr = h[0]; montaHerramientas(); redibuja(); }
  });
  window.addEventListener("beforeunload", (e) => { if (sucio || palSucia) { e.preventDefault(); e.returnValue = ""; } });

  $("archivo").onchange = async () => {
    if ((sucio) && !confirm("Hay cambios sin guardar en " + F.nombre + ". ¿Descartarlos?")) { $("archivo").value = F.nombre; return; }
    await cargaArchivo($("archivo").value);
  };
  $("guardar").onclick = guardar; $("deshacer").onclick = deshacer; $("rehacer").onclick = rehacer;
  $("exportar").onclick = exportaPng; $("guardarPal").onclick = guardarPaletas;
  $("paleta").onchange = () => { dibujaMuestras(); redibuja(); };
  $("porFila").onchange = redibuja; $("fondoVista").onchange = () => { dibujaMuestras(); redibuja(); };
  $("rejilla").onchange = redibuja;
  $("zoom").oninput = () => { zoom = +$("zoom").value; $("zoomV").textContent = zoom + "×"; ajustaCanvas(); redibuja(); };
  ["cr", "cg", "cb"].forEach((id) => ($(id).oninput = cambiaColor));

  async function arranque() {
    montaHerramientas();
    try {
      const lista = JSON.parse(await api("/api/archivos"));
      P = F_.leerPaletas(await api("/api/archivo?n=paletas.txt"));
      llenaSelectorPaleta("s1");
      const s = $("archivo"); s.innerHTML = "";
      lista.filter((n) => n !== "paletas.txt").forEach((n) => { const o = document.createElement("option"); o.value = n; o.textContent = n; s.appendChild(o); });
      s.value = lista.includes("fondo/tiles.txt") ? "fondo/tiles.txt" : s.options[0].value;
      dibujaMuestras();
      await cargaArchivo(s.value);
    } catch (e) { estado("No se pudo abrir (¿está en marcha tools/editor_sprites.py?): " + e.message, true); }
  }
  arranque();
})();
