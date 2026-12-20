"""R2139 and R2320: Gaia DR4 sees both pairs accelerate on the sky (JerkColour solutions from the house's December 20 pull,
quoted below), and their flank-baseline eclipse times (timing/flank-retime-80139688.csv, -210250484.csv) curve. A
parabola (and a cubic) in time through the per-event times, with each sector's scatter as a floor, gives the line-of-sight
acceleration of the pair at the times' mid-epoch: a_los = 2 c2 c (c2 the quadratic coefficient of the delay). Joined with
DR4's sky-plane acceleration (photocentre; equal to the pair's for a dark third body, which their separations from the
2026 offsets entry point to) it gives a lower bound on the total acceleration, and so on m3 / r^2 = |a| / (4 pi^2)
(Msun, au, yr). The two epochs differ (DR4: 2014.6-2020.1, mean J2017.5; TESS: 2019-2026), so this is a bound of order of
magnitude, not a fit. Needs numpy. Run from the repository root:
Inner masses: DR4's SB1 m1 (FLAME) plus its m2 lower bound (R2139 1.51 + 0.60, R2320 1.18 + 0.40 Msun). For a circular
outer orbit the pair's own orbit is a12 = r m3 / (M12 + m3) with r = sqrt(4 pi^2 m3 / |a|), so the timing's half-range
(a12 sin i at least that) and the total acceleration together bound m3 from below.
  python3 reviews/duet-findings/triples/dr4_jerk_additions.py > reviews/duet-findings/triples/dr4-jerk-additions-output.txt"""
import numpy as np, csv
C_AU_YR = 63241.077; MIN_YR = 1 / (60 * 24 * 365.25)
DR4 = {  # source_id, parallax mas, acceleration (ra, dec) and error mas/yr^2, jerk (ra, dec) mas/yr^3, significance
    'R2139': dict(M12=1.51 + 0.60, tic='80139688', sid='2932534404782349312', plx=2.27945, acc=(0.06950, 0.18222), eacc=(0.00610, 0.00578), jerk=(-0.0321, -0.0145), sig=33.3),
    'R2320': dict(M12=1.18 + 0.40, tic='210250484', sid='5871253420778312064', plx=1.64602, acc=(0.12543, 0.25864), eacc=(0.00408, 0.00470), jerk=(0.0697, -0.0380), sig=63.5)}
for rid, g in DR4.items():
    rows = list(csv.DictReader(open(f'reviews/duet-findings/timing/flank-retime-{g["tic"]}.csv')))
    t = np.array([float(r['btjd']) for r in rows]); y = np.array([float(r['oc_line_min']) for r in rows])
    e = np.array([float(r['err_line_min']) for r in rows]); s = np.array([int(r['sector']) for r in rows])
    yr = (t - t.mean()) / 365.25
    # per-sector floor: inflate errors so each sector's scatter about its own mean is reduced chi2 1
    ef = e.copy()
    for k in set(s):
        m = s == k
        if m.sum() > 2:
            r = y[m] - np.average(y[m], weights=1 / e[m] ** 2); red = np.sum((r / e[m]) ** 2) / (m.sum() - 1)
            ef[m] *= max(1, np.sqrt(red))
    w = 1 / ef ** 2
    out = {}
    for deg in (1, 2, 3):
        X = np.vander(yr, deg + 1); cf, *_ = np.linalg.lstsq(X * np.sqrt(w)[:, None], y * np.sqrt(w), rcond=None)
        chi = np.sum(w * (y - X @ cf) ** 2); cov = np.linalg.inv((X * w[:, None]).T @ X) * max(1, chi / (len(y) - deg - 1))
        out[deg] = (cf, np.sqrt(np.diag(cov)), chi)
        print(f'{rid} (TIC {g["tic"]}): degree {deg}: chi2 {chi:.1f} for {len(y) - deg - 1}')
    cf, ecf, _ = out[2]; c2, ec2 = cf[0], ecf[0]
    alos = 2 * c2 * MIN_YR * C_AU_YR; ealos = 2 * ec2 * MIN_YR * C_AU_YR
    asky = np.hypot(*g['acc']) / g['plx']; easky = np.hypot(g['acc'][0] * g['eacc'][0], g['acc'][1] * g['eacc'][1]) / np.hypot(*g['acc']) / g['plx']
    atot = np.hypot(alos, asky)
    print(f'  sectors {sorted(set(s))}; mid-epoch BTJD {t.mean():.0f}; quadratic term {c2:+.2f} +- {ec2:.2f} min/yr^2 -> a_los {alos:+.3f} +- {ealos:.3f} au/yr^2 (positive: away)')
    print(f'  DR4 sky-plane {np.hypot(*g["acc"]):.4f} mas/yr^2 at parallax {g["plx"]} mas = {asky:.3f} +- {easky:.3f} au/yr^2 (significance {g["sig"]}); jerk {np.hypot(*g["jerk"]) / g["plx"]:.3f} au/yr^3')
    print(f'  total >= {atot:.3f} au/yr^2 -> m3 / r^2 >= {atot / (4 * np.pi ** 2):.4f} Msun/au^2: r <= {np.sqrt(0.1 * 4 * np.pi ** 2 / atot):.1f} au for m3 0.1, '
          f'{np.sqrt(0.5 * 4 * np.pi ** 2 / atot):.1f} au for 0.5, {np.sqrt(1.0 * 4 * np.pi ** 2 / atot):.1f} au for 1.0 Msun')
    span = (t.max() - t.min()) / 365.25; rng = np.ptp([np.average(y[s == k], weights=w[s == k]) for k in set(s)])
    print(f'  timing span {span:.1f} yr, sector means range {rng:.1f} min; a light-travel orbit of semi-amplitude >= {rng / 2:.1f} min needs a12 sin i >= {rng / 2 * 60 / 499.005:.2f} au')
    from scipy.optimize import brentq
    need = rng / 2 * 60 / 499.005
    f = lambda m3: np.sqrt(4 * np.pi ** 2 * m3 / atot) * m3 / (g['M12'] + m3) - need
    m3min = brentq(f, 1e-3, 20); r = np.sqrt(4 * np.pi ** 2 * m3min / atot)
    print(f'  with M12 {g["M12"]:.2f} Msun: m3 >= {m3min:.2f} Msun, at r = {r:.1f} au (outer period about {np.sqrt(r ** 3 / (g["M12"] + m3min)):.1f} yr)')
