"""Pixel check for the ground-survey leads at the November adopted period (catalogue position from 03-ground.csv,
no proper motion applied)."""
import sys, os, json, csv, math, time
sys.path.insert(0, '/home/user/work')
sys.path.insert(0,'/home/user/repo/reviews/duet-findings/ffi-pixels')
import numpy as np
import concurrent.futures as cf
import pix as X, wcsmeta as WM, pixwcs, ffi_wcs as FW
D = '/home/user/data'
GB = os.environ.get('GBASE', 'g')
rows = {r['tic']: r for r in csv.DictReader(open(os.environ.get('GCSV', '/home/user/kit/03-ground.csv'), encoding='utf-8-sig'))}
os.makedirs(f'{D}/pix_{GB}', exist_ok=True)

def pick(tic):
    a = json.load(open(f'{D}/res_{GB}/{tic}.json')); b = json.load(open(f'{D}/res_{GB}_pw/{tic}.json'))
    if b.get('status') != 'ok': return 'std', a
    h = b.get('harm_amp_ppt') or [0, 0, 0]; wave = math.hypot(h[0], h[1]); b['wave_ppt'] = wave
    if a.get('status') != 'ok': return 'pw', b
    if wave >= 0.25 * b['depth_ppt'] or wave >= 3.0: return 'pw', b
    a['wave_ppt'] = wave
    return 'std', a

def run(tic):
    mode, r = pick(tic)
    if r.get('status') != 'ok': return tic, 'skip'
    res = dict(tic=tic, mode=mode, P=r['P'], T0=r['T0'], T14_h=r['T14_h'], sectors=[])
    for s in X.pick_sectors(r):
        try: res['sectors'].append(X.do_sector(tic, r, s))
        except Exception as ex: res['sectors'].append(dict(sector=s, error=repr(ex)[:200]))
    json.dump(res, open(f'{D}/pix_{GB}/{tic}.json', 'w'))
    return tic, 'ok'

if __name__ == '__main__':
    t0 = time.time()
    if '--wcs-only' not in sys.argv:
        with cf.ThreadPoolExecutor(8) as ex:
            for i, (t, st) in enumerate(ex.map(run, list(rows))): print(i, t, st, f'{time.time()-t0:.0f}s', flush=True)
    W = json.load(open(f'{D}/wcs.json'))
    keys = set()
    for t in rows:
        p = f'{D}/pix_{GB}/{t}.json'
        if os.path.exists(p):
            for s in json.load(open(p))['sectors']:
                if 'cam' in s: keys.add((s['sector'], s['cam'], s['ccd']))
    todo = [k for k in keys if 'CRVAL1' not in W.get(f'{k[0]}-{k[1]}-{k[2]}', {})]
    with cf.ThreadPoolExecutor(12) as ex:
        for k, w in ex.map(WM.meta, todo): W[f'{k[0]}-{k[1]}-{k[2]}'] = w
    json.dump(W, open(f'{D}/wcs.json', 'w'))
    def predict(tic, sector, cam, ccd):
        w = W.get(f'{sector}-{cam}-{ccd}')
        if not w or 'CRVAL1' not in w: return None
        p = FW.sky2pix(w, float(rows[tic]['ra_deg']), float(rows[tic]['dec_deg']))
        return None if p is None else (float(p[0]), float(p[1]))
    for t in rows:
        p = f'{D}/pix_{GB}/{t}.json'
        if os.path.exists(p):
            r = json.load(open(p)); pixwcs.augment(r, predict); json.dump(r, open(p, 'w'))
    print('done', len(todo), 'new wcs', f'{time.time()-t0:.0f}s')
