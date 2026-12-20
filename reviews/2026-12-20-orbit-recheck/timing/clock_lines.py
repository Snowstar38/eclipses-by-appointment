"""Measure each target's time offsets against the FFI frame times, per Duet's qlp_cube_clock.py."""
import numpy as np
import json,csv
from qlp_clock import HERE,FAULTY,roemer_min
from cube_times import clockpath,key
from eclib import read_table,QLP

def line(p,ra,dec):
    tic=p.parent.name
    s,c,d=key(p)
    lc=read_table(p)[2]
    tq,cad=lc['TIME'],lc['CADENCENO']
    cube=np.load(clockpath((s,c,d)))
    tc=cube['tc']
    tcs=tc-(roemer_min(tc,ra,dec)-roemer_min(tc,cube["ra"],cube["dec"]))/1440.
    cadence = float(np.nanmedian(np.diff(tcs)) * 86400)
    if len(tq) == len(tcs): dt = (tq - tcs) * 86400; how = 'frame'
    else:
        idx0 = (cad - cad[0]).astype(int); best = None
        for k in range(-60, 61):
            ii = idx0 + k; ok = (ii >= 0) & (ii < len(tcs))
            if ok.sum() < 0.5 * len(tq): continue
            m = np.nanmedian(np.abs((tq[ok] - tcs[ii[ok]]) * 86400))
            if best is None or m < best[0]: best = (m, k)
        if best is None: return None
        ii = idx0 + best[1]; ok = (ii >= 0) & (ii < len(tcs)); dt = np.full(len(tq), np.nan); dt[ok] = (tq[ok] - tcs[ii[ok]]) * 86400
        dt = (dt + cadence / 2) % cadence - cadence / 2; how = 'aligned'
    g = np.isfinite(dt) & np.isfinite(tq); tg, dg = tq[g], dt[g]
    # segments between data gaps and between clock steps (s85's step falls mid-orbit, with no gap)
    cuts = tg[1:][(np.diff(tg) > 0.3) | (np.abs(np.diff(dg)) > 20)]
    edges = np.concatenate([[-np.inf], cuts, [np.inf]])
    out = []
    for k, (a, b) in enumerate(zip(edges[:-1], edges[1:]), 1):
        m = (tg >= a) & (tg < b)
        if m.sum() < 50: continue
        tm = float(np.median(tg[m])); A = np.vstack([np.ones(m.sum()), tg[m] - tm]).T
        cf_, *_ = np.linalg.lstsq(A, dg[m], rcond=None); r = dg[m] - A @ cf_
        out.append(dict(tic=str(tic), sector=s, orbit=k, camera=c, ccd=d, t_from=float(tg[m].min()), t_to=float(tg[m].max()), tmid_btjd=tm,
                        offset_s=cf_[0], slope_s_per_d=cf_[1], rms_s=float(np.std(r)), n=int(m.sum()), match=how, cadence_s=cadence))
    return out



def main():
    targets={r['tic']:r for r in csv.DictReader((HERE.parent/'queue.csv').open(encoding='utf-8-sig'))}
    lines=[]
    for t,r in targets.items():
        for p in sorted((QLP/t).glob('s*.fits')):
            if int(p.stem[1:]) not in FAULTY:continue
            rows=line(p,float(r['ra_deg']),float(r['dec_deg']))
            assert rows,p
            lines+=rows
    with (HERE/'clock-lines.csv').open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,list(lines[0]),lineterminator='\n')
        w.writeheader();w.writerows(lines)
    for s in FAULTY:
        v=[r for r in lines if r['sector']==s]
        print(s,len(v),'offsets',np.round(np.percentile([r['offset_s'] for r in v],[0,50,100]),1),'max RMS',max(r['rms_s'] for r in v))

if __name__=='__main__':main()
