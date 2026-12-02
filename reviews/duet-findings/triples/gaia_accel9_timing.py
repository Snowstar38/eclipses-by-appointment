"""Gaia DR3 Acceleration9 solutions of R625, R114 and R1125 as circular outer orbits, tested on TESS eclipse times.

Gaia fits position = x0 + mu tau + g tau^2/2 + gdot tau^3/6 (reference 2016.0, 34 months). A circular photocentre
orbit of period P is, in each sky coordinate, a cos(n t) + b sin(n t): four Thiele-Innes-type constants that enter
linearly. Sampled uniformly over the DR3 span (BTJD -136.1 to 901.5) and fitted with Gaia's cubic, each constant gives
a fixed (g, gdot) in that coordinate, so at every trial P exactly one circular orbit reproduces Gaia's four numbers
(g and gdot in RA and Dec). Its constants give the photocentre semi-major axis a_ph, inclination and phase
(Thiele-Innes inversion; the i / 180 - i and direction-of-motion ambiguity is kept by trying both signs of the
line-of-sight motion). For a dark tertiary the eclipsing pair moves as the photocentre, so its light-travel delay is
a_ph sin i sin(n (t - t0) + w) / (parallax c); a luminous tertiary lighter in light than in mass (beta < B) makes the
pair move further and the delay larger, so the dark case is the smallest delay each P allows.
The delays at the TESS sector-mean times (timing/ruwe-all-sectors-summary.csv for R625 and R114,
timing/ltt-candidates-sectors.csv for R1125; primaries and secondaries, one offset each and a common period refitted)
are compared with the observed means: chi2 against the linear ephemeris alone. P runs over 150-12000 d. The
photocentre semi-major axis also gives the total mass a dark tertiary needs at each P (Kepler's law with the pair's
mass), reported as m3 for an assumed 1.6 Msun pair. A size test fits sinusoids of s times the Gaia-implied
semi-amplitude with period and phase free, and a phase test compares Gaia's own phase with random ones. Uniform sampling stands in for Gaia's scan times, so
P below about half the span is indicative only. Run from the repository root (NumPy, pandas):
  python3 reviews/duet-findings/triples/gaia_accel9_timing.py > reviews/duet-findings/triples/gaia-accel9-timing-output.txt
"""
import csv, math
import numpy as np, pandas as pd

T = 'reviews/duet-findings/timing/'
NSS = 'reviews/2026-12-01-opus-dr3-rv-census/dr3-nss_acceleration_astro.csv'
C_MIN_AU = 499.005 / 60
TAU = np.linspace(-136.1, 901.5, 600); TY = (TAU - 389.0) / 365.25
Q = np.vstack([np.ones_like(TY), TY, TY ** 2 / 2, TY ** 3 / 6]).T
QP = np.linalg.pinv(Q)[2:4]  # rows giving fitted (g, gdot)
PGRID = np.exp(np.linspace(np.log(150), np.log(12000), 400))
M1 = {'R625': 1.0, 'R114': 1.0, 'R1125': 1.0}  # pair = 1.6 x this: an assumed 1.6 Msun


def elements(A, B, F, G):
    u = (A * A + B * B + F * F + G * G) / 2; v = A * G - B * F
    a0 = math.sqrt(u + math.sqrt(max((u + v) * (u - v), 0.0)))
    i = math.acos(max(-1.0, min(1.0, v / a0 ** 2)))
    wpO = math.atan2(B - F, A + G); wmO = math.atan2(-B - F, A - G)
    return a0, i, (wpO + wmO) / 2


def m3_needed(a_au, Py, M12):
    q = a_au ** 3 / Py ** 2  # pair orbit about the barycentre: m3^3 / (M12 + m3)^2
    m = np.exp(np.linspace(np.log(1e-3), np.log(1e4), 6000))
    f = m ** 3 / (M12 + m) ** 2
    return float(np.interp(q, f, m, right=np.inf))


