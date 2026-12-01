"""Search for tidally excited oscillations (single orbital harmonics standing out of the light) in the eccentric A
systems of the apsidal forecast (timing/apsidal-forecast.csv: same-period Gaia orbit, e >= 0.1), with A104's
8 f_orb line (gaia-errors/a104_heartbeat.py) as the known case.

Light: one product per sector from MAST's public bucket (SPOC or TESS-SPOC PDCSAP first, else QLP's SAP flux, since
its detrended flux removes oscillations of a day or two, as A104 shows; the loader of timing/ruwe_all_sectors.py), divided by its median, both eclipses masked (primary from a box fold on the
tabled period, secondary from the deepest box elsewhere; each masked over 1.5 box widths), a quadratic removed per
TESS orbit, 20-min bins. For each harmonic n = 4..60 of the orbital frequency (n f_orb < 8 c/d), a sinusoid with a
mean per TESS orbit is fitted at exactly n f_orb; the noise is the median amplitude at 300 frequencies between
harmonics (n + 0.2..0.8) f_orb, times 1.2 for the median of a Rayleigh amplitude. A harmonic counts when its amplitude
is >= 5 times that noise, above both neighbours and >= 1.8 times their mean (a pulse at periastron makes a smooth
harmonic comb; an oscillation stands out of it, with sidebands at n +- 1 if its amplitude changes around the orbit), and it appears in at least two sectors at a consistent phase
(phases within 60 deg of the all-data phase in >= 2/3 of the sectors where it is fitted at >= 2 sigma). A second pass
(--refine) fits each line's frequency freely on all the data: only a line within 3 sigma of n f_orb is at the harmonic,
since for long periods several harmonics fall inside one sector's resolution. Because the
eclipse masks repeat every orbit, strong low harmonics leak into exact harmonics (A151's ellipsoidal light makes
0.4-0.6 ppt at 7 and 9 f_orb that vanish in a joint fit), so each line is refitted together with harmonics 1-3
(those faster than 0.15 c/d) and n-3..n+3 and kept only if it is still >= 5 times the noise and 1.5 times its
neighbours.
Needs numpy, pandas, astropy. Run from the repository root (network: stpubdata); prints to
heartbeats/tidal-harmonics-output.txt and writes heartbeats/tidal-harmonics.csv. Per-system results are cached in
~/.cache/eba-tess/tidal-harmonics/, so a second run only rebuilds the output."""
import os, sys, json, shutil
import numpy as np, pandas as pd
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'timing'))
import ruwe_all_sectors as R

F = 'reviews/duet-findings/timing/apsidal-forecast.csv'
ACC = 'accepted-systems.csv'
PART = os.path.expanduser('~/.cache/eba-tess/tidal-harmonics')
ORDER = ['spoc', 'tess-spoc', 'qlp']


def light(rid, tic, P0):
    R.CACHE = os.path.join(os.path.expanduser('~/.cache/eba-tess'), 'th-' + rid)
    try:
        best = {}
        for k in R.keys(tic):
            s, p = R.sector(k), R.product(k)
            if s not in best or ORDER.index(p) < ORDER.index(best[s][0]): best[s] = (p, k)
        lcs = {}
        for s, (p, k) in best.items():
            try:
                r = R.load(k, raw=(p == 'qlp'))      # QLP's detrended flux removes A104's 1.8-d line; its SAP flux keeps it
            except Exception:
                r = None
            if r is not None: lcs[s] = (p, r[0], r[1])
    finally:
        shutil.rmtree(R.CACHE, ignore_errors=True)
    return lcs


