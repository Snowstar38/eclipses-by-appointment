"""Gaia DR4 epoch velocities against the light-travel orbits that the eclipse times allow (R1121, R1903).

The eclipse times (TESS sector means and the house's ASAS-SN ground blocks, asassn/ltt_ground_ecc.py's data and grid:
outer period P3 300-8,000 d, e 0-0.9, omega in 15-deg steps, periastron phase in 0.02 steps, the physical cut of its
--phys mode) leave a family of eccentric light-travel orbits within chi2 +4 of the best. Each one predicts the pair's
centre-of-mass velocity, v = c d(delay)/dt, over Gaia's 2014-2019 epochs, years before most of the times, with no
free parameter. Gaia's epoch velocities (one per transit, the pair's light blended: rv_assumed_sb2 false) carry the
inner orbit too, so every fit here has a systemic velocity and the inner orbit's sine and cosine at the eclipse
ephemeris's phase free (circular inner orbit). Compared, with each epoch's error scaled so that a model-free outer term
(line + parabola in time) gives chi2/dof = 1:
  no outer orbit; each timing solution's predicted curve (k = 1); the same scaled by a free k; a line + parabola.
Then the timing and velocity chi2 are added, which narrows the outer period.
Velocities: timing/<row>-dr4-epoch-rv.csv (the house's DR4 epoch fetch; valid = rv_validity_flag or invalid reason 8;
BTJD = obs_time_rv - 1802.5). Writes timing/ltt-rv-test-<row>-output.txt.
    python3 ltt_rv_test.py R1121 [R1903]"""
import os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, 'asassn'))
import ltt_ground_ecc as L  # noqa: E402
CKMS = 299792.458


def family(row):
    e, groups, y, s, n, kind = L.load(row)
    L.PHYS = (2.0, 2.0, e['p'])
    gg = groups; idx = np.r_[[0], np.cumsum([len(g) for g in gg])][:-1]; cnt = np.array([len(g) for g in gg])
    allt = np.concatenate(gg); W = 1/s
    X0 = np.column_stack([np.ones_like(n), n])*W[:, None]; yw = y*W
    Q, _ = np.linalg.qr(X0); yr = yw - Q @ (Q.T @ yw); chi_line = float(yr @ yr)
    out = []
    for p3 in L.P3S:
        Mb = np.mod(2*np.pi*(allt[None, :]/p3 - L.PHS[:, None]), 2*np.pi)
        for ec in L.ES:
            E = Mb.copy()
            for _ in range(30): E = E - (E - ec*np.sin(E) - Mb)/(1 - ec*np.cos(E))
            v = 2*np.arctan2(np.sqrt(1 + ec)*np.sin(E/2), np.sqrt(1 - ec)*np.cos(E/2)); r = (1 - ec*ec)/(1 + ec*np.cos(v))
            for w in (L.WS if ec > 0 else L.WS[:1]):
                f = r*np.sin(v + w) + ec*np.sin(w)
                col = np.add.reduceat(f, idx, axis=1)/cnt[None, :]; cw = col*W[None, :]
                cr = cw - (cw @ Q) @ Q.T; num = cr @ yr; den = np.einsum('ij,ij->i', cr, cr)
                chi = chi_line - num**2/den; A = num/den
                chi = np.where(L.feasible(np.abs(A), p3, ec), chi, np.inf)
                for j in np.where(np.isfinite(chi))[0]:
                    out.append((p3, ec, w, L.PHS[j], chi[j], A[j]))
    F = pd.DataFrame(out, columns=['p3', 'e', 'w', 'ph', 'chi_t', 'A'])
    return e, F, chi_line, len(y)


def vpred(t, p3, ec, w, ph, A, h=0.5):
    d = lambda tt: A/1440*L.shape(tt, p3, ec, w, ph)
    return CKMS*(d(t + h) - d(t - h))/(2*h)


