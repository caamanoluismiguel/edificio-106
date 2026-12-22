// Corte del alero con el sol, y las horas de sol de cada fachada en un día. Es geometría: la posición del sol (sol.js) y el corte
// del piso 2 leído en el modelo 3D. No cuenta nubes, árboles ni edificios vecinos, y ninguna medida está tomada en sitio.
// Alturas del modelo: alero (su cara de abajo) a 3,74 y 7,40 m; vidrio del piso 2 de 5,62 a 7,12 m, 10 cm hacia adentro del
// muro. Con el alero del modelo, 1,65 m, todo el vidrio queda al sol por debajo de ~9° de perfil y a la sombra por encima de ~45°.
import { posicionSol, incidencia, FACHADAS } from './sol.js';

const rad = Math.PI / 180;

export const CORTE = { alero: 7.4, losa: 3.74, esp: 0.2, vidAbajo: 5.62, vidArriba: 7.12, rehundido: 0.1, muro: 0.3 };   // muro: grueso de los paños entre ventanas en el modelo (solo dibuja)
export const ALERO_MODELO = 1.65;
/** Coseno de incidencia desde el que el visor cuenta que el sol da en un muro (más rasante no se nota). */
export const INC_MIN = 0.02;

/** Ángulo de perfil (grados) del sol sobre una fachada de rumbo dado, o null si está detrás o bajo el horizonte. */
export function perfil(alt, az, rumbo) {
  const c = Math.cos((az - rumbo) * rad);
  if (alt <= 0 || c <= 0.01) return null;
  return Math.atan(Math.tan(alt * rad) / c) / rad;
}

/** El corte del piso 2 con el sol p: { alt, az }, alero de L metros y faldón de F. k: 'se', 'no', 'ne' o 'so'. */
export function estadoCorte(p, L, k, F = 0) {
  const C = CORTE, pf = perfil(p.alt, p.az, FACHADAS['fachada-' + k].rumbo);
  if (pf == null) return { pf, motivo: p.alt <= 0 ? 'noche' : 'detras' };
  const t = Math.tan(pf * Math.PI / 180);
  const dw = F + L * t, dg = F + (L + C.rehundido) * t;           // cuánto baja la sombra en el muro y en el vidrio (el rayo roza el borde del faldón)
  const alto = C.vidArriba - C.vidAbajo, sup = C.alero - C.vidArriba;
  const frac = Math.min(1, Math.max(0, (dg - sup) / alto));       // parte del vidrio (desde arriba) a la sombra
  const vidrio = frac >= 0.97 ? 'sombra' : frac >= 0.75 ? 'casiSombra' : frac > 0.25 ? 'medias' : frac > 0.03 ? 'casiSol' : 'sol';
  return { pf, t, dw, dg, frac, vidrio, hSombra: C.alero - dw, pisoEntero: C.alero - dw <= C.losa + C.esp };
}

/** ¿Da el sol en el muro de la fachada k, como si no tuviera alero? */
export const solEnMuro = (p, k) => incidencia(p.alt, p.az, FACHADAS['fachada-' + k].rumbo) > INC_MIN;
/** ¿Le llega sol al vidrio del piso 2, aunque sea a una parte, con el alero del modelo? */
export function solEnVidrio(p, k) {
  if (!solEnMuro(p, k)) return false;
  const E = estadoCorte(p, ALERO_MODELO, k);
  return E.pf != null && E.frac < 1;                              // sombra completa: el mismo borde que la curva llena de la carta solar
}

/** Tramos [desde, hasta) en minutos del día en que `cumple` es verdad, minuto a minuto. Vacío si nunca. */
export function tramos(cumple) {
  const out = []; let a = null;
  for (let m = 0; m <= 1440; m++) {
    const si = m < 1440 && cumple(m);
    if (si && a === null) a = m; else if (!si && a !== null) { out.push([a, m]); a = null; }
  }
  return out;
}

/** Horas de sol de la fachada k en la fecha f { y, m, d }: { muro, vidrio }, cada una una lista de tramos en minutos. */
export function horasDeSol(f, k) {
  const sol = Array.from({ length: 1440 }, (_, min) => posicionSol({ ...f, h: 0, min }));
  return { muro: tramos((m) => solEnMuro(sol[m], k)), vidrio: tramos((m) => solEnVidrio(sol[m], k)) };
}
