# Calor que entra de afuera a cada salón del 106. Es la única vía para rehacer los datos de calor/index.html.
#
#   python3 fuente/calor/calor.py               reproduce la página anterior (un alero), calcula con los tres y muestra el antes y el después
#   python3 fuente/calor/calor.py --escribir    además rehace los grupos (menos de un minuto) y escribe el bloque de datos de calor/index.html
#   python3 fuente/calor/calor.py --comprobar   rehace todo y falla si la página tiene otros datos
#
# Lee datos/clima_horario.bin.gz, datos/ajuste_albrook.json y entradas.json. Solo necesita numpy.
#
# Qué calcula, por salón, mes y hora (W, promedio de 2001 a 2025):
#   ventanas  g · área · sol que llega al vidrio
#   muros     U · área · absortancia · sol que llega al muro / h exterior, repartido en el tiempo con una exponencial
#   techo     lo mismo con el sol del techo, más la diferencia de temperatura con adentro (solo 3.er piso)
#   aire      (U · área de vidrio + U · área de muro) · (temperatura de afuera − la de adentro). No es aire que entra.
# No cuenta humedad, aire que se cuela, gente, luces ni equipos.
#
# El alero: franja horizontal larga a la altura H, que vuela P desde la superficie. Para un punto a la altura z:
#   sol directo   llega si z < H − P · tan(perfil), con tan(perfil) = sen(altura del sol) / cos(incidencia)
#   cielo         sen(β) / 2 del hemisferio, con tan(β) = (H − z) / P; sin alero sería 1/2
#   cara de abajo ocupa lo que le quita al cielo, (1 − sen β) / 2, y devuelve reflejo_sofito · albedo · radiación global
#   suelo         1/2, igual con o sin alero
import argparse, gzip, json, os, re, sys
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__)); RAIZ = os.path.join(AQUI, '..', '..'); PAGINA = os.path.join(RAIZ, 'calor', 'index.html')
E = json.load(open(os.path.join(AQUI, 'entradas.json'), encoding='utf8'))
FACHADAS = ('SE', 'NO', 'NE', 'SO'); PISOS = ('PB', 'P2', 'P3'); PARTES = ('ventanas', 'muros', 'techo', 'aire')
S0 = {k: v['valor'] for k, v in E['supuestos'].items()}
A, B = E['jornada']; RAD = np.pi / 180


# ---------- clima ----------
def leer_clima():
    b = gzip.decompress(open(os.path.join(RAIZ, 'datos/clima_horario.bin.gz'), 'rb').read()); assert b[:4] == b'C107'
    n = int(np.frombuffer(b[4:8], '<u4')[0]); C = {}; o = 8
    for k in ('nubes', 'lluvia', 'temp', 'hum', 'dni', 'dif', 'viento', 'dir'):
        t = np.dtype('<u2' if k == 'lluvia' else 'u1'); C[k] = np.frombuffer(b[o:o + n * t.itemsize], t).astype(float); o += n * t.itemsize
    assert o == len(b)
    C['temp'] = C['temp'] / 6 + 10; C['dni'] *= 4; C['dif'] *= 4; C['dir'] *= 2
    dia = np.datetime64('2001-01-01T00', 'h') + np.arange(n)
    C.update(n=n, dia=dia, mes=dia.astype('M8[M]').astype(int) % 12, hora=np.arange(n) % 24, anio=dia.astype('M8[Y]').astype(int) + 1970)
    # el ajuste a Albrook que ya usa el visor (fuente/src/ajuste.js)
    aj = json.load(open(os.path.join(RAIZ, 'datos/ajuste_albrook.json')))
    ruido = ((np.arange(n, dtype=np.uint64) * np.uint64(2654435761)) % np.uint64(2**32)).astype(float) / 2**32
    x = C['temp'] + (ruido - .5) / 6; T = np.empty(n)
    for m in range(12):
        for h in range(24):
            s = (C['mes'] == m) & (C['hora'] == h); qe, qs = (np.array(q) for q in aj['temperatura']['tabla'][m][h][:2]); v = x[s]
            T[s] = np.where(v <= qe[0], v + qs[0] - qe[0], np.where(v >= qe[-1], v + qs[-1] - qe[-1], np.interp(v, qe, qs)))
    ps = lambda t: 610.94 * np.exp(17.625 * t / (t + 243.04))
    pv = C['hum'] / 100 * ps(x); w = np.maximum(.1, 622 * pv / (101325 - pv) - np.array(aj['humedad']['sesgo'])[C['mes']])
    C['T'] = T; C['HR'] = np.minimum(100, 100 * w * 101325 / (622 + w) / ps(T))
    return C


