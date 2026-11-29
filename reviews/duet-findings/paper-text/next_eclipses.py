"""Recompute Table A1b's next primary eclipse from its own P and T0.
Run from the repository root: python3 reviews/duet-findings/paper-text/next_eclipses.py"""
import re, numpy as np, pandas as pd, html, datetime as dt
t = open('paper.html').read()
i = t.find('Appendix A. Ephemerides'); j = t.find('Appendix B.', i)
tabs = re.findall(r'<table.*?</table>', t[i:j], flags=re.S)
rows = []
for r in re.findall(r'<tr.*?</tr>', tabs[1], flags=re.S):
    c = [html.unescape(re.sub('<[^>]+>', '', x)).strip() for x in re.findall(r'<td[^>]*>(.*?)</td>', r, flags=re.S)]
    if len(c) == 4: rows.append(c)
a = pd.DataFrame(rows, columns=['label', 'P', 'T0', 'next'])
num = lambda s, k: float(re.findall(r'[\d.]+', s)[k]) if len(re.findall(r'[\d.]+', s)) > k else np.nan
a['P_d'] = a.P.map(lambda s: num(s, 0)); a['sP'] = a.P.map(lambda s: num(s, 1) if '±' in s else np.nan)
a['T0_bjd'] = a.T0.map(lambda s: num(s, 0) if s else np.nan); a['sT0'] = a.T0.map(lambda s: num(s, 1) if '±' in s else np.nan)
card = pd.read_csv('CHECKCARD.csv').drop_duplicates('label').set_index('label')
sysc = pd.read_csv('overview/systems.csv').drop_duplicates('review_id').set_index('review_id')
a['ra'] = a.label.map(card.RA_deg).fillna(a.label.map(sysc.ra_deg)); a['dec'] = a.label.map(card.Dec_deg).fillna(a.label.map(sysc.dec_deg))
def ref(lbl):
    n = int(lbl[1:])
    return dt.datetime(2026, 10, 14 if n <= 118 else 19 if n <= 159 else 21 if n <= 179 else 22)
JD_UNIX = 2440587.5
def jd(d): return JD_UNIX + d.timestamp() / 86400 if d.tzinfo else JD_UNIX + d.replace(tzinfo=dt.timezone.utc).timestamp() / 86400
def earth_bary_au(jd_):
    # low-precision Sun position (Astronomical Almanac), Earth = -Sun (barycentre offset ignored, < 5 s)
    n = jd_ - 2451545.0; L = np.radians((280.460 + 0.9856474 * n) % 360); g = np.radians((357.528 + 0.9856003 * n) % 360)
    lam = L + np.radians(1.915) * np.sin(g) + np.radians(0.020) * np.sin(2 * g); R = 1.00014 - 0.01671 * np.cos(g) - 0.00014 * np.cos(2 * g)
    eps = np.radians(23.439 - 4e-7 * n)
    return -R * np.array([np.cos(lam), np.cos(eps) * np.sin(lam), np.sin(eps) * np.sin(lam)])
AU_D = 499.004784 / 86400
def roemer(jd_, ra, dec):
    nh = np.array([np.cos(np.radians(dec)) * np.cos(np.radians(ra)), np.cos(np.radians(dec)) * np.sin(np.radians(ra)), np.sin(np.radians(dec))])
    return earth_bary_au(jd_) @ nh * AU_D
TDB_UTC = 69.184 / 86400
out = []
for _, r in a.iterrows():
    if not np.isfinite(r.T0_bjd) or not np.isfinite(r.ra) or not re.match(r'\d{4}', r.next): continue
    start = jd(ref(r.label))
    # BJD of an event = UTC_geo + TDB-UTC + roemer ; find first event with UTC_geo >= start
    n = np.ceil((start + TDB_UTC - r.T0_bjd) / r.P_d) - 1
    while True:
        b = r.T0_bjd + n * r.P_d
        utc = b - TDB_UTC - roemer(b, r.ra, r.dec)
        if utc >= start: break
        n += 1
    tab = r.next
    fmt = '%Y-%m-%d %H:%M' if ':' in tab else '%Y-%m-%d'
    tj = jd(dt.datetime.strptime(tab, fmt))
    pred = dt.datetime(1970, 1, 1) + dt.timedelta(days=utc - JD_UNIX)
    sig = np.hypot(np.nan_to_num(r.sT0), n * np.nan_to_num(r.sP)) * 24
    if ':' in tab:
        diff_min = (tj - utc) * 1440; ncyc = (tj - utc) / r.P_d
    else:
        diff_min = np.nan; ncyc = round((tj + 0.5 - utc) / r.P_d)
    nalt = (tj - (utc if ':' in tab else np.floor(utc - 0.5) + 0.5)) / r.P_d
    out.append(dict(label=r.label, P_d=r.P_d, T0_bjd=r.T0_bjd, ref_date=ref(r.label).date(), tabled=tab, recomputed_utc=pred.strftime('%Y-%m-%d %H:%M'),
                    diff_min=round(diff_min, 1) if np.isfinite(diff_min) else '', date_match=tab[:10] == pred.strftime('%Y-%m-%d'),
                    cycles_off=round(float(nalt), 3), roemer_min=round(roemer(b, r.ra, r.dec) * 1440, 2), sigma_h=round(sig, 3), n_cycles=int(n)))
o = pd.DataFrame(out)
o.to_csv('reviews/duet-findings/paper-text/next-eclipses.csv', index=False)
timed = o[o.diff_min != '']
d = timed.diff_min.astype(float)
print(f'{len(o)} rows recomputed; {len(timed)} with a tabled clock time, {len(o)-len(timed)} with a date only')
print('date mismatches:', (~o.date_match).sum())
print('timed rows |diff| <= 2 min:', (d.abs() <= 2).sum(), ' 2-10 min:', ((d.abs() > 2) & (d.abs() <= 10)).sum(), ' >10 min:', (d.abs() > 10).sum())
print('median diff (min):', round(d.median(), 2))
pd.set_option('display.width', 250)
print(o[(~o.date_match) | (pd.to_numeric(o.diff_min, errors='coerce').abs() > 2)].to_string(index=False))

# Uncertainty: 1 sigma from the tabled P and T0 errors, propagated without correlation over the cycles to the next eclipse
named = ['A31', 'A32', 'A35', 'A36', 'A37', 'A38', 'A40', 'A41']   # the note's "0.02-0.10 d" list
o['sigma_min'] = o.sigma_h * 60
wide = o[o.sigma_min > 10].sort_values('sigma_min', ascending=False)
print(f'\n{len(wide)} predictions have 1 sigma above 10 min (the note says most are good to a few minutes):')
for _, r in wide.iterrows():
    print(f"  {r.label:5s} P = {r.P_d:<10g} {r.n_cycles:4d} cycles  sigma = {r.sigma_min:6.1f} min = {r.sigma_min/1440:.3f} d  {'named in the note' if r.label in named else ''}")
over = o[o.sigma_min > 0.02 * 1440]
print('above 0.02 d:', ', '.join(over.sort_values('sigma_min', ascending=False).label), f'({len(over)})')
print('named in the note but below 0.02 d:', ', '.join(o[o.label.isin(named) & (o.sigma_min <= 0.02 * 1440)].label))