def bins(lcs, P0):
    T = np.concatenate([v[1] for v in lcs.values()]); Fl = np.concatenate([v[2] - 1 for v in lcs.values()])
    P, t0, D = R.box_fold(T, Fl, P0, dPrel=2e-4, durs=(0.06, 0.1, 0.15, 0.22, 0.3, 0.4))
    ph = ((T - t0) / P) % 1; grid = np.linspace(0.08, 0.92, 337); dep = []
    for g in grid:
        m = np.abs(ph - g) < 0.5 * D / P; dep.append(-np.mean(Fl[m]) if m.sum() > 20 else 0)
    g2 = grid[int(np.argmax(dep))]
    tb, yb, sb, cb = [], [], [], []; ch = 0
    for s, (p, t, f) in sorted(lcs.items()):
        y = f / np.median(f) - 1; phs = ((t - t0) / P) % 1
        dist = np.minimum(np.abs((phs + 0.5) % 1 - 0.5), np.abs(((phs - g2) + 0.5) % 1 - 0.5)) * P
        keep = dist > 1.5 * D; t, y = t[keep], y[keep]
        gap = np.where(np.diff(t) > 0.5)[0]; edges = np.r_[0, gap + 1, len(t)]
        for a, b in zip(edges[:-1], edges[1:]):
            if b - a < 100 or np.ptp(t[a:b]) < 3: continue
            x = t[a:b] - t[a:b].mean(); yy = y[a:b] - np.polyval(np.polyfit(x, y[a:b], 2), x)
            idx = np.floor((t[a:b] - t[a]) / (20 / 1440)).astype(int)
            for k in np.unique(idx):
                m = idx == k
                tb.append(t[a:b][m].mean()); yb.append(yy[m].mean()); sb.append(s); cb.append(ch)
            ch += 1
    return P, t0, D, g2, np.array(tb), np.array(yb), np.array(sb), np.array(cb)


def amp(t, y, c, f):
    """sinusoid at f with one mean per TESS orbit; amplitude, its error and phase (deg)"""
    u = np.unique(c); A = np.zeros((len(t), 2 + len(u)))
    A[:, 0] = np.cos(2 * np.pi * f * t); A[:, 1] = np.sin(2 * np.pi * f * t)
    for j, k in enumerate(u): A[c == k, 2 + j] = 1
    co, *_ = np.linalg.lstsq(A, y, rcond=None); r = y - A @ co; s2 = np.sum(r ** 2) / max(len(t) - A.shape[1], 1)
    a = np.hypot(co[0], co[1]); err = np.sqrt(2 * s2 / len(t))
    return a, err, np.degrees(np.arctan2(co[1], co[0])) % 360


def joint(t, y, c, fo, ns):
    """amplitudes of several harmonics fitted together, with one mean per TESS orbit"""
    u = np.unique(c); cols = []
    for n in ns: cols += [np.cos(2 * np.pi * n * fo * t), np.sin(2 * np.pi * n * fo * t)]
    B = np.zeros((len(t), len(u)))
    for j, k in enumerate(u): B[c == k, j] = 1
    co, *_ = np.linalg.lstsq(np.hstack([np.vstack(cols).T, B]), y, rcond=None)
    return {n: np.hypot(co[2 * i], co[2 * i + 1]) for i, n in enumerate(ns)}


def one(rid, tic, P0):
    lcs = light(rid, tic, P0)
    if not lcs: return dict(review_id=rid, note='no light curves')
    P, t0, D, g2, t, y, s, c = bins(lcs, P0)
    if len(t) < 500: return dict(review_id=rid, note='too few points')
    fo = 1 / P; nmax = int(min(60, 8 / fo)); ns = np.arange(4, nmax + 1)
    rng = np.random.default_rng(int(tic) % 2 ** 31)
    off = (rng.integers(4, nmax, 300) + rng.uniform(0.2, 0.8, 300)) * fo
    noise = 1.2 * np.median([amp(t, y, c, f)[0] for f in off])
    A = {n: amp(t, y, c, n * fo) for n in range(3, nmax + 2)}
    hits = []
    for n in ns:
        a, e, phi = A[n]; nb = 0.5 * (A[n - 1][0] + A[n + 1][0])
        if a < 5 * noise or a < 1.8 * nb or a < max(A[n - 1][0], A[n + 1][0]): continue
        # the eclipse masks repeat every orbit, so strong low harmonics (ellipsoidal, reflection) leak into exact
        # harmonics: refit with harmonics 1-3 (where faster than 0.15 c/d, else the per-orbit baseline takes them)
        # and n-3..n+3 together, and keep the line only if it still stands out
        base = [k for k in range(1, n + 4) if k * fo >= 0.15 and (k <= 3 or abs(k - n) <= 3)]
        J = joint(t, y, c, fo, base); aj = J[n]; nbj = 0.5 * (J.get(n - 1, 0) + J.get(n + 1, 0))
        if aj < 5 * noise or aj < 1.5 * nbj: continue
        good, tot, per = 0, 0, []
        for sec in np.unique(s):
            m = s == sec
            if m.sum() < 300: continue
            a_, e_, p_ = amp(t[m], y[m], c[m], n * fo); per.append((int(sec), round(a_ * 1e3, 3), round(p_)))
            if a_ > 2 * e_:
                tot += 1; good += abs((p_ - phi + 180) % 360 - 180) < 60
        hits.append(dict(n=int(n), f=round(n * fo, 6), amp_ppt=round(a * 1e3, 3), joint_amp_ppt=round(aj * 1e3, 3), snr=round(a / noise, 1), over_neighbours=round(a / max(nb, 1e-9), 1),
                         sectors_fitted=int(tot), sectors_in_phase=int(good), coherent=bool(tot >= 2 and good >= 2 * tot / 3), per_sector=per))
    return dict(review_id=rid, tic=int(tic), P=round(P, 7), sec_phase=round(g2, 4), box_h=round(D * 24, 2), sectors=sorted(int(x) for x in lcs),
                products=sorted({v[0] for v in lcs.values()}), n_bins=len(t), noise_ppt=round(noise * 1e3, 4), hits=hits)


