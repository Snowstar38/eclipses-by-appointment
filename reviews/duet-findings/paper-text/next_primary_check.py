"""Recompute Table A1b's next primary eclipse from its own P and T0 (BJD_TDB) and compare
with the printed time, which the paper calls geocentric UTC. Needs numpy and astropy.
Usage: python next_primary_check.py <repo root>  (writes next-primary-check.csv beside itself)"""
import re, html, csv, sys, os
import numpy as np
from astropy.time import Time
from astropy.coordinates import SkyCoord, EarthLocation
GEO = EarthLocation.from_geocentric(0, 0, 0, unit='m')
import astropy.units as u
root = sys.argv[1] if len(sys.argv) > 1 else '.'
s = open(f'{root}/paper.html').read()
i = s.index('<b>Table A1b.</b>'); j = s.index('<b>Table A1c.</b>')
rows = re.findall(r'<tr[^>]*>(.*?)</tr>', s[i:j], flags=re.S)
clean = lambda c: html.unescape(re.sub(r'<sup>.*?</sup>', '', c)).replace('±', '±')
cells = [[re.sub(r'<[^>]+>', '', clean(c)).strip() for c in re.findall(r'<td[^>]*>(.*?)</td>', r, flags=re.S)] for r in rows]
radec = {r['review_id']: (float(r['ra_deg']), float(r['dec_deg']))
         for r in csv.DictReader(open(f'{root}/accepted-systems.csv')) if r['ra_deg']}
def cutoff(lab):   # Table A1 caption
    n = int(lab[1:])
    return '2026-10-22' if n >= 180 else '2026-10-21' if n >= 160 else '2026-10-19' if n >= 119 else '2026-10-14'
num = lambda x: float(re.match(r'\d+\.?\d*', x).group())
def geo_tdb(bjd, sc):       # invert BJD = t + ltt(t)
    t = bjd
    for _ in range(3):
        t = bjd - Time(t, format='jd', scale='tdb', location=GEO).light_travel_time(sc, kind='barycentric').jd
    return t
out = []
for c in cells:
    if len(c) < 4 or not re.fullmatch(r'A\d+', c[0]): continue
    lab, nxt = c[0], c[3]
    if not re.match(r'\d{4}-\d\d-\d\d', nxt) or lab not in radec: continue
    P, T0 = num(c[1]), num(c[2])
    sc = SkyCoord(*radec[lab], unit='deg')
    cut = Time(cutoff(lab) + ' 00:00', scale='utc').tdb.jd
    n = int(np.ceil((cut - T0) / P))
    bjd = T0 + n * P
    tg = geo_tdb(bjd, sc)
    ltt = (bjd - tg) * 1440
    pred = Time(tg, format='jd', scale='tdb').utc
    has_time = ' ' in nxt
    printed = Time(nxt if has_time else nxt + ' 12:00', scale='utc')
    d = (printed.jd - pred.jd) * 1440
    d_bjd = (printed.jd - Time(bjd, format='jd', scale='tdb').utc.jd) * 1440      # if BJD printed as UTC
    d_tdb = (printed.jd - (tg)) * 1440                                         # geocentric TDB printed as UTC
    out.append(dict(label=lab, P=P, T0=T0, cycles=n, printed=nxt, recomputed_geo_utc=pred.iso[:16],
                    printed_minus_geo_utc_min=round(d, 2), printed_minus_bjd_min=round(d_bjd, 2),
                    printed_minus_geo_tdb_min=round(d_tdb, 2), ltt_min=round(ltt, 2), has_time=has_time,
                    diff_in_periods=round(d / 1440 / P, 3)))
t = [o for o in out if o['has_time']]
g = np.array([o['printed_minus_geo_utc_min'] for o in t]); b = np.array([o['printed_minus_bjd_min'] for o in t])
td = np.array([o['printed_minus_geo_tdb_min'] for o in t]); l = np.array([o['ltt_min'] for o in t])
print(f'{len(out)} rows with a printed date and coordinates; {len(t)} give a time to the minute')
for name, x in [('geocentric UTC (paper)', g), ('BJD read as UTC', b), ('geocentric TDB read as UTC', td)]:
    ok = abs(x) <= 1.0
    print(f'  printed - {name}: median {np.median(x):+.2f} min, within 1 min {ok.sum()}, 1-30 min {((abs(x)>1)&(abs(x)<30)).sum()}, >30 min {(abs(x)>=30).sum()}')
m = abs(g) < 30
print(f'  printed - geocentric UTC against light-travel time: slope {np.polyfit(l[m], g[m], 1)[0]:+.3f}, LTT spans {l.min():+.1f} to {l.max():+.1f} min')
print('Rows off by more than 1 min (time given) or more than half a day (date only):')
for o in out:
    if (o['has_time'] and abs(o['printed_minus_geo_utc_min']) > 1) or abs(o['printed_minus_geo_utc_min']) > 720:
        print(f"  {o['label']}: printed {o['printed']}, recomputed {o['recomputed_geo_utc']} ({o['printed_minus_geo_utc_min']:+.1f} min = {o['diff_in_periods']:+.3f} P; vs BJD {o['printed_minus_bjd_min']:+.1f}; LTT {o['ltt_min']:+.1f})")

# Propagated formal error of each printed prediction, against the note's list of loose ones
note_loose = {'A31', 'A32', 'A35', 'A36', 'A37', 'A38', 'A40', 'A41', 'A1', 'A2', 'A19', 'A72', 'A73'}
errs = {}
for c in cells:
    if len(c) < 4 or not re.fullmatch(r'A\d+', c[0]): continue
    pe = re.search(r'±\s*([\d.]+)', c[1]); te = re.search(r'±\s*([\d.]+)', c[2])
    errs[c[0]] = (float(pe.group(1)) if pe else None, float(te.group(1)) if te else 0.0)
print('Predictions whose formal error (P error x cycles, plus T0 error, in quadrature) exceeds 5 min:')
for o in out:
    pe, te = errs.get(o['label'], (None, 0))
    if pe is None:
        print(f"  {o['label']}: no period error printed{' (in the note)' if o['label'] in note_loose else ''}"); continue
    sig = np.hypot(pe * o['cycles'], te) * 1440
    o['formal_err_min'] = round(sig, 1)
    if sig > 5:
        print(f"  {o['label']}: {sig:.0f} min ({sig/1440:.4f} d) over {o['cycles']} cycles{'' if o['label'] in note_loose else '  <-- not in the note'}")
early = [o for o in out if o['has_time'] and -30 < o['printed_minus_geo_utc_min'] < -1.0]
print(f"{len(early)} rows print a time 1-3 min before the tabled ephemeris gives; their formal errors:",
      ', '.join(f"{o['label']} {o.get('formal_err_min', 0):.0f}" for o in early), 'min')
w = csv.DictWriter(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'next-primary-check.csv'), 'w'), fieldnames=list(out[0]) + ['formal_err_min'])
w.writeheader(); w.writerows(out)
