"""R1732 (TIC 47056924): the tertiary eclipse in sector 8 (BTJD 1528.21; r1732_tertiary_pixels.py puts it on the star) in
the three-body solution.  r1732_nbody.py's flat solution has star 3 passing behind the pair at BTJD 1528.2 with the
pair's stars 0.098 au apart on the sky, so star 3 sits between them there; here the alignment of star 3 behind one twin
(star 1 or star 2) at the observed centre is added to the eleven eclipse times and the width ratio as one more datum, and
the nine-parameter fit (r1732_nbody.fit's parameters, flat orbits, masses 1.1 + 1.1) is redone for each twin.
The alignment: star 3's sky x at the time its light passes the twin (light travel across their line-of-sight separation)
equal to the twin's, at observer time T3 (the twin's own light travel to the observer, as the pair's eclipses); error
TERR. Then the dip's shape: QLP sector 8 raw flux (timing/r1732_events.py's reader), a line divided out over
|t - T3| 0.3-0.8 d; model: a limb-darkened star 3 (quadratic 0.38/0.24, radius R3, a share f3 of the light) occulted by the
twin (radius from r1732_photodyn.py's coplanar fit) along a straight chord at the n-body solution's relative sky speed,
miss distance b free; 30-min exposures averaged. Free: T3, f3, R3, b.
Modes: python3 r1732_tertiary.py            shape fit at the flat solution's speed, then the timing refits for both twins
       python3 r1732_tertiary.py --shape    shape fit only
       python3 r1732_tertiary.py --forecast pair and tertiary forecasts from r1732-tertiary.json
pip install rebound numpy scipy pandas astropy (network for the QLP light curve)."""
import os, sys, math, json
import numpy as np
from scipy.optimize import least_squares
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'timing'))
import r1732_nbody as N  # noqa: E402
RSUN = 1/215.032; TERR = 5/1440
R1, R2 = 1.075, 1.062   # r1732_photodyn.py, coplanar fit on this solution
OUT = []
def say(*a):
    s = ' '.join(str(x) for x in a); print(s, flush=True); OUT.append(s)


def s8():
    argv = sys.argv; sys.argv = [argv[0], 'x']
    import r1732_events as RE
    sys.argv = argv
    t, f = RE.R.load(RE.KEYS[8], raw=True); return np.asarray(t, float), np.asarray(f, float)


def align(p, twin, t0=1526.5, t1=1532.0, dt=0.01):
    """observer times when star 3 crosses behind (or in front of) twin 1 or 2 in sky x, with the relative sky speed (Rsun/d)
    and star 3's line-of-sight position relative to the twin (au, + = nearer the observer)"""
    sim = N.build(p)
    if sim is None: return []
    out = []; prev = None; t = t0
    while t <= t1:
        sim.integrate(t, exact_finish_time=1); q = sim.particles; k = q[twin - 1]
        dz = q[2].z - k.z   # light from star 3 reaches the twin's distance dz/C later (dz < 0: star 3 behind)
        x3 = q[2].x - q[2].vx*(-dz/N.C)   # star 3 where its light, passing the twin now, left it
        g = x3 - k.x; vrel = (q[2].vx - k.vx)/RSUN
        tobs = t - k.z/N.C
        if prev is not None and np.sign(prev[0]) != np.sign(g):
            u = prev[0]/(prev[0] - g); out.append((prev[1] + u*(tobs - prev[1]), vrel, dz))
        prev = (g, tobs); t += dt
    return out


