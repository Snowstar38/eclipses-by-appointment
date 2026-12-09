"""Equal-dip rows: Gaia DR3's epoch-velocity span as a P-or-2P test.

At 2P, equal dips are circular twins, each star moving by K = v_rel/2 (tens to a hundred km/s at these periods). At P
with no visible secondary, the companion is small and faint, so the visible star moves by a K1 of a few tens of km/s
at most. Gaia DR3's rv_amplitude_robust (max - min of the epoch velocities after outlier rejection,
reviews/2026-12-01-opus-dr3-rv-census/dr3-rv-all.csv; RVS stars to G_RVS 12) separates the two where the star is
bright enough.
For each of the 121 equal-dip rows (host-table/equal-dips-2P-test.csv) with an amplitude: primary mass from
Earthshine's TIC mass (host-table/earthshine-pop-results-855.csv), else the main-sequence table at the TIC Teff.
Twins at 2P: two stars of that mass, circular, period 2P; with one template on a double-lined spectrum Gaia's
velocity follows one star's line (chosen at random) where the lines are more than 40 km/s apart and the blend's centre
where closer. At P: a companion of mass equal to the minimum radius the depth needs (R2_min in solar units, a
low-mass main-sequence star; at least 0.08 Msun), and of three times that mass, circular. Each is simulated with the
row's transit count at random phases and 5 km/s noise (2,000 draws). Reading: 2P when the span is above the P model's
95th percentile at 3 x R2_min mass and within the twins' 1-99% range scaled down to half (a blend can only shrink it);
P when the span is below the twins' 1st percentile at half amplitude; otherwise open. Rows with RUWE > 1.4 are flagged
(another source in the image can own the velocities).
Run from the repository root: python3 reviews/duet-findings/host-table/equal_dips_rv_span.py
(writes equal-dips-rv-span.csv and equal-dips-rv-span-output.txt)."""
import numpy as np, pandas as pd
HERE = 'reviews/duet-findings/host-table/'
OUT = []
def P_(s): print(s); OUT.append(s)
G, Msun = 6.674e-11, 1.989e30
t = pd.read_csv(HERE + 'equal-dips-2P-test.csv')
e = pd.read_csv(HERE + 'earthshine-pop-results-855.csv').drop_duplicates('review_id').set_index('review_id')
r = pd.read_csv('reviews/2026-12-01-opus-dr3-rv-census/dr3-rv-all.csv', dtype={'source_id': str}).drop_duplicates('review_id')
m = t.merge(r[['review_id', 'rv_amplitude_robust', 'rv_nb_transits', 'rv_chisq_pvalue', 'ruwe', 'grvs_mag']], on='review_id', how='left')
m = m[m.rv_amplitude_robust.notna()].copy()
MS = np.array([(3410, 0.40), (3680, 0.47), (3850, 0.57), (4440, 0.69), (5270, 0.88), (5770, 1.00), (6100, 1.15),
               (6510, 1.32), (6810, 1.46), (7220, 1.61), (8180, 1.9), (9700, 2.3), (12000, 3.0)])
m['M1'] = [e.mass.get(i, np.nan) if np.isfinite(e.mass.get(i, np.nan)) else np.interp(tf, MS[:, 0], MS[:, 1])
           for i, tf in zip(m.review_id, m.teff)]
def vrel(Mtot, Pd): return (2*np.pi*G*Mtot*Msun/(Pd*86400))**(1/3)/1e3
rng = np.random.default_rng(5); nd = 2000; sig = 5.0
rows = []
for _, x in m.iterrows():
    N = int(x.rv_nb_transits); P = x.P_d
    K2P = vrel(2*x.M1, 2*P)/2
    s = np.sin(2*np.pi*rng.uniform(size=(nd, N))); pick = np.where(rng.uniform(size=(nd, N)) < 0.5, 1, -1)
    v = np.where(2*K2P*np.abs(s) > 40, pick*K2P*s, 0.0) + sig*rng.standard_normal((nd, N)); a2 = v.max(1) - v.min(1)
    out = dict(review_id=x.review_id, P_d=P, teff=x.teff, M1=round(x.M1, 2), n_transits=N, span_kms=round(x.rv_amplitude_robust, 1),
               ruwe=round(x.ruwe, 2), K_twins_2P=round(K2P, 1), twins_p01=round(np.percentile(a2, 1), 0), twins_med=round(np.median(a2), 0))
    for lab, M2 in (('P_min', max(x.R2_min, 0.08)), ('P_3x', 3*max(x.R2_min, 0.08))):
        K1 = vrel(x.M1 + M2, P)*M2/(x.M1 + M2)
        v = K1*np.sin(2*np.pi*rng.uniform(size=(nd, N))) + sig*rng.standard_normal((nd, N)); a = v.max(1) - v.min(1)
        out[f'K1_{lab}'] = round(K1, 1); out[f'{lab}_p95'] = round(np.percentile(a, 95), 0)
    sp = x.rv_amplitude_robust
    out['reading'] = ('2P' if (sp > out['P_3x_p95'] and sp > 0.5*out['twins_p01']) else
                      'P' if sp < 0.5*out['twins_p01'] else 'open')
    out['invisible_secondary'] = x.reading; out['parity'] = x.verdict; out['P_excluded_strict'] = x.P_excluded_strict
    out['P_excluded_default'] = x.P_excluded_default
    rows.append(out)
o = pd.DataFrame(rows).sort_values('review_id')
o.to_csv(HERE + 'equal-dips-rv-span.csv', index=False)
P_(f'{len(t)} equal-dip rows; {len(o)} have a Gaia DR3 velocity span (G_RVS <= 12); {int((o.ruwe > 1.4).sum())} of them RUWE > 1.4')
P_(o.reading.value_counts().to_string())
P_('\nagainst the invisible-secondary test (P excluded strict / default only / not excluded):')
grp = np.where(o.P_excluded_strict.astype(str) == 'True', 'strict', np.where(o.P_excluded_default.astype(str) == 'True', 'default only', 'not excluded'))
P_(pd.crosstab(o.reading, grp).to_string())
P_('\nagainst Earthshine\'s parity test:')
P_(pd.crosstab(o.reading, o.parity.fillna('none')).to_string())
cols = ['review_id', 'P_d', 'teff', 'M1', 'n_transits', 'span_kms', 'K_twins_2P', 'twins_p01', 'twins_med', 'K1_P_min', 'P_3x_p95', 'ruwe',
        'reading', 'invisible_secondary', 'parity', 'P_excluded_strict']
P_('\nall rows:')
P_(o[cols].to_string(index=False))
open(HERE + 'equal-dips-rv-span-output.txt', 'w').write('\n'.join(OUT) + '\n')
