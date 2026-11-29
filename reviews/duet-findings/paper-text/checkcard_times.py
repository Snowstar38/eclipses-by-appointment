"""Every CHECKCARD.csv row's next_primary_UTC against its own P_days, T0_primary_BTJD and computed_UTC,
and sigma_from_eP_min against cycles x eP. Uses the time conversion of next_eclipses.py (TT - UTC = 69.184 s,
light time to the barycentre from a low-precision solar ephemeris, Sun-barycentre offset ignored: under 5 s).
Run from the repository root: python3 reviews/duet-findings/paper-text/checkcard_times.py"""
import datetime as dt, numpy as np, pandas as pd
src = open('reviews/duet-findings/paper-text/next_eclipses.py').read()
g = {'np': np}; exec(src[src.find('AU_D'):src.find('TDB_UTC')], g); exec(src[src.find('def earth_bary_au'):src.find('AU_D')], g)
roemer = g['roemer']; TDB_UTC = 69.184 / 86400; JD_UNIX = 2440587.5
def jd(s): return JD_UNIX + pd.Timestamp(s).tz_localize(None).tz_localize('UTC').timestamp() / 86400
k = pd.read_csv('CHECKCARD.csv')
rows = []
for r in k.itertuples():
    try: P, T0 = float(r.P_days), float(r.T0_primary_BTJD) + 2457000
    except (TypeError, ValueError): continue
    if not (np.isfinite(P) and np.isfinite(T0)) or not isinstance(r.next_primary_UTC, str): continue
    start = jd(r.computed_UTC)
    n = np.floor((start - T0) / P) - 1
    while True:
        b = T0 + n * P; utc = b - TDB_UTC - roemer(b, r.RA_deg, r.Dec_deg)
        if utc >= start: break
        n += 1
    card = jd(r.next_primary_UTC)
    eP = pd.to_numeric(r.eP_days, errors='coerce')
    rows.append(dict(label=r.label, P_days=P, card_next=r.next_primary_UTC, recomputed=(pd.Timestamp('1970-01-01') + pd.Timedelta(days=utc - JD_UNIX)).strftime('%Y-%m-%dT%H:%M:%S'),
                     diff_s=round((card - utc) * 86400, 1), card_cycles=r.cycles_since_T0, cycles=int(n),
                     card_sigma_min=r.sigma_from_eP_min, sigma_min=round(n * eP * 1440, 1) if np.isfinite(eP) else np.nan))
o = pd.DataFrame(rows); o.to_csv('reviews/duet-findings/paper-text/checkcard-times.csv', index=False)
d = o.diff_s.abs()
print(f'{len(o)} CHECKCARD rows with an ephemeris and a next time (of {len(k)})')
print(f'within 10 s: {(d <= 10).sum()}; 10-60 s: {((d > 10) & (d <= 60)).sum()}; over 60 s: {(d > 60).sum()}; median |diff| {d.median():.1f} s')
pd.set_option('display.width', 220)
print(o[d > 60].to_string(index=False))
cs = pd.to_numeric(o.card_sigma_min, errors='coerce')
print('sigma_from_eP_min differing from cycles x eP by more than 0.2 min:', ((cs - o.sigma_min).abs() > 0.2).sum())
print(o[(cs - o.sigma_min).abs() > 0.2][['label', 'card_cycles', 'cycles', 'card_sigma_min', 'sigma_min']].to_string(index=False))
