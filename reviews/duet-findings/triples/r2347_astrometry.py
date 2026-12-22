"""R2347 (TIC 234527336, Gaia 4709090898834807936): the fourth body of r2347_fourth.py against Gaia's proper motions
in DR2, DR3 and DR4 (and the DR3 and DR4 positions), which differ by far more than their errors.

Each release fits a single-star track (position, proper motion, parallax) to its own span of observations: DR2
2014.56-2016.39 (reference epoch 2015.5), DR3 2014.56-2017.41 (2016.0), DR4 2014.56-2020.05 (2017.5). A photocentre on
an orbit gives each release the least-squares slope of the orbit over its own span, so the three proper motions differ.
The span is sampled at Gaia's own transit times: the 40 valid DR4 epoch-velocity times (r2347-dr4-rv.csv; the velocity
transits are a subset of the field transits), with each release's fit taking the times inside its span, and the fit
includes a parallax term with the Earth's parallax factors. (--uniform samples each span every 10 d instead.)

The fourth body's orbit is r2347_fourth.py's: circular, period P4, light-travel B cos(2 pi (t - tc)/P4) minutes
(r2347-fourth.json). That fixes the line-of-sight motion of the triple, z = c B cos(phase), and so the size of its
orbit up to sin i (a1 = c B / sin i) and its phase. The sky-plane track is then fixed up to the inclination i and the
node Omega: along the node -a1 sin(phase), across it a1 cos i cos(phase). The photocentre follows the triple's centre
of mass, less the fourth body's own light (factor f = 1 - beta M/m4; f 1.0 by default, --f to change).
Free: the system's own proper motion (2, linear) and, with positions, its position (2, linear); cos i and Omega on a
grid (200 x 360). Errors: the catalogue's, with floors of 0.08 mas/yr for DR2 (its bright-star frame against DR3) and
0.02 mas/yr for DR3 and DR4 (--floor= to change; the bright-star frame corrections of DR3 are up to ~0.05), plus the 234-d third star's own photocentre wobble, whose effect on each release's
proper motion is taken as an extra error (rms over 2000 random orientations of a 0.19-mas, 233.7-d, e 0.13 orbit at
the same sampling: the pair's orbit about the triple's centre for 1.28 + 0.87 + 0.30 Msun, a = 1.00 au, 0.12 au at 1.567 mas). The DR3 and DR4 positions (each at its own reference epoch) enter with --pos, with a 0.1-mas
floor for the frames.

Mass of the fourth body: a1 = c B / sin i is the triple's orbit about the quadruple's centre of mass; with the
triple at 2.45 Msun (1.28 + 0.87 + 0.30), m4^3/(M + m4)^2 = a1^3/P4^2.
--frame puts DR3 on DR4's frame with the house walk's rotation (gaia-geometry/pm-walk-corrected.csv) and its error inflation.
Run from the repository root:  python3 reviews/duet-findings/triples/r2347_astrometry.py > reviews/duet-findings/triples/r2347-astrometry-output.txt
Needs numpy, pandas."""
import os, sys, json, math
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))

YR = 365.25
AU_PER_MIN = 60*299792.458/1.495978707e8   # c * 1 min in au
PLX = 1.5674          # mas, DR4
RA, DEC = math.radians(16.4321683), math.radians(-64.5607896)
EPS = math.radians(23.4393)
MTRIPLE = 2.45
F_PHOT = 1.0
FLOOR = 0.02
for a in sys.argv[1:]:
    if a.startswith('--f='): F_PHOT = float(a[4:])
    if a.startswith('--floor='): FLOOR = float(a[8:])
UNIFORM = '--uniform' in sys.argv
FRAME = '--frame' in sys.argv   # DR3's proper motion moved onto DR4's frame with the house walk's per-magnitude rotation
                                 # (gaia-geometry/pm-walk-corrected.csv: shift = raw DR4-DR3 minus corrected), and DR3/DR4
                                 # errors scaled by the walk's inflation (inflated over formal DR4-DR3 error), no extra floor
USEPOS = '--pos' in sys.argv

