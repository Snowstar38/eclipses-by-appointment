"""Do Gaia's SB2 separations leave room for each eclipse and the system's light?

For every accepted system with a Gaia SB2 orbit at the eclipse period (masses/sb2-masses.csv) and a tabled depth and
duration (paper Table A1c), the eclipse duration on Gaia's orbit fixes the chord: half-chord = v_sky T14 / 2, with
v_sky = 2 pi a sin i (1 + e sin(nu + omega)) / (P sqrt(1 - e^2)) at each conjunction (the faster of the two is used, which
allows the most room). Over all pairs (R_E, R_C) with that chord, the brightest that still makes the primary depth
(uniform disks, overlap x 1.3 for limb darkening; companion surface brightness = secondary/primary depth, or 1 where
no secondary is tabled, which again allows the most room) sets the most light the system can have and still show
that depth, third light included (overlap / depth), expressed as the radius of one star at the eclipsed star's
surface brightness, R_max. The TIC radius (from the parallax and Teff, as for a single star) is compared with
it: R_TIC / R_max > 1 means Gaia's separation is too small for the eclipse and the light together, or the duration is.
Run from the repository root: python3 reviews/duet-findings/masses/sb2_chord_light.py
Needs numpy and pandas. Writes sb2-chord-light.csv and sb2-chord-light-output.txt here.
"""
import os, re, html
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
F_LD = 1.3


def table_a1c():
    rows = {}; L = open('paper.html', encoding='utf8').read().split('\n')
    i = next(j for j, x in enumerate(L) if x.strip() == '<tr><td>A28</td><td>20&ndash;21</td><td>5</td><td>34.1</td></tr>')
    lo = max(j for j in range(i) if '<table' in L[j]); hi = min(j for j in range(i, len(L)) if '</table>' in L[j])
    for line in L[lo:hi]:
        m = re.fullmatch(r'<tr><td>([AR]\d+)</td><td>([^<]*)</td><td>([^<]*)</td><td>([^<]*)</td></tr>', line.strip())
        if not m: continue
        num = lambda x: (lambda v: np.mean([float(u) for u in v]) if v else np.nan)(re.findall(r'[\d.]+', html.unescape(x)))
        rows.setdefault(m.group(1), (num(m.group(2)), num(m.group(3)), num(m.group(4))))
    return pd.DataFrame.from_dict(rows, orient='index', columns=['depth_pct', 'sec_pct', 'T14_h'])


def overlap(R, r, d):
    R, r, d = np.broadcast_arrays(R, r, d); out = np.zeros(R.shape)
    full = d <= np.abs(R - r); out[full] = np.pi*np.minimum(R, r)[full]**2
    part = (d < R + r) & ~full
    Rp, rp, dp = R[part], r[part], d[part]
    a = rp**2*np.arccos(np.clip((dp**2 + rp**2 - Rp**2)/(2*dp*rp), -1, 1)); b = Rp**2*np.arccos(np.clip((dp**2 + Rp**2 - rp**2)/(2*dp*Rp), -1, 1))
    out[part] = a + b - 0.5*np.sqrt(np.clip((-dp + rp + Rp)*(dp + rp - Rp)*(dp - rp + Rp)*(dp + rp + Rp), 0, None))
    return out


def r_max(half, d1, S):
    RE, RC = np.meshgrid(np.linspace(0.05, 6*half + 5, 900), np.linspace(0.05, 6*half + 5, 900))
    s = RE + RC; ok = s > half
    d = np.sqrt(np.where(ok, s**2 - half**2, 0)); L = RE**2 + S*RC**2
    A = F_LD*overlap(RE, RC, d)/np.pi
    good = ok & (A/L >= d1)            # the pair's own light can carry the depth; third light may add up to A/d1
    return np.sqrt((A[good]/d1).max()) if good.any() else np.nan


def main():
    m = pd.read_csv(os.path.join(HERE, 'sb2-masses.csv')).set_index('review_id')
    w = pd.read_csv(os.path.join(HERE, 'sb2-eclipsing.csv')).drop_duplicates('review_id').set_index('review_id').omega
    T = table_a1c()
    m = m[m.accepted & m.same_period].join(T, how='left').join(w)
    rows = []
    for rid, r in m.iterrows():
        if not (np.isfinite(r.depth_pct) and np.isfinite(r.T14_h)): continue
        om = np.radians(r.omega if np.isfinite(r.omega) else 90.0)
        # sky speed factor at the conjunctions nu = 90 - omega and 270 - omega: (1 + e cos nu)/sqrt(1 - e^2)
        vA = (1 + r.e*np.cos(np.pi/2 - om)); vB = (1 + r.e*np.cos(1.5*np.pi - om))
        half = np.pi*r.asini_Rsun/(r.P*24)*r.T14_h*max(vA, vB)/np.sqrt(1 - r.e**2)
        S = r.sec_pct/r.depth_pct if np.isfinite(r.sec_pct) and r.sec_pct > 0 else 1.0
        S = min(S, 1.0)
        R = r_max(half, r.depth_pct/100, S)
        rows.append(dict(review_id=rid, P=r.P, e=r.e, asini=r.asini_Rsun, depth_pct=r.depth_pct, sec_pct=r.sec_pct, T14_h=r.T14_h,
                         half_chord=half, R_max=R, R_tic=r.rad, lumclass=r.lumclass, Teff=r.Teff, ratio=r.rad/R,
                         T14_for_tic_h=r.P*24/np.pi*np.arcsin(min((r.rad*(1 + np.sqrt(r.depth_pct/100)))/r.asini_Rsun, 1))*np.sqrt(1 - r.e**2)/max(vA, vB)))
    D = pd.DataFrame(rows).sort_values('ratio', ascending=False)
    D.round(3).to_csv(os.path.join(HERE, 'sb2-chord-light.csv'), index=False)
    out = open(os.path.join(HERE, 'sb2-chord-light-output.txt'), 'w')
    print(f'{len(D)} accepted eclipsing SB2s at the eclipse period with a tabled depth and duration', file=out)
    print(f'R_TIC / R_max: median {D.ratio.median():.2f}; above 1: {", ".join(f"{a} {b:.2f}" for a, b in D[D.ratio > 1][["review_id", "ratio"]].values)}', file=out)
    print(D.round(2).to_string(index=False), file=out)
    out.close()


if __name__ == '__main__':
    main()
