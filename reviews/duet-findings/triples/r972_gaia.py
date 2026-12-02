"""R972 (TIC 468704546, 1.663-d eclipsing pair): what Gaia DR3 says about which star eclipses and what its
5.1-yr AstroSpectroSB1 orbit is.
1. RV scatter: the DR3 radial_velocity_error of a bright star is sqrt(pi/(2N)) times the scatter of its epoch RVs,
   so the dominant spectrum's epoch-RV scatter follows; compare with the K1 the G dwarf would have if it were the
   eclipsing pair's primary (companion from the eclipse fit's surface-brightness ratio, triples/r972_light.py).
2. Photocentre orbit from the Thiele-Innes constants (Monte Carlo over their errors, no covariance) in au at the
   orbital-solution parallax.
3. Light and mass budget: a G dwarf plus an eclipsing pair of two main-sequence dwarfs, total M_G within reach of
   Gaia's G and parallax (A_G 0-0.25 mag), photocentre a_rel (m_EB/M - beta_G) and the pair's own orbit a_rel m_A/M;
   and the dark-companion alternative (photocentre = the eclipsing pair).
4. Eclipse timing (sector means of both eclipses, timing/shallow-sweep-both-eclipses-events.csv) against Gaia's
   P, e, periastron time and omega; how often random orbital phases do as well; the 2027 forecast (s121-122).
Needs numpy only; reads triples/r972-gaia-dr3.csv. Run from the repository root:
  python3 reviews/duet-findings/triples/r972_gaia.py > reviews/duet-findings/triples/r972-gaia-output.txt"""
import csv, numpy as np
D = 'reviews/duet-findings/'
g = {r['quantity']: (r['value'], r['error']) for r in csv.DictReader(open(D + 'triples/r972-gaia-dr3.csv'))}
f = lambda k: float(g[k][0]); fe = lambda k: float(g[k][1])
rng = np.random.default_rng(972)
AUM0 = 499.005 / 60

# 1. epoch-RV scatter of the spectrum Gaia measured
N, eps = f('rv_nb_transits'), fe('radial_velocity')
sig = np.sqrt(max(eps**2 - 0.11**2, 0) * 2 * N / np.pi)
print(f"1. Gaia DR3 RVs: {int(N)} transits, radial_velocity_error {eps:.2f} km/s -> epoch scatter {sig:.1f} km/s; "
      f"rv_amplitude_robust {f('rv_amplitude_robust'):.1f} km/s")
for m1, m2 in ((1.0, 0.78), (1.0, 0.6), (1.0, 0.4)):
    K1 = 212.9 * m2 / ((m1 + m2) ** (2 / 3) * 1.662929 ** (1 / 3)) * np.sin(np.radians(80))
    print(f"   if the G dwarf ({m1} Msun) were the eclipsing primary with a {m2} Msun companion: K1 {K1:.0f} km/s, "
          f"scatter {K1/np.sqrt(2):.0f}, robust amplitude ~{2*K1:.0f} km/s")

# 2. photocentre orbit
A, B, F, G = (f(k + '_thiele_innes') for k in 'abfg'); eA, eB, eF, eG = (fe(k + '_thiele_innes') for k in 'abfg')
plx = f('parallax'); P = f('period'); e = f('eccentricity'); Tp = 389.0 + f('t_periastron')
def geo(A, B, F, G):
    u = (A*A + B*B + F*F + G*G) / 2; v = A*G - B*F; a = np.sqrt(u + np.sqrt(u*u - v*v))
    k1 = np.hypot(A + G, B - F); k2 = np.hypot(A - G, B + F)
    w = (np.arctan2(B - F, A + G) + np.arctan2(-B - F, A - G)) / 2
    return a, np.degrees(np.arccos((k1 - k2) / (k1 + k2))), np.degrees(w) % 180
a0, i0, w0 = geo(A, B, F, G)
aS, iS, _ = geo(*(rng.normal(x, s, 40000) for x, s in ((A, eA), (B, eB), (F, eF), (G, eG))))
pa = np.percentile(aS / plx, [2.5, 16, 50, 84, 97.5])
print(f"\n2. photocentre orbit: P {P:.0f} +- {fe('period'):.0f} d, e {e:.3f}, a {a0:.2f} mas = {a0/plx:.2f} au at "
      f"parallax {plx:.3f} mas, i {i0:.1f} deg, omega {w0:.0f} or {w0+180:.0f} deg")
print(f"   a (au) 2.5/16/50/84/97.5%: {np.round(pa, 2)}; i 16-84%: {np.round(np.percentile(iS, [16, 84]), 1)}")
MGtot = f('phot_g_mean_mag') + 5 * np.log10(plx / 100)
print(f"   M_G of the whole system {MGtot:.2f} (no extinction)")