def main():
    rows = [a for a in sys.argv[1:] if not a.startswith('-')] or ['R1121']
    for row in rows:
        OUT = []
        say = lambda *a: (print(*a, flush=True), OUT.append(' '.join(str(x) for x in a)))
        d = pd.read_csv(os.path.join(HERE, f'{row.lower()}-dr4-epoch-rv.csv'))
        d = d[d.rv_validity_flag.astype(str).str.lower().isin(['true', '1']) | (d.rv_invalid_reason == 8)]
        t = d.obs_time_rv.values - 1802.5; v = d.radial_velocity.values; er = d.radial_velocity_error.values
        e, F, chi_line, ny = family(row)
        ph = 2*np.pi*(t - e['t0'])/e['p']; base = np.c_[np.ones_like(t), np.sin(ph), np.cos(ph)]
        yrs = (t - 1000)/365.25
        def wfit(A, sig):
            w = 1/sig**2; c = np.linalg.solve(A.T @ (A*w[:, None]), A.T @ (w*v)); r = v - A @ c
            return c, float(np.sum(w*r*r)), np.linalg.inv(A.T @ (A*w[:, None]))
        _, x_quad, _ = wfit(np.c_[base, yrs, yrs**2], er); scale = np.sqrt(x_quad/(len(t) - 5)); sig = er*scale
        say(f"{row}: {len(t)} DR4 epoch velocities, BTJD {t.min():.0f}-{t.max():.0f} (median error {np.median(er):.2f} km/s, "
            f"scaled by {scale:.2f}); eclipse ephemeris T0 {e['t0']:.5f}, P {e['p']:.7f} d; {ny} timing points")
        c0, x0, cv0 = wfit(base, sig)
        say(f"  inner orbit only: chi2 {x0:.1f} for {len(t) - 3}; systemic {c0[0]:+.2f}, sine {c0[1]:+.2f} +- {np.sqrt(cv0[1, 1]):.2f}, "
            f"cosine {c0[2]:+.2f} +- {np.sqrt(cv0[2, 2]):.2f} km/s (the inner orbit at the eclipses' phase)")
        cq, xq, cvq = wfit(np.c_[base, yrs, yrs**2], sig)
        say(f"  inner + line + parabola: chi2 {xq:.1f} for {len(t) - 5}; slope {cq[3]:+.2f} +- {np.sqrt(cvq[3, 3]):.2f} km/s/yr, "
            f"curvature {cq[4]:+.2f} +- {np.sqrt(cvq[4, 4]):.2f} km/s/yr^2 (at BTJD 1000)")
        cmin = F.chi_t.min(); fam = F[F.chi_t < cmin + 4].copy()
        say(f"  timing: best light-travel chi2 {cmin:.1f} (line alone {chi_line:.1f}); {len(fam)} trial orbits within +4, "
            f"P3 {L.runs(sorted(set(fam.p3)))} d")
        x1, kk, ke, xk = [], [], [], []
        for r in fam.itertuples():
            vp = vpred(t, r.p3, r.e, r.w, r.ph, r.A)
            c, x, _ = wfit(base, sig); w = 1/sig**2
            cc = np.linalg.solve(base.T @ (base*w[:, None]), base.T @ (w*(v - vp))); x1.append(float(np.sum(w*(v - vp - base @ cc)**2)))
            ck, xx, cvk = wfit(np.c_[base, vp], sig); kk.append(ck[3]); ke.append(np.sqrt(cvk[3, 3])); xk.append(xx)
        fam['chi_rv'] = x1; fam['k'] = kk; fam['k_err'] = ke; fam['chi_rv_k'] = xk
        q = np.percentile(fam.chi_rv, [0, 50, 100])
        say(f"  each timing orbit's predicted velocity curve (k = 1, nothing fitted but the systemic velocity and inner orbit): "
            f"chi2 {q[0]:.1f} / {q[1]:.1f} / {q[2]:.1f} (min / median / max) for {len(t) - 3}, against {x0:.1f} with no outer orbit")
        b = fam.loc[fam.chi_rv.idxmin()]
        say(f"    best: P3 {b.p3:.0f} d, e {b.e:.1f}, omega {np.degrees(b.w):.0f}, A {b.A:+.1f} min (timing chi2 {b.chi_t:.1f}); "
            f"with k free k {b.k:.2f} +- {b.k_err:.2f}")
        good = fam[fam.chi_rv < x0]
        say(f"    {len(good)} of {len(fam)} predicted curves fit better than no outer orbit; k free over the family: median "
            f"{np.median(fam.k):.2f}, share with |k - 1| < 2 sigma {np.mean(np.abs(fam.k - 1) < 2*fam.k_err):.2f}")
        fam['chi_j'] = fam.chi_t + fam.chi_rv; cj = fam.chi_j.min()
        # joint over every trial (not only the timing family): compute chi_rv for trials within +25 of the timing best
        wide = F[F.chi_t < cmin + 25].copy(); xr = []
        for r in wide.itertuples():
            vp = vpred(t, r.p3, r.e, r.w, r.ph, r.A); w = 1/sig**2
            cc = np.linalg.solve(base.T @ (base*w[:, None]), base.T @ (w*(v - vp))); xr.append(float(np.sum(w*(v - vp - base @ cc)**2)))
        wide['chi_j'] = wide.chi_t + np.array(xr); cj = wide.chi_j.min(); okj = wide[wide.chi_j < cj + 4]
        bj = wide.loc[wide.chi_j.idxmin()]
        say(f"  timing + velocities: best chi2 {cj:.1f} at P3 {bj.p3:.0f} d, e {bj.e:.1f}, omega {np.degrees(bj.w):.0f}, A {bj.A:+.1f} min "
            f"(timing {bj.chi_t:.1f}, velocities {bj.chi_j - bj.chi_t:.1f}); within +4: P3 {L.runs(sorted(set(okj.p3)))} d, "
            f"e {okj.e.min():.1f}-{okj.e.max():.1f}, |A| {okj.A.abs().min():.0f}-{okj.A.abs().max():.0f} min")
        m3 = [L.m3_from_A(abs(r.A), r.p3, 2.0) for r in okj.itertuples()]
        say(f"    minimum third-body mass over those (pair 2 Msun, edge-on): {min(m3):.2f}-{max(m3):.2f} Msun")
        open(os.path.join(HERE, f'ltt-rv-test-{row.lower()}-output.txt'), 'w').write('\n'.join(OUT) + '\n')


if __name__ == '__main__':
    main()
