# Baja los partes METAR del aeropuerto de Albrook (MPMG) del Iowa Environmental Mesonet, un archivo por año (UTC).
# Los datos no se copian a este repositorio (ver ../albrook-cruzada.md, «Datos y procedencia»).
#
#   python3 docs/validacion/albrook/descargar.py <carpeta> [primer año] [último año]      (por defecto, 2001 a 2025)
#
# Pide un año a la vez y espera entre pedidos. Son unos 14 MB en total. Un año que ya está en la carpeta no se vuelve a pedir.
import os, sys, time, urllib.parse, urllib.request

if len(sys.argv) < 2: sys.exit('uso: descargar.py <carpeta> [primer año] [último año]')
dst = sys.argv[1]; a0, a1 = (int(sys.argv[2]), int(sys.argv[3])) if len(sys.argv) > 3 else (2001, 2025)
os.makedirs(dst, exist_ok=True)
for y in range(a0, a1 + 1):
    f = os.path.join(dst, f'MPMG-{y}.csv')
    if os.path.exists(f): print(f'MPMG-{y}.csv: ya está'); continue
    q = [('station', 'MPMG'), ('data', 'tmpf'), ('data', 'dwpf'), ('data', 'metar'), ('year1', y), ('month1', 1), ('day1', 1),
         ('year2', y + 1), ('month2', 1), ('day2', 1), ('tz', 'UTC'), ('format', 'onlycomma'), ('latlon', 'no'), ('elev', 'no'),
         ('missing', 'M'), ('trace', 'T'), ('direct', 'no'), ('report_type', 3), ('report_type', 4)]
    with urllib.request.urlopen('https://mesonet.agron.iastate.edu/cgi-bin/request/asos.py?' + urllib.parse.urlencode(q), timeout=300) as r: b = r.read()
    if not b.startswith(b'station,valid,tmpf,dwpf,metar'): sys.exit(f'{y}: respuesta inesperada: {b[:200]!r}')
    open(f, 'wb').write(b); partes = b.count(b'\n') - 1; print(f'MPMG-{y}.csv: {partes} partes', flush=True); time.sleep(3)