def sol(jd):
    """NOAA/Meeus, como fuente/src/sol.js, sin refracción. jd: día juliano en UTC. Devuelve seno de la altura y azimut en grados."""
    la, lo = E['sitio']['lat'] * RAD, E['sitio']['lon']
    T = (jd - 2451545) / 36525; L = (280.46646 + T * (36000.76983 + T * .0003032)) % 360; g = (357.52911 + T * (35999.05029 - .0001537 * T)) * RAD
    e = .016708634 - T * .000042037
    c = np.sin(g) * (1.914602 - T * .004817) + np.sin(2 * g) * (.019993 - .000101 * T) + np.sin(3 * g) * .000289
    om = (125.04 - 1934.136 * T) * RAD; lam = (L + c - .00569 - .00478 * np.sin(om)) * RAD
    ob = (23.4392911 - .0130042 * T + .00256 * np.cos(om)) * RAD; dec = np.arcsin(np.sin(ob) * np.sin(lam)); y = np.tan(ob / 2)**2; l = L * RAD
    eq = 4 / RAD * (y * np.sin(2 * l) - 2 * e * np.sin(g) + 4 * e * y * np.sin(g) * np.cos(2 * l) - .5 * y * y * np.sin(4 * l) - 1.25 * e * e * np.sin(2 * g))
    ha = ((((jd + .5) % 1) * 1440 + eq + 4 * lo) / 4 - 180) * RAD
    s = np.sin(la) * np.sin(dec) + np.cos(la) * np.cos(dec) * np.cos(ha)
    az = np.degrees(np.arctan2(np.sin(ha), np.cos(ha) * np.sin(la) - np.tan(dec) * np.cos(la))) + 180
    return np.clip(s, -1, 1), az % 360


def tabla(C, x):
    """Promedio por mes y hora: matriz de 12 × 24."""
    k = C['mes'] * 24 + C['hora']; return (np.bincount(k, x, 288) / np.bincount(k, minlength=288)).reshape(12, 24)


def preparar():
    """Las casillas de la página van de una hora a la siguiente: usan el dato de ERA5 que cierra la hora y el sol a la mitad."""
    C = leer_clima(); fin = lambda a: np.append(a[1:], a[-1])
    jd = 2451910.5 + (np.arange(C['n']) + .5 - E['sitio']['utc']) / 24                       # 2001-01-01 00:00 UTC = 2451910,5
    s, az = sol(jd); F = dict(C=C, sen=s, az=az, DNI=fin(C['dni']), DIF=fin(C['dif']), T=fin(C['T']), HR=fin(C['HR']))
    F['GHI'] = F['DNI'] * np.maximum(s, 0) + F['DIF']; F['nubes'], F['viento'], F['dir'] = (fin(C[k]) for k in ('nubes', 'viento', 'dir'))
    F['frente'] = {}
    for f in FACHADAS:
        ci = np.sqrt(1 - s * s) * np.cos((az - E['rumbos'][f]) * RAD); i = np.flatnonzero((s > 0) & (ci > 1e-6))      # solo horas con el sol de frente
        F['frente'][f] = dict(i=i, k=(C['mes'] * 24 + C['hora'])[i], ci=ci[i], tan=s[i] / ci[i], I=F['DNI'][i] * ci[i])
    F['cuenta'] = np.bincount(C['mes'] * 24 + C['hora'], minlength=288)
    F['tT'], F['tGHI'], F['tDIF'] = (tabla(C, F[k]) for k in ('T', 'GHI', 'DIF'))
    # la parte del cielo que se mueve con el sol (Hay y Davies), para la prueba de rangos
    a = np.clip(F['DNI'] / 1361, 0, 1); F['tDIFiso'] = tabla(C, F['DIF'] * (1 - a))
    for f in FACHADAS:
        q = F['frente'][f]; q['R'] = (F['DIF'] * a)[q['i']] * q['ci'] / np.maximum(s[q['i']], .05)
    return F


# ---------- alero ----------
def al_sol(tan, z0, z1, H, P):
    """Parte de la franja z0–z1 que recibe sol directo bajo un alero a la altura H que vuela P. H=None: sin alero."""
    return np.ones_like(tan) if H is None else np.clip((H - P * tan - z0) / (z1 - z0), 0, 1)


