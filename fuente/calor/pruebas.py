# Pruebas del cálculo de calor/ con respuestas conocidas. Se corren con: python3 fuente/calor/pruebas.py
import csv, os, sys
import numpy as np
import calor as K

malas = 0
def prueba(nombre, valor, espera, tol, u=''):
    global malas; ok = abs(valor - espera) <= tol; malas += not ok
    print(f"{'bien ' if ok else 'FALLA'}  {nombre}: {valor:.4g}{u}, se esperaba {espera:.4g} ± {tol:g}")
g = np.radians; uno = lambda t, *a: float(K.al_sol(np.array([t]), *a)[0])

# 1. Sombra del alero sobre el sol directo
prueba('sin alero llega todo', uno(5., 0, 1, None, 1), 1, 0)
prueba('alero sin vuelo no tapa', uno(5., 0, 1, 1, 0), 1, 0)
prueba('perfil 45°, vuelo 1 m, franja de 2 m bajo el borde: tapa la mitad', uno(1., 0, 2, 2, 1), .5, 1e-12)
prueba('sol al ras del horizonte: llega todo', uno(0., 0, 1, 1, 9), 1, 0)
prueba('lo que queda por encima del borde está a la sombra', uno(0., 0, 2, 1, 1), .5, 1e-12)
al = K.aleros(); p2 = (*K.E['vidrio']['P2'], al['P2']['H'], al['P2']['vidrio'])
corte = np.degrees(np.arctan((p2[2] - p2[0]) / p2[3])); prueba('perfil que deja a la sombra todo el vidrio del 2.º piso (el visor da 45,5°)', corte, 45.5, .05, '°')
prueba('medio grado por encima de ese corte no llega sol', uno(np.tan(g(corte + .5)), *p2), 0, 0)
prueba('perfil bajo el que llega a todo el vidrio (el visor da unos 9°)', np.degrees(np.arctan((p2[2] - p2[1]) / p2[3])), 9, .2, '°')

# 2. Cielo que tapa el alero
prueba('cielo sin alero', K.ve_cielo(0, 1, None, 1), 1, 0)
prueba('punto a 1 m del borde con vuelo de 1 m: sen 45°', K.ve_cielo(0, 1e-6, 1, 1), np.sqrt(.5), 1e-5)
prueba('por encima del borde no hay cielo', K.ve_cielo(2, 3, 1, 1), 0, 0)
rng = np.random.default_rng(1); n = 2_000_000; z0, z1, H, P = p2                    # el vidrio del 2.º piso, con rayos al azar contra un alero de 400 m
r, f = np.sqrt(rng.random(n)), rng.random(n) * 2 * np.pi; dx, dz, dn = r * np.cos(f), r * np.sin(f), np.sqrt(1 - r * r); z = rng.uniform(z0, z1, n)
sube = dz > 0; t = np.where(sube, (H - z) / np.where(sube, dz, 1), 0); tapa = sube & (t * dn < P) & (np.abs(t * dx) < 200)
prueba('fórmula del cielo contra 2 millones de rayos', K.ve_cielo(*p2), float((sube & ~tapa).sum() / sube.sum()), .001)
prueba('la cara de abajo del alero ocupa lo que le quita al cielo (rayos)', .5 * (1 - K.ve_cielo(*p2)), float(tapa.mean()), .001)

