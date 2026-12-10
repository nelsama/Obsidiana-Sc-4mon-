// Comprueba que leer + escribir devuelve cada gfx/*.txt idéntico, y cuenta los bloques.
const fs = require("fs"), path = require("path");
const F = require("./formato.js");
const dir = path.join(__dirname, "..", "..", "gfx");
let mal = 0;
const todos = (d) => fs.readdirSync(d, { withFileTypes: true }).flatMap((e) =>
  e.isDirectory() ? todos(path.join(d, e.name)) : e.name.endsWith(".txt") ? [path.join(d, e.name)] : []);
for (const ruta of todos(dir)) {
  const n = path.relative(dir, ruta).split(path.sep).join("/");
  const t = fs.readFileSync(ruta, "utf8");
  if (n === "paletas.txt") {
    const p = F.leerPaletas(t);
    const ok = F.escribirPaletas(p) === t;
    console.log(n, ok ? "OK" : "DIFIERE", Object.keys(p.pal).length, "paletas");
    mal += ok ? 0 : 1;
    continue;
  }
  const f = F.leer(t, n);
  const ok = F.escribir(f) === t;
  const bl = f.items.filter((i) => i.blk);
  // y con todos los bloques marcados como cambiados: la cabecera reconstruida debe valer igual
  bl.forEach((b) => { b.cabSucio = true; b.pxSucio = true; });
  const ok2 = F.escribir(f) === t;
  console.log(n, ok ? "OK" : "DIFIERE", ok2 ? "cab-OK" : "cab-DIFIERE", bl.length, "bloques");
  mal += (ok ? 0 : 1) + (ok2 ? 0 : 1);
}
process.exit(mal ? 1 : 0);
