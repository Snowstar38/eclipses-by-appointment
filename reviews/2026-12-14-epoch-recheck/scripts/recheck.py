"""Re-time the primary eclipse of published rows on pipeline light curves, with the eclipse centre free.

For each row of a host-stars.csv: download (or reuse) SPOC 2-min, else TESS-SPOC, else QLP light curves,
detrend each sector with a running median that masks the primary, fold on the row's P and T0, and fit a
symmetric trapezoid with a linear baseline. Reports the fitted centre's offset from the row's epoch in
minutes, a bootstrap error over eclipse events, and the offset per sector.

python recheck.py <host-stars.csv> <out.json> [--review R1868,R1869 ...] [--tic 123,456] [--dur tic:hours,...] [--redo]

T14 comes from the row's evidence text ("T14 5.3 h"); --dur overrides it, and rows without either get 3.6 h."""
import argparse, json, os, re, sys, csv
import numpy as np
from scipy.optimize import least_squares
KIT = 'C:/Home/Opus 5.5/made/dr4-pervet-dec13/kit'
sys.path.insert(0, KIT)
from run_star_lc import get_lcs, read_lc
from r2lib import detrend

def model(p, dt):
    D, t14, t23, t0, L, s = p
    a = np.abs(dt - t0)
    ramp = max(1e-6, (t14 - t23) / 2)
    y = np.where(a < t23 / 2, D, np.where(a < t14 / 2, D * (t14 / 2 - a) / ramp, 0))
    return (L + s * dt) * (1 - y)

def fit(dt, R, dur):
    best = None
    for t14 in (0.7 * dur, dur, 1.4 * dur):
        core = R[np.abs(dt) < dur / 4]
        D0 = max(1e-4, 1 - np.percentile(core, 10)) if core.size else 0.01
        p0 = [D0, t14, 0.3 * t14, 0.0, 1.0, 0.0]
        lo = [0, 0.3 * dur, 0, -0.3 * dur, 0.8, -1]
        hi = [0.95, 3 * dur, 3 * dur, 0.3 * dur, 1.2, 1]
        try:
            r = least_squares(lambda p: model(p, dt) - R, np.clip(p0, lo, hi), bounds=(lo, hi))
        except Exception:
            continue
        if r.x[2] > r.x[1]:
            continue
        if best is None or r.cost < best.cost:
            best = r
    return best

def load(tic):
    for prov in ('SPOC', 'TESS-SPOC', 'QLP'):
        try:
            files = get_lcs(tic, prov)
        except Exception as e:
            print(f'  {prov}: {e}'); files = []
        T, F, S = [], [], []
        for s, p in files:
            t, f, col = read_lc(p, 'SAP_FLUX' if prov == 'QLP' else 'PDCSAP_FLUX')
            if len(t) < 50: continue
            T.append(t); F.append(f); S.append(np.full(len(t), s))
        if T:
            return prov, np.concatenate(T), np.concatenate(F), np.concatenate(S)
    return None, None, None, None

ap = argparse.ArgumentParser(); ap.add_argument('csv'); ap.add_argument('out')
ap.add_argument('--review', default=None); ap.add_argument('--tic', default=None)
ap.add_argument('--dur', default=''); ap.add_argument('--redo', action='store_true')
a = ap.parse_args()
rows = list(csv.DictReader(open(a.csv, encoding='utf-8')))
if a.redo and not (a.review or a.tic): sys.exit('--redo needs --review or --tic')
if a.review: rows = [r for r in rows if r['review_id'] in a.review.split(',')]
if a.tic: rows = [r for r in rows if r['tic'] in a.tic.split(',')]
out = json.load(open(a.out, encoding='utf-8')) if os.path.exists(a.out) else {}
rng = np.random.default_rng(1)
for r in rows:
    tic, rid = r['tic'], r['review_id']
    if tic in out and not a.redo: continue
    P, T0 = float(r['period_days']), float(r['epoch_btjd'])
    m = re.search(r'T14 (?:of )?([\d.]+) ?h', r['evidence'])
    dur = float(m.group(1)) / 24 if m else 0.15
    over = dict(x.split(':') for x in a.dur.split(',') if x)
    if tic in over: dur, m = float(over[tic]) / 24, True
    dur = min(max(dur, 0.04), 0.2 * P)
    prov, T, F, S = load(tic)
    if prov is None:
        print(f'{rid} {tic}: no pipeline light curve'); out[tic] = dict(review_id=rid, status='no lc'); continue
    cyc = np.round((T - T0) / P); dt = T - T0 - cyc * P
    mask = np.abs(dt) < 0.75 * dur
    win = max(1.0, 4 * dur)
    FD = np.concatenate([detrend(T[S == s], F[S == s], mask[S == s], win=win) for s in sorted(set(S))])
    k = np.isfinite(FD) & (np.abs(dt) < 1.5 * dur)
    if k.sum() < 30:
        print(f'{rid} {tic}: too few points near eclipse'); out[tic] = dict(review_id=rid, status='sparse', prov=prov); continue
    b = fit(dt[k], FD[k], dur)
    if b is None:
        print(f'{rid} {tic}: fit failed'); out[tic] = dict(review_id=rid, status='fit failed', prov=prov); continue
    off = b.x[3] * 1440
    ev = np.unique(cyc[k])
    boots = []
    for _ in range(80):
        pick = rng.choice(ev, len(ev), replace=True)
        mm = np.concatenate([np.where(k & (cyc == e))[0] for e in pick])
        bb = fit(dt[mm], FD[mm], dur)
        if bb is not None: boots.append(bb.x[3] * 1440)
    err = float(np.std(boots)) if len(boots) > 10 else float('nan')
    per = {}
    for s in sorted(set(S.astype(int))):
        ks = k & (S == s)
        if ks.sum() < 30 or len(np.unique(cyc[ks])) < 1: continue
        bs = fit(dt[ks], FD[ks], b.x[1])
        if bs is not None: per[int(s)] = dict(off_min=round(bs.x[3] * 1440, 2), n_ev=int(len(np.unique(cyc[ks]))), t_mid=round(float(np.median(T[ks])), 1))
    out[tic] = dict(review_id=rid, prov=prov, P=P, T0_row=T0, offset_min=round(off, 2), err_min=round(err, 2),
                    depth_ppt=round(b.x[0] * 1000, 2), row_depth_ppt=float(r['depth_ppt']), t14_h=round(b.x[1] * 24, 2),
                    t14_row_h=round(dur * 24, 2) if m else None, events=int(len(ev)), T0_fit=round(T0 + b.x[3], 6), per_sector=per)
    ps = ' '.join(f"s{s}:{v['off_min']:+.1f}" for s, v in per.items())
    print(f"{rid} {tic:>10s} {prov:9s} off {off:+7.2f} +- {err:5.2f} min  depth {b.x[0]*1000:7.2f} (row {r['depth_ppt']})  t14 {b.x[1]*24:5.2f} h  ev {len(ev):3d}  | {ps}", flush=True)
    json.dump(out, open(a.out, 'w', encoding='utf-8', newline='\n'), indent=1)
json.dump(out, open(a.out, 'w', encoding='utf-8', newline='\n'), indent=1)