def ve_cielo(z0, z1, H, P):
    """Cielo que ve la franja con alero, entre el que vería sin él (promedio exacto de sen β). Por encima del borde no ve cielo."""
    if H is None: return 1.
    a, b = max(H - z1, 0), max(H - z0, 0); return float((np.hypot(b, P) - np.hypot(a, P)) / (z1 - z0))


def aleros(vuelo=None, dz=0.):
    """Los tres del visor, contados desde el piso de planta baja. El vidrio va rehundido: para él el alero vuela 10 cm más."""
    a = E['aleros']; v = a['vuelo'] if vuelo is None else vuelo; pb = E['piso_pb_sobre_suelo']['valor']
    return {p: dict(H=a['sobre_suelo'][p] - pb + dz, muro=v, vidrio=v + a['rehundido_vidrio']) for p in PISOS}


UNO = {p: dict(H=E['alero_publicado']['canto_sobre_pb'], vidrio=E['alero_publicado']['vuelo_desde_vidrio'], muro=None) for p in PISOS}


def llega(F, al, S, cielo=True):
    """Sol en el vidrio y en el muro de cada piso y fachada: (12 × 24, 12 × 24) W/m². cielo=False deja el cielo entero, como la página anterior."""
    r = {}; med = lambda k, x: (np.bincount(k, x, 288) / F['cuenta']).reshape(12, 24); c = S['parte_resplandor']
    for p in PISOS:
        z = E['piso_nivel'][p]
        for f in FACHADAS:
            q = F['frente'][f]; par = []
            for (z0, z1), P in ((E['vidrio'][p], al[p]['vidrio']), ((z, z + S['altura_muro']), al[p]['muro'])):
                H = al[p]['H'] if P is not None else None
                v = ve_cielo(z0, z1, H, P) if cielo else 1.
                x = med(q['k'], (q['I'] + c * q['R']) * al_sol(q['tan'], z0, z1, H, P))
                x = x + .5 * v * ((1 - c) * F['tDIF'] + c * F['tDIFiso']) + .5 * S['albedo_suelo'] * F['tGHI']
                par.append(x + .5 * (1 - v) * S['reflejo_sofito'] * S['albedo_suelo'] * F['tGHI'])
            r[p, f] = par
    return r


# ---------- salones ----------
def retraso(x, tau):
    """Reparte el calor en las horas siguientes con una exponencial; el día típico se repite."""
    j = np.arange(96); w = np.exp(-j / tau); w /= w.sum(); k = np.bincount(j % 24, w, 24)
    return np.real(np.fft.ifft(np.fft.fft(x, axis=-1) * np.fft.fft(k), axis=-1))


def salones(F, q, S, escala=None):
    """W por parte, para todos los espacios: arreglo [espacio, parte, mes, hora]."""
    R = np.zeros((len(E['espacios']), 4, 12, 24)); dT = F['tT'] - S['T_interior']
    muro = {k: retraso(v[1], S['retraso_muros_h']) for k, v in q.items()}
    techo = S['U_techo'] * retraso(S['absortancia_techo'] * F['tGHI'] / S['h_exterior'] + dT, S['retraso_techo_h'])
    for i, e in enumerate(E['espacios']):
        p = e['piso']; vt = {f: a * (1 if escala is None else escala[i][FACHADAS.index(f)]) for f, a in e['ventanas'].items()}
        for f, a in vt.items(): R[i, 0] += S['g_vidrio'] * a * q[p, f][0]
        for f, m in e['fachadas'].items():
            am = max(0., m * S['altura_muro'] - vt.get(f, 0)); R[i, 1] += S['U_muro'] * am * S['absortancia_muro'] / S['h_exterior'] * muro[p, f]
            R[i, 3] += (S['U_vidrio'] * vt.get(f, 0) + S['U_muro'] * am) * dT
        if p == 'P3': R[i, 2] = techo * e['area']
    return R


EN = [i for i, e in enumerate(E['espacios']) if e['enLista']]; AREA = np.array([e['area'] for e in E['espacios']])
jornada = lambda x: x[..., A:B].mean(-1)


