"""QLP light of one star, every sector binned to 30 min and flattened by a 20-h running median; dips are runs of three or more bins below 4.5 scatters.  Used by step3_dips.py."""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,io,urllib.request,urllib.error,time,pickle,numpy as np,pandas as pd
from astropy.io import fits
from scipy.ndimage import median_filter
from multiprocessing import Pool
from concurrent.futures import ThreadPoolExecutor
B='https://stpubdata.s3.amazonaws.com/mast/hlsp/qlp/'
def get(a):
    tic,s=a;t=f'{tic:016d}'
    for v in(('v01',) if not 74<=s<=79 else('v02','v01')):
        for _ in range(3):
            try: return s,urllib.request.urlopen(f'{B}s{s:04d}/{t[0:4]}/{t[4:8]}/{t[8:12]}/{t[12:16]}/hlsp_qlp_tess_ffi_s{s:04d}-{t}_tess_{v}_llc.fits',timeout=20).read()
            except urllib.error.HTTPError: break
            except Exception: time.sleep(.3)
    return s,None
def flat(b,s):
    d=fits.open(io.BytesIO(b))[1].data;q=d['QUALITY'];t=d['TIME'];f=d['SAP_FLUX'].astype(float);k=np.isfinite(t)&np.isfinite(f)&((q&~4096)==0);t,f=t[k],f[k]
    if len(t)<250: return None
    dt=np.median(np.diff(t));n=1/48.
    if dt<n*.8:
        i=np.floor((t-t[0])/n).astype(int);u,j=np.unique(i,return_inverse=True);c=np.bincount(j);t,f=np.bincount(j,t)/c,np.bincount(j,f)/c
    f=f/np.median(f);T=[];Y=[]
    for g in np.split(np.arange(len(t)),np.where(np.diff(t)>.4)[0]+1):
        if len(g)<60: continue
        y=f[g]/median_filter(f[g],41,mode='nearest')-1;w=(t[g]>t[g][0]+.35)&(t[g]<t[g][-1]-.35);T.append(t[g][w]);Y.append(y[w])
    if not T: return None
    T,Y=np.concatenate(T),np.concatenate(Y);sd=1.4826*np.median(np.abs(Y-np.median(Y)));return s,T.astype(float),Y,sd
def star(a):
    tic,secs=a
    with ThreadPoolExecutor(6) as p: r=list(p.map(get,[(tic,s) for s in secs]))
    L=[]
    for s,b in r:
        if b is None: continue
        try: x=flat(b,s)
        except Exception: x=None
        if x: L.append(x)
    if not L: return tic,0,None,None
    E=[]        # single deep events: runs of >=3 bins below -5 sd
    for s,t,y,sd in L:
        m=y<-max(4.5*sd,.0012);i=0
        while i<len(m):
            if m[i]:
                j=i
                while j+1<len(m) and m[j+1] and t[j+1]-t[j]<.05: j+=1
                if j-i>=2: k=i+np.argmin(y[i:j+1]);E.append((s,float(np.average(t[i:j+1],weights=-y[i:j+1])),float(-y[i:j+1].min()),j-i+1,float(sd)))
                i=j+1
            else: i+=1
    return tic,len(L),E,[(s,t.astype(np.float64),y.astype(np.float32),sd) for s,t,y,sd in L]
