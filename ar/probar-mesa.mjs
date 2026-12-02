// Prueba del edificio sobre la mesa (WebXR, sin tarjeta) sin celular: Chromium como teléfono de 390 × 844 con un WebXR
// falso (ar/probar-mesa.mjs crea navigator.xr, la sesión, el hit-test contra una mesa plana a y = 0 y una capa que dibuja
// en el lienzo de la página). No prueba el rastreo real de ARCore ni la cámara: eso solo se ve en el teléfono. Sí prueba
// el flujo (norte, anillo, toque, mover, salir), que el sol caiga desde el norte real con el azimut y la altura de sol.js
// (por un camino que no usa vectorSol), la escala 1:200 / 1:100 / 1:320, la persona, la lente, los errores y el inicio
// según el aparato (Android con WebXR, iPhone con Quick Look, computador sin AR), y el modo sin cámara a 390 px en
// Chromium y WebKit con la lente Sol (que el edificio no quede detrás del panel).
// Uso: node ar/probar-mesa.mjs [--capturas=carpeta]
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';
import { servir } from './generar-tarjeta.mjs';
import { posicionSol } from './sol.js';

const raiz = path.join(path.dirname(fileURLToPath(import.meta.url)), '..');
const pw = createRequire(path.join(raiz, 'fuente', 'package.json'))('playwright');
const arg = k => process.argv.find(a => a.startsWith(`--${k}=`))?.slice(k.length + 3);
const capturas = arg('capturas'); if (capturas) fs.mkdirSync(capturas, { recursive: true });
const foto = async (p, n) => { if (capturas) await p.screenshot({ path: path.join(capturas, n) }); };
let ok = true;
const res = (pasa, txt) => { console.log(`${pasa ? '✓' : '✗'} ${txt}`); if (!pasa) ok = false; };
const espera = ms => new Promise(r => setTimeout(r, ms));
const rad = Math.PI / 180;
const UA_ANDROID = 'Mozilla/5.0 (Linux; Android 15; SM-S936B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36';
const TELEFONO = { viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true, userAgent: UA_ANDROID };