# 3. Sol y clima
d = np.array([[float(x) for x in q[1:]] for q in csv.reader(l for l in open(os.path.join(K.RAIZ, 'fuente/spa_referencia.csv')) if l.startswith('pos'))])
s, az = K.sol(d[:, 0] / 86400000 + 2440587.5); a = np.degrees(np.arcsin(s))
d = d[a > 5]; az = az[a > 5]; a = a[a > 5]; a = a + 1.02 / 60 / np.tan(g(a + 10.3 / (a + 5.11))) * 283 / 300      # SPA trae la refracción (Saemundsson); calor.py no la usa
prueba(f'altura del sol contra SPA de NREL, peor de {len(d)} posiciones a más de 5°', float(np.abs(a - d[:, 1]).max()), 0, .05, '°')
v = np.radians(np.stack([a, d[:, 1]])); ang = np.degrees(np.arccos(np.clip(np.sin(v[0]) * np.sin(v[1]) + np.cos(v[0]) * np.cos(v[1]) * np.cos(g(az - d[:, 2])), -1, 1)))
prueba('dirección del sol contra SPA, peor separación', float(ang.max()), 0, .05, '°')
F = K.preparar(); T = F['C']['T']
prueba('horas al año a más de 30 °C con el ajuste a Albrook (el repo publica 1.310)', float((T > 30).sum() / 25), 1310, 2)
i = int(T.argmax()); prueba('hora más calurosa (el repo publica 35,6 °C el 27/03/2010 a las 14)', float(T[i]), 35.6, .06, ' °C'); assert str(F['C']['dia'][i]) == '2010-03-27T14'

# 4. El cálculo completo
_, _, err = K.reproduce(F)
prueba('página anterior con un alero, error medio', 100 * float(np.abs(err).mean()), 0, .5, ' %'); prueba('página anterior, error máximo', 100 * float(np.abs(err).max()), 0, 2, ' %')
nada = {p: dict(H=None, vidrio=None, muro=None) for p in K.PISOS}; q0, q3 = K.llega(F, nada, K.S0), K.llega(F, al, K.S0)
prueba('sin alero todos los pisos reciben lo mismo por m²', max(float(np.abs(q0['PB', f][k] - q0['P3', f][k]).max()) for f in K.FACHADAS for k in (0, 1)), 0, 1e-9)
prueba('horas en que el alero sube lo que llega', sum(int((q3[k][j] > q0[k][j] + 1e-9).sum()) for k in q0 for j in (0, 1)), 0, 0)
lejos = {p: dict(H=1e6, vidrio=1.75, muro=1.65) for p in K.PISOS}; ql = K.llega(F, lejos, K.S0)
prueba('un alero altísimo no tapa nada', max(float(np.abs(ql[k][j] - q0[k][j]).max()) for k in q0 for j in (0, 1)), 0, 1e-3, ' W/m²')
negro = K.llega(F, {p: dict(H=-1., vidrio=1.75, muro=1.65) for p in K.PISOS}, K.S0)
prueba('alero por debajo del vidrio: solo quedan el suelo y su reflejo', float(np.abs(negro['P2', 'SE'][0] - .5 * .2 * 1.3 * F['tGHI']).max()), 0, 1e-9, ' W/m²')
x = np.zeros((12, 24)); x[:, 9] = 1; y = K.retraso(x, 3.); prueba('el retraso conserva el calor del día', float(y.sum(1).max()), 1, 1e-12); prueba('y empieza a la hora en que llega', int(y[0].argmax()), 9, 0)
R = K.salones(F, q3, K.S0); prueba('salones sin fachada y sin techo encima: cero', float(max(np.abs(R[i]).max() for i, e in enumerate(K.E['espacios']) if not e['fachadas'] and e['piso'] != 'P3')), 0, 0)

# 5. Los valores escritos en el texto de la página son los de entradas.json
html = open(K.PAGINA, encoding='utf8').read(); co = lambda x, d=1: f'{x:.{d}f}'.replace('.', ','); S, a = K.S0, K.E['aleros']; h = [co(x, 2) for x in a['sobre_suelo'].values()]
for t in (f'{h[0]}, {h[1]} y {h[2]} m sobre el suelo', f"vuelo de los aleros, {co(a['vuelo'], 2)} m", f"el {100 * S['g_vidrio']:.0f} % del sol y adentro hay {S['T_interior']:.0f} °C", f"{co(S['U_vidrio'])} W por m² de vidrio, {co(S['U_muro'])} de muro y {co(S['U_techo'])} de techo",
          f"devuelve el {100 * S['reflejo_sofito']:.0f} % de la luz", f"{K.E['grupos']['combinaciones']:,} veces".replace(',', '.')): prueba(f'la página dice «{t}»', html.count(t), 1, 0)
sys.exit(print(f'\n{malas} pruebas fallan') or 1 if malas else print('\nTodas bien') or 0)
