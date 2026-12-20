"""Do the December 19 fold review's per-event eclipse times carry sector-wide offsets where a star's out-of-eclipse light
is large next to its eclipse? For every candidate addition (R2021-R2920) whose review fold has harmonic out-of-eclipse
light of at least 0.2 of its primary depth (larger of the first two harmonics; phot.json harm_amp_ppt) and eclipses in
three or more sectors, each primary is re-timed with timing/flank_retime.py (baseline from the event's own flanks, raw
flux, no detrending) and matched cycle by cycle with the review's time (both on QLP's own clock, no sector 14-15/80/85 correction). Per sector: the weighted mean of (flank - review)
minus the star's overall mean, i.e. how far the review's detrended fit moved that whole sector. Stars with a sector moved
by >= 3 min and >= 4 sigma are listed. Needs network (QLP on stpubdata, the full-frame cubes). Run from the repository root:
  python3 reviews/duet-findings/timing/flank_audit.py [processes] [all]
With 'all', every catalogue row the review measured (not only the additions). Writes timing/flank-audit[-all].csv (one line
per star-sector) and timing/flank-audit[-all]-output.txt."""
import sys, os, json, csv, glob
import numpy as np
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
REV = os.path.join(HERE, '..', '..', '2026-12-19-dr4-fold-review')
ROOT = os.path.join(HERE, '..', '..', '..')
rid = {r[1]: r[0] for r in csv.reader(open(os.path.join(ROOT, 'overview', 'systems.csv'))) if len(r) > 1}


def pick():
    out = []
    for p in sorted(glob.glob(os.path.join(REV, 'stars', '*', 'phot.json'))):
        tic = p.split(os.sep)[-2]; r = rid.get(tic, '')
        if not r: continue
        if not ALL and not (r.startswith('R') and r[1:].isdigit() and 2021 <= int(r[1:]) <= 2920): continue
        d = json.load(open(p)); h = d.get('harm_amp_ppt'); D = d.get('depth_ppt') or 0
        if not h or D <= 0: continue
        ad = max(h[0], h[1]) / D
        if ad >= 0.2 and len({e[4] for e in d['events']}) >= 3: out.append((tic, r, ad))
    return out


def one(arg):
    tic, r, ad = arg
    try:
        import flank_retime as F
        F.CLOCK = False            # both on QLP's own clock: the comparison is of methods, not clocks
        res = F.run(tic, write=False)
    except Exception as ex:
        return tic, r, ad, None, repr(ex)
    d = json.load(open(os.path.join(REV, 'stars', tic, 'phot.json')))
    rv = {(int(e[4]), int(e[0])): (e[1], e[2] * 1440) for e in d['events'] if e[5]}
    A, sec = res['A'], res['sec']; rows = []
    for a, s in zip(A, sec):
        k = (int(s), int(a[0]))
        if k in rv: rows.append((int(s), (a[1] - rv[k][0]) * 1440, np.hypot(a[3], rv[k][1])))
    return tic, r, ad, rows, None


ALL = 'all' in sys.argv
if __name__ == '__main__':
    stars = pick(); n = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 8
    TAG = '-all' if ALL else ''
    with Pool(n) as pool: res = pool.map(one, stars, chunksize=1)
    OUT = []; say = lambda x: (print(x, flush=True), OUT.append(x))
    say(f'{len(stars)} {"catalogue rows" if ALL else "additions"} with out-of-eclipse light >= 0.2 of the depth and >= 3 sectors')
    lines = []; flagged = []; n_ok = 0
    for tic, r, ad, rows, err in res:
        if not rows or len({x[0] for x in rows}) < 2:
            say(f'  {r} TIC {tic}: not compared ({err or "too few matched events"})'); continue
        n_ok += 1; x = np.array(rows); w = 1 / np.maximum(x[:, 2], 0.3) ** 2; m0 = (w * x[:, 1]).sum() / w.sum()
        worst = (0, 0, 0)
        for s in sorted(set(x[:, 0].astype(int))):
            k = x[:, 0] == s; ww = w[k]; v = x[k, 1] - m0
            mu = (ww * v).sum() / ww.sum(); er = max(np.sqrt(1 / ww.sum()), (np.std(v, ddof=1) / np.sqrt(k.sum())) if k.sum() > 1 else 0)
            lines.append((r, tic, f'{ad:.2f}', s, k.sum(), f'{mu:+.2f}', f'{er:.2f}'))
            if abs(mu) > abs(worst[1]): worst = (s, mu, er)
        if abs(worst[1]) >= 3 and abs(worst[1]) / worst[2] >= 4: flagged.append((r, tic, ad, worst))
    with open(os.path.join(HERE, f'flank-audit{TAG}.csv'), 'w') as fh:
        fh.write('row_id,tic,ooe_over_depth,sector,n_events,flank_minus_review_min,err_min\n')
        for l in lines: fh.write(','.join(map(str, l)) + '\n')
    say(f'{n_ok} compared; {len(flagged)} have a sector moved by >= 3 min at >= 4 sigma:')
    for r, tic, ad, (s, mu, er) in sorted(flagged, key=lambda z: -abs(z[3][1])):
        say(f'  {r} TIC {tic} (out-of-eclipse/depth {ad:.2f}): s{s} {mu:+.1f} +- {er:.1f} min')
    big = np.array([float(l[5]) for l in lines]); say(f'all star-sectors: median |shift| {np.median(np.abs(big)):.2f} min; '
        f'{np.mean(np.abs(big) > 3):.3f} beyond 3 min')
    open(os.path.join(HERE, f'flank-audit{TAG}-output.txt'), 'w').write('\n'.join(OUT) + '\n')
