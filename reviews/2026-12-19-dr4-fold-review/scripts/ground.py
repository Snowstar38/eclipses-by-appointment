"""The 44 ground-survey leads (03-ground.csv): the same QLP measurement and pixel check, without a Gaia orbit.
Each is measured at the November adopted period and at its listed twin alternative, plain and wave-removed.
python3 -I ground.py  -> /home/user/data/res_g/<tic>[_alt].json, res_g_pw/, pix_g/<tic>.json"""
import sys, os, json, csv, math, time, traceback
sys.path.insert(0, '/home/user/work')
import numpy as np
import measure as M, eclib as E
D = '/home/user/data'
GB = os.environ.get('GBASE', 'g')            # 'g': the 44 ground-survey leads; 'p': the catalogue's probable rows
rows = {r['tic']: r for r in csv.DictReader(open(os.environ.get('GCSV', '/home/user/kit/03-ground.csv'), encoding='utf-8-sig'))}

def one(a):
    tic, alt, pw = a
    r = rows[tic]
    P = float(r['P_twin_alternative'] or 0) if alt else float(r['P_adopted'])
    out = f"{D}/res_{GB}{'_pw' if pw else ''}/{tic}{'_alt' if alt else ''}.json"
    if not P: return tic, 'no alt'
    try:
        dur = float(r['duration_h'] or 3.0)
        row = dict(fold_period_d=P, dur_h=dur, tag='', queue='03', gaia_period_d=P)
        res = M.measure(tic, row, {}, prewhiten=pw)
    except Exception as ex:
        res = dict(tic=tic, status='error', error=repr(ex), tb=traceback.format_exc()[-800:])
    json.dump(res, open(out, 'w'))
    return tic, res.get('status')

if __name__ == '__main__':
    import multiprocessing as mp
    for d_ in ('', '_pw'): os.makedirs(f'{D}/res_{GB}{d_}', exist_ok=True)
    jobs = [(t, alt, pw) for t in rows for alt in (False, True) for pw in (False, True) if not alt or rows[t].get('P_twin_alternative')]
    t0 = time.time()
    with mp.Pool(4) as pool:
        for i, (tic, st) in enumerate(pool.imap_unordered(one, jobs)):
            if i % 20 == 0: print(i, tic, st, f'{time.time()-t0:.0f}s', flush=True)
    print('done', f'{time.time()-t0:.0f}s')