def chi2_at(t, y, c, f):
    u = np.unique(c); A = np.zeros((len(t), 2 + len(u)))
    A[:, 0] = np.cos(2 * np.pi * f * t); A[:, 1] = np.sin(2 * np.pi * f * t)
    for j, k in enumerate(u): A[c == k, 2 + j] = 1
    co, *_ = np.linalg.lstsq(A, y, rcond=None); return float(np.sum((y - A @ co) ** 2))


def refine(rid, tic, P0, row):
    """for each line found: the free frequency near n f_orb (all data), its 1-sigma range, and the offset from the
    exact harmonic in sigma and as a fraction of the harmonic spacing"""
    lcs = light(rid, tic, P0); P, t0, D, g2, t, y, s, c = bins(lcs, P0); fo = 1 / P; T = np.ptp(t)
    for h in row['hits']:
        f0 = h['n'] * fo; grid = np.arange(f0 - 0.3 * fo, f0 + 0.3 * fo, 0.1 / T)
        ch = np.array([chi2_at(t, y, c, f) for f in grid]); fb = grid[int(np.argmin(ch))]
        fine = np.arange(fb - 1.5 / T, fb + 1.5 / T, 0.005 / T); cf = np.array([chi2_at(t, y, c, f) for f in fine])
        s2 = cf.min() / (len(t) - 2 - len(np.unique(c))); ok = fine[(cf - cf.min()) / s2 < 1]
        fb = fine[int(np.argmin(cf))]; sig = max(0.5 * (ok.max() - ok.min()), 1e-9)
        h.update(f_free=round(float(fb), 7), f_sigma=float(f'{sig:.2g}'), offset_sigma=round(float((fb - f0) / sig), 1),
                 offset_spacing=round(float((fb - f0) / fo), 4), span_d=round(float(T)))
    return row


