// Prueba de las horas de sol por fachada (src/horas-sol.js), sin navegador: node fuente/probar-horas-sol.mjs
// 1) Contra el corte del alero: un cálculo aparte, con vectores (el rayo desde el punto más bajo del vidrio cruza o no la losa del
//    alero), debe dar los mismos tramos, minuto a minuto, en las 4 fachadas y en solsticios, equinoccios y el 21 de cada mes.
// 2) Referencias del panel para la sureste el 21 de diciembre: muro hasta 15:41 (geometría pura) y ~15:30 con el corte del visor
//    (incidencia de 0,02); vidrio del piso 2 en sombra desde 10:10.
// 3) Casos sin sol, de noche y de varios tramos.
import { posicionSol, FACHADAS, incidencia } from './src/sol.js';
import { CORTE, ALERO_MODELO, INC_MIN, estadoCorte, horasDeSol, solEnVidrio, tramos } from './src/horas-sol.js';

const hh = (m) => `${String(Math.floor(m / 60)).padStart(2, '0')}:${String(m % 60).padStart(2, '0')}`;
const txt = (l) => l.map(([a, b]) => `${hh(a)}-${hh(b)}`).join(' y ') || 'sin sol';
let mal = 0; const ok = (si, t) => { if (!si) mal++; console.log(`${si ? 'bien ' : 'MAL  '} ${t}`); };
const rad = Math.PI / 180;

/** Cálculo aparte: el sol como vector (este, norte, arriba); un punto del vidrio está al sol si el rayo hacia el sol pasa por
 *  fuera de la punta del alero al llegar a su altura. */
function vidrioAparte(p, rumbo) {
  if (p.alt <= 0) return false;
  const s = [Math.cos(p.alt * rad) * Math.sin(p.az * rad), Math.cos(p.alt * rad) * Math.cos(p.az * rad), Math.sin(p.alt * rad)];
  const afuera = s[0] * Math.sin(rumbo * rad) + s[1] * Math.cos(rumbo * rad);     // lo que avanza el rayo hacia afuera del muro
  if (afuera <= INC_MIN) return false;
  const dt = (CORTE.alero - CORTE.vidAbajo) / s[2];
  return -CORTE.rehundido + afuera * dt > ALERO_MODELO;
}

const fechas = [[3, 20], [6, 21], [9, 22], [12, 21]]; for (let m = 1; m <= 12; m++) if (![6, 12].includes(m)) fechas.push([m, 21]);
let peor = 0, casos = 0, dentro = true;
for (const [m, d] of fechas) for (const k of ['se', 'no', 'ne', 'so']) {
  const f = { y: 2026, m, d }, H = horasDeSol(f, k), rumbo = FACHADAS['fachada-' + k].rumbo;
  const T = tramos((min) => vidrioAparte(posicionSol({ ...f, h: 0, min }), rumbo));
  casos++;
  if (T.length !== H.vidrio.length) { ok(false, `${d}/${m} ${k}: ${txt(H.vidrio)} frente a ${txt(T)}`); continue; }
  T.forEach((t, i) => { peor = Math.max(peor, Math.abs(t[0] - H.vidrio[i][0]), Math.abs(t[1] - H.vidrio[i][1])); });
  // el vidrio nunca tiene sol cuando el muro no lo tiene, y en cada borde el corte del alero cambia de estado
  for (const [a, b] of H.vidrio) {
    if (!H.muro.some(([x, y]) => a >= x && b <= y)) dentro = false;
    const E = estadoCorte(posicionSol({ ...f, h: 0, min: a }), ALERO_MODELO, k); if (!(E.frac < 1) || estadoCorte(posicionSol({ ...f, h: 0, min: Math.floor((a + b) / 2) }), ALERO_MODELO, k).frac >= 1) dentro = false;
  }
  if ([[3, 20], [6, 21], [12, 21]].some(([x, y]) => x === m && y === d)) console.log(`      ${String(d).padStart(2)}/${String(m).padStart(2, '0')} ${k.toUpperCase()}  muro ${txt(H.muro).padEnd(14)} vidrio del piso 2 ${txt(H.vidrio)}`);
}
ok(peor <= 1, `vidrio contra el cálculo aparte del alero: ${casos} casos, diferencia máxima ${peor} min`);
ok(dentro, 'el sol en el vidrio cae siempre dentro del sol en el muro y del corte');

const dic = { y: 2026, m: 12, d: 21 }, se = horasDeSol(dic, 'se');
const pura = tramos((min) => { const p = posicionSol({ ...dic, h: 0, min }); return incidencia(p.alt, p.az, 146) > 0; });
ok(Math.abs(pura.at(-1)[1] - (15 * 60 + 41)) <= 1, `SE, 21 dic, muro con geometría pura: hasta ${hh(pura.at(-1)[1])} (referencia 15:41)`);
ok(Math.abs(se.muro.at(-1)[1] - (15 * 60 + 30)) <= 3, `SE, 21 dic, muro con el corte del visor: hasta ${hh(se.muro.at(-1)[1])} (referencia ~15:30)`);
ok(Math.abs(se.vidrio.at(-1)[1] - (10 * 60 + 10)) <= 3, `SE, 21 dic, vidrio del piso 2: hasta ${hh(se.vidrio.at(-1)[1])} (referencia 10:10)`);

ok(tramos(() => false).length === 0, 'sin sol: lista vacía');
ok(JSON.stringify(tramos((m) => (m >= 10 && m < 20) || m >= 1430)) === '[[10,20],[1430,1440]]', 'varios tramos, el último hasta el fin del día');
ok(!solEnVidrio(posicionSol({ ...dic, h: 22 }), 'se'), 'de noche no hay sol en el vidrio');
console.log(mal ? `\n${mal} comprobaciones fallaron` : '\ntodo bien'); process.exit(mal ? 1 : 0);