# releases: span (BTJD) and reference epoch (BTJD); proper motions, errors and positions from r2347-gaia-astrometry.csv
# (Gaia archive, DR2/DR3/DR4 gaia_source rows of 4709090898834807936, pulled by the house)
SPAN = {'DR2': (-136.5, 531.5, 206.0, max(0.08, FLOOR)), 'DR3': (-136.5, 901.5, 389.0, FLOOR), 'DR4': (-136.5, 1868.5, 936.875, FLOOR)}
_GA = pd.read_csv(os.path.join(HERE, 'r2347-gaia-astrometry.csv')).set_index('release')
REL = {}
for _k, (_t0, _t1, _tr, _fl) in SPAN.items():
    _r = _GA.loc[_k]
    REL[_k] = dict(t0=_t0, t1=_t1, tref=_tr, pm=(float(_r.pmra), float(_r.pmdec)), e=(float(_r.pmra_error), float(_r.pmdec_error)), floor=_fl)
    if not pd.isna(_r.ra): REL[_k]['pos'] = (float(_r.ra), float(_r.dec))
if FRAME:
    _w = pd.read_csv(os.path.join(HERE, '..', 'gaia-geometry', 'pm-walk-corrected.csv'))
    _w = _w[_w.gaia_dr3_source_id == 4709090898834807936].iloc[0]
    _raw = np.subtract(REL['DR4']['pm'], REL['DR3']['pm']); _cor = np.array([_w.dpmra_corrected, _w.dpmdec_corrected])
    _sh = _raw - _cor
    _ef = np.hypot(REL['DR3']['e'], REL['DR4']['e']); _k = np.array([_w.err_pmra_inflated, _w.err_pmdec_inflated])/_ef
    REL['DR3']['pm'] = tuple(float(v) for v in np.add(REL['DR3']['pm'], _sh))
    for _r in ('DR3', 'DR4'): REL[_r]['e'] = tuple(float(v) for v in np.multiply(REL[_r]['e'], _k)); REL[_r]['floor'] = 0.0
    FRAME_NOTE = f'DR3 shifted by {_sh[0]:+.4f}, {_sh[1]:+.4f} mas/yr onto DR4\'s frame; DR3/DR4 errors x{_k[0]:.2f}, x{_k[1]:.2f}'

RV = pd.read_csv(os.path.join(HERE, 'r2347-dr4-rv.csv'))
RV = RV[RV.rv_validity_flag.astype(str).str.lower() == 'true']
TG = np.sort(RV.obs_time_rv.values + 2455197.5 - 2457000.0)


def earth_xyz(t):
    """Barycentric Earth position (au, equatorial), low-precision Sun ephemeris; t in BTJD."""
    n = t + 2457000.0 - 2451545.0
    L = np.radians(280.460 + 0.9856474*n); g = np.radians(357.528 + 0.9856003*n)
    lam = L + np.radians(1.915)*np.sin(g) + np.radians(0.020)*np.sin(2*g)
    R = 1.00014 - 0.01671*np.cos(g)
    xs, ys, zs = R*np.cos(lam), R*np.sin(lam)*math.cos(EPS), R*np.sin(lam)*math.sin(EPS)
    return -xs, -ys, -zs


def plx_factors(t):
    X, Y, Z = earth_xyz(t)
    fa = X*math.sin(RA) - Y*math.cos(RA)
    fd = X*math.cos(RA)*math.sin(DEC) + Y*math.sin(RA)*math.sin(DEC) - Z*math.cos(DEC)
    return fa, fd


def times(r):
    if UNIFORM: return np.arange(r['t0'], r['t1'], 10.0)
    return TG[(TG >= r['t0']) & (TG <= r['t1'])]


# per-release linear operator: orbit offsets (x, y at sample times) -> (pos at tref, pm); parallax shared in the fit
OPS = {}
for k, r in REL.items():
    t = times(r); fa, fd = plx_factors(t); n = len(t); dt = (t - r['tref'])/YR
    # unknowns: x0, y0, mux, muy, plx ; data: x(t_j), y(t_j)
    A = np.zeros((2*n, 5)); A[:n, 0] = 1; A[n:, 1] = 1; A[:n, 2] = dt; A[n:, 3] = dt; A[:n, 4] = fa; A[n:, 4] = fd
    OPS[k] = dict(t=t, P=np.linalg.pinv(A), n=n)


def fit_offsets(k, x, y):
    """Least-squares (x0, y0, mux, muy) a release gives for an orbit track x(t), y(t) (mas) at its sample times."""
    s = OPS[k]['P'] @ np.r_[x, y]
    return s[:4]


