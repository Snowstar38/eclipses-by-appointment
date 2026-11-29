"""Accepted systems that are TESS Objects of Interest, with their dispositions and, where Gaia has an
SB1 orbit at the same period, the companion's minimum mass. Run from the repository root."""
import json
import pandas as pd
t = pd.read_csv('reviews/2026-11-05-catalogue-recovery/catalogues/toi.csv', low_memory=False)
a = pd.read_csv('accepted-systems.csv')
cs = pd.read_csv('reviews/duet-findings/gaia-geometry/companion-size.csv').set_index('review_id')
m = a.merge(t, left_on='tic', right_on='TIC ID')
print(f'{m.review_id.nunique()} of {len(a)} accepted systems are TOIs (TOI table in the repository: {len(t)} rows)')
for _, r in m.iterrows():
    line = (f"{r.review_id} ({r.tier}) = TOI-{r.TOI:.2f}: TESS {r['TESS Disposition']}, TFOPWG {r['TFOPWG Disposition']}, "
            f"alerted {r['Date TOI Alerted (UTC)']}; P {r['Period (days)']:.6f} d, depth {r['Depth (ppm)']:.0f} ppm, "
            f"planet radius {r['Planet Radius (R_Earth)']:.1f} R_E; comment: {r['Comments']}")
    if r.review_id in cs.index:
        c = cs.loc[r.review_id]
        g = json.load(open(c.source))[str(r.tic)]
        line += (f"\n    Gaia SB1 P {g['period_days']:.6f} +- {g['period_error_days']:.6f} d, f(M) {g['mass_function_solar']:.5f} Msun, "
                 f"minimum companion {g['minimum_m2_solar']:.3f} Msun for m1 {g['assumed_m1_solar']:.2f}; eclipse "
                 f"{g['closest']['offset_days']:+.3f} d from conjunction kind {g['closest']['kind']} (Gaia error {g['closest']['gaia_covariance_linear_error_days']:.3f} d)")
    print(line)
