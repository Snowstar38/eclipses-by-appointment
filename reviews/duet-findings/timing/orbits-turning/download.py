"""QLP light curves of sample.csv (sectors 1-98 but 14 and 15) into long-orbits/qlp.py's cache: about 10,700 files, 1 min.  Needs tess-point.
Run from the repository root:  python3 reviews/duet-findings/timing/orbits-turning/download.py"""
import sys,os,urllib.request,numpy as np,pandas as pd,time
from concurrent.futures import ThreadPoolExecutor
from tess_stars2px import tess_stars2px_function_entry as S2
C=os.path.expanduser('~/.cache/long-orbits-qlp');os.makedirs(C,exist_ok=True);B='https://stpubdata.s3.amazonaws.com/mast/hlsp/qlp/'
d=pd.read_csv(os.path.join(os.path.dirname(os.path.abspath(__file__)),'sample.csv'));i,_,_,sec,*_=S2(np.arange(len(d)),d.ra.values,d.dec.values)
J=[(int(d.tic[a]),int(b)) for a,b in zip(i,sec) if b<=98 and b not in(14,15)];print(len(J))
def get(j):
    tic,s=j;t=f'{tic:016d}'
    for v in (('v02','v01') if 74<=s<=79 else ('v01',)):
        p=f'{C}/{t}_{s}_{v}.fits'
        if os.path.exists(p): return 1
        try:
            x=urllib.request.urlopen(f'{B}s{s:04d}/{t[0:4]}/{t[4:8]}/{t[8:12]}/{t[12:16]}/hlsp_qlp_tess_ffi_s{s:04d}-{t}_tess_{v}_llc.fits',timeout=60).read();open(p+'.tmp','wb').write(x);os.rename(p+'.tmp',p);return 1
        except Exception: pass
    return 0
t0=time.time()
with ThreadPoolExecutor(64) as p:
    n=k=0
    for r in p.map(get,J):
        n+=1;k+=r
        if n%1000==0: print(n,k,round(time.time()-t0))
print('done',n,k,time.time()-t0)