def wobble_rms(n=2000, seed=1):
    """rms of each release's pm (and position) offsets from the 234-d third star's photocentre orbit."""
    rng = np.random.default_rng(seed); P = 233.7; e = 0.13; a = 0.19
    out = {k: [] for k in REL}
    for _ in range(n):
        ci = rng.uniform(-1, 1); Om = rng.uniform(0, 2*np.pi); w = rng.uniform(0, 2*np.pi); tp = rng.uniform(0, P)
        for k in REL:
            t = OPS[k]['t']; M = 2*np.pi*(t - tp)/P; E = M.copy()
            for _ in range(30): E = E - (E - e*np.sin(E) - M)/(1 - e*np.cos(E))
            X = a*(np.cos(E) - e); Y = a*math.sqrt(1 - e*e)*np.sin(E)
            xo = X*math.cos(w) - Y*math.sin(w); yo = (X*math.sin(w) + Y*math.cos(w))*ci
            ra = xo*math.sin(Om) + yo*math.cos(Om); de = xo*math.cos(Om) - yo*math.sin(Om)
            out[k].append(fit_offsets(k, ra, de))
    return {k: np.sqrt(np.mean(np.array(v)**2, axis=0)) for k, v in out.items()}


WOB = wobble_rms()

# data vectors
MASD = 3.6e6
D, E, ROWS = [], [], []
for k in ('DR2', 'DR3', 'DR4'):
    r = REL[k]
    for j in (0, 1):
        D.append(r['pm'][j]); E.append(math.hypot(math.hypot(r['e'][j], r['floor']), WOB[k][2 + j])); ROWS.append((k, 'pm', j))
if USEPOS:
    # positions as offsets from DR4's, in mas (RA* and Dec)
    for k in ('DR3', 'DR4'):
        ra, de = REL[k]['pos']
        D.append((ra - REL['DR4']['pos'][0])*MASD*math.cos(DEC)); D.append((de - REL['DR4']['pos'][1])*MASD)
        for j in (0, 1):
            E.append(math.hypot(0.1, WOB[k][j])); ROWS.append((k, 'pos', j))
D, E = np.array(D), np.array(E)


def design_linear():
    """Columns for the free system motion: mux, muy (and x_b, y_b at DR4's epoch with --pos)."""
    cols = []
    for (k, kind, j) in ROWS:
        row = np.zeros(4)
        if kind == 'pm': row[j] = 1.0
        else:
            row[2 + j] = 1.0; row[j] = (REL[k]['tref'] - REL['DR4']['tref'])/YR
        cols.append(row)
    A = np.array(cols)
    return A if USEPOS else A[:, :2]


AL = design_linear()


def orbit_vec(P4, B, tc, ci, Om, f=F_PHOT):
    """Model offsets (in ROWS order) of the photocentre's 4th-body orbit for one geometry."""
    si = math.sqrt(max(1e-12, 1 - ci*ci))
    a_mas = f*abs(B)*AU_PER_MIN*PLX/si
    sgn = 1.0 if B >= 0 else -1.0   # B < 0 flips the phase
    out = []
    cache = {}
    for (k, kind, j) in ROWS:
        if k not in cache:
            t = OPS[k]['t']; ph = 2*np.pi*(t - tc)/(P4*YR)
            xn = -sgn*a_mas*np.sin(ph); yp = sgn*a_mas*ci*np.cos(ph)
            ra = xn*math.sin(Om) + yp*math.cos(Om); de = xn*math.cos(Om) - yp*math.sin(Om)
            cache[k] = fit_offsets(k, ra, de)
        s = cache[k]
        out.append(s[2 + j] if kind == 'pm' else s[j])
    return np.array(out)


def chi2_linear(resid_target):
    W = 1/E
    A = AL*W[:, None]; b = resid_target*W
    x, *_ = np.linalg.lstsq(A, b, rcond=None)
    r = b - A@x
    return float(r@r), x


def m4_from(a1, P):
    """m4 from the triple's orbit a1 (au) about the quadruple's centre and P (yr): m4^3/(M+m4)^2 = a1^3/P^2."""
    f = a1**3/P**2; m = 0.5
    for _ in range(200): m = (f*(MTRIPLE + m)**2)**(1/3)
    return m