def main():
    if '--refine' in sys.argv:
        f = pd.read_csv(F).set_index('review_id'); acc = pd.read_csv(ACC).set_index('review_id')
        for x in sorted(os.listdir(PART)):
            r = json.load(open(os.path.join(PART, x)))
            if not r.get('hits') or all('f_free' in h for h in r['hits']): continue
            r = refine(r['review_id'], int(acc.loc[r['review_id'], 'tic']), float(f.loc[r['review_id'], 'P_d']), r)
            json.dump(r, open(os.path.join(PART, x), 'w'), default=int); print(r['review_id'], [(h['n'], h['offset_sigma'], h['offset_spacing']) for h in r['hits']], flush=True)
        return
    f = pd.read_csv(F).set_index('review_id'); acc = pd.read_csv(ACC).set_index('review_id')
    ids = [a for a in sys.argv[1:] if not a.startswith('-')] or list(f.index)
    os.makedirs(PART, exist_ok=True)
    if '--summary' not in sys.argv:
        for rid in ids:
            p = os.path.join(PART, rid + '.json')
            if os.path.exists(p): continue
            try:
                row = one(rid, int(acc.loc[rid, 'tic']), float(f.loc[rid, 'P_d']))
            except Exception as ex:
                row = dict(review_id=rid, note=f'error {type(ex).__name__}')
            json.dump(row, open(p, 'w'), default=int); print(rid, row.get('note', ''), len(row.get('hits', [])), flush=True)
        if sys.argv[1:] and '--all' not in sys.argv: return
    rows = [json.load(open(os.path.join(PART, x))) for x in sorted(os.listdir(PART)) if x.endswith('.json')]
    L = [__doc__.split('\n')[0], '']
    ok = [r for r in rows if 'hits' in r]
    L.append(f"{len(rows)} systems; {len(ok)} with light curves searched; " +
             ', '.join(f"{n} {k}" for k, n in pd.Series([r['note'] for r in rows if 'hits' not in r]).value_counts().items()))
    out = []
    for r in ok:
        fc = f.loc[r['review_id']]
        for h in r['hits']:
            out.append(dict(review_id=r['review_id'], tic=r['tic'], P_d=r['P'], gaia_e=fc.gaia_e, evolved=bool(fc.evolved), n=h['n'], f_cd=h['f'],
                            amp_ppt=h['amp_ppt'], joint_amp_ppt=h.get('joint_amp_ppt'), snr=h['snr'], over_neighbours=h['over_neighbours'], sectors_fitted=h['sectors_fitted'],
                            sectors_in_phase=h['sectors_in_phase'], coherent=h['coherent'], f_free=h.get('f_free'), f_sigma=h.get('f_sigma'),
                            offset_sigma=h.get('offset_sigma'), offset_spacing=h.get('offset_spacing'),
                            at_harmonic=bool(h.get('offset_sigma') is not None and abs(h['offset_sigma']) < 3 and h['coherent']), noise_ppt=r['noise_ppt'], sectors=' '.join(map(str, r['sectors'])),
                            products=' '.join(r['products']), per_sector=' '.join(f"s{a}:{b}/{c}" for a, b, c in h['per_sector'])))
    d = pd.DataFrame(out)
    d.to_csv('reviews/duet-findings/heartbeats/tidal-harmonics.csv', index=False)
    if len(d):
        co = d[d.coherent]; ex = d[d.at_harmonic]
        L.append(f"isolated harmonics at >= 5x noise and >= 1.8x their neighbours: {len(d)} in {d.review_id.nunique()} systems; "
                 f"coherent across sectors: {len(co)} in {co.review_id.nunique()}; with the free frequency within 3 sigma of n f_orb "
                 f"(the rest are other signals that fall near a harmonic in single sectors, where n f_orb is closer than the sectors' resolution): "
                 + (', '.join(f"{r.review_id} n={r.n} ({r.f_free:.6f} ± {r.f_sigma:.1g} c/d, {r.offset_sigma:+.1f} sigma, {len(r.per_sector.split())} sectors)" for _, r in ex.iterrows()) or 'none'))
        L.append('')
        L.append('id     P(d)     e    n    f(c/d)   amp(ppt) joint  S/N  x-neighb  sectors in phase/fitted  free frequency  per sector amp/phase')
        for _, h in d.sort_values(['at_harmonic', 'coherent', 'snr'], ascending=[False, False, False]).iterrows():
            L.append(f"{h.review_id:5s} {h.P_d:8.4f} {h.gaia_e:4.2f} {h.n:3d} {h.f_cd:8.5f} {h.amp_ppt:8.3f} {h.joint_amp_ppt:6.3f} {h.snr:5.1f} {h.over_neighbours:6.1f}   "
                     f"{h.sectors_in_phase}/{h.sectors_fitted}{'  coherent' if h.coherent else '          '}  free f {h.f_free} ({h.offset_sigma:+.1f} sigma)  {h.per_sector[:120]}"
                     + ('  evolved' if h.evolved else ''))
    txt = '\n'.join(L); print(txt)
    open('reviews/duet-findings/heartbeats/tidal-harmonics-output.txt', 'w').write(txt + '\n')


if __name__ == '__main__':
    main()