def shape(T, F, vrel, Rk, label):
    """fit the dip: star 3 behind a twin of radius Rk moving at vrel (Rsun/d) on a straight chord"""
    near = np.abs(T - 1528.21) < 0.3; tc0 = T[near][np.argmin(F[near])]
    w = (np.abs(T - tc0) < 0.8) & (np.abs(T - 1526.225) > 0.35); t, f = T[w], F[w]   # the pair's primary 2 d before kept out
    oot = np.abs(t - tc0) > 0.3; c = np.polyfit(t[oot] - tc0, f[oot], 1); f = f/np.polyval(c, t - tc0)
    sig = np.std(f[oot]); xr = (np.arange(200) + 0.5)/200; mu = np.sqrt(1 - xr*xr); I = 1 - 0.38*(1 - mu) - 0.24*(1 - mu)**2
    norm = np.sum(I*xr)
    def model(q, tt):
        T3, f3, R3, b = q; out = []
        for u in np.linspace(-0.5, 0.5, 9)*30/1440:
            x = (tt + u - T3)*vrel; d = np.hypot(x, b)
            r = xr[None, :]*R3; arg = (r*r + d[:, None]**2 - Rk*Rk)/(2*r*np.maximum(d[:, None], 1e-9))
            frac = np.arccos(np.clip(arg, -1, 1))/np.pi
            out.append(1 - f3*np.sum(I[None, :]*xr[None, :]*frac, axis=1)/norm)
        return np.mean(out, axis=0)
    best = None
    for b0 in (0.0, 0.5, 1.0, 1.5):
        for R30 in (0.6, 0.9, 1.2):
            r = least_squares(lambda q: (f - model(q, t))/sig, [tc0, 0.3, R30, b0], bounds=([tc0 - 0.1, 0.01, 0.2, 0], [tc0 + 0.1, 0.9, 3.0, 4.0]))
            if best is None or r.cost < best.cost: best = r
    J = best.jac; cov = np.linalg.pinv(J.T @ J)*max(1, 2*best.cost/(len(f) - 4)); e = np.sqrt(np.diag(cov))
    T3, f3, R3, b = best.x
    say(f"  {label}: twin radius {Rk:.3f} Rsun, relative sky speed {vrel:.2f} Rsun/d: centre BTJD {T3:.4f} +- {e[0]*1440:.1f} min, "
        f"star 3's share of the light {f3:.3f} +- {e[1]:.3f}, R3 {R3:.2f} +- {e[2]:.2f} Rsun, miss distance b {b:.2f} +- {e[3]:.2f} Rsun; "
        f"chi2 {2*best.cost:.1f} for {len(f)} points (rms {sig*100:.2f}%)")
    return best.x, e


def main():
    T, F = s8()
    best = json.load(open(os.path.join(HERE, 'r1732-nbody-best.json')))['p']
    say("R1732 tertiary eclipse, sector 8. The flat solution (r1732-nbody-best.json): star 3 crosses each twin in sky x at")
    al = {k: align(best, k) for k in (1, 2)}
    for k in (1, 2):
        for tt, v, dz in al[k]:
            say(f"  twin {k}: BTJD {tt:.3f}, relative sky speed {v:+.2f} Rsun/d, star 3 {'behind' if dz < 0 else 'in front'} by {abs(dz):.3f} au")
    say("Shape fits of the dip (QLP raw flux) at each twin's crossing speed in the flat solution:")
    shp = {}
    for k in (1, 2):
        v = min(al[k], key=lambda a: abs(a[0] - 1528.21))[1]
        shp[k] = shape(T, F, abs(v), R1 if k == 1 else R2, f"behind twin {k}")
    if '--shape' in sys.argv: return
    if '--forecast' in sys.argv:
        js = json.load(open(os.path.join(HERE, 'r1732-tertiary.json'))); forecast(best, js['twin2']); return
    T3 = float(np.mean([shp[k][0][0] for k in (1, 2)]))
    say(f"Timing refits with star 3 behind a twin at BTJD {T3:.4f} +- {TERR*1440:.0f} min, from the flat solution:")
    ch0 = float(np.sum(N.resid(best)**2)); say(f"  without the tertiary datum: chi2 {ch0:.2f} (11 times + width ratio)")
    res = {}
    for k in (1, 2):
        def rfun(q, k=k):
            r = N.resid(q)
            a = [x for x in align(q, k, 1526.6, 1532.0) if x[2] < 0]
            r3 = min((x[0] - T3 for x in a), key=abs)/TERR if a else 50.0
            return np.r_[r, r3]
        bestk = None
        for dl2 in (0.0, -0.02, 0.02):
            q0 = list(best); q0[7] += dl2
            r = least_squares(rfun, np.clip(q0, np.array(N.LO) + 1e-9, np.array(N.HI) - 1e-9), bounds=(N.LO, N.HI), x_scale=N.XS, max_nfev=300)
            if bestk is None or r.cost < bestk.cost: bestk = r
        q = list(bestk.x); rr = rfun(q); res[k] = q
        e2 = q[5]**2 + q[6]**2; m3 = 10**q[8]
        say(f"  behind twin {k}: chi2 {np.sum(rr**2):.2f} (times + ratio {np.sum(rr[:-1]**2):.2f}, tertiary {rr[-1]**2:.2f}); "
            f"P2 {q[4]:.2f} d, e2 {e2:.3f}, m3 {m3:.3f} Msun (m3/(M1 + M2) {m3/(N.M1 + N.M2):.3f}); max time residual "
            f"{np.max(np.abs(rr[:11]*N.ERR*1440)):.2f} min")
        for tt, v, dz in align(q, k, 1526.6, 1532.0):
            say(f"    crossing BTJD {tt:.4f}, speed {v:+.2f} Rsun/d, star 3 {'behind' if dz < 0 else 'in front'} by {abs(dz):.3f} au")
    json.dump({f'twin{k}': res[k] for k in res}, open(os.path.join(HERE, 'r1732-tertiary.json'), 'w'), indent=1)
    v2 = [x for x in align(res[2], 2, 1527.0, 1529.6) if x[2] < 0]
    say("Shape fit again at twin 2's refitted crossing speed:")
    shape(T, F, abs(min(v2, key=lambda a: abs(a[0] - T3))[1]), R2, "behind twin 2 (refit)")
    forecast(best, res[2])


