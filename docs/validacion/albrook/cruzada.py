# Prueba cruzada del ajuste de ERA5 al aeropuerto de Albrook con el método publicado (fuente/ajuste_albrook.py): 23 nudos,
# ERA5 y METAR desredondeados. El corte deja fuera años completos. Documento: ../albrook-cruzada.md
#
#   python3 docs/validacion/albrook/descargar.py <carpeta>            (los METAR, fuera del repo)
#   nice python3 docs/validacion/albrook/cruzada.py <carpeta>         (numpy y node; unos minutos; no escribe en datos/)
#
# Escribe resultado.json y resultado.txt en esta carpeta.
import csv, datetime as dt, glob, gzip, hashlib, json, os, shutil, subprocess, sys, tempfile
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__)); RAIZ = os.path.abspath(os.path.join(AQUI, '../../..'))
if len(sys.argv) < 2: sys.exit('uso: cruzada.py <carpeta con MPMG-AAAA.csv>')
METAR = os.path.abspath(sys.argv[1]); datos = lambda f: os.path.join(RAIZ, 'datos', f)
B_EVAL, B_CAL, SEM = 10000, 500, 106                                       # remuestreos de años y semilla
PUB = json.load(open(datos('ajuste_albrook.json'))); CONF = json.load(open(datos('confort.json'))); P = PUB['percentiles']
sal, txt = {}, []
def di(s=''): print(s, flush=True); txt.append(s)
def c(x, d=2, signo=False):                                                # coma decimal y punto de miles
    s = f'{x:+,.{d}f}' if signo else f'{x:,.{d}f}'
    if float(s.replace(',', '')) == 0: s = s.replace('-', '').replace('+', '')
    return s.replace(',', 'ª').replace('.', ',').replace('ª', '.').replace('-', '−')

# ---------- lectura: igual que fuente/ajuste_albrook.py ----------
b = gzip.decompress(open(datos('clima_horario.bin.gz'), 'rb').read()); assert b[:4] == b'C107'
n = int(np.frombuffer(b[4:8], np.uint32)[0]); C = {}; o = 8
for k in ['nubes', 'lluvia', 'temp', 'hum', 'dni', 'dif', 'viento', 'dir']:
    t = np.dtype('<u2' if k == 'lluvia' else np.uint8); C[k] = np.frombuffer(b[o:o + n * t.itemsize], t).astype(float); o += n * t.itemsize
ET, ERH = C['temp'] / 6 + 10, C['hum']
ETj = ET + (((np.arange(n, dtype=np.uint64) * np.uint64(2654435761)) % np.uint64(4294967296)).astype(float) / 4294967296.0 - 0.5) / 6
tl = np.datetime64('2001-01-01T00', 'h') + np.arange(n)
yr = tl.astype('datetime64[Y]').astype(int) + 1970; mo = tl.astype('datetime64[M]').astype(int) % 12 + 1; hr = np.arange(n) % 24
def w_de(t, rh=None, td=None, p=101325.):
    pv = 610.94 * np.exp(17.625 * td / (td + 243.04)) if td is not None else rh / 100 * 610.94 * np.exp(17.625 * t / (t + 243.04))
    return 622 * pv / (p - pv)