# 3. light and mass budget (main-sequence table after Pecaut & Mamajek: mass, Teff, M_V, BP-RP, V-G)
T = np.array([[0.37, 3430, 10.90, 2.40, 0.95], [0.44, 3560, 10.30, 2.20, 0.80], [0.50, 3660, 9.50, 2.00, 0.68],
              [0.57, 3850, 8.86, 1.84, 0.58], [0.63, 4070, 8.15, 1.65, 0.50], [0.70, 4410, 7.36, 1.43, 0.40],
              [0.73, 4600, 7.06, 1.35, 0.35], [0.78, 4830, 6.70, 1.22, 0.30], [0.82, 5040, 6.33, 1.10, 0.25],
              [0.88, 5280, 5.86, 0.98, 0.20], [0.94, 5490, 5.48, 0.93, 0.17], [0.97, 5660, 5.10, 0.87, 0.15],
              [1.00, 5770, 4.80, 0.82, 0.13], [1.06, 5930, 4.47, 0.79, 0.12], [1.15, 6050, 4.20, 0.75, 0.10]])
def mags(m):
    MV, br, VG = (np.interp(m, T[:, 0], T[:, j]) for j in (2, 3, 4)); MG = MV - VG
    return MG, MG - (0.55 * br - 0.02), np.interp(m, T[:, 0], T[:, 1])
fl = lambda M: 10 ** (-0.4 * M)
Py = P / 365.25; R = []
for mA in np.arange(0.85, 1.155, 0.01):
    for m1 in np.arange(0.37, 1.0, 0.01):
        for m2 in np.arange(0.37, m1 + 1e-9, 0.01):
            (GA, TA, _), (G1, T1, t1), (G2, T2, t2) = mags(mA), mags(m1), mags(m2)
            fG = fl(GA) + fl(G1) + fl(G2); bG = (fl(G1) + fl(G2)) / fG; bT = (fl(T1) + fl(T2)) / (fl(TA) + fl(T1) + fl(T2))
            M = mA + m1 + m2; ar = (M * Py * Py) ** (1 / 3); Bm = (m1 + m2) / M
            R.append((mA, m1, m2, -2.5 * np.log10(fG), bT, ar * (Bm - bG), ar * (1 - Bm), t2 / t1))
R = np.array(R); ok = (R[:, 3] > MGtot - 0.25) & (R[:, 3] < MGtot + 0.05)
print(f"\n3. luminous triple (G dwarf + eclipsing pair of two dwarfs), total M_G {MGtot-0.25:.2f}-{MGtot+0.05:.2f}: "
      f"{ok.sum()} combinations; largest photocentre {R[ok, 5].max():.2f} au")
for lo in (pa[0], pa[1]):
    s = ok & (R[:, 5] >= lo)
    if s.sum() == 0:
        print(f"   photocentre >= {lo:.2f} au: none"); continue
    S = R[s]
    print(f"   photocentre >= {lo:.2f} au: {s.sum()} combinations; m_A {S[:,0].min():.2f}-{S[:,0].max():.2f}, "
          f"m1 {S[:,1].min():.2f}-{S[:,1].max():.2f}, m2 {S[:,2].min():.2f}-{S[:,2].max():.2f} Msun; "
          f"pair's TESS light fraction {S[:,4].min():.2f}-{S[:,4].max():.2f}; pair's own orbit {S[:,6].min():.2f}-"
          f"{S[:,6].max():.2f} au; Teff2/Teff1 {S[:,7].min():.2f}-{S[:,7].max():.2f}")
s = ok & (R[:, 4] >= 0.16) & (R[:, 4] <= 0.20)
S = R[s]; mA, mEB = S[:, 0], S[:, 1] + S[:, 2]; aA = S[:, 6] * mEB / mA
KA = 2 * np.pi * aA * 4.7406 * np.sin(np.radians(i0)) / (Py * np.sqrt(1 - e * e))
print(f"   with the pair's TESS light fraction measured by triples/r972_light.py (0.16-0.20, L3 0.80-0.84): {s.sum()} "
      f"combinations; m_A {mA.min():.2f}-{mA.max():.2f}, m1 {S[:,1].min():.2f}-{S[:,1].max():.2f}, m2 "
      f"{S[:,2].min():.2f}-{S[:,2].max():.2f} Msun; photocentre {S[:,5].min():.2f}-{S[:,5].max():.2f} au "
      f"({S[:,5].min()*plx:.1f}-{S[:,5].max()*plx:.1f} mas, Gaia's {np.mean(aS/plx <= S[:,5].max()):.0%} quantile at the top); "
      f"pair's orbit {S[:,6].min():.2f}-{S[:,6].max():.2f} au (light-travel semi-amplitude "
      f"{S[:,6].min()*np.sin(np.radians(i0))*AUM0:.0f}-{S[:,6].max()*np.sin(np.radians(i0))*AUM0:.0f} min); "
      f"G dwarf's velocity semi-amplitude {KA.min():.0f}-{KA.max():.0f} km/s")