// ---------- el WebXR falso, dentro de la página ----------
function xrFalso() {
  const d = Math.PI / 180;
  const F = window.__xrFalso = { cam: { x: 0, y: 0.45, z: 0.45, yaw: 0, pitch: -45 }, mesa: true, soporta: true, negar: null, sesion: null, init: null };
  // cámara: posición y R = Ry(yaw) · Rx(pitch), en columnas (como WebXR)
  const matCam = () => {
    const { x, y, z, yaw, pitch } = F.cam, cy = Math.cos(yaw * d), sy = Math.sin(yaw * d), cp = Math.cos(pitch * d), sp = Math.sin(pitch * d);
    return new Float32Array([cy, 0, -sy, 0, sy * sp, cp, cy * sp, 0, sy * cp, -sp, cy * cp, 0, x, y, z, 1]);
  };
  const proy = () => {
    const a = innerWidth / innerHeight, f = 1 / Math.tan(30 * d), n = 0.02, l = 50;
    return new Float32Array([f / a, 0, 0, 0, 0, f, 0, 0, 0, 0, (l + n) / (n - l), -1, 0, 0, 2 * l * n / (n - l), 0]);
  };
  // la mesa: el plano y = 0; el rayo sale del centro de la cámara hacia adelante
  const hit = () => {
    if (!F.mesa) return null;
    const m = matCam(), fx = -m[8], fy = -m[9], fz = -m[10];
    if (fy > -0.05) return null;
    const t = -m[13] / fy;
    return { x: m[12] + fx * t, y: 0, z: m[14] + fz * t };
  };
  const frame = sesion => ({
    session: sesion,
    getViewerPose() { const m = matCam(); return { transform: { matrix: m }, views: [{ eye: 'none', projectionMatrix: proy(), transform: { matrix: m } }] }; },
    getHitTestResults() { const h = hit(); return h ? [{ getPose: () => ({ transform: { matrix: new Float32Array([1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, h.x, h.y, h.z, 1]) } }) }] : []; },
  });
  class Sesion extends EventTarget {
    constructor() { super(); this.renderState = { depthNear: 0.1, depthFar: 1000, baseLayer: null }; this.enabledFeatures = ['hit-test', 'dom-overlay'];
      this.environmentBlendMode = 'alpha-blend'; this.inputSources = []; this.visibilityState = 'visible'; this.domOverlayState = { type: 'screen' }; this._r = new Map(); this._n = 0; }
    updateRenderState(s) { Object.assign(this.renderState, s); }
    async requestReferenceSpace(tipo) { return { tipo }; }
    async requestHitTestSource() { return { cancel() {} }; }
    requestAnimationFrame(cb) { const id = ++this._n; this._r.set(id, requestAnimationFrame(t => { this._r.delete(id); if (!this._fin) cb(t, frame(this)); })); return id; }
    cancelAnimationFrame(id) { cancelAnimationFrame(this._r.get(id)); }
    async end() { if (this._fin) return; this._fin = true; this.dispatchEvent(new Event('end')); }
  }
  window.XRWebGLLayer = class {
    constructor(s, gl) { this._gl = gl; this.framebuffer = null; this.ignoreDepthValues = true; this.framebufferWidth = gl.drawingBufferWidth; this.framebufferHeight = gl.drawingBufferHeight; }
    getViewport() { return { x: 0, y: 0, width: this._gl.drawingBufferWidth, height: this._gl.drawingBufferHeight }; }
  };
  Object.defineProperty(window, 'XRWebGLBinding', { configurable: true, value: undefined });
  for (const C of [window.WebGL2RenderingContext, window.WebGLRenderingContext]) if (C) C.prototype.makeXRCompatible = async function () {};
  Object.defineProperty(navigator, 'xr', { configurable: true, value: {
    isSessionSupported: async m => F.soporta && m === 'immersive-ar',
    requestSession: async (m, init) => { if (F.negar) throw new DOMException('prueba', F.negar); F.init = init; return (F.sesion = new Sesion()); },
  } });
  F.tocar = () => { const e = new Event('select'); e.inputSource = {}; F.sesion.dispatchEvent(e); };
  // brújula: rumbo h de la cámara con el celular derecho (beta 90, gamma 0): alfa = 360 − h
  F.brujula = h => dispatchEvent(Object.assign(new Event('deviceorientationabsolute'), { alpha: (360 - h) % 360, beta: 90, gamma: 0, absolute: true }));
}

// ---------- utilidades de imagen (en el navegador, sin librerías) ----------
const png = async p => (await p.screenshot()).toString('base64');
async function difFrac(p, a, b) {
  return p.evaluate(async ([a, b]) => {
    const leer = async s => { const i = new Image(); i.src = 'data:image/png;base64,' + s; await i.decode();
      const g = document.createElement('canvas'); g.width = 195; g.height = 422; const x = g.getContext('2d'); x.drawImage(i, 0, 0, 195, 422); return x.getImageData(0, 0, 195, 422).data; };
    const [da, db] = await Promise.all([leer(a), leer(b)]); let n = 0;
    for (let i = 0; i < da.length; i += 4) if (Math.abs(da[i] - db[i]) + Math.abs(da[i + 1] - db[i + 1]) + Math.abs(da[i + 2] - db[i + 2]) > 24) n++;
    return n / (195 * 422);
  }, [a, b]);
}
async function fracColores(p, s, colores) {
  return p.evaluate(async ([s, cs]) => {
    const i = new Image(); i.src = 'data:image/png;base64,' + s; await i.decode();
    const g = document.createElement('canvas'); g.width = 195; g.height = 422; const x = g.getContext('2d'); x.drawImage(i, 0, 0, 195, 422);
    const d = x.getImageData(0, 0, 195, 422).data, rgb = cs.map(c => [1, 3, 5].map(k => parseInt(c.slice(k, k + 2), 16))); let n = 0;
    for (let j = 0; j < d.length; j += 4) if (rgb.some(c => Math.abs(d[j] - c[0]) + Math.abs(d[j + 1] - c[1]) + Math.abs(d[j + 2] - c[2]) < 40)) n++;
    return n / (195 * 422);
  }, [s, colores]);
}
const ponerHora = (p, m) => p.evaluate(m => { const r = document.getElementById('hora'); r.value = m; r.dispatchEvent(new Event('input')); }, m);
const est = p => p.evaluate(() => { const { medir, fechas, camara, centroEnPantalla, ...e } = window.__ar; return { ...e, medida: medir() }; });
const dentro = (p, sel) => p.evaluate(s => { const r = document.querySelector(s).getBoundingClientRect(); return { top: r.top, bottom: r.bottom, alto: innerHeight, visible: r.height > 0 && r.top >= 0 && r.bottom <= innerHeight }; }, sel);