def forecast(best, q, R3=1.09):
    """pair eclipses 2026 Dec - 2027 Mar from the flat and the tertiary-eclipse solutions, and star 3's line-ups with each
    twin 2026-2028 (sky x within the radius sums; flat orbits, so whether a line-up eclipses depends on the small sky
    offset the flat model cannot give: the sector-8 one missed twin 2's centre by about 0.2 Rsun)"""
    from astropy.time import Time
    utc = lambda t: Time(t + 2457000, format='jd', scale='tdb').utc.iso[:16]
    say("Pair eclipses, flat solution / with the tertiary eclipse (UTC):")
    c0 = N.conj(N.build(best), 4395.0, 4475.0); c1 = N.conj(N.build(q), 4395.0, 4475.0)
    for a in c0:
        b = min(c1, key=lambda x: abs(x[0] - a[0]))
        say(f"  {a[1]} {utc(a[0])} / {utc(b[0])} ({(b[0] - a[0])*1440:+.1f} min)")
    say("Star 3 lined up with a twin (sky x within R3 + R_twin), tertiary-eclipse solution, 2026 Jun - 2028 Dec:")
    for k, Rk in ((1, R1), (2, R2)):
        sim = N.build(q); t = 4250.0; inside = None
        while t < 5110.0:
            sim.integrate(t, exact_finish_time=1); p = sim.particles; tw = p[k - 1]
            dz = p[2].z - tw.z; x3 = p[2].x - p[2].vx*(-dz/N.C); d = abs(x3 - tw.x)/RSUN; tobs = t - tw.z/N.C
            if d < R3 + Rk and inside is None: inside = [tobs, tobs, d, dz]
            elif d < R3 + Rk: inside[1] = tobs; inside[2] = min(inside[2], d)
            elif inside is not None:
                say(f"  twin {k}: {utc(inside[0])} to {utc(inside[1])}, star 3 {'behind' if inside[3] < 0 else 'in front'} "
                    f"(BTJD {inside[0]:.2f}-{inside[1]:.2f})"); inside = None
            t += 0.01


if __name__ == '__main__':
    main()
    if '--shape' not in sys.argv and '--forecast' not in sys.argv:
        open(os.path.join(HERE, 'r1732-tertiary-output.txt'), 'w').write('\n'.join(OUT) + '\n')