nss = {r['review_id']: r for r in csv.DictReader(open(NSS))}
rows = []
sec_all = pd.concat([pd.read_csv(T + 'ruwe-all-sectors-summary.csv').drop_duplicates(), pd.read_csv(T + 'ltt-candidates-sectors.csv')])
for rid in ('R625', 'R114', 'R1125'):
    r = nss[rid]; plx = float(r['parallax'])
    g = np.array([float(r['accel_ra']), float(r['deriv_accel_ra']), float(r['accel_dec']), float(r['deriv_accel_dec'])])
    ge = np.array([float(r['accel_ra_error']), float(r['deriv_accel_ra_error']), float(r['accel_dec_error']), float(r['deriv_accel_dec_error'])])
    s = sec_all[(sec_all.review_id == rid) & (sec_all.err_min > 0)].drop_duplicates(['sector', 'kind'])
    t = s.btjd.values; y = s.oc_min.values; e = s.err_min.values; sec = (s.kind == 'sec').values.astype(float)
    x = (t - t.mean()) / 1000
    Bm = np.column_stack([np.ones_like(x), x] + ([sec] if sec.any() else []))
    W = 1 / e
    def chi2(model):
        c = np.linalg.lstsq(Bm * W[:, None], (y - model) * W, rcond=None)[0]
        return float(np.sum(((y - model - Bm @ c) * W) ** 2))
    c2lin = chi2(np.zeros_like(y))
    print(f"{rid}: Gaia Acceleration9 g = ({g[0]:+.2f}, {g[2]:+.2f}) mas/yr^2, gdot = ({g[1]:+.2f}, {g[3]:+.2f}) mas/yr^3 "
          f"(errors {ge[0]:.2f}-{ge.max():.2f}); parallax {plx:.3f} mas; angle between g and gdot "
          f"{math.degrees(math.acos(np.dot(g[[0, 2]], g[[1, 3]]) / np.linalg.norm(g[[0, 2]]) / np.linalg.norm(g[[1, 3]]))):.0f} deg; "
          f"|gdot|/|g| = {np.linalg.norm(g[[1, 3]]) / np.linalg.norm(g[[0, 2]]):.2f} /yr (2 pi / that = {2 * math.pi / (np.linalg.norm(g[[1, 3]]) / np.linalg.norm(g[[0, 2]])):.1f} yr)")
    print(f"   TESS: {int((sec == 0).sum())} primary and {int(sec.sum())} secondary sector means over {np.ptp(t) / 365.25:.1f} yr; "
          f"linear ephemeris chi2 {c2lin:.1f} for {len(y) - Bm.shape[1]} dof")
    M12 = 1.6 * M1[rid]
    res = []
    for P in PGRID:
        n = 2 * math.pi / (P / 365.25)
        cb = np.vstack([np.cos(n * TY), np.sin(n * TY)])  # unit tracks
        Mk = QP @ cb.T  # 2x2: (g, gdot) from (a, b)
        try:
            ra = np.linalg.solve(Mk, g[[0, 1]]); de = np.linalg.solve(Mk, g[[2, 3]])
        except np.linalg.LinAlgError:
            continue
        # sky track: dec = A X + F Y, ra = B X + G Y with X = cos(n tau), Y = sin(n tau), tau from 2016.0
        A_, F_ = de; B_, G_ = ra
        a0, inc, w = elements(A_, B_, F_, G_)
        a_au = a0 / plx; Py = P / 365.25
        tt = (t - 389.0) / 365.25
        z = a_au * math.sin(inc) * np.sin(n * tt + w) * C_MIN_AU  # minutes
        c2 = min(chi2(z), chi2(-z))
        res.append((P, a0, math.degrees(inc), a_au * math.sin(inc) * C_MIN_AU, m3_needed(a_au, Py, M12), c2))
    R = np.array(res)
    ok = R[:, 5] < c2lin + 4
    print('   circular orbits matched exactly to Gaia; P ranges where the dark-tertiary delay fits the TESS means no worse than a linear ephemeris (+4):')
    # contiguous ranges
    rng, start = [], None
    for k in range(len(R)):
        if ok[k] and start is None:
            start = k
        if (not ok[k] or k == len(R) - 1) and start is not None:
            end = k if ok[k] else k - 1; rng.append((R[start, 0], R[end, 0], R[start:end + 1, 4].min(), R[start:end + 1, 4].max())); start = None
    print('      ' + ('; '.join(f'{lo:.0f}-{hi:.0f} d (dark m3 {mlo:.2f}-{mhi:.2f} Msun)' for lo, hi, mlo, mhi in rng) if rng else 'none'))
    best = R[np.argmin(R[:, 5])]
    print(f"   best: P {best[0]:.0f} d, a_ph {best[1]:.2f} mas, i {best[2]:.0f} deg, delay semi-amplitude {best[3]:.2f} min, "
          f"chi2 {best[5]:.1f} (linear {c2lin:.1f}), dark m3 {best[4]:.2f} Msun")
    for P0 in (300, 500, 700, 1000, 1500, 2000, 3000, 5000, 8000):
        k = np.argmin(abs(R[:, 0] - P0)); v = R[k]
        print(f"      P {v[0]:6.0f} d: a_ph {v[1]:6.2f} mas, i {v[2]:3.0f} deg, delay semi-amplitude {v[3]:7.2f} min, dark m3 {v[4]:7.2f} Msun, timing chi2 {v[5]:8.1f}")
    rows.append(pd.DataFrame(R, columns=['P_d', 'a_ph_mas', 'i_deg', 'ltt_semiamp_min', 'm3_dark', 'timing_chi2']).assign(rid=rid))
    # Size test: sinusoids of s times the Gaia-implied semi-amplitude, P (where the dark m3 <= 1.5 Msun) and phase free.
    phys = R[(R[:, 4] <= 1.5) & (R[:, 0] >= 500)]
    print(f"   at P {phys[:, 0].min():.0f}-{phys[:, 0].max():.0f} d (dark m3 <= 1.5 Msun) Gaia implies a delay semi-amplitude of "
          f"{phys[:, 3].min():.1f}-{phys[:, 3].max():.1f} min (dark m3 {phys[:, 4].min():.2f}-{phys[:, 4].max():.2f}); TESS mean O-C range "
          f"{np.ptp(y[sec == 0]):.1f} min (primaries)")
    line = '   size test, best chi2 over P and phase for s x that semi-amplitude:'
    for sc in (0.25, 0.5, 0.75, 1.0, 1.5, 2.0, 4.0):
        b = min(chi2(sc * A * np.sin(2 * math.pi / P * (t - 389.0) + ph)) for P, A in zip(phys[::2, 0], phys[::2, 3])
                for ph in np.linspace(0, 2 * math.pi, 48, endpoint=False))
        line += f'  s {sc}: {b:.0f}'
    print(line)
    # Phase test: Gaia's own phase against random phases (one phase at 2016.0 per trial, the same P and amplitudes).
    rng = np.random.default_rng(1); obs = phys[:, 5].min(); mins = []
    for _ in range(200):
        ph = rng.uniform(0, 2 * math.pi)
        mins.append(min(chi2(A * np.sin(2 * math.pi / P * (t - 389.0) + ph)) for P, A in zip(phys[:, 0], phys[:, 3])))
    print(f"   phase test: Gaia's orbits reach chi2 {obs:.1f}; random phases reach that or less in {100 * np.mean(np.array(mins) <= obs):.0f}% of 200 trials")
pd.concat(rows).to_csv('reviews/duet-findings/triples/gaia-accel9-timing.csv', index=False, float_format='%.4g')
