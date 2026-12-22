// Lo que cruzada.py necesita del código del visor, sin copiar fórmulas: la posición del sol, el lado de la fachada SO y el
// UTCI (src/sol.js y src/confort.js), con las mismas convenciones que fuente/confort.mjs.
//   node visor.mjs <carpeta>      lee entrada.json, T_<serie>.f64 y H_<serie>.f64; escribe sol.f64 y utci_<serie>.f64 en la carpeta
import fs from 'node:fs';
import path from 'node:path';
import { posicionSol, FACHADAS } from '../../../fuente/src/sol.js';
import { utci, tmrtSol, tmrtSombra } from '../../../fuente/src/confort.js';

const D = process.argv[2], { n, series } = JSON.parse(fs.readFileSync(path.join(D, 'entrada.json')));
const leer = (f) => { const b = fs.readFileSync(path.join(D, f)); return new Float64Array(b.buffer.slice(b.byteOffset, b.byteOffset + b.length)); };
const escribir = (f, a) => fs.writeFileSync(path.join(D, f), Buffer.from(a.buffer));
const dni = leer('dni.f64'), dif = leer('dif.f64'), v = leer('viento.f64'), T0 = Date.UTC(2001, 0, 1);
const alt30 = new Float64Array(n), sol = new Float64Array(3 * n);          // por hora: altura a la hora del dato, lado SO (0/1), altura media hora antes
for (let i = 0; i < n; i++) {
  const f = new Date(T0 + i * 3.6e6), q = { y: f.getUTCFullYear(), m: f.getUTCMonth() + 1, d: f.getUTCDate(), h: f.getUTCHours() };
  const p = posicionSol({ ...q, min: 0 }), r = FACHADAS['fachada-so'].rumbo;
  sol[3 * i] = p.alt; sol[3 * i + 1] = p.alt > 0 && Math.cos((p.az - r) * Math.PI / 180) > 0 ? 1 : 0;
  sol[3 * i + 2] = alt30[i] = posicionSol({ ...q, min: -30 }).alt;
}
escribir('sol.f64', sol);
for (const s of series) {
  const T = leer(`T_${s}.f64`), H = leer(`H_${s}.f64`), U = new Float64Array(2 * n).fill(NaN);
  for (let i = 0; i < n; i++) {
    if (alt30[i] <= 5 || Number.isNaN(T[i]) || Number.isNaN(H[i])) continue;
    const ta = T[i], va = v[i] / 3.6, o = { recortarViento: true };
    U[2 * i] = utci(ta, tmrtSol({ ta, altSol: alt30[i], dni: dni[i], difusa: dif[i] }), va, H[i], o);
    U[2 * i + 1] = utci(ta, tmrtSombra({ ta, difusa: dif[i], altSol: alt30[i], dni: dni[i] }), va, H[i], o);
  }
  escribir(`utci_${s}.f64`, U);
}