def grupos(F, avance=False):
    """Prueba el orden con combinaciones al azar de los rangos de entradas.json. Letra por salón: a (más alto), m (medio), b (más bajo)."""
    G = E['grupos']; rng = np.random.default_rng(G['semilla']); N = G['combinaciones']; K = G['puestos']; n = len(EN)
    alto = np.zeros((2, n, 12, 26)); bajo = np.zeros_like(alto); a = E['aleros']                 # vistas: 24 horas, jornada del mes, jornada del año
    for c in range(N):
        S = {k: v['valor'] if not v['rango'] else float(np.exp(rng.uniform(*np.log(v['rango'])))) if v.get('reparto') else rng.uniform(*v['rango']) for k, v in E['supuestos'].items()}
        esc = rng.uniform(*E['supuestos']['escala_area_ventana']['rango'], (len(E['espacios']), 4))
        T = salones(F, llega(F, aleros(rng.uniform(*a['rango_vuelo']), rng.uniform(*a['rango_altura'])), S), S, esc).sum(1)[EN]
        J = jornada(T)[..., None]; V = np.concatenate([T, J, np.broadcast_to(J.mean(1, keepdims=True), J.shape)], -1)
        for u, X in enumerate((V, V / AREA[EN][:, None, None])):
            r = np.argsort(np.argsort(-X, 0, kind='stable'), 0); alto[u] += r < K; bajo[u] += r >= n - K
        if avance and c % 200 == 199: print(f'  {c + 1} de {N}', file=sys.stderr)
    L = np.where(alto >= G['confianza'] * N, 'a', np.where(bajo >= G['confianza'] * N, 'b', 'm')); t = lambda x: ''.join(x)
    g = {k: dict(hora=[[t(L[u, :, m, h]) for h in range(24)] for m in range(12)], jornada=[t(L[u, :, m, 24]) for m in range(12)], anual=t(L[u, :, 0, 25])) for u, k in enumerate(('kW', 'm2'))}
    return g, alto[:, :, 0, 25] / N, bajo[:, :, 0, 25] / N


# ---------- página ----------
def red(x, d=1): return [red(v, d) for v in x] if np.ndim(x) else round(float(x), d) + 0.


def datos(F, R, gr):
    C = F['C']; t = lambda x, d=0: red(tabla(C, x), d); u, w = np.sin(F['dir'] * RAD), np.cos(F['dir'] * RAD)
    U, W = tabla(C, u * F['viento']), tabla(C, w * F['viento'])
    jd = np.array([[(np.datetime64(f'2025-{m:02d}-15') - np.datetime64('2000-01-01')).astype(int) + 2451544.5 + (h + .5 - E['sitio']['utc']) / 24 for h in range(24)] for m in range(1, 13)])
    s, az = sol(jd); frente = lambda f: (F['viento'] >= E['umbral_viento_kmh']) & (np.abs((F['dir'] - E['rumbos'][f] + 180) % 360 - 180) <= 60)
    fach = lambda f: (np.bincount(F['frente'][f]['k'], F['frente'][f]['I'], 288) / F['cuenta']).reshape(12, 24) + .5 * F['tDIF'] + .5 * S0['albedo_suelo'] * F['tGHI']
    al = E['aleros']
    sup = {**{k: v for k, v in S0.items() if k not in ('escala_area_ventana', 'parte_resplandor')}, 'aleros_sobre_suelo': al['sobre_suelo'], 'alero_vuelo': al['vuelo'], 'vidrio_rehundido': al['rehundido_vidrio']}
    esp = []
    for i, e in enumerate(E['espacios']):
        x = R[i] / e['area']; j = jornada(x.sum(0))
        esp.append({**e, 'peorMes': int(np.argmax(j)), 'jornada': red(j), 'jornadaAnual': red(j.mean()), 'total': red(x.sum(0)), 'comp': {k: red(x[n]) for n, k in enumerate(PARTES)}})
    return dict(titulo='Edificio 106 · qué salones reciben más calor de afuera',
        fuente='Clima horario 2001–2025, reanálisis ERA5 vía Open-Meteo (CC BY 4.0; contiene información modificada del Servicio de Cambio Climático de Copernicus), celda 9,000° N 79,500° O, tal como lo empaca el repo público edificio-106 (datos/clima_horario.bin.gz). Temperatura ajustada a Albrook (MPMG) por cuantiles, con la tabla del repo (datos/ajuste_albrook.json, METAR de Iowa Environmental Mesonet, calibración 2017–2025). Sol: fórmula de la NOAA para 8,9993° N 79,5827° O. Lo escribe fuente/calor/calor.py.',
        clases=E['clases_kW'], clasesM2=E['clases_Wm2'], jornada=E['jornada'], umbralViento=E['umbral_viento_kmh'], rumbos={f: E['rumbos'][f] for f in FACHADAS}, supuestos=sup, horas=C['n'],
        grupos=gr, clima=dict(temp=t(F['T'], 1), hum=t(F['HR']), nubes=t(F['nubes']), dni=t(F['DNI']), difusa=t(F['DIF']), ghi=t(F['GHI']), viento=t(F['viento'], 1),
            vientoDe=red(np.degrees(np.arctan2(U, W)) % 360, 0), vientoVec=red(np.hypot(U, W)), barlovento={f: t(100. * frente(f)) for f in FACHADAS}, fachadas={f: red(fach(f), 0) for f in FACHADAS},
            sol=[[[round(float(np.degrees(np.arcsin(s[m, h]))), 1), round(float(az[m, h]), 1)] for h in range(24)] for m in range(12)]), espacios=esp)


