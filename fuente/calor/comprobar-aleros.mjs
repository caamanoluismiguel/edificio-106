// Comprueba contra modelo/cubiertas.glb la sombra de los tres aleros que supone calor.py: lee las cotas del borde y lanza rayos
// hacia el sol desde el vidrio. Solo lee; no abre el navegador.   node fuente/calor/comprobar-aleros.mjs   (con fuente/node_modules)
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { cargarTriangulos, Rayos } from '../verificar-geometria.mjs';

const aqui = path.dirname(fileURLToPath(import.meta.url)), E = JSON.parse(fs.readFileSync(path.join(aqui, 'entradas.json'), 'utf8'));
const t = await cargarTriangulos(path.join(aqui, '../..'), ['cubiertas']), rayos = new Rayos(t), pb = E.piso_pb_sobre_suelo.valor, A = E.aleros;
const MURO = { SE: 11.5, NO: 11.5, NE: 22.75, SO: 22.75 };                    // cara del muro en el modelo, desde el centro
// en la escena, x va hacia el rumbo 56 (NE) y z hacia el 146 (SE)
const punto = { SE: (u, h, d) => [u, h, d], NO: (u, h, d) => [u, h, -d], NE: (u, h, d) => [d, h, u], SO: (u, h, d) => [-d, h, u] };
let mal = 0; const num = (x, d = 2) => x.toFixed(d).replace('.', ',');

for (const p of ['PB', 'P2', 'P3']) {                                          // borde más bajo y vuelo, en la cara larga y en la corta
  const H = A.sobre_suelo[p]; let bajo = 99, largo = 0, corto = 0;
  for (let i = 0; i < t.mat.length * 9; i += 3) { const [x, y, z] = t.tri.slice(i, i + 3); if (y < H - 0.3 || y > H + 1) continue; bajo = Math.min(bajo, y); largo = Math.max(largo, Math.abs(z)); corto = Math.max(corto, Math.abs(x)); }
  const ok = Math.abs(bajo - H) < 0.08 && Math.abs(largo - 11.5 - A.vuelo) < 0.01 && Math.abs(corto - 22.75 - A.vuelo) < 0.01; mal += !ok;
  console.log(`${ok ? 'bien ' : 'FALLA'}  ${p}: borde a ${num(bajo)} m (se usa ${num(H)}), vuelo de ${num(largo - 11.5)} y ${num(corto - 22.75)} m (se usa ${num(A.vuelo)})`);
}

let peor = 0, suma = 0, n = 0;                                                 // parte del vidrio al sol: rayos contra fórmula
for (const p of ['PB', 'P2', 'P3']) for (const f of ['SE', 'NO', 'NE', 'SO']) {
  const [z0, z1] = E.vidrio[p], H = A.sobre_suelo[p] - pb, P = A.vuelo + A.rehundido_vidrio;
  for (const perfil of [5, 15, 25, 35, 45, 55]) for (const lado of [-40, 0, 40]) {
    const c = Math.cos(lado * Math.PI / 180), d = punto[f](Math.sin(lado * Math.PI / 180), Math.tan(perfil * Math.PI / 180) * c, c), l = Math.hypot(...d).valueOf(), dir = d.map((x) => x / l + 1e-9);
    let sol = 0, N = 0;
    for (const u of [-3.1, 0.13, 2.7]) for (let k = 0; k < 60; k++) { N++; if (!rayos.lanzar(punto[f](u, pb + z0 + (z1 - z0) * (k + 0.5) / 60, MURO[f] - A.rehundido_vidrio), dir)) sol++; }
    const formula = Math.min(1, Math.max(0, (H - P * Math.tan(perfil * Math.PI / 180) - z0) / (z1 - z0))), e = Math.abs(sol / N - formula);
    peor = Math.max(peor, e); suma += e; n++;
  }
}
const ok = peor < 0.08; mal += !ok;
console.log(`${ok ? 'bien ' : 'FALLA'}  parte del vidrio al sol en ${n} casos: diferencia media ${num(100 * suma / n, 1)} puntos, peor ${num(100 * peor, 1)}`);
process.exit(mal ? 1 : 0);