def main():
    rows = json.load(open(os.path.join(HERE, 'r2347-fourth.json')))
    print(f"Gaia proper motions of 4709090898834807936 (mas/yr): DR2 {REL['DR2']['pm']}, DR3 {REL['DR3']['pm']}, DR4 {REL['DR4']['pm']}")
    print(f"Sampling: {'uniform 10-d' if UNIFORM else 'DR4 epoch-velocity transit times'}; samples DR2/DR3/DR4 = {OPS['DR2']['n']}/{OPS['DR3']['n']}/{OPS['DR4']['n']}; "
          f"photocentre factor f {F_PHOT}; positions {'used' if USEPOS else 'not used'}")
    if FRAME: print(FRAME_NOTE)
    print('234-d third star wobble, rms offsets per release (pos x, y mas; pm x, y mas/yr): ' +
          '; '.join(f"{k} " + ' '.join(f'{v:.3f}' for v in WOB[k]) for k in REL))
    c0, x0 = chi2_linear(D)
    nd = len(D); nl = AL.shape[1]
    print(f"No fourth body (one proper motion for all releases): chi2 {c0:.1f} for {nd - nl} dof")
    print()
    print(' P4 (yr)  B (min)  times chi2   astrometry chi2 (dof)   cos i     i (deg)   Omega   a1 (au)  m4 (Msun)  sep (au)  times+RV+astr')
    CI = np.linspace(-0.995, 0.995, 200); OM = np.radians(np.arange(0, 360, 1.0))
    res = []
    for r in rows:
        P4, B, tc = r['P4'], r['p'][15], r['p'][16]
        best = (1e99, None)
        grid = np.full((len(CI), len(OM)), np.nan)
        for a_, ci in enumerate(CI):
            for b_, om in enumerate(OM):
                c, _ = chi2_linear(D - orbit_vec(P4, B, tc, ci, om))
                grid[a_, b_] = c
                if c < best[0]: best = (c, (ci, om))
        c, (ci, om) = best
        si = math.sqrt(1 - ci*ci); a1 = abs(B)*AU_PER_MIN/si; m4 = m4_from(a1, P4)
        sep = (MTRIPLE + m4)**(1/3)*P4**(2/3)
        # range of cos i within dchi2 < 1 (profile over Omega)
        prof = np.nanmin(grid, axis=1); ok = CI[prof < c + 1]
        m4lo = m4_from(abs(B)*AU_PER_MIN, P4)
        tot = r['chi2'] + r.get('rv_chi2_k1', np.nan) + c
        res.append(dict(P4=P4, B=B, chi2_astrometry=c, cosi=ci, Omega=math.degrees(om), a1=a1, m4=m4, m4_edge_on=m4lo,
                        cosi_range=[float(ok.min()), float(ok.max())], total=tot))
        print(f"  {P4:5.1f}  {B:+7.2f}    {r['chi2']:6.1f}       {c:7.1f} ({nd - nl - 2})        {ci:+.3f}    {math.degrees(math.acos(ci)):6.1f}   {math.degrees(om):5.0f}   "
              f"{a1:6.2f}    {m4:6.2f}    {sep:5.1f}     {tot:6.1f}   |cos i| range {abs(ok).min():.2f}-{abs(ok).max():.2f}")
    print()
    b = min(res, key=lambda z: z['total'])
    print(f"Best times + velocities + astrometry: P4 {b['P4']:.0f} yr (chi2 {b['total']:.1f}); its astrometry chi2 {b['chi2_astrometry']:.1f}, "
          f"cos i {b['cosi']:+.3f} ({b['cosi_range'][0]:+.2f} to {b['cosi_range'][1]:+.2f}), m4 {b['m4']:.2f} Msun (edge-on minimum {b['m4_edge_on']:.2f})")
    # residuals at the best
    rb = next(r for r in rows if r['P4'] == b['P4'])
    mv = orbit_vec(b['P4'], rb['p'][15], rb['p'][16], b['cosi'], math.radians(b['Omega']))
    c, x = chi2_linear(D - mv)
    pred = mv + AL @ x
    print('  data, model, (data - model)/error:')
    for (k, kind, j), d, p, e in zip(ROWS, D, pred, E):
        print(f"    {k} {kind} {'xy'[j]}: {d:+9.3f} {p:+9.3f} {(d - p)/e:+6.2f}")
    print(f"  system proper motion {x[0]:+.3f}, {x[1]:+.3f} mas/yr")
    tag = ('-uniform' if UNIFORM else '') + ('-pos' if USEPOS else '') + (f'-f{F_PHOT:g}' if F_PHOT != 1.0 else '') + (f'-floor{FLOOR:g}' if FLOOR != 0.02 else '') + ('-frame' if FRAME else '')
    json.dump(res, open(os.path.join(HERE, f'r2347-astrometry{tag}.json'), 'w'), indent=1)


if __name__ == '__main__':
    main()
