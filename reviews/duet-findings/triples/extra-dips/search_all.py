"""search.py's hunt for extra single dips, run on every QLP sector (1-98) of every catalogue row with a clock instead of four a row.  Light curves are read from MAST's bucket, binned to 30 min and kept in ~/.cache/duet-qlp-binned.pkl (0.3 GB, about 2 min on a fast line; the search takes about 2 min on 4 cores).
Kept: dips over 8 times the box noise and 1.7 times the sector's strongest rise, at a phase of the row's own period covered in at least one other cycle, whose time fewer than 3 other rows share within 0.15 d.  Writes events-all.csv.
Run from the repository root:  python3 reviews/duet-findings/triples/extra-dips/search_all.py > reviews/duet-findings/triples/extra-dips/search-all-output.txt   (needs tess-point)"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,io,time,pickle,collections,importlib.util,urllib.request,urllib.error,numpy as np,pandas as pd
from multiprocessing import Pool
from concurrent.futures import ThreadPoolExecutor
from astropy.io import fits
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,os.path.join(H,'..','..','second-eclipsers'));import search as S
sp=importlib.util.spec_from_file_location('single_dips',os.path.join(H,'search.py'));SD=importlib.util.module_from_spec(sp);sp.loader.exec_module(SD)
PK=os.path.expanduser('~/.cache/duet-qlp-binned.pkl');B='https://stpubdata.s3.amazonaws.com/mast/hlsp/qlp/';E=S.ephem();DD=collections.defaultdict(list)
def where(a):
    from tess_stars2px import tess_stars2px_function_entry as X
    return a[0],sorted({int(s) for s in X(0,a[1],a[2])[3] if 1<=s<=98})
def get(a):
    tic,s=a;t=f'{tic:016d}'
    for v in('v01','v02'):
        for _ in range(3):
            try: return tic,s,urllib.request.urlopen(f'{B}s{s:04d}/{t[0:4]}/{t[4:8]}/{t[8:12]}/{t[12:16]}/hlsp_qlp_tess_ffi_s{s:04d}-{t}_tess_{v}_llc.fits',timeout=30).read()
            except urllib.error.HTTPError: break
            except Exception: time.sleep(.5)
    return tic,s,None
def chunk(J):
    O=[]
    with ThreadPoolExecutor(24) as p:
        for tic,s,b in p.map(get,J):
            if b is None: continue
            try: d=fits.open(io.BytesIO(b))[1].data
            except Exception: continue
            q=d['QUALITY'];t=d['TIME'];f=d['SAP_FLUX'].astype(float);k=np.isfinite(t)&np.isfinite(f)&((q&~4096)==0);t,f=t[k],f[k]
            if len(t)<300: continue
            b=np.floor(t*48).astype(int);b-=b[0];n=np.bincount(b);g=n>0;O.append((tic,s,np.bincount(b,t)[g]/n[g],(np.bincount(b,f)[g]/n[g]/np.median(f)).astype(np.float32)))
    return O
def go(a): return SD.one(a)
if __name__=='__main__':
    c=S.C.reset_index().drop_duplicates('tic').set_index('tic')
    if not os.path.exists(PK):
        with Pool(4) as p: R=p.map(where,[(int(t),c.ra_deg[t],c.dec_deg[t]) for t in c.index if t in E and c.ra_deg[t]==c.ra_deg[t]],chunksize=40)
        J=[(t,s) for t,v in R for s in v]
        with Pool(5) as p: A=[x for o in p.imap_unordered(chunk,[J[i:i+240] for i in range(0,len(J),240)]) for x in o]
        pickle.dump(A,open(PK,'wb'))
    for tic,s,t,f in pickle.load(open(PK,'rb')): DD[tic].append((s,t,f.astype(float)))
    S.load=lambda tic,secs:iter(sorted(DD[tic],key=lambda x:x[0]))
    ex=set(pd.read_csv(os.path.join(H,'..','..','second-eclipsers','second-signals.csv')).tic);J=[(k,[x[0] for x in v],E[k]) for k,v in DD.items() if k in E and k not in ex];J.sort(key=lambda j:-len(j[1]))
    with Pool(4) as p: R=[x for r in p.imap_unordered(go,J,chunksize=4) for x in r]
    d=pd.DataFrame(R,columns='tic sector sn time width_h depth_ppt noise_ppt phase rise_sn covered repeats other_max_ppt'.split());d.insert(0,'row_id',d.tic.map(c.row_id))
    d['shared']=[((d.sector==s)&(np.abs(d.time-t)<.15)&(d.tic!=k)).sum() for s,t,k in zip(d.sector,d.time,d.tic)]
    k=d[(d.sn>8)&(d.sn>1.7*d.rise_sn)&(d.shared<3)&(d.covered>=1)].sort_values(['tic','time']).round(4);k.to_csv(os.path.join(H,'events-all.csv'),index=False);print(len(J),'rows,',sum(len(j[1]) for j in J),'star-sectors;',len(d),'dips over 7,',len(k),'kept in',k.tic.nunique(),'rows')
