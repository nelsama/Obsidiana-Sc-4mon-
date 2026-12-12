// Yara completa: monta cada cuadro con sus piezas (como tools/animar.py y tools/yara_ani.py) y
// deja dibujar encima: el píxel que se pinta va a la pieza original, en el archivo en que esté.
// Los colores son los de las bandas del archivo (aproximados: el juego además sombrea el pelo).
(function () {
  const F_ = window.Formato || window.F_ || (typeof Formato !== "undefined" ? Formato : null);
  const $ = (id) => document.getElementById(id);
  const ARCHIVOS = ["yara/animaciones.txt", "yara/piernas.txt", "yara/partes.txt", "yara/trepar.txt", "yara/agachar.txt", "yara/muerte.txt"];
  const GRUPOS = [["QUIETA", "Reposo"], ["CAMINA", "Caminar"], ["CORRE", "Correr"], ["SJ", "Saltar"], ["GOLPE", "Golpe (estocada)"],
                  ["BAJO", "Golpe bajo"], ["AGACHA", "Agacharse"], ["RODAR", "Rodar"], ["TREPA", "Trepar"], ["HERIDA", "Herida"],
                  ["MUERTE_A", "Muerte A (cae hacia delante)"], ["MUERTE_C", "Muerte C (se arrodilla)"]];
  const CAR = F_.CAR;

  let archivos = {};            // nombre -> objeto de formato.leer
  let partes = {};              // NOMBRE -> { blk, archivo, w, h }
  let cfg = { franjas: [], bandas: [0, 1, 1, 2], arma: [0, 0, 0], fondo: 0xBCC, w: 24, h: 32 };
  let anims = {};               // NOMBRE -> [capas[]]
  let cuadros = [];             // { nombre, grupo, capas, lanza }
  let conLanza = new Set();
  let grupo = "QUIETA", actual = null, capaSel = -1, color = 1, zoom = 14, trazo = null;
  let sucios = new Set(), deshacerPila = [];

  const estado = (t, e) => { const s = $("estado"); s.textContent = t || ""; s.style.color = e ? "#ff8a80" : ""; };
  const css = (c) => "rgb(" + (((c >> 8) & 15) * 17) + "," + (((c >> 4) & 15) * 17) + "," + ((c & 15) * 17) + ")";
  async function api(url, opc) {
    const r = await fetch(url, opc);
    if (!r.ok) throw new Error(await r.text());
    return r.text();
  }

  // ------------------------------------------------------------------ lectura
  function leeCapas(trozos) {
    return trozos.split(",").map((tr) => {
      const t = tr.trim().split(/\s+/);
      let busto = 0, mapa = null;
      t.slice(3).forEach((e) => { if (/^b-?\d+$/.test(e)) busto = parseInt(e.slice(1), 10); else if (e.indexOf("m=") === 0) mapa = e.slice(2); });
      return { nombre: t[0], x: +t[1], y: +t[2], inv: t.slice(3).indexOf("inv") >= 0, busto: busto, mapa: mapa };
    });
  }
  function procesa() {
    partes = {}; anims = {};
    ARCHIVOS.forEach((n) => {
      let ultima = null;
      archivos[n].items.forEach((it) => {
        if (it.blk) { partes[it.nombre] = { blk: it, archivo: n, w: it.w, h: it.h }; return; }
        const l = it.raw.split("#")[0].trim();
        if (!l) return;
        const p = l.split(/\s+/);
        if (p[0] === "paleta") {
          cfg.fondo = parseInt(p[1].split("=")[1], 16);
          cfg.franjas = l.slice(l.indexOf(p[2])).split("|").map((g) => g.trim().split(/\s+/).map((c) => parseInt(c, 16)));
        } else if (p[0] === "arma") cfg.arma = p.slice(1, 4).map((c) => parseInt(c, 16));
        else if (p[0] === "bandas") cfg.bandas = Array.from(p[1], Number);
        else if (p[0] === "marco") { const q = p[1].split("x"); cfg.w = +q[0]; cfg.h = +q[1]; }
        else if (p[0] === "anim") { ultima = p[1]; anims[ultima] = []; }
        else if (p[0] === "f" && ultima) anims[ultima].push(leeCapas(l.slice(1)));
      });
    });
  }
  function procesaFrames(texto) {
    cuadros = []; conLanza = new Set();
    texto.split(/\r?\n/).forEach((lin) => {
      const l = lin.split("#")[0].trim();
      if (!l || l.indexOf("=") < 0) return;
      const i = l.indexOf("="), nombre = l.slice(0, i).trim(), resto = l.slice(i + 1).trim();
      if (nombre === "LANZA") { resto.split(/\s+/).forEach((x) => conLanza.add(x)); return; }
      if (nombre === "RESIDENTE") return;
      let capas;
      if (resto.indexOf("capas ") === 0) capas = leeCapas(resto.slice(6));
      else { const q = resto.split(/\s+/); capas = anims[q[0]] && anims[q[0]][+q[1]]; }
      if (!capas) return;
      const g = (GRUPOS.find((x) => nombre.indexOf(x[0]) === 0 && /^\d*$/.test(nombre.slice(x[0].length))) || [null])[0];
      cuadros.push({ nombre: nombre, grupo: g || "OTROS", capas: capas });
    });
    // la muerte (yara/muerte.txt): piezas MA1 (cuerpo) y MA1_L (lanza) de 52x36 por cuadro
    Object.keys(partes).filter((n) => /^M[AC]\d+$/.test(n)).sort((x, y) => (x[1] === y[1] ? +x.slice(2) - +y.slice(2) : x < y ? -1 : 1)).forEach((n) => {
      const p = partes[n], capas = [{ nombre: n, x: 0, y: 0, inv: false, busto: 0, mapa: null }];
      if (partes[n + "_L"]) capas.push({ nombre: n + "_L", x: 0, y: 0, inv: false, busto: 0, mapa: null });
      cuadros.push({ nombre: n, grupo: "MUERTE_" + n[1], capas: capas, w: p.w, h: p.h });
    });
  }
  function capasDe(c) {
    // (las capas LANZA_* de las animaciones no se copian al juego: la lanza la añade yara_ani.py)
    const base = c.capas.filter((k) => k.nombre.indexOf("LANZA_") !== 0);
    if (!$("lanza").checked || !conLanza.has(c.nombre)) return base;
    let ty = null;
    const out = base.map((k) => {
      if (k.nombre.indexOf("TORSO") === 0) { ty = k.y; return Object.assign({}, k, { nombre: "TORSO_LANZA" }); }
      return k;
    });
    return ty === null ? base : [{ nombre: "LANZA_V", x: 17, y: ty - 8, inv: false, busto: 0, mapa: null }].concat(out);
  }

  // ------------------------------------------------------------------ montaje
  function monta(capas, dim) {
    const W = (dim && dim.w) || cfg.w, H = (dim && dim.h) || cfg.h;
    const g = Array.from({ length: H }, () => new Array(W).fill(0));
    const org = Array.from({ length: H }, () => new Array(W).fill(null));
    capas.forEach((c, ci) => {
      const p = partes[c.nombre]; if (!p) return;
      for (let py = 0; py < p.h; py++) for (let px = 0; px < p.w; px++) {
        let sy = py;
        if (c.busto && py >= 1 && py <= 5 && px >= 10) sy = Math.min(5, Math.max(1, py - c.busto));
        const v = p.blk.px[sy][px];
        if (!v) continue;
        const x = c.x + px, y = c.y + py;
        if (x < 0 || y < 0 || x >= W || y >= H) continue;
        let o = v;
        if (c.inv && (v === 2 || v === 3)) o = v === 2 ? 3 : 2;
        if (c.mapa && v >= 1 && v <= 3) { const ch = c.mapa[v - 1]; if (ch === ".") continue; o = CAR.indexOf(ch); }
        g[y][x] = o; org[y][x] = { ci: ci, px: px, py: sy, inv: c.inv, mapa: !!c.mapa };
      }
    });
    return { g: g, org: org };
  }
  // El pelo (como tools/yara_ani.pelo_de): el juego da a las baldosas donde manda el pelo la paleta
  // roja (s5: rojo, caoba, piel con luz) y sombrea los bordes de la trenza. Aquí se imita para
  // que el editor se vea como el juego. Las piezas de la muerte (52x36) llevan su propio pelo (r, 4).
  const X0 = 4, PELO = /^(TRENZA|MELENA|SUELTO|CARA)/;
  function compone(capas, dim) {
    const m = monta(capas, dim);
    const H = m.g.length, W = m.g[0].length;
    m.v = m.g; m.hair = null;
    if (dim && dim.w) return m;
    const pelo = Array.from({ length: H }, () => new Array(W).fill(false));
    const sombra = Array.from({ length: H }, () => new Array(W).fill(false));
    const expl = m.g.map((f) => f.map((v) => v >= 7));       // r / 4 pintados a mano: pelo y su sombra
    m.g = m.g.map((f) => f.map((v) => (v === 7 ? 1 : v === 8 ? 2 : v)));
    capas.forEach((c) => {
      const gg = monta([c], dim).g, es = PELO.test(c.nombre);
      for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) if (gg[y][x]) {
        const ojo = c.nombre === "CARA" && x - c.x >= 11;
        pelo[y][x] = es && gg[y][x] === 1 && !ojo;
        sombra[y][x] = pelo[y][x] && c.nombre !== "CARA";
      }
    });
    for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) if (expl[y][x]) { pelo[y][x] = m.g[y][x] === 1; sombra[y][x] = false; }
    const g = m.g;
    const esPelo = (y, x) => y >= 0 && y < H && x >= 0 && x < W && pelo[y][x] && g[y][x] === 1;
    const v = g.map((f) => f.slice());
    for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
      if (esPelo(y, x) && sombra[y][x] && ((!esPelo(y + 1, x) && y > 3) || (!esPelo(y, x - 1) && (x + y) % 2 === 0))) v[y][x] = 2;
    }
    const hair = Array.from({ length: H }, () => new Array(W).fill(false));
    for (let k = 0; k < 8; k++) {
      const ty = k >> 1, tx = k & 1;
      let p = 0, o = 0, e = 0;
      for (let y = ty * 8; y < ty * 8 + 8; y++) for (let x = X0 + tx * 8; x < X0 + tx * 8 + 8; x++) {
        if (y < H && x < W) { if (expl[y][x]) e++; if (g[y][x] === 1) { if (pelo[y][x]) p++; else o++; } }
      }
      if (e || p > o || (p === o && p >= 4)) {
        for (let y = ty * 8; y < ty * 8 + 8; y++) for (let x = X0 + tx * 8; x < X0 + tx * 8 + 8; x++) {
          if (y < H && x < W) { hair[y][x] = true; if (v[y][x] === 1 && !pelo[y][x] && !expl[y][x]) v[y][x] = 2; }
        }
      }
    }
    m.v = v; m.hair = hair;
    return m;
  }
  function colorDe(v, y, pelo) {
    if (v === 0) return "#b8cccf";
    if (pelo && v <= 3) return css([0, 0xC42, 0x821, 0xE86][v]);
    if (v === 7) return css(0xC42);
    if (v === 8) return css(0x821);
    if (v >= 4) return css(cfg.arma[v - 4]);
    const fr = cfg.franjas[cfg.bandas[Math.min(cfg.bandas.length - 1, y >> 3)]] || [];
    return css(fr[v - 1] || 0);
  }
  function pinta(cv, g, z, hair) {
    const gw = g[0].length, gh = g.length;
    cv.width = gw * z; cv.height = gh * z;
    const cx = cv.getContext("2d");
    cx.fillStyle = "#b8cccf"; cx.fillRect(0, 0, cv.width, cv.height);
    for (let y = 0; y < gh; y++) for (let x = 0; x < gw; x++) {
      if (!g[y][x]) continue;
      cx.fillStyle = colorDe(g[y][x], y, hair && hair[y][x]); cx.fillRect(x * z, y * z, z, z);
    }
    return cx;
  }
  function redibuja() {
    if (!actual) return;
    const capas = capasDe(actual), m = compone(capas, actual);
    actual.montaje = m;
    const cx = pinta($("lienzo"), m.v, zoom, m.hair);
    if (zoom >= 10) {
      cx.lineWidth = 1;
      for (let x = 1; x < m.g[0].length; x++) { cx.strokeStyle = x % 8 === 0 ? "rgba(0,0,0,.5)" : "rgba(0,0,0,.13)"; cx.beginPath(); cx.moveTo(x * zoom + .5, 0); cx.lineTo(x * zoom + .5, m.g.length * zoom); cx.stroke(); }
      for (let y = 1; y < m.g.length; y++) { cx.strokeStyle = y % 8 === 0 ? "rgba(0,0,0,.5)" : "rgba(0,0,0,.13)"; cx.beginPath(); cx.moveTo(0, y * zoom + .5); cx.lineTo(m.g[0].length * zoom, y * zoom + .5); cx.stroke(); }
    }
    if (capaSel >= 0 && capas[capaSel] && partes[capas[capaSel].nombre]) {
      const c = capas[capaSel], p = partes[c.nombre];
      cx.strokeStyle = "#ffcf5a"; cx.lineWidth = 2; cx.setLineDash([5, 4]);
      cx.strokeRect(c.x * zoom + 1, c.y * zoom + 1, p.w * zoom - 2, p.h * zoom - 2);
      cx.setLineDash([]);
    }
    if ($("busto").checked) marcaBusto(cx, capas);
    pintaTira(); pintaCapas(); infoMuerte();
  }
  // La zona del busto (filas 1-5, columnas 10-15 de las piezas TORSO*): en rosa si en este cuadro
  // se mueve (b1 = 1 px abajo, b-1 = 1 px arriba: la fila del borde se repite para tapar el
  // hueco, así que un píxel de ahí sale dos veces); en gris si está quieta (b0).
  function marcaBusto(cx, capas) {
    capas.forEach((c) => {
      const p = partes[c.nombre];
      if (!p || (!c.busto && c.nombre.indexOf("TORSO") !== 0)) return;
      const x0 = (c.x + 10) * zoom, y0 = (c.y + 1) * zoom, w = (p.w - 10) * zoom, h = 5 * zoom;
      cx.save();
      cx.setLineDash([4, 3]); cx.lineWidth = 2;
      cx.strokeStyle = c.busto ? "#ff2d95" : "rgba(60,60,60,.55)";
      if (c.busto) { cx.fillStyle = "rgba(255,45,149,.13)"; cx.fillRect(x0, y0, w, h); }
      cx.strokeRect(x0 + 1, y0 + 1, w - 2, h - 2);
      cx.fillStyle = c.busto ? "#c2005f" : "#444"; cx.font = "bold 12px sans-serif"; cx.textBaseline = "bottom";
      cx.fillText(c.busto ? "busto " + (c.busto > 0 ? "↓" : "↑") + Math.abs(c.busto) : "busto quieto", x0 + 3, y0 - 1 < 12 ? y0 + h + 14 : y0 - 1);
      cx.restore();
    });
  }
  function pintaTira() {
    const t = $("tira"); t.innerHTML = "";
    cuadros.filter((c) => c.grupo === grupo).forEach((c) => {
      const cv = document.createElement("canvas");
      const m = compone(capasDe(c), c);
      pinta(cv, m.v, 3, m.hair);
      cv.title = c.nombre; cv.className = actual === c ? "sel" : "";
      cv.onclick = () => { actual = c; capaSel = -1; redibuja(); };
      t.appendChild(cv);
    });
  }
  function usos(nombre) {
    const s = new Set();
    cuadros.forEach((c) => {
      [c.capas, capasDe(Object.assign({}, c, { nombre: c.nombre }))].forEach((cs) => { if (cs.some((k) => k.nombre === nombre)) s.add(c.nombre); });
    });
    return s.size;
  }
  function pintaCapas() {
    const cont = $("capas"); cont.innerHTML = "";
    const auto = document.createElement("div");
    auto.className = "capa" + (capaSel < 0 ? " sel" : ""); auto.innerHTML = "<b>Auto</b><small>la pieza bajo el cursor</small>";
    auto.onclick = () => { capaSel = -1; redibuja(); };
    cont.appendChild(auto);
    const capas = capasDe(actual);
    capas.forEach((c, i) => {
      const p = partes[c.nombre];
      const d = document.createElement("div");
      d.className = "capa" + (capaSel === i ? " sel" : "");
      d.innerHTML = "<span>" + c.nombre + (c.busto ? " <b style=\"color:#ff2d95\">busto " + (c.busto > 0 ? "↓" : "↑") + Math.abs(c.busto) + "</b>" : "") + (c.inv ? " ↔" : "") + "</span><small>" + (p ? usos(c.nombre) + " cuadros" : "¿falta?") + "</small>";
      d.title = p ? p.archivo : "";
      d.onclick = () => { capaSel = i; redibuja(); };
      cont.appendChild(d);
    });
    $("pie").textContent = actual.nombre + " — " + capas.length + " capas. Pieza en edición: " +
      (capaSel >= 0 && capas[capaSel] && partes[capas[capaSel].nombre] ? capas[capaSel].nombre + " (" + partes[capas[capaSel].nombre].archivo + ")" : "la que haya bajo el cursor");
  }
  function pintaGrupos() {
    const cont = $("grupos"); cont.innerHTML = "";
    GRUPOS.concat([["OTROS", "Otros"]]).forEach(([k, txt]) => {
      const n = cuadros.filter((c) => c.grupo === k).length; if (!n) return;
      const d = document.createElement("div");
      d.className = "grupo" + (grupo === k ? " sel" : ""); d.textContent = txt + " (" + n + ")";
      d.onclick = () => { grupo = k; actual = cuadros.find((c) => c.grupo === k); capaSel = -1; pintaGrupos(); redibuja(); };
      cont.appendChild(d);
    });
  }
  function pintaMuestras() {
    const cont = $("muestras"); cont.innerHTML = "";
    for (let c = 0; c < 9; c++) {
      const d = document.createElement("div");
      d.className = "muestra" + (c === color ? " sel" : "");
      d.style.background = c === 0 ? "#b8cccf" : colorDe(c, 8);
      d.innerHTML = "<span style=\"color:" + (c === 0 ? "#000" : "#fff") + "\">" + (c === 0 ? "∅" : c >= 4 ? "abcr4"[c - 4] : c) + "</span>";
      d.onclick = () => { color = c; pintaMuestras(); };
      cont.appendChild(d);
    }
  }

  // ------------------------------------------------------------------ edición
  function posRaton(e) {
    const r = $("lienzo").getBoundingClientRect();
    const W = actual.w || cfg.w, H = actual.h || cfg.h;
    return { x: Math.max(0, Math.min(W - 1, Math.floor((e.clientX - r.left) / zoom))),
             y: Math.max(0, Math.min(H - 1, Math.floor((e.clientY - r.top) / zoom))) };
  }
  // devuelve {p, px, py, inv} de la pieza que recibe el píxel (x, y) del cuadro, o null
  function destino(x, y) {
    const capas = capasDe(actual), m = actual.montaje;
    let ci = capaSel;
    if (ci < 0) { const o = m.org[y][x]; if (!o) { estado("Ahí no hay nada: elige una capa a la derecha para pintar en ella.", true); return null; } ci = o.ci; }
    const c = capas[ci], p = partes[c.nombre];
    if (!p) return null;
    if (c.mapa) { estado("Esta capa usa un mapa de colores (m=): no se puede pintar desde aquí.", true); return null; }
    const px = x - c.x; let py = y - c.y;
    if (px < 0 || py < 0 || px >= p.w || py >= p.h) { estado("Ese punto cae fuera de la pieza " + c.nombre + ".", true); return null; }
    if (c.busto && py >= 1 && py <= 5 && px >= 10) {
      const ny = Math.min(5, Math.max(1, py - c.busto));
      estado("Zona del busto (" + (c.busto > 0 ? "baja " : "sube ") + Math.abs(c.busto) + " px en este cuadro): el píxel va a la fila " + ny + " de " + c.nombre +
             (ny === 1 || ny === 5 ? " y esa fila se repite en la de al lado." : "."));
      py = ny;
    } else if (!c.busto && c.nombre.indexOf("TORSO") === 0 && py >= 1 && py <= 5 && px >= 10) {
      estado("Zona del busto: en este cuadro está quieta, pero en otros se mueve (cambia todos los cuadros que usan " + c.nombre + ").");
    }
    return { p: p, px: px, py: py, inv: c.inv };
  }
  // ----- baldosas de la muerte (como tools/muerte.py: la cuadrícula de 8x8 que menos casillas ocupa)
  const MANI_MAX = 776, MAX_SPR = 13;
  const esMuerte = (n) => /^M[AC]\d+(_L)?$/.test(n);
  function cuentaBaldosas(blk) {
    let x0 = 1e9, y0 = 1e9, hay = false;
    for (let y = 0; y < blk.h; y++) for (let x = 0; x < blk.w; x++) if (blk.px[y][x]) { hay = true; if (x < x0) x0 = x; if (y < y0) y0 = y; }
    if (!hay) return 0;
    let mejor = 1e9;
    for (let gx = 0; gx < 8; gx++) for (let gy = 0; gy < 8; gy++) {
      const ox = x0 - (((x0 - gx) % 8) + 8) % 8, oy = y0 - (((y0 - gy) % 8) + 8) % 8;
      const oc = new Set();
      for (let y = 0; y < blk.h; y++) for (let x = 0; x < blk.w; x++) if (blk.px[y][x]) oc.add(Math.floor((x - ox) / 8) + "," + Math.floor((y - oy) / 8));
      if (oc.size < mejor) mejor = oc.size;
    }
    return mejor;
  }
  function baldosasDe(c) { return c.capas.reduce((s, k) => s + (partes[k.nombre] ? cuentaBaldosas(partes[k.nombre].blk) : 0), 0); }
  // bytes de tablas de MUERTE.ANI: 2 por cuadro + (1 + 5 por baldosa) por cuadro + las secuencias
  function presupuesto() {
    const m = cuadros.filter((c) => c.grupo.indexOf("MUERTE") === 0);
    if (!m.length) return null;
    const n = m.map(baldosasDe);
    const bytes = 2 * m.length + n.reduce((s, k) => s + 1 + 5 * k, 0) + (2 * m.filter((c) => c.nombre[1] === "A").length + 2) + (2 * m.filter((c) => c.nombre[1] === "C").length + 2);
    return { bytes: bytes, max: Math.max.apply(null, n) };
  }
  function infoMuerte() {
    const e = $("presup");
    if (!actual || actual.grupo.indexOf("MUERTE") !== 0) { e.textContent = ""; return; }
    const p = presupuesto(), n = baldosasDe(actual);
    const mal = p.bytes > MANI_MAX || n > MAX_SPR;
    e.style.color = mal ? "#ff6b6b" : "";
    e.textContent = "Baldosas de este cuadro: " + n + " (máx " + MAX_SPR + ") · tablas de la muerte: " + p.bytes + " / " + MANI_MAX + " bytes" + (p.bytes > MANI_MAX ? " — NO CABE: make fallará" : "");
  }
  function pon(x, y, v) {
    const d = destino(x, y); if (!d) return;
    let o = v;
    if (d.inv && (v === 2 || v === 3)) o = v === 2 ? 3 : 2;
    const antes = d.p.blk.px[d.py][d.px];
    if (antes === o) return;
    const bloquea = $("bloqueo").checked && esMuerte(d.p.blk.nombre);
    const n0 = bloquea ? cuentaBaldosas(d.p.blk) : 0;
    d.p.blk.px[d.py][d.px] = o;
    if (bloquea && cuentaBaldosas(d.p.blk) > n0) {
      d.p.blk.px[d.py][d.px] = antes;
      estado("Bloqueado: ese píxel obligaría a una baldosa de 8x8 más y las tablas de la muerte no tienen sitio. Píntalo dentro de una baldosa que ya exista (o quita el bloqueo).", true);
      return;
    }
    trazo.push({ blk: d.p.blk, archivo: d.p.archivo, px: d.px, py: d.py, antes: antes });
    d.p.blk.pxSucio = true;
    sucios.add(d.p.archivo); $("guardar").className = "on";
  }
  $("lienzo").addEventListener("contextmenu", (e) => e.preventDefault());
  $("lienzo").addEventListener("pointerdown", (e) => {
    if (!actual) return;
    $("lienzo").setPointerCapture(e.pointerId);
    trazo = [];
    const p = posRaton(e);
    pon(p.x, p.y, e.button === 2 ? 0 : color);
    trazo.v = e.button === 2 ? 0 : color;
    trazo.cx = e.clientX; trazo.cy = e.clientY; trazo.arrastra = false;
    redibuja();
  });
  $("lienzo").addEventListener("pointermove", (e) => {
    if (!trazo) return;
    // un temblor del ratón al hacer clic no debe pintar el píxel de al lado
    if (!trazo.arrastra && Math.hypot(e.clientX - trazo.cx, e.clientY - trazo.cy) < 6) return;
    trazo.arrastra = true;
    const p = posRaton(e);
    pon(p.x, p.y, trazo.v); redibuja();
  });
  const fin = () => { if (trazo && trazo.length) deshacerPila.push(trazo); trazo = null; };
  $("lienzo").addEventListener("pointerup", fin);
  $("lienzo").addEventListener("pointercancel", fin);

  function deshacer() {
    const t = deshacerPila.pop(); if (!t) return;
    for (let i = t.length - 1; i >= 0; i--) { t[i].blk.px[t[i].py][t[i].px] = t[i].antes; t[i].blk.pxSucio = true; }
    redibuja();
  }
  async function guardar() {
    try {
      for (const n of Array.from(sucios)) {
        await api("/api/archivo?n=" + encodeURIComponent(n), { method: "PUT", body: F_.escribir(archivos[n]) });
        archivos[n].items.forEach((i) => { if (i.blk) { i.cab = F_.cabecera(i); i.filas = i.px.map((f, y) => f.map((v) => (v ? CAR[v] : (i.ceroFila[y] || i.cero))).join("")); i.cabSucio = false; i.pxSucio = false; } });
      }
      const n = sucios.size; sucios.clear(); $("guardar").className = "";
      estado(n ? "Guardado (" + n + " archivo" + (n > 1 ? "s" : "") + ", copia anterior en .bak)." : "Nada que guardar.");
    } catch (e) { estado("No se pudo guardar: " + e.message, true); }
  }

  // ------------------------------------------------------------------ animación (vista previa)
  // Tiempo por cuadro de cada movimiento (ms), el de las animaciones del archivo; ×0,5, ×1 o ×2.
  const MS = { QUIETA: 100, CAMINA: 120, CORRE: 85, SJ: 100, GOLPE: 150, BAJO: 150, AGACHA: 150, RODAR: 100, TREPA: 160, HERIDA: 200 };
  let reproduce = true, animK = 0, animT = 0;
  function animTick(t) {
    requestAnimationFrame(animTick);
    if (!actual) return;
    const lista = cuadros.filter((c) => c.grupo === grupo);
    if (!lista.length) return;
    const ms = (MS[grupo] || 150) / +$("vel").value;
    if (reproduce && t - animT >= ms) { animT = t; animK = (animK + 1) % lista.length; }
    if (animK >= lista.length) animK = 0;
    const c = lista[animK], cv = $("anim");
    const m = compone(capasDe(c), c);
    pinta(cv, m.v, grupo.indexOf("MUERTE") === 0 ? 3 : 4, m.hair);
    cv.style.transform = $("volt").checked ? "scaleX(-1)" : "";
    $("animInfo").textContent = c.nombre + " (" + (animK + 1) + "/" + lista.length + ", " + Math.round(ms) + " ms por cuadro)";
  }
  $("play").onclick = () => { reproduce = !reproduce; $("play").textContent = reproduce ? "⏸ Pausa" : "▶ Reproducir"; $("play").className = reproduce ? "on" : ""; };
  requestAnimationFrame(animTick);

  $("guardar").onclick = guardar; $("deshacer").onclick = deshacer;
  $("lanza").onchange = () => { redibuja(); };
  $("busto").onchange = () => { redibuja(); };
  $("zoom").oninput = () => { zoom = +$("zoom").value; redibuja(); };
  document.addEventListener("keydown", (e) => {
    if (e.target.tagName === "INPUT" && e.target.type === "text") return;
    const k = e.key.toLowerCase();
    if (e.ctrlKey || e.metaKey) {
      if (k === "z") { e.preventDefault(); deshacer(); } else if (k === "s") { e.preventDefault(); guardar(); }
      return;
    }
    if (k >= "0" && k <= "8") { color = +k; pintaMuestras(); }
  });
  window.addEventListener("beforeunload", (e) => { if (sucios.size) { e.preventDefault(); e.returnValue = ""; } });

  (async function () {
    try {
      for (const n of ARCHIVOS) archivos[n] = F_.leer(await api("/api/archivo?n=" + encodeURIComponent(n)), n);
      procesa();
      procesaFrames(await api("/api/archivo?n=yara/frames.txt"));
      pintaMuestras(); pintaGrupos();
      actual = cuadros.find((c) => c.grupo === grupo);
      redibuja();
      estado(cuadros.length + " cuadros de Yara.");
    } catch (e) { estado("No se pudo cargar: " + e.message, true); }
  })();
})();