const { srv, url } = await servir(raiz);
const errores = [];
const vigilar = (p, n, esperados = []) => {
  p.on('pageerror', e => errores.push(`${n}: ${e}`));
  p.on('console', m => { if (m.type() === 'error' && !esperados.some(x => m.text().includes(x))) errores.push(`${n}: ${m.text()}`); });
};
const nav = await pw.chromium.launch({ args: ['--use-angle=metal', '--ignore-gpu-blocklist'] });
try {
  // 1. inicio en Android con WebXR: «Poner en la mesa» a la vista sin bajar
  const ctx = await nav.newContext(TELEFONO);
  await ctx.addInitScript(xrFalso);
  await ctx.route('**/gc.zgo.at/**', r => r.abort());
  const p = await ctx.newPage(); vigilar(p, 'mesa', ['gc.zgo.at', 'ERR_FAILED']);
  await p.goto(`${url}/ar/`);
  await p.waitForFunction(() => window.__ar?.capacidad);
  let e = await est(p);
  const bE = await dentro(p, '#empezar'), txtE = await p.textContent('#empezar');
  const vis = async s => p.isVisible(s);
  res(e.capacidad === 'mesa' && txtE === 'Poner en la mesa' && bE.visible && await vis('#pasos-mesa') && !(await vis('#pasos-tarjeta')) && !(await vis('#b-quicklook')) && await vis('#extra-mesa'),
    `inicio en Android con WebXR: «${txtE}» de ${bE.top.toFixed(0)} a ${bE.bottom.toFixed(0)} px (pantalla de ${bE.alto}: se ve sin bajar), pasos de la mesa y enlace a la tarjeta`);
  await foto(p, 'mesa-inicio.png');

  // 2. empezar: sesión con hit-test y la capa; paso del norte
  await p.click('#empezar');
  await p.waitForFunction(() => window.__ar.fase === 'norte' || window.__ar.fase === 'error', null, { timeout: 30000 });
  const init = await p.evaluate(() => ({ req: window.__xrFalso.init?.requiredFeatures, opt: window.__xrFalso.init?.optionalFeatures, raiz: window.__xrFalso.init?.domOverlay?.root?.id }));
  const tN0 = await p.textContent('#norte-txt');
  res(init.req?.includes('hit-test') && init.opt?.includes('dom-overlay') && init.raiz === 'capa' && await vis('#paso-norte') && !(await vis('#inicio')) && tN0.startsWith('Apunta la cámara hacia el norte'),
    `la sesión pide hit-test y la capa #${init.raiz}; paso del norte a la vista, sin brújula: «${tN0.slice(0, 40)}…»`);
  await p.waitForFunction(() => window.__ar.medir().modelo, null, { timeout: 30000 });

  // 3. con brújula: la cámara gira 20° a la izquierda (yaw) y la brújula dice 30°: el norte queda 30° a la izquierda de la cámara
  const YAW = 20, H = 30;
  await p.evaluate(([y, h]) => { window.__xrFalso.cam.yaw = y; window.__xrFalso.brujula(h); }, [YAW, H]);
  await espera(100);
  const tN1 = await p.textContent('#norte-txt');
  res(tN1.includes('apunta a 30°'), `con la brújula: «${tN1.slice(0, 70)}…»`);
  await foto(p, 'mesa-norte.png');
  await p.evaluate(h => window.__xrFalso.brujula(h), H);
  await p.click('#b-norte-ok');
  await p.waitForFunction(() => window.__ar.mesa?.hit, null, { timeout: 10000 }).catch(() => {});
  e = await est(p);
  const avisoT = await p.textContent('#aviso-txt');
  res(e.fase === 'poner' && e.mesa?.hit && e.mesa.norte === 'brujula' && avisoT.startsWith('Toca la pantalla'), `norte fijado con la brújula; la mesa aparece y el aviso dice «${avisoT}»`);
  await foto(p, 'mesa-anillo.png');

  // 4. tocar: el edificio queda sobre el punto de la mesa
  await p.evaluate(() => window.__xrFalso.tocar());
  await espera(300);
  e = await est(p);
  const hitP = await p.evaluate(() => { const m = window.__xrFalso; const c = m.cam, d = Math.PI / 180; const fx = -Math.sin(c.yaw * d) * Math.cos(c.pitch * d), fy = Math.sin(c.pitch * d), fz = -Math.cos(c.yaw * d) * Math.cos(c.pitch * d); const t = -c.y / fy; return [c.x + fx * t, 0, c.z + fz * t]; });
  const dC = Math.hypot(e.medida.centroReal[0] - hitP[0], e.medida.centroReal[2] - hitP[2]) * 1000;
  res(e.fase === 'mesa' && await vis('#panel') && !(await vis('#aviso')) && dC < 10, `toque: el edificio queda sobre la mesa, su centro a ${dC.toFixed(1)} mm del punto tocado (meta < 10 mm); panel a la vista`);

  // 5. el sol, desde el norte real: el norte está 30° a la izquierda (antihorario visto desde arriba) de la cámara
  const phiN = (90 + YAW + H) * rad;                       // ángulo antihorario desde +x: adelante (−z) es 90°, la cámara giró YAW
  const nR = [Math.cos(phiN), -Math.sin(phiN)], eR = [-nR[1], nR[0]];   // norte y este en (x, z) del mundo real
  const hoy = new Date(Date.now() - 5 * 3600e3), F0 = { y: hoy.getUTCFullYear(), m: hoy.getUTCMonth() + 1, d: hoy.getUTCDate() };
  let peor = 0;
  for (const min of [7 * 60, 12 * 60, 16 * 60 + 30]) {
    await ponerHora(p, min);
    const s = (await est(p)).medida.solReal, r = posicionSol({ ...F0, h: 0, min });
    const ca = Math.cos(r.alt * rad), esp = [ca * (nR[0] * Math.cos(r.az * rad) + eR[0] * Math.sin(r.az * rad)), Math.sin(r.alt * rad), ca * (nR[1] * Math.cos(r.az * rad) + eR[1] * Math.sin(r.az * rad))];
    peor = Math.max(peor, Math.acos(Math.min(1, s[0] * esp[0] + s[1] * esp[1] + s[2] * esp[2])) / rad);
  }
  res(peor < 0.1, `el sol sobre la mesa sale del norte real con el azimut y la altura de sol.js: difiere ${peor.toFixed(3)}° como máximo (7:00, 12:00 y 16:30)`);

  // 6. escala: 1:200, 1:100, 1:320 y vuelta
  e = await est(p);
  // la altura: el giro del norte cambia la caja en planta, no la altura
  const k200 = e.medida.modeloReal[1] / e.medida.modelo[1];
  const notaOculta = !(await vis('#escala-nota'));
  await p.click('#b-escala'); await espera(100);
  e = await est(p);
  const k100 = e.medida.modeloReal[1] / e.medida.modelo[1], nota = await p.textContent('#escala-nota');
  await p.click('#b-escala'); await espera(100);
  const m320 = (await est(p)).medida, k320 = m320.modeloReal[1] / m320.modelo[1];
  await p.click('#b-escala'); await espera(100);
  e = await est(p);
  res(Math.abs(k200 * 200 - 1) < 1e-3 && Math.abs(k100 * 100 - 1) < 1e-3 && Math.abs(k320 * 320 - 1) < 1e-3 && e.escala === 200 && notaOculta && /^A 1:100 el edificio, sin la entrada, mide unos 49 por 26 cm sobre la mesa; con la entrada y el letrero ocupa unos 69 por 31 cm\. La persona mide 17,0 mm\.$/.test(nota),
    `escala en la mesa: 1:${num(1 / k200)}, 1:${num(1 / k100)} y 1:${num(1 / k320)}, y vuelve a 1:200; nota «${nota}»`);

  // 7. persona con su anillo
  await p.click('#b-persona'); await espera(200);
  e = await est(p);
  res(Math.abs(e.medida.persona - 1.7) < 0.01 && Math.abs(e.medida.personaReal * 1000 - 8.5) < 0.05, `persona: 1,70 m en la escena, ${(e.medida.personaReal * 1000).toFixed(2)} mm sobre la mesa a 1:200, con su anillo en el piso`);

  // 8. la hora mueve la sombra, y la frase dice qué mirar
  await ponerHora(p, 8 * 60); await espera(250); const a8 = await png(p);
  const f8 = await p.textContent('#frase');
  await ponerHora(p, 16 * 60); await espera(250); const a16 = await png(p);
  const r0 = await difFrac(p, a16, await png(p)), dh = await difFrac(p, a8, a16);
  await ponerHora(p, 12 * 60); const f12 = await p.textContent('#frase');
  await ponerHora(p, 1130); const fN = await p.textContent('#frase');
  res(dh > 0.004 && dh > 5 * r0 + 0.001, `la hora mueve la sombra: de 8:00 a 16:00 cambia ${(dh * 100).toFixed(2)} % de la pantalla (ruido ${(r0 * 100).toFixed(2)} %)`);
  res(f8 === 'Sombra de hoy a las 08:00. Mueve la hora y mira hacia dónde cae.' && /de altura y la sombra mide menos de un tercio|Mueve la hora y mira/.test(f12) && fN === 'A las 18:50 no hay sol. Mueve la hora.',
    `frase de qué mirar: «${f8}» · «${f12}» · «${fN}»`);
  await ponerHora(p, 9 * 60); await espera(250);
  await foto(p, 'mesa-persona-9h.png');

  // 9. lente Sol sobre la mesa: las paredes con sus franjas, el techo en gris
  const sinL = await png(p);
  await p.click('#b-sol'); await espera(300);
  const conL = await png(p);
  const TODAS = ['#22305e', '#8e2a3c', '#d2401c', '#ef8a1f', '#f8d23a'];
  const tS = await fracColores(p, sinL, TODAS), tC = await fracColores(p, conL, TODAS), gris = await fracColores(p, conL, ['#9a968c', '#8a8680', '#6f6c66']);
  const notaL = await p.textContent('#leyenda-nota');
  res(tC > 0.003 && tC > 3 * tS + 0.001 && notaL.includes('Inclina el celular'), `lente Sol en la mesa: colores de la lente ${(tS * 100).toFixed(2)} % → ${(tC * 100).toFixed(2)} % de la pantalla (techo gris ${(gris * 100).toFixed(1)} %); nota con «Inclina el celular»`);
  await foto(p, 'mesa-lente.png');
  await p.click('#b-sol'); await p.click('#b-persona');

  // 10. mover: vuelve a buscar la mesa y lo deja en otro punto, con el mismo norte
  const th0 = e.mesa.theta;
  await p.click('#b-mover');
  await p.evaluate(() => { window.__xrFalso.cam.x = 0.2; });
  await p.waitForFunction(() => window.__ar.fase === 'poner' && window.__ar.mesa?.hit && window.__ar.mesa.pos[0] > 0, null, { timeout: 5000 });
  await p.evaluate(() => window.__xrFalso.tocar()); await espera(200);
  e = await est(p);
  res(e.fase === 'mesa' && Math.abs(e.mesa.pos[0] - (hitP[0] + 0.2)) < 0.005 && e.mesa.theta === th0, `«Mover»: queda 20 cm más allá (x ${e.mesa.pos[0].toFixed(3)} m) con el mismo norte`);

  // 11. salir: vuelve al inicio, sin errores, y «Ver sin cámara» sigue andando
  await p.click('#b-salir'); await espera(300);
  e = await est(p);
  const xrOn = await p.evaluate(() => !!window.__xrFalso.sesion?._fin);
  res(e.modo === null && e.fase === 'inicio' && await vis('#inicio') && !(await vis('#panel')) && !(await vis('#b-salir')) && xrOn && e.escala === 320, `«Salir»: sesión terminada, de vuelta al inicio, escala de la tarjeta`);
  await p.click('#sin-camara');
  await p.waitForFunction(() => window.__ar.fase === 'sin-camara' || window.__ar.fase === 'error', null, { timeout: 30000 });
  e = await est(p);
  res(e.fase === 'sin-camara' && await vis('#b-visor') && !(await vis('#b-mover')), `después de la mesa, «Ver sin cámara» carga (fase «${e.fase}») con el botón del visor de vuelta`);
  await ctx.close();

  // 12. sin norte: la frase lo dice
  {
    const c = await nav.newContext(TELEFONO); await c.addInitScript(xrFalso); await c.route('**/gc.zgo.at/**', r => r.abort());
    const q = await c.newPage(); vigilar(q, 'sin norte', ['gc.zgo.at', 'ERR_FAILED']);
    await q.goto(`${url}/ar/`); await q.click('#empezar');
    await q.waitForFunction(() => window.__ar.fase === 'norte' && window.__ar.medir().modelo, null, { timeout: 30000 });
    await q.click('#b-norte-no');
    await q.waitForFunction(() => window.__ar.mesa?.hit, null, { timeout: 5000 });
    await q.evaluate(() => window.__xrFalso.tocar()); await espera(200);
    await ponerHora(q, 9 * 60);
    const f = await q.textContent('#frase'), m = (await est(q)).mesa;
    res(m.norte === null && f.endsWith('Sin norte fijado, la sombra puede no caer hacia el lado real.'), `«Seguir sin norte»: la frase avisa («…${f.slice(-52)}»)`);
    await c.close();
  }

  // 13. permiso negado: el mensaje queda a la vista y con el foco
  {
    const c = await nav.newContext(TELEFONO); await c.addInitScript(xrFalso); await c.route('**/gc.zgo.at/**', r => r.abort());
    const q = await c.newPage(); vigilar(q, 'permiso', ['gc.zgo.at', 'ERR_FAILED', 'prueba']);
    await q.goto(`${url}/ar/`); await q.waitForFunction(() => window.__ar?.capacidad);
    await q.evaluate(() => { window.__xrFalso.negar = 'NotAllowedError'; });
    await q.click('#empezar'); await espera(400);
    const d = await dentro(q, '#error'), foco = await q.evaluate(() => document.activeElement?.id), t = await q.textContent('#error'), b = await q.textContent('#empezar');
    res(d.visible && foco === 'error' && t.startsWith('El celular no dio permiso') && t.includes('Chrome') && b === 'Intentar de nuevo', `permiso negado: «${t.slice(0, 45)}…» de ${d.top.toFixed(0)} a ${d.bottom.toFixed(0)} px, con el foco; botón «${b}»`);
    await foto(q, 'mesa-permiso.png');
    await c.close();
  }

  // 14. computador sin WebXR: «Ver sin cámara» es lo principal
  {
    const c = await nav.newContext({ viewport: { width: 1280, height: 800 } }); await c.addInitScript(() => { Object.defineProperty(navigator, 'xr', { configurable: true, value: undefined }); });
    await c.route('**/gc.zgo.at/**', r => r.abort());
    const q = await c.newPage(); vigilar(q, 'computador', ['gc.zgo.at', 'ERR_FAILED']);
    await q.goto(`${url}/ar/`); await q.waitForFunction(() => window.__ar?.capacidad);
    const cap = await q.evaluate(() => window.__ar.capacidad), principal = await q.getAttribute('#sin-camara', 'class');
    res(cap === 'sin-ar' && principal?.includes('principal') && !(await q.isVisible('#empezar')) && !(await q.isVisible('#b-quicklook')), `computador sin WebXR: «Ver sin cámara» como botón principal`);
    await foto(q, 'computador-inicio.png');
    await c.close();
  }

  // 14b. Android sin WebXR de AR (sin ARCore): su propio texto, «Ver sin cámara» como principal
  {
    const c = await nav.newContext(TELEFONO); await c.addInitScript(xrFalso); await c.addInitScript(() => { window.__xrFalso.soporta = false; });
    await c.route('**/gc.zgo.at/**', r => r.abort());
    const q = await c.newPage(); vigilar(q, 'android sin xr', ['gc.zgo.at', 'ERR_FAILED']);
    await q.goto(`${url}/ar/`); await q.waitForFunction(() => window.__ar?.capacidad);
    const cap = await q.evaluate(() => window.__ar.capacidad), ent = await q.textContent('#entrada');
    res(cap === 'sin-ar' && ent.includes('ARCore') && !(await q.isVisible('#empezar')), `Android sin WebXR de AR: «${ent.slice(0, 60)}…»`);
    await c.close();
  }

  // 15. sin cámara a 390 px con la lente Sol, en Chromium y en WebKit: el edificio no queda detrás del panel
  for (const motor of ['chromium', 'webkit']) {
    const b = motor === 'webkit' ? await pw.webkit.launch() : nav;
    const c = await b.newContext(motor === 'webkit' ? { ...pw.devices['iPhone 13'], viewport: { width: 390, height: 664 } } : TELEFONO);
    await c.route('**/gc.zgo.at/**', r => r.abort());
    const q = await c.newPage(); vigilar(q, `sin cámara ${motor}`, ['gc.zgo.at', 'ERR_FAILED', 'Failed to load resource']);
    await q.goto(`${url}/ar/`); await q.waitForFunction(() => window.__ar?.capacidad);
    const cap = await q.evaluate(() => window.__ar.capacidad);
    if (motor === 'webkit') {
      const d = await dentro(q, '#b-quicklook'), ent = await q.textContent('#entrada');
      res(cap === 'quicklook' && d.visible && ent.includes('usa su propia luz y no la del sol') && !(await q.isVisible('#empezar')),
        `WebKit como iPhone: «Ponerlo en la mesa con Quick Look» de ${d.top.toFixed(0)} a ${d.bottom.toFixed(0)} px (pantalla de ${d.alto}), con el aviso de la luz`);
      await foto(q, 'iphone-inicio.png');
    }
    await q.click('#sin-camara');
    await q.waitForFunction(() => window.__ar.fase === 'sin-camara' || window.__ar.fase === 'error', null, { timeout: 60000 });
    await ponerHora(q, 9 * 60);
    await q.click('#b-sol'); await espera(1200);
    const r = await q.evaluate(() => ({ c: window.__ar.centroEnPantalla(), top: document.getElementById('panel').getBoundingClientRect().top, abajo: window.__ar.vista.abajo, W: innerWidth }));
    res(r.abajo && r.c[1] < r.top - 20 && r.c[0] > 0 && r.c[0] < r.W, `sin cámara en ${motor} a 390 px con la lente Sol: el centro del edificio en (${r.c[0].toFixed(0)}, ${r.c[1].toFixed(0)}), sobre el panel que empieza en ${r.top.toFixed(0)}`);
    await foto(q, `sin-camara-lente-${motor}.png`);
    await c.close();
    if (motor === 'webkit') await b.close();
  }
} finally { await nav.close(); srv.close(); }
function num(v) { return Math.round(v); }
res(errores.length === 0, `sin errores en la consola${errores.length ? ':\n   ' + errores.slice(0, 6).join('\n   ') : ''}`);
console.log(ok ? 'MESA: todo pasa' : 'MESA: HAY FALLAS, no seguir');
process.exit(ok ? 0 : 1);