T = np.full(n, np.nan); Td = np.full(n, np.nan); U0 = dt.datetime(2001, 1, 1, 5)
arch = sorted(glob.glob(os.path.join(METAR, 'MPMG-*.csv'))); assert len(arch) == 25, f'se esperaban 25 archivos en {METAR}'
huella = hashlib.sha256()                                                  # de lo que se usa: hora, temperatura y rocío de rutina
for f in arch:
    for r in csv.DictReader(open(f)):
        v = r['valid']
        if v[14:16] != '00': continue
        huella.update(f"{v},{r['tmpf']},{r['dwpf']}\n".encode())
        i = int((dt.datetime.fromisoformat(v) - U0).total_seconds() // 3600)
        if 0 <= i < n:
            if r['tmpf'] != 'M': T[i] = round((float(r['tmpf']) - 32) * 5 / 9)
            if r['dwpf'] != 'M': Td[i] = round((float(r['dwpf']) - 32) * 5 / 9)
excl = int((T >= 37).sum()); T[T >= 37] = np.nan
Tdes = T + np.random.default_rng(106).uniform(-0.5, 0.5, n)                # el mismo ruido del ajuste publicado
WE, WA = w_de(ET, rh=ERH), w_de(None, td=Td); WEj = w_de(ETj, rh=ERH)
ok, okw = ~np.isnan(T), ~np.isnan(WA)
CEL = (mo - 1) * 24 + hr                                                   # celda mes por hora
POR = [np.flatnonzero(CEL == k) for k in range(288)]

# ---------- modelos: el publicado y las referencias ----------
def calibrar(anios, completo=True):
    """anios: lista de años (con repeticiones en el remuestreo). completo=False deja sin ajuste las celdas con menos de 30 partes
    (2009–2016 no tiene noches). Devuelve la tabla publicada, la humedad y las correcciones medias."""
    peso = np.bincount(np.asarray(anios) - 2001, minlength=25); w = peso[yr - 2001]
    tab, mh, mv = [], np.empty(288), np.empty((288, 3))
    for k in range(288):
        s = POR[k]; s = s[(w[s] > 0) & ok[s]]; s = np.repeat(s, w[s])
        if len(s) < 30:
            assert not completo, (k, len(s)); tab.append(None); mh[k] = np.nan; mv[k] = np.nan; continue
        tab.append((np.round(np.percentile(ETj[s], P), 2), np.round(np.percentile(Tdes[s], P), 2))); mh[k] = (Tdes[s] - ETj[s]).mean(); mv[k] = ETj[s].mean(), Tdes[s].std() / ETj[s].std(), Tdes[s].mean()
    mes, q = np.empty(12), np.empty(12)
    for m in range(1, 13):
        s = np.flatnonzero((mo == m) & (w > 0) & ok); mes[m - 1] = np.average(Tdes[s] - ETj[s], weights=w[s])
        s = np.flatnonzero((mo == m) & (w > 0) & okw); q[m - 1] = round(float(np.average(WE[s] - WA[s], weights=w[s])), 3)
    s = np.flatnonzero((w > 0) & okw)
    return dict(tab=tab, mh=mh, mv=mv, mes=mes, q=q, q1=np.average(WE[s] - WA[s], weights=w[s]))
def cuantiles(M, sel):
    y = np.full(n, np.nan)
    for k in range(288):
        if M['tab'][k] is None: continue
        s = POR[k]; s = s[sel[s]]; t = ETj[s]; qe, qs = M['tab'][k]
        v = np.interp(t, qe, qs); v = np.where(t < qe[0], t + qs[0] - qe[0], v); y[s] = np.where(t > qe[-1], t + qs[-1] - qe[-1], v)
    return y
PS = lambda t: 610.94 * np.exp(17.625 * t / (t + 243.04))
def humedad(q, TA):                                                        # como ajustarHR en src/ajuste.js, tope de 100 % incluido
    w = np.maximum(0.1, WEj - q); return np.minimum(100, 100 * (w * 101325 / (622 + w)) / PS(TA))
def aplicar(M, sel):
    """Todas las series, solo en las horas de sel. T_*: °C; W_*: g/kg."""
    nan = np.where(sel & ~np.isnan(M['mh'][CEL]), 0., np.nan); r = {'T_crudo': ET + nan, 'T_mes': ETj + M['mes'][mo - 1] + nan, 'T_mh': ETj + M['mh'][CEL] + nan, 'T_mv': (ETj - M['mv'][CEL, 0]) * M['mv'][CEL, 1] + M['mv'][CEL, 2] + nan, 'T_metodo': cuantiles(M, sel)}
    r['H_metodo'] = humedad(M['q'][mo - 1], r['T_metodo']); r['H_mes'] = humedad(M['q'][mo - 1], r['T_mes'])
    r['W_crudo'] = WE + nan; r['W_anual'] = WE - M['q1'] + nan; r['W_metodo'] = w_de(r['T_metodo'], rh=r['H_metodo']); return r
def pliegues(bloques, todos):
    out = {}
    for fuera in bloques:
        r = aplicar(calibrar([y for y in todos if y not in fuera]), np.isin(yr, fuera))
        for k, v in r.items(): out[k] = np.where(np.isnan(out[k]), v, out[k]) if k in out else v.copy()
    return out

NOM = {'crudo': 'ERA5 sin ajustar', 'mes': 'Media por mes', 'mh': 'Media por mes y hora', 'mv': 'Media y dispersión por mes y hora', 'metodo': 'Método publicado', 'anual': 'Una resta para todo el año'}
A9 = list(range(2017, 2026)); PRE = list(range(2009, 2017)); rng = np.random.default_rng(SEM)
IDX = {k: rng.integers(0, k, (B_EVAL, k)) for k in (8, 9)}

# ---------- medidas, con remuestreo de años enteros ----------
def sumas(X, O, D, anios, sel=None, umbral=30.):
    """Por año: n, Σe, Σ|e|, Σe², horas ≥ umbral (serie, observado, ambas). O = parte en grados enteros; D = desredondeado."""
    f = np.zeros((len(anios), 7))
    for j, y in enumerate(anios):
        s = (yr == y) & ~np.isnan(O) & ~np.isnan(X)
        if sel is not None: s &= sel
        e = X[s] - O[s]; p, q = X[s] >= umbral, D[s] >= umbral
        f[j] = s.sum(), e.sum(), np.abs(e).sum(), (e ** 2).sum(), p.sum(), q.sum(), (p & q).sum()
    return f
def resumir(S):
    f = lambda A: np.stack([A[..., 1] / A[..., 0], A[..., 2] / A[..., 0], np.sqrt(A[..., 3] / A[..., 0]), 100 * (A[..., 4] - A[..., 5]) / np.where(A[..., 5] > 0, A[..., 5], np.nan)], -1)
    bt = f(S[IDX[len(S)]].sum(1)); vacia = np.isnan(bt).all(0); return f(S.sum(0)), np.where(vacia, np.nan, np.nanpercentile(np.where(vacia, 0, bt), [2.5, 97.5], axis=0)), bt
MED = ['sesgo', 'mae', 'rmse', 'error30_pct']
def fila(X, O, D, anios, sel=None):
    S = sumas(X, O, D, anios, sel); v, ic, bt = resumir(S); z = S.sum(0)
    r = {m: [round(float(v[i]), 3), round(float(ic[0, i]), 3), round(float(ic[1, i]), 3)] for i, m in enumerate(MED)}
    if not z[5]: r['error30_pct'] = None                                    # sin horas de 30 °C no hay error relativo
    r.update(n=int(z[0]), h30_serie=int(z[4]), h30_obs=int(z[5]), aciertos30_pct=round(100 * z[6] / z[5], 1) if z[5] else None,
             anio_mae_h30=round(float(np.abs(S[:, 4] - S[:, 5]).mean()), 1)); return r, S, bt
ci = lambda x, d=2, s=False: f'{c(x[0], d, s)} ({c(x[1], d, s)} a {c(x[2], d, s)})'
def w1(X, D, anios):
    """Distancia media entre cuantiles (1 a 99), por año y hora del día: una fila por año. Juntar los años antes de medir no serviría
    como prueba, porque al dejar un año fuera cada vez los errores de unos años se cancelan con los de otros."""
    q = np.arange(1, 100); f = []
    for y in anios:
        d = []
        for h in range(24):
            s = (yr == y) & (hr == h) & ~np.isnan(D) & ~np.isnan(X)
            if s.sum() >= 100: d.append(np.abs(np.percentile(X[s], q) - np.percentile(D[s], q)).mean())
        f.append(np.mean(d))
    return np.array(f)
def bloque(tit, R, anios, clave, O=T, D=Tdes, pre='T_', cuales=('crudo', 'mes', 'mh', 'mv', 'metodo'), conteo=True, sel=None):
    di(f'\n### {tit}\n'); u = '°C' if pre == 'T_' else 'g/kg'; j = {}; bts = {}
    di(f'| Serie | n | Sesgo, {u} | MAE, {u} | RMSE, {u} |' + (' Horas ≥ 30 °C: serie / Albrook | Error del total, % | Coinciden en la hora, % | Error medio por año, h |' if conteo else ''))
    di('|---|---|---|---|---|' + ('---|---|---|---|' if conteo else ''))
    for k in cuales:
        r, S, bt = fila(R[pre + k], O, D, anios, sel); j[k] = r; bts[k] = (S, bt)
        di(f"| {NOM[k]} | {c(r['n'], 0)} | {ci(r['sesgo'], 2, True)} | {ci(r['mae'])} | {ci(r['rmse'])} |" + (f" {c(r['h30_serie'], 0)} / {c(r['h30_obs'], 0)} | {ci(r['error30_pct'], 0, True)} | {c(r['aciertos30_pct'], 0)} | {c(r['anio_mae_h30'], 0)} |" if conteo else ''))
    di('\nDiferencia pareada, método menos referencia (negativo = el método se equivoca menos), y años en que gana:\n'); j['pareado'] = {}
    di(f'| Contra | MAE, {u} | RMSE, {u} | Años con menor RMSE |' + (' Años con mejor total de 30 °C |' if conteo else '')); di('|---|---|---|---|' + ('---|' if conteo else ''))
    Sm, bm = bts['metodo']
    for k in cuales:
        if k == 'metodo': continue
        S, bt = bts[k]; d = {m: [round(j['metodo'][m][0] - j[k][m][0], 3)] + [round(float(x), 3) for x in np.percentile(bm[:, i] - bt[:, i], [2.5, 97.5])] for i, m in enumerate(MED) if i in (1, 2)}
        d['anios_rmse'] = int((Sm[:, 3] < S[:, 3]).sum()); d['anios_h30'] = int((np.abs(Sm[:, 4] - Sm[:, 5]) < np.abs(S[:, 4] - S[:, 5])).sum()); j['pareado'][k] = d
        di(f"| {NOM[k]} | {ci(d['mae'], 3, True)} | {ci(d['rmse'], 3, True)} | {d['anios_rmse']} de {len(anios)} |" + (f" {d['anios_h30']} de {len(anios)} |" if conteo else ''))
    sal[clave] = j; return j

di('# Resultado de cruzada.py\n'); di(f'Generado con numpy {np.__version__}. Intervalos: percentiles 2,5 y 97,5 de {c(B_EVAL, 0)} remuestreos de años enteros. No editar a mano.')
sal['huella_metar_sha256'] = huella.hexdigest(); sal['partes_excluidos_37'] = excl
di(f'\nHuella SHA-256 de los partes de rutina usados: `{huella.hexdigest()}`. Partes de 37 °C o más excluidos: {excl}.')

# ---------- 0. control: mi calibración 2017–2025 tiene que ser la publicada ----------
MP = calibrar(A9); dif = 0
for m in range(12):
    for h in range(24):
        a, e = MP['tab'][m * 24 + h], PUB['temperatura']['tabla'][m][h]; dif = max(dif, np.abs(a[0] - e[0]).max(), np.abs(a[1] - e[1]).max())
dq = np.abs(MP['q'] - np.array(PUB['humedad']['sesgo'])).max(); assert dif < 1e-9 and dq < 1e-9, (dif, dq)
di('\nControl: calibrado con 2017–2025, este script da la misma tabla y el mismo sesgo de humedad que `datos/ajuste_albrook.json` (diferencia 0).')
TODO = np.ones(n, bool); RP = aplicar(MP, TODO)
sal['cobertura'] = {int(y): dict(partes=int(ok[yr == y].sum()), pct=round(100 * ok[yr == y].mean(), 1), pct_noche=round(100 * ok[(yr == y) & ((hr >= 23) | (hr <= 5))].mean(), 1), mes_min=int(min(ok[(yr == y) & (mo == m)].sum() for m in range(1, 13)))) for y in range(2001, 2026)}
di('\n### Partes de rutina con temperatura, por año\n\n| Año | Partes | % de las horas | % de 23 a 5 h | Mes con menos partes |\n|---|---|---|---|---|')
for y, v in sal['cobertura'].items(): di(f"| {y} | {c(v['partes'], 0)} | {c(v['pct'], 0)} | {c(v['pct_noche'], 0)} | {v['mes_min']} |")

# ---------- 1. pruebas ----------
R1 = pliegues([[y] for y in A9], A9); R3 = pliegues([A9[0:3], A9[3:6], A9[6:9]], A9)
bloque('A. Fuera de muestra: cada año de 2017–2025, ajustado con los otros ocho', R1, A9, 'A_un_anio_fuera')
bloque('A2. Fuera de muestra: tres años seguidos fuera, ajustado con los otros seis', R3, A9, 'A2_tres_anios_fuera')
bloque('B. Fuera de muestra: la tabla publicada (2017–2025) medida en 2009–2016', RP, PRE, 'B_publicada_2009_2016')
RV = aplicar(calibrar(PRE, False), np.isin(yr, A9)); bloque('B2. Fuera de muestra, al revés: ajustado con 2009–2016 y medido en 2017–2025, solo las horas del día con partes en los dos períodos', RV, A9, 'B2_inversa')
bloque('B3. La prueba B solo en horas de clase, de 7 a 17 h (para comparar con el ensayo de octubre)', RP, PRE, 'B3_clase', sel=(hr >= 7) & (hr <= 17))
bloque('C. NO es prueba: la tabla publicada medida en los mismos años con que se ajustó (2017–2025)', RP, A9, 'C_dentro')
di('\n## Humedad específica')
hum = dict(O=WA, D=WA, pre='W_', cuales=('crudo', 'anual', 'metodo'), conteo=False)
bloque('A. Fuera de muestra, un año fuera, 2017–2025', R1, A9, 'A_humedad', **hum)
bloque('B. Fuera de muestra: la tabla publicada en 2009–2016', RP, PRE, 'B_humedad', **hum)

# por mes y por hora
def tabla_corte(tit, eje, vals, clave):
    di(f'\n### {tit}\n\n| | n | Sesgo antes | Sesgo después | MAE antes | MAE después | RMSE antes | RMSE después | ≥ 30 °C al año: antes / después / Albrook | Error del total después, % |\n|---|---|---|---|---|---|---|---|---|---|'); sal[clave] = {}
    for v in vals:
        a, _, _ = fila(R1['T_crudo'], T, Tdes, A9, eje == v); d, _, _ = fila(R1['T_metodo'], T, Tdes, A9, eje == v); m, _, _ = fila(R1['T_mh'], T, Tdes, A9, eje == v)
        sal[clave][int(v)] = dict(crudo=a, metodo=d, media_mes_hora=m)
        di(f"| {v} | {c(a['n'], 0)} | {ci(a['sesgo'], 2, True)} | {ci(d['sesgo'], 2, True)} | {ci(a['mae'])} | {ci(d['mae'])} | {ci(a['rmse'])} | {ci(d['rmse'])} | {c(a['h30_serie'] / 9, 0)} / {c(d['h30_serie'] / 9, 0)} / {c(a['h30_obs'] / 9, 0)} | {ci(d['error30_pct'], 0, True) if a['h30_obs'] >= 90 else '(menos de 10 h al año)'} |")
di('\n## Prueba A por mes y por hora (temperatura, °C)'); tabla_corte('Por mes', mo, range(1, 13), 'A_por_mes'); tabla_corte('Por hora del día (hora de Panamá)', hr, range(24), 'A_por_hora')
di('\n### Por año\n\n| Año | n | Sesgo antes | Sesgo después | Horas ≥ 30 °C: antes / media por mes y hora / media y dispersión / método / Albrook |\n|---|---|---|---|---|'); sal['A_por_anio'] = {}
for y in A9:
    S = {k: sumas(R1['T_' + k], T, Tdes, [y])[0] for k in ('crudo', 'mh', 'mv', 'metodo')}; a, h, m = S['crudo'], S['mh'], S['metodo']
    sal['A_por_anio'][y] = dict(n=int(a[0]), sesgo_antes=round(a[1] / a[0], 3), sesgo_despues=round(m[1] / m[0], 3), h30=dict(crudo=int(a[4]), media_mes_hora=int(h[4]), media_dispersion=int(S['mv'][4]), metodo=int(m[4]), albrook=int(a[5])))
    di(f'| {y} | {c(a[0], 0)} | {c(a[1] / a[0], 2, True)} | {c(m[1] / m[0], 2, True)} | {c(a[4], 0)} / {c(h[4], 0)} / {c(S['mv'][4], 0)} / {c(m[4], 0)} / {c(a[5], 0)} |')

# distribución
def dist(R, anios, clave, tit):
    s = np.isin(yr, anios) & ok & ~np.isnan(R['T_mh']); q = [1, 5, 25, 50, 75, 95, 99]; di(f'\n### {tit}\n\n| Serie | ' + ' | '.join(f'P{x}' for x in q) + ' | Desviación | Distancia media entre cuantiles, por año y hora |\n|' + '---|' * (len(q) + 3)); sal[clave] = {}; W = {}
    for k, X in [('Albrook', Tdes)] + [(k, R['T_' + k]) for k in ('crudo', 'mes', 'mh', 'mv', 'metodo')]:
        p = np.percentile(X[s], q); d = None if k == 'Albrook' else w1(X, Tdes, anios); W[k] = d; bt = [0, 0] if d is None else np.percentile(d[IDX[len(anios)]].mean(1), [2.5, 97.5]); d = None if d is None else [round(float(x), 3) for x in (d.mean(), *bt)]; sal[clave][k] = dict(percentiles=dict(zip(map(str, q), np.round(p, 2).tolist())), desviacion=round(float(X[s].std()), 3), distancia=d)
        di(f'| {NOM.get(k, k)} | ' + ' | '.join(c(x, 1) for x in p) + f' | {c(X[s].std())} | {ci(d) if d else ""} |')
    for k in ('mes', 'mh', 'mv'):
        z = W['metodo'] - W[k]; v = [round(float(x), 3) for x in (z.mean(), *np.percentile(z[IDX[len(anios)]].mean(1), [2.5, 97.5]))]; sal[clave]['metodo_menos_' + k] = v; di(f'\nDistancia, método menos {NOM[k].lower()}: {ci(v, 3, True)} °C; el método queda más cerca en {(z < 0).sum()} de {len(z)} años.')
di('\n## Distribución (temperatura, °C)'); dist(R1, A9, 'dist_A', 'Prueba A, 2017–2025'); dist(RP, PRE, 'dist_B', 'Prueba B, 2009–2016')
# otros umbrales, y el conteo sin ruido (parte entero ≥ 30 contra serie ≥ 29,5)
di('\n### Sensibilidad del conteo, prueba A: error del total de horas, %\n\n| Umbral | Media por mes | Media por mes y hora | Media y dispersión | Método |\n|---|---|---|---|---|'); sal['A_umbral'] = {}
for u, O, lab in [(28., Tdes, '28 °C'), (29., Tdes, '29 °C'), (30., Tdes, '30 °C'), (31., Tdes, '31 °C'), (32., Tdes, '32 °C'), (29.5, T, 'Parte entero ≥ 30 contra serie ≥ 29,5 °C, sin ruido')]:
    f = {}
    for k in ('mes', 'mh', 'mv', 'metodo'): v, ic, _ = resumir(sumas(R1['T_' + k], T, O, A9, None, u)); f[k] = [round(float(v[3]), 1), round(float(ic[0, 3]), 1), round(float(ic[1, 3]), 1)]
    sal['A_umbral'][lab] = f; di(f'| {lab} | ' + ' | '.join(ci(f[k], 0, True) for k in f) + ' |')

# ---------- 2. confort: fuera de muestra contra Albrook ----------
CLASE = (hr >= 7) & (hr <= 17); DIA = np.arange(n) // 24
def media_dia(X): return X.reshape(-1, 24).mean(1)
def tpma(X):
    m = media_dia(X); k = np.concatenate([[0], np.cumsum(m)]); r = np.full(len(m), np.nan); r[7:] = (k[7:-1] - k[:-8]) / 7; return np.repeat(r, 24)
def ashrae(X, tp, sel):
    s = sel & ~np.isnan(X) & ~np.isnan(tp); tc = .31 * tp + 17.8; a = (X >= tc - 3.5) & (X <= tc + 3.5); e = (X >= tc - 3.5) & (X <= tc + 3.5 + np.where(X > 25, 1.2, 0)); return s, a, e
def boot(sel, anios, *f):
    """% por serie, diferencia con la última (Albrook) con su intervalo, y diferencia media por año en valor absoluto."""
    Y = np.array([[((yr == y) & sel).sum()] + [(g & sel & (yr == y)).sum() for g in f] for y in anios], float); q = lambda A: 100 * A[..., 1:] / A[..., :1]
    v, bt, a = q(Y.sum(0)), q(Y[IDX[len(anios)]].sum(1)), q(Y); return v, np.percentile(bt - bt[:, -1:], [2.5, 97.5], axis=0), np.abs(a - a[:, -1:]).mean(0)
def tabla_confort(clave, cols, orden, nombres):
    r = {}
    for i, k in enumerate(orden):
        r[k] = {}; celdas = []
        for nom, (v, d, a) in cols.items():
            r[k][nom] = dict(pct=round(v[i], 1), dif=[round(x, 1) for x in (v[i] - v[-1], d[0, i], d[1, i])], dif_abs_anual=round(a[i], 1))
            celdas += [c(v[i], 1), ci(r[k][nom]['dif'], 1, True) if i < len(orden) - 1 else '', c(a[i], 1) if i < len(orden) - 1 else '']
        di(f'| {nombres[k]} | ' + ' | '.join(celdas) + ' |')
    sal[clave] = r
llena = lambda R, k: np.where(np.isnan(R[k]), RP[k], R[k])                 # los años que no están en la prueba solo entran en la media de 7 días de su borde
CAB = lambda a, b_: f'| Serie | {a}, % | Diferencia con Albrook, puntos | Diferencia por año, sin signo | {b_}, % | Diferencia con Albrook, puntos | Diferencia por año, sin signo |\n|---|---|---|---|---|---|---|'
di('\n## Confort fuera de muestra (horas con parte)\n\nPara Albrook, la media de los 7 días anteriores es la de la serie del método, porque hasta 2018 no hay noches.')
KS = ['crudo', 'mes', 'mh', 'mv', 'metodo']; NOMA = {**NOM, 'albrook': 'Albrook'}
for clave, R, anios, tit in (('A_ashrae', R1, A9, 'Prueba A, 2017–2025'), ('B_ashrae', RP, PRE, 'Prueba B, la tabla publicada en 2009–2016')):
    s = np.isin(yr, anios) & CLASE & ok; tM = tpma(llena(R, 'T_metodo')); F = [ashrae(R['T_' + k], tpma(llena(R, 'T_' + k)), s) for k in KS] + [ashrae(Tdes, tM, s)]
    di(f'\n### ASHRAE 55 en horas de clase. {tit} ({c(s.sum(), 0)} horas)\n\n' + CAB('Aire quieto', 'Con 0,6 m/s')); tabla_confort(clave, {'a80': boot(s, anios, *[x[1] for x in F]), 'a80_06': boot(s, anios, *[x[2] for x in F])}, KS + ['albrook'], NOMA)
s = np.isin(yr, A9) & CLASE & ok; tM = tpma(llena(R1, 'T_metodo'))
nd = ok.reshape(-1, 24).sum(1); md = np.array([np.nanmean(x) if k >= 20 else np.nan for x, k in zip(Tdes.reshape(-1, 24), nd)]); r7 = np.full(len(md), np.nan)
for d in range(7, len(md)): r7[d] = md[d - 7:d].mean()
tpo = np.repeat(r7, 24); s7 = s & ~np.isnan(tpo); a, e = 100 * ashrae(Tdes, tpo, s7)[1][s7].mean(), 100 * ashrae(R1['T_metodo'], tM, s7)[1][s7].mean(); sal['control_tpma_albrook'] = dict(horas=int(s7.sum()), albrook=round(a, 1), metodo=round(e, 1))
di(f'\nControl con la media de 7 días del propio Albrook, donde los 7 días tienen 20 partes o más ({c(s7.sum(), 0)} horas): Albrook {c(a, 1)} %, método {c(e, 1)} %.')
amp = {}
for k, X in (('Albrook', T), ('crudo', R1['T_crudo']), ('mh', R1['T_mh']), ('metodo', R1['T_metodo'])):
    D = np.where(np.isnan(Tdes) if k != 'Albrook' else False, np.nan, X).reshape(-1, 24); g = (nd >= 20) & (yr[::24] >= 2019); f = np.full(len(D), np.nan); f[g] = np.nanmax(D[g], 1) - np.nanmin(D[g], 1); amp[k] = [round(float(np.nanmean(f[g & (mo[::24] == m)])), 1) for m in range(1, 13)]
sal['A_oscilacion_diaria'] = amp; di('\nOscilación diaria media por mes, en días de 2019–2025 con 20 partes o más (°C, enero a diciembre):\n'); [di(f'- {NOM.get(k, k)}: ' + ' · '.join(c(x, 1) for x in v)) for k, v in amp.items()]

# ---------- 3. lo que publica el visor ----------
tmp = tempfile.mkdtemp(prefix='albrook-'); os.makedirs(os.path.join(tmp, 'v'))
Ho = np.minimum(100, 100 * (WA * 101325 / (622 + WA)) / PS(Tdes)); com = ok & okw
SER = {'pub': (RP['T_metodo'], RP['H_metodo']), 'crudo': (ET, ERH), 'oof': (R1['T_metodo'], R1['H_metodo']), 'oofmes': (R1['T_mes'], R1['H_mes']), 'pubmes': (RP['T_mes'], RP['H_mes']), 'obs': (Tdes, Ho)}
dv = os.path.join(tmp, 'v'); json.dump(dict(n=n, series=list(SER)), open(os.path.join(dv, 'entrada.json'), 'w'))
for k, x in dict(dni=C['dni'] * 4, dif=C['dif'] * 4, viento=C['viento']).items(): x.tofile(os.path.join(dv, k + '.f64'))
for k, (a, h) in SER.items(): a.tofile(os.path.join(dv, f'T_{k}.f64')); h.tofile(os.path.join(dv, f'H_{k}.f64'))
subprocess.run(['node', os.path.join(AQUI, 'visor.mjs'), dv], check=True)
SOL = np.fromfile(os.path.join(dv, 'sol.f64')).reshape(-1, 3); UT = {k: np.fromfile(os.path.join(dv, f'utci_{k}.f64')).reshape(-1, 2) for k in SER}
di('\nEl UTCI va con la temperatura y la humedad de cada serie y el mismo viento y la misma radiación de ERA5; horas de día.')
for clave, anios, orden, tit in (('A_utci', A9, ['crudo', 'oofmes', 'oof', 'obs'], 'Prueba A, 2017–2025'), ('B_utci', PRE, ['crudo', 'pubmes', 'pub', 'obs'], 'Prueba B, la tabla publicada en 2009–2016')):
    s = com & np.isin(yr, anios) & np.logical_and.reduce([~np.isnan(UT[k][:, 0]) for k in orden]); nm = dict(zip(orden, (NOM['crudo'], 'Media por mes (y humedad por mes)', NOM['metodo'], 'Con el aire de Albrook')))
    di(f'\n### UTCI. {tit} ({c(s.sum(), 0)} horas)\n\n' + CAB('38 °C o más al sol', '32 °C o más bajo el alero')); tabla_confort(clave, {'sol38': boot(s, anios, *[UT[k][:, 0] >= 38 for k in orden]), 'alero32': boot(s, anios, *[UT[k][:, 1] >= 32 for k in orden])}, orden, nm)

# copia de fuente/ y datos/ para correr confort.mjs y ajuste_albrook.py sin tocar el repo
cop = os.path.join(tmp, 'copia'); os.makedirs(os.path.join(cop, 'datos')); shutil.copytree(os.path.join(RAIZ, 'fuente/src'), os.path.join(cop, 'fuente/src'))
for f in ('confort.mjs', 'ajuste_albrook.py'): shutil.copy(os.path.join(RAIZ, 'fuente', f), os.path.join(cop, 'fuente'))
shutil.copy(datos('clima_horario.bin.gz'), os.path.join(cop, 'datos')); cj = os.path.join(cop, 'datos/ajuste_albrook.json'); cc = os.path.join(cop, 'datos/confort.json')
corre = lambda *a: subprocess.run(a, cwd=os.path.join(cop, 'fuente'), check=True, stdout=subprocess.DEVNULL); igual = lambda a, b_: open(a, 'rb').read() == open(b_, 'rb').read()
corre(sys.executable, 'ajuste_albrook.py', METAR); i1 = igual(cj, datos('ajuste_albrook.json')); corre('node', 'confort.mjs'); i2 = igual(cc, datos('confort.json')); sal['byte_a_byte'] = dict(ajuste_albrook=i1, confort=i2)
di(f'\n## Lo que publica el visor\n\n`ajuste_albrook.json` rehecho desde los METAR: {"idéntico byte a byte" if i1 else "DISTINTO"}. `confort.json` rehecho: {"idéntico byte a byte" if i2 else "DISTINTO"}.')
def cifras(TA, J):
    U = J['utci']['anual']; pc = lambda x: 100 * x / U['horas']; q = lambda t: np.array([(t[yr == y] >= 30).sum() for y in range(2001, 2026)])
    h = TA >= 30; lado = SOL[:, 1] > 0; k = q(TA)
    return {'Horas de 30 °C o más al año': k.mean(), 'Año con menos': k.min(), 'Año con más': k.max(), 'Máxima, °C': TA.max(), 'Sol del lado SO en esas horas, %': 100 * lado[h].mean(), 'Ídem con directa de 120 W/m² o más, %': 100 * (lado & (C['dni'] * 4 >= 120))[h].mean(),
            'Givoni, aire quieto, %': J['pct']['quieto'], 'Givoni, con brisa, %': J['pct']['ventilacion'], 'ASHRAE 55, aire quieto, %': J['pct']['adaptativo80'], 'ASHRAE 55, 0,6 m/s, %': J['pct']['adaptativo80_06'],
            'UTCI al sol, estrés muy fuerte (38 a 46 °C), %': pc(U['sol'][8]), 'UTCI al sol, estrés fuerte (32 a 38 °C), %': pc(U['sol'][7]), 'UTCI bajo el alero, estrés fuerte, %': pc(U['sombra'][7]), 'Alivio medio del alero, °C': J['utci']['alivioMedioAlero']}
def con(M):                                                                # corre confort.mjs con otra calibración
    A = json.loads(json.dumps(PUB)); A['humedad']['sesgo'] = [float(x) for x in M['q']]
    A['temperatura']['tabla'] = [[[M['tab'][m * 24 + h][0].tolist(), M['tab'][m * 24 + h][1].tolist(), 0] for h in range(24)] for m in range(12)]
    json.dump(A, open(cj, 'w')); corre('node', 'confort.mjs'); return json.load(open(cc))
pub = cifras(RP['T_metodo'], CONF); jk = []
for y in A9: M = calibrar([z for z in A9 if z != y]); jk.append(cifras(cuantiles(M, TODO), con(M)))
o9 = {}
for lab, a in (('2009–2025', PRE + A9), ('2009–2016', PRE)):
    M = calibrar(a, False); M['tab'] = [t if t is not None else p for t, p in zip(M['tab'], MP['tab'])]; X = cuantiles(M, TODO); o9[lab] = (cifras(X, con(M)), X, M)
corre('node', 'confort.mjs', '--crudo'); Jc = json.load(open(cc)); cr = cifras(ET, Jc)
# por períodos: 2009–2016 hasta 2016 y 2017–2025 después; las noches sin partes en 2009–2016 usan la tabla publicada
Xp = np.where(yr <= 2016, o9['2009–2016'][1], RP['T_metodo'])
di('\nMargen: error estándar por jackknife de los 9 años de calibración (se rehace el ajuste nueve veces, cada vez sin un año). Mide solo cuánto depende la cifra de los años elegidos; no incluye el error de ERA5, el de la estación ni la distancia al edificio.\n')
di('| Cifra, 2001–2025 | Publicado | ± jackknife | Mín. y máx. quitando un año | Calibrando con 2009–2025 | ERA5 sin ajustar |\n|---|---|---|---|---|---|'); sal['publicado'] = {}
for k in pub:
    v = np.array([x[k] for x in jk]); se = float(np.sqrt(8 / 9 * ((v - v.mean()) ** 2).sum())); d = 0 if 'oras' in k and '%' not in k or 'Año' in k else 1; r = dict(valor=round(float(pub[k]), 2), jackknife=round(se, 2), min=round(float(v.min()), 2), max=round(float(v.max()), 2), calib_2009_2025=round(float(o9['2009–2025'][0][k]), 2), crudo=round(float(cr[k]), 2)); sal['publicado'][k] = r
    di(f"| {k} | {c(r['valor'], d)} | {c(se, d)} | {c(r['min'], d)} a {c(r['max'], d)} | {c(r['calib_2009_2025'], d)} | {c(r['crudo'], d)} |")
rb = np.random.default_rng(SEM + 2); hb, ab, a6 = [], [], []; sc = CLASE & (np.arange(n) >= 168)
for _ in range(B_CAL):
    try: X = cuantiles(calibrar(rb.choice(A9, 9)), TODO)
    except AssertionError: continue                                        # alguna celda queda con menos de 30 partes
    hb.append((X >= 30).sum() / 25); _, a, e = ashrae(X, tpma(X), sc); ab.append(100 * a[sc].mean()); a6.append(100 * e[sc].mean())
_, a, e = ashrae(RP['T_metodo'], tpma(RP['T_metodo']), sc); assert abs(100 * a[sc].mean() - CONF['pct']['adaptativo80']) < .051 and abs(100 * e[sc].mean() - CONF['pct']['adaptativo80_06']) < .051
ic = lambda x: [round(float(v), 1) for v in np.percentile(x, [2.5, 97.5])]; sal['publicado_bootstrap'] = dict(validos=len(hb), horas30=ic(hb), ashrae80=ic(ab), ashrae80_06=ic(a6)); q = sal['publicado_bootstrap']
di(f"\nRemuestreando los años de calibración ({len(hb)} de {B_CAL} remuestreos válidos): horas de 30 °C, {c(q['horas30'][0], 0)} a {c(q['horas30'][1], 0)} al año; ASHRAE 55, {c(q['ashrae80'][0], 1)} a {c(q['ashrae80'][1], 1)} %; con 0,6 m/s, {c(q['ashrae80_06'][0], 1)} a {c(q['ashrae80_06'][1], 1)} %.")
GIV = np.array(CONF['zonas']['ventilacion'])
def brisa(X, H):                                                            # % de horas de clase dentro del polígono de Givoni con brisa, como dentroPoligono
    y, x, d = w_de(X, rh=H)[sc], X[sc], np.zeros(sc.sum(), bool); xj, yj = GIV[-1]
    for xi, yi in GIV:
        cr = (yi > y) != (yj > y)
        if yi != yj: d ^= cr & (x < (xj - xi) * (y - yi) / (yj - yi) + xi)
        xj, yj = xi, yi
    return 100 * d.mean()
assert abs(brisa(RP['T_metodo'], RP['H_metodo']) - CONF['pct']['ventilacion']) < .051
q0 = o9['2009–2016'][2]['q']; Hp = humedad(np.where(yr <= 2016, q0[mo - 1], MP['q'][mo - 1]), Xp); gp = brisa(Xp, Hp)
_, a, _ = ashrae(Xp, tpma(Xp), sc); sal['por_periodos'] = dict(horas30=round(float((Xp >= 30).sum() / 25)), ashrae80=round(100 * float(a[sc].mean()), 1), givoni_brisa=round(float(gp), 1)); di(f"\nPor períodos (2009–2016 hasta 2016, 2017–2025 después): {c((Xp >= 30).sum() / 25, 0)} horas de 30 °C al año; ASHRAE 55, {c(100 * a[sc].mean(), 1)} %; Givoni con brisa, {c(gp, 1)} %.")
sal['giv_brisa_por_calibracion'] = {k: v[0]['Givoni, con brisa, %'] for k, v in o9.items()}
hs, Tpub = [], Tdes
for k in range(20): Tdes = T + np.random.default_rng(1000 + k).uniform(-.5, .5, n); hs.append((cuantiles(calibrar(A9), TODO) >= 30).sum() / 25)
Tdes = Tpub; sal['semillas_horas30'] = [round(float(x), 1) for x in (min(hs), max(hs))]; di(f'\nCon otras 20 semillas para desredondear los METAR: {c(min(hs), 0)} a {c(max(hs), 0)} horas de 30 °C al año.')
tar = (hr >= 12) & (hr <= 17); x = [float(np.nanmean((RP['T_metodo'] - T)[np.isin(yr, a) & tar])) for a in (PRE, range(2001, 2009), range(2001, 2017))]; w = [float(np.nanmean((RP['W_metodo'] - WA)[np.isin(yr, a)])) for a in (PRE, range(2001, 2009), range(2001, 2017))]
sal['antes_de_2017'] = dict(tarde_12_17=dict(zip(('2009-2016', '2001-2008', '2001-2016'), [round(v, 2) for v in x])), humedad=dict(zip(('2009-2016', '2001-2008', '2001-2016'), [round(v, 2) for v in w])))
di(f'\nTabla publicada menos Albrook antes de 2017 (2009–2016 · 2001–2008 · 2001–2016): de 12 a 17 h, ' + ' · '.join(c(v, 2, True) for v in x) + ' °C; humedad, todas las horas, ' + ' · '.join(c(v, 2, True) for v in w) + ' g/kg.')
# el mismo conteo con la receta del ensayo: 99 nudos, ERA5 sin desredondear
def ensayo(nudos, x, red=None):
    s_, t_ = np.isin(yr, A9) & ok, 0
    for p in POR:
        i = p[s_[p]]; qe, qs = np.percentile(x[i], nudos), np.percentile(Tdes[i], nudos)
        if red is not None: qe, qs = np.round(qe, red), np.round(qs, red)
        t = x[p]; v = np.interp(t, qe, qs); v = np.where(t < qe[0], t + qs[0] - qe[0], v); v = np.where(t > qe[-1], t + qs[-1] - qe[-1], v); t_ += (v >= 30).sum()
    return t_ / 25
di('\n### Por qué el ensayo daba 1.386\n\n| Nudos | ERA5 | Tabla | Horas de 30 °C al año |\n|---|---|---|---|'); sal['receta'] = {}
for nud, x, red, lab in [(range(1, 100), ET, None, '99 | redondeado a 1/6 °C | sin redondear'), (range(1, 100), ET, 2, '99 | redondeado a 1/6 °C | a centésimas'), (P, ET, None, '23 | redondeado a 1/6 °C | sin redondear'), (P, ET, 2, '23 | redondeado a 1/6 °C | a centésimas'), (range(1, 100), ETj, None, '99 | desredondeado | sin redondear'), (P, ETj, 2, '23 | desredondeado | a centésimas (publicado)')]:
    v = ensayo(list(nud), x, red); sal['receta'][lab] = round(float(v), 1); di(f'| {lab} | {c(v, 1)} |')
al = [max((T[(yr == y)][~np.isnan(T[yr == y])]), default=0) for y in range(2001, 2026)]; sal['maxima_albrook'] = float(max(al)); di(f'\nMáxima de Albrook en los partes de rutina, sin los de 37 °C o más: {c(max(al), 0)} °C.')
shutil.rmtree(tmp)
json.dump(sal, open(os.path.join(AQUI, 'resultado.json'), 'w'), ensure_ascii=False, separators=(',', ':'), default=float, allow_nan=False); open(os.path.join(AQUI, 'resultado.txt'), 'w').write('\n'.join(txt) + '\n')
