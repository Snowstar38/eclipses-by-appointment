"""QLP light curves (sectors 1-98, MAST's public bucket) of every catalogue row with a clock, in 30-min bins: SAP flux, the small and large apertures, aperture centroid and background.
Kept in ~/.cache/duet-cbp/<k>.pkl (about 1 GB, a few minutes on 4 cores).
Run from the repository root:  python3 reviews/duet-findings/circumbinary/fetch.py   (needs tess-point)"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,io,pickle,numpy as np
from multiprocessing import Pool
from concurrent.futures import ThreadPoolExecutor
from astropy.io import fits
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,os.path.join(H,'..','triples','extra-dips'));import search_all as A
CACHE=os.path.expanduser('~/.cache/duet-cbp');os.makedirs(CACHE,exist_ok=True)
def binned(t,v):
    b=np.floor(t*48).astype(int);b-=b[0];n=np.bincount(b);g=n>0;return [(np.bincount(b,x)[g]/n[g]) for x in v]
def one(tic,s,b):
    d=fits.open(io.BytesIO(b))[1].data;t=d['TIME'];f=d['SAP_FLUX'].astype(float);k=np.isfinite(t)&np.isfinite(f)&((d['QUALITY']&~4096)==0)
    if k.sum()<300: return None
    c=[x for x in('KSPSAP_FLUX_SML','KSPSAP_FLUX_LAG','SAP_X','SAP_Y','SAP_BKG') if x in d.names];z=binned(t[k],[t[k],f[k]/np.median(f[k])]+[np.nan_to_num(d[x][k].astype(float),nan=np.nanmedian(d[x][k])) for x in c])
    return tic,s,z[0],{n:v.astype(np.float32) for n,v in zip(['F']+c,z[1:])}
def chunk(a):
    k,J=a;O=[]
    with ThreadPoolExecutor(24) as p:
        for tic,s,b in p.map(A.get,J):
            if b is None: continue
            try: r=one(tic,s,b)
            except Exception: continue
            if r: O.append(r)
    pickle.dump(O,open(f'{CACHE}/{k}.pkl','wb'));return len(O)
if __name__=='__main__':
    c=A.S.C.reset_index().drop_duplicates('tic').set_index('tic')
    with Pool(4) as p: R=p.map(A.where,[(int(t),c.ra_deg[t],c.dec_deg[t]) for t in c.index if t in A.E and c.ra_deg[t]==c.ra_deg[t]],chunksize=40)
    J=[(t,s) for t,v in R for s in v];print(len(R),'rows',len(J),'star-sectors',flush=True)
    with Pool(5) as p: print(sum(p.imap_unordered(chunk,[(i//240,J[i:i+240]) for i in range(0,len(J),240)])),'light curves')
