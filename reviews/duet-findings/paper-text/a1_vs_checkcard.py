"""Table A1 (paper.html) against CHECKCARD.csv: P, T0, primary depth and duration.
Run from the repository root: python3 reviews/duet-findings/paper-text/a1_vs_checkcard.py"""
import re, html, numpy as np, pandas as pd
t = open('paper.html').read()
i = t.find('Appendix A. Ephemerides'); j = t.find('Appendix B.', i)
tabs = re.findall(r'<table.*?</table>', t[i:j], flags=re.S)
def rows(tb, n):
    out = []
    for r in re.findall(r'<tr.*?</tr>', tb, flags=re.S):
        c = [html.unescape(re.sub('<[^>]+>', '', x)).strip() for x in re.findall(r'<td[^>]*>(.*?)</td>', r, flags=re.S)]
        if len(c) == n: out.append(c)
    return out
b = pd.DataFrame(rows(tabs[1], 4), columns=['label', 'P', 'T0', 'next'])
c = pd.DataFrame(rows(tabs[2], 4), columns=['label', 'depth_prim', 'depth_sec', 'dur'])
k = pd.read_csv('CHECKCARD.csv')
f = lambda s: float(re.findall(r'[\d.]+', s)[0]) if re.findall(r'[\d.]+', s) else np.nan
m = b.merge(c, on='label').merge(k[['label', 'P_days', 'T0_primary_BTJD', 'depth_primary_pct', 'duration_h', 'status']], on='label', how='left')
for col in ['P_days', 'T0_primary_BTJD', 'depth_primary_pct', 'duration_h']: m[col] = pd.to_numeric(m[col], errors='coerce')
for col in ['P', 'T0', 'depth_prim', 'depth_sec', 'dur']: m[col + '_f'] = m[col].map(f)
m['dT0_d'] = m.T0_f - 2457000 - m.T0_primary_BTJD
m['flag'] = ''
m.loc[(m.dT0_d.abs() > 1e-3) | ((m.P_f - m.P_days).abs() > 1e-5), 'flag'] += 'ephemeris;'
m.loc[(m.depth_prim_f - m.depth_primary_pct).abs() > 0.15 * m.depth_primary_pct, 'flag'] += 'depth;'
m.loc[(m.dur_f - m.duration_h).abs() > 0.15 * m.duration_h, 'flag'] += 'duration;'
m.loc[m.dur_f.isna() & m.duration_h.notna(), 'flag'] += 'duration blank in A1c;'
print(f'{len(m)} Table A1 rows, {m.P_days.notna().sum()} in CHECKCARD')
out = m[m.flag != ''][['label', 'P', 'T0', 'depth_prim', 'depth_sec', 'dur', 'P_days', 'T0_primary_BTJD', 'depth_primary_pct', 'duration_h', 'flag']]
pd.set_option('display.width', 250); pd.set_option('display.max_colwidth', 40)
print(out.to_string(index=False))
out.to_csv('reviews/duet-findings/paper-text/a1-vs-checkcard.csv', index=False)

# Where T0 sits on Gaia's orbit for the rows flagged above: the eclipse at true anomaly nu lasts about
# 1 / (1 + e cos nu) in relative terms, so the ratio says how much longer (or shorter) T0's eclipse is than the other.
nss = pd.read_csv('reviews/duet-findings/gaia-errors/fable51-nss-appointments.csv').drop_duplicates('review_id').set_index('review_id')
GAIA_OFFSET = 389.0
def t_nu(P, e, Tp, nu):
    E = 2 * np.arctan(np.sqrt((1 - e) / (1 + e)) * np.tan(nu / 2)); return Tp + (E - e * np.sin(E)) / (2 * np.pi) * P
geo = []
for _, r in out.iterrows():
    if r.label not in nss.index: continue
    n = nss.loc[r.label]; P, e, w = float(n.period), float(n.eccentricity), np.radians(float(n.arg_periastron))
    Tp = float(n.t_periastron) + GAIA_OFFSET
    T0 = float(m.loc[m.label == r.label, 'T0_primary_BTJD'].iloc[0])
    best = None
    for nu in (np.pi / 2 - w, 3 * np.pi / 2 - w):
        tc = t_nu(P, e, Tp, nu); ph = ((T0 - tc) / P + 0.5) % 1 - 0.5
        if best is None or abs(ph) < abs(best[1]): best = (nu, ph)
    nu0 = best[0]; nu1 = nu0 + np.pi
    geo.append(dict(label=r.label, gaia_e=round(e, 3), gaia_omega_deg=round(np.degrees(w), 1), T0_phase_from_conj=round(best[1], 4),
                    T0_true_anomaly_deg=round(np.degrees(nu0) % 360, 1), duration_ratio_T0_over_other=round((1 + e * np.cos(nu1)) / (1 + e * np.cos(nu0)), 2),
                    card_depth=r.depth_primary_pct, card_dur_h=r.duration_h, table_depth_prim=r.depth_prim, table_depth_sec=r.depth_sec))
g = pd.DataFrame(geo)
print('\nGaia geometry of T0 for the flagged rows:')
print(g.to_string(index=False))
g.to_csv('reviews/duet-findings/paper-text/a1-t0-geometry.csv', index=False)