for apc, lab in ((pa[0], '2.5%'), (pa[2], 'median')):
    fm = apc**3 / Py**2; m3 = np.linspace(0.01, 10, 100000)
    print(f"   dark companion with the pair as the light source, photocentre {apc:.2f} au ({lab}): f(m) {fm:.2f} Msun; "
          f"m3 >= {m3[np.argmin(abs(m3**3/(1.8+m3)**2 - fm))]:.2f} Msun for a 1.8 Msun pair, "
          f"{m3[np.argmin(abs(m3**3/(1.4+m3)**2 - fm))]:.2f} for 1.4")

# 4. timing
ev = list(csv.DictReader(open(D + 'timing/shallow-sweep-both-eclipses-events.csv')))
best = {'spoc': 0, 'tess-spoc': 1, 'qlp': 2}; rows = {}
for r in ev:
    if r['review_id'] != 'R972' or float(r['err_min']) >= 10: continue
    rows.setdefault(int(r['sector']), []).append(r)
t, oc = [], []
for s in sorted(rows):
    pb = min((x['product'] for x in rows[s]), key=best.get); q = [x for x in rows[s] if x['product'] == pb]
    w = np.array([1 / max(float(x['err_min']), 0.2) ** 2 for x in q])
    t.append(np.mean([float(x['btjd']) for x in q])); oc.append(np.sum(w * [float(x['oc_min']) for x in q]) / w.sum())
t, oc = np.array(t), np.array(oc)
AUM = 499.005 / 60
def ltt(tt, a, om, P=P, Tp=Tp, e=e):
    M = 2 * np.pi * (tt - Tp) / P; E = M.copy()
    for _ in range(40): E = E - (E - e * np.sin(E) - M) / (1 - e * np.cos(E))
    nu = 2 * np.arctan2(np.sqrt(1 + e) * np.sin(E / 2), np.sqrt(1 - e) * np.cos(E / 2))
    return a * AUM * ((1 - e * e) * np.sin(nu + om) / (1 + e * np.cos(nu)) + e * np.sin(om))
X = np.vstack([np.ones_like(t), (t - t.mean()) / 1000]).T
def rms(model):
    r = oc - model; c, *_ = np.linalg.lstsq(X, r, rcond=None); return np.sqrt(np.mean((r - X @ c) ** 2)), c
print(f"\n4. sector means of both eclipses (min): " + ", ".join(f"BTJD {a:.0f} {b:+.1f}" for a, b in zip(t, oc)) +
      " (errors 0.1-0.3 min)")
print(f"   straight line: rms {rms(0*t)[0]:.1f} min")
si = np.sin(np.radians(i0))
for wd in (w0 + 180, w0):
    for a in (1.7, a0 / plx, 2.5):
        print(f"   Gaia orbit, pair's omega {wd:.0f} deg, a12 {a:.2f} au: rms {rms(ltt(t, a*si, np.radians(wd)))[0]:.1f} min")
for a in (1.7, a0 / plx):
    o = rms(ltt(t, a * si, np.radians(w0 + 180)))[0]
    rr = np.array([rms(ltt(t, a * si, om, Tp=tp))[0] for tp, om in zip(rng.uniform(0, P, 20000), rng.uniform(0, 2*np.pi, 20000))])
    print(f"   a12 {a:.2f} au: random periastron times and omegas do as well or better in {np.mean(rr <= o):.0%} of trials")
tf = np.array([4613.0, 4640.0]); cl = rms(0 * t)[1]
print(f"   2027 (s121 ~BTJD 4613, s122 ~4640): straight line O-C {cl[0]+cl[1]*(tf[0]-t.mean())/1000:+.0f} min")
for a in (1.7, a0 / plx):
    d = []
    for _ in range(4000):
        PP = rng.normal(P, fe('period')); TT = rng.normal(Tp, fe('t_periastron')); ee = max(0, rng.normal(e, fe('eccentricity')))
        om = np.radians(rng.normal(w0 + 180, 10)); m = ltt(t, a * si, om, PP, TT, ee)
        c = rms(m)[1]; d.append(c[1] * (tf[0] - t.mean()) / 1000 + c[0] + ltt(tf[:1], a * si, om, PP, TT, ee)[0] - (cl[0] + cl[1] * (tf[0] - t.mean()) / 1000))
    print(f"   Gaia orbit at a12 {a:.2f} au: s121 eclipses {np.percentile(d, 50):+.0f} min from the straight line "
          f"(16-84%: {np.percentile(d, 16):+.0f} to {np.percentile(d, 84):+.0f})")
