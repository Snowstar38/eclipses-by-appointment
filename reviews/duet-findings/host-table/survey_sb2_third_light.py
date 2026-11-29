"""Whose lines did GALAH see? Survey double-lined spectra against the eclipsing companion's share of the light.

Data: survey-velocity-population.csv (errata's matches of host rows to single GALAH spectra, Traven et al. 2020:
dv_max is the separation of the two components in one spectrum) and Earthshine's 855-row fits
(earthshine-pop-results-855.csv: primary depth, T23/T14, secondary depth, TIC radius, mass).
Rows kept: a real secondary at P (Earthshine, SNR >= 15, depth >= 2 ppt), so the orbit and the companion's surface
brightness are measured. When the occultation is total, its depth is the companion's share of the TESS-band light;
a cooler companion gives a smaller share in GALAH's optical band.
The pair's own relative orbital speed: Krel = (2 pi G (M1 + M2) / P)^(1/3), M1 the TIC mass (1 Msun if none), M2 the
main-sequence mass of R2 = R1 sqrt(depth / 1.15) (R = M^0.9). If GALAH measured the eclipsing pair's own two stars,
dv/Krel = |sin| of a random orbital phase (times sin i, about 1): median 0.71, and P(dv/Krel < x) = (2/pi) asin(x).
Run from the repository root: python3 reviews/duet-findings/host-table/survey_sb2_third_light.py
Needs numpy, pandas and SciPy. Writes survey-sb2-third-light.csv and survey-sb2-third-light-output.txt here.
"""
import os
import numpy as np, pandas as pd
from scipy.stats import mannwhitneyu, binom, kstest

HERE = os.path.dirname(os.path.abspath(__file__))
FAINT = 20.0   # ppt: companion under 2% of the TESS light


def main():
    v = pd.read_csv(os.path.join(HERE, 'survey-velocity-population.csv')).set_index('row')
    e = pd.read_csv(os.path.join(HERE, 'earthshine-pop-results-855.csv')).set_index('review_id')
    x = v.join(e[['depth_fit_ppt', 'T23_over_T14', 'sec_depth_ppt', 'sec_real', 'sec_snr', 'sec_phase', 'teff', 'rad', 'mass']], how='left')
    x = x[(x.sec_real == True) & (x.sec_snr >= 15) & (x.sec_depth_ppt >= 2)].copy()
    k = np.sqrt(x.depth_fit_ppt/1e3/1.15); M2 = (k*x.rad)**(1/0.9); M1 = x.mass.fillna(1.0)
    x['Krel'] = (2*np.pi*6.674e-11/(x.P_d*86400))**(1/3)*((M1 + M2)*1.989e30)**(1/3)/1e3
    x['dv_over_Krel'] = x.dv_max/x.Krel; x['faint'] = x.sec_depth_ppt < FAINT
    x.round(3).to_csv(os.path.join(HERE, 'survey-sb2-third-light.csv'))
    out = open(os.path.join(HERE, 'survey-sb2-third-light-output.txt'), 'w'); say = lambda *a: print(*a, file=out)
    say(f'{len(x)} GALAH double-lined host rows with a real secondary at P ({", ".join(f"{g} {n}" for g, n in x.group.value_counts().items())})')
    cdf = lambda q: 2/np.pi*np.arcsin(np.clip(q, 0, 1))
    for lab, s in (('companion under 2% of the TESS light (secondary < 20 ppt)', x[x.faint]), ('companion 2% or more', x[~x.faint])):
        n = len(s); below = int((s.dv_over_Krel < 0.3).sum())
        say(f'\n{lab}: {n} rows; secondary median {s.sec_depth_ppt.median():.1f} ppt; T23/T14 median {s.T23_over_T14.median():.2f}')
        say(f'   dv median {s.dv_max.median():.0f} km/s; dv/Krel median {s.dv_over_Krel.median():.2f} (pair\'s own lines: 0.71); '
            f'{below} of {n} below 0.3 (expected {n*cdf(0.3):.1f}; binomial chance of {below} or more {binom.sf(below - 1, n, cdf(0.3)):.1e}); '
            f'KS against random phase p = {kstest(s.dv_over_Krel.clip(0, 1), cdf).pvalue:.1e}')
    say(f'\nfaint against bright, dv/Krel: Mann-Whitney p = {mannwhitneyu(x[x.faint].dv_over_Krel, x[~x.faint].dv_over_Krel).pvalue:.1e}')
    say('\nrobustness (faint median, bright median, Mann-Whitney p):')
    for c in (10, 15, 30, 50):
        f, b = x[x.sec_depth_ppt < c], x[x.sec_depth_ppt >= c]
        say(f'   cut {c} ppt: {len(f)} faint rows, {f.dv_over_Krel.median():.2f} against {b.dv_over_Krel.median():.2f}, p = {mannwhitneyu(f.dv_over_Krel, b.dv_over_Krel).pvalue:.1e}')
    for lo, hi in ((0, 5), (5, 1e9)):
        s = x[(x.P_d >= lo) & (x.P_d < hi)]; f, b = s[s.faint], s[~s.faint]
        say(f'   P {lo}-{hi if hi < 1e9 else "up"} d: {len(f)} faint, {len(b)} bright, {f.dv_over_Krel.median():.2f} against {b.dv_over_Krel.median():.2f}, p = {mannwhitneyu(f.dv_over_Krel, b.dv_over_Krel).pvalue:.1e}')
    say('   GALAH needs resolvable lines, so it misses small separations; that bias works against this result.')
    say('\nfaint rows:'); say(x[x.faint].sort_values('sec_depth_ppt')[['group', 'P_d', 'dv_max', 'Krel', 'dv_over_Krel', 'depth_fit_ppt', 'sec_depth_ppt', 'sec_phase', 'T23_over_T14']].round(2).to_string())
    out.close()


if __name__ == '__main__':
    main()