BLOQUE = re.compile(r'(<script type="application/json" id="calor">)(.*?)(</script>)', re.S)


def reproduce(F):
    """La página anterior: un alero a 10,5 m que solo tapaba sol directo en el vidrio."""
    ref = json.load(open(os.path.join(AQUI, 'publicado-un-alero.json'), encoding='utf8'))['salones']; R = salones(F, llega(F, UNO, S0, cielo=False), S0)[EN]
    v = jornada(R.sum(1)).mean(1) / AREA[EN]; p = np.array([ref[E['espacios'][i]['codigo']]['jornadaAnual'] for i in EN]); return R, p, v / p - 1


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--escribir', action='store_true'); ap.add_argument('--comprobar', action='store_true'); o = ap.parse_args()
    F = preparar(); R1, pub, err = reproduce(F); q = llega(F, aleros(), S0); R = salones(F, q, S0); cod = [E['espacios'][i]['codigo'] for i in EN]; ar = AREA[EN]
    print(f'Página anterior, un alero: {len(EN)} salones, error medio {100 * np.abs(err).mean():.2f} %, máximo {100 * np.abs(err).max():.2f} % ({cod[int(np.abs(err).argmax())]})')
    solo = salones(F, llega(F, aleros(), S0, cielo=False), S0); kw = lambda X: jornada(X[EN].sum(1)).mean(1) / 1000
    a, d, n = pub * ar / 1000, kw(solo), kw(R); piso = np.array([E['espacios'][i]['piso'] for i in EN])
    print('\nPromedio del año, 7 a 18 h (kW)      antes   tapando solo sol directo   tapando también cielo')
    for p in PISOS + (None,):
        s = piso == p if p else piso != ''; print(f"  {p or 'los 29':8s} {s.sum():2d} salones            {a[s].sum():6.1f}   {d[s].sum():6.1f} ({100 * (d[s].sum() / a[s].sum() - 1):+.0f} %)              {n[s].sum():6.1f} ({100 * (n[s].sum() / a[s].sum() - 1):+.0f} %)")
    print('\nSalón    antes  ahora kW          antes  ahora W/m²')
    for i in np.argsort(-n): print(f'  {cod[i]:6s} {a[i]:5.2f}  {n[i]:5.2f} ({100 * (n[i] / a[i] - 1):+.0f} %)   {pub[i]:6.1f}  {n[i] * 1000 / ar[i]:6.1f}')
    if not (o.escribir or o.comprobar): return
    gr, pa, pb = grupos(F, True)
    for u, k in enumerate(('kW', 'm2')):
        print(f'\nGrupos del año por {k}:', {n_: [c for c, l in zip(cod, gr[k]['anual']) if l == x] for x, n_ in (('a', 'más alto'), ('m', 'medio'), ('b', 'más bajo'))})
        print('  al filo (80 a 97 %):', {c: f'{max(x, y):.0%}' for c, x, y in zip(cod, pa[u], pb[u]) if .8 <= max(x, y) < .97})
    D = json.dumps(datos(F, R, gr), ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c'); html = open(PAGINA, encoding='utf8').read(); assert len(BLOQUE.findall(html)) == 1
    if o.comprobar:
        ok = BLOQUE.search(html)[2] == D; print('\nLa página tiene estos mismos datos.' if ok else '\nLA PÁGINA TIENE OTROS DATOS: corre --escribir.'); sys.exit(0 if ok else 1)
    open(PAGINA, 'w', encoding='utf8').write(BLOQUE.sub(lambda m: m[1] + D + m[3], html)); print('\nEscrito calor/index.html')


if __name__ == '__main__': main()
