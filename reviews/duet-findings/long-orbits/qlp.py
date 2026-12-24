"""QLP SAP light curves (sectors 1-98) from MAST's public bucket, cached in ~/.cache/long-orbits-qlp. Imported by the scripts here."""
import os,urllib.request,numpy as np
from astropy.io import fits
from concurrent.futures import ThreadPoolExecutor
B='https://stpubdata.s3.amazonaws.com/mast/hlsp/qlp/'
CACHE=os.path.expanduser('~/.cache/long-orbits-qlp'); os.makedirs(CACHE,exist_ok=True)
def get(tic,s):
    t=f'{tic:016d}'
    for v in ('v01','v02'):
        p=os.path.join(CACHE,f'{t}_{s}_{v}.fits');u=f'{B}s{s:04d}/{t[0:4]}/{t[4:8]}/{t[8:12]}/{t[12:16]}/hlsp_qlp_tess_ffi_s{s:04d}-{t}_tess_{v}_llc.fits'
        if os.path.exists(p): return p
        try: urllib.request.urlretrieve(u,p);return p
        except Exception: pass
def lc(tic,s,col='SAP_FLUX'):
    p=get(tic,s)
    if p is None: return None
    d=fits.open(p)[1].data;q=d['QUALITY'];t=d['TIME'];f=d[col].astype(float)
    ok=np.isfinite(t)&np.isfinite(f)&((q&~4096)==0)
    return t[ok],f[ok]
def allsec(tic,secs=range(1,99)):
    with ThreadPoolExecutor(24) as p: r=list(p.map(lambda s:(s,lc(tic,s)),secs))
    return {s:x for s,x in r if x is not None}
