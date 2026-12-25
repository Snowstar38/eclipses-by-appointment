"""Light curves of the giants and the controls: QLP's SAP flux of every sector (10-min bins, 30 min for sectors 1-26), and TESS-SPOC's PDCSAP in its place where that exists, the star is brighter than T 11.5 and SPOC is the quieter.  Kept in ~/.cache/duet-osc.
Run from the repository root:  python3 reviews/duet-findings/masses/oscillations/light.py giants|controls   (under a minute each; needs tess-point)"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,io,pickle,time,urllib.request,urllib.error,numpy as np,pandas as pd
from multiprocessing import Pool
from concurrent.futures import ThreadPoolExecutor
from astropy.io import fits
H=os.path.dirname(os.path.abspath(__file__));D=os.path.join(H,'..','..');K=os.path.expanduser('~/.cache/duet-osc');os.makedirs(K,exist_ok=True)
B='https://stpubdata.s3.amazonaws.com/mast/hlsp/qlp/';BS='https://stpubdata.s3.amazonaws.com/mast/hlsp/tess-spoc/'
def where(a):
    from tess_stars2px import tess_stars2px_function_entry as X
    r=X(0,a[1],a[2]);return [(a[0],int(s),int(cm)) for s,cm in zip(r[3],r[4]) if 1<=s<=98]
def get(a):
    tic,s,cam=a;t=f'{tic:016d}'
    for v in('v01','v02'):
        for _ in range(3):
            try: return a,urllib.request.urlopen(f'{B}s{s:04d}/{t[0:4]}/{t[4:8]}/{t[8:12]}/{t[12:16]}/hlsp_qlp_tess_ffi_s{s:04d}-{t}_tess_{v}_llc.fits',timeout=30).read()
            except urllib.error.HTTPError: break
            except Exception: time.sleep(.4)
    return a,None
def chunk(J):
    O=[]
    with ThreadPoolExecutor(20) as p:
        for (tic,s,cam),b in p.map(get,J):
            if b is None: continue
            try: d=fits.open(io.BytesIO(b))[1].data
            except Exception: continue
            q=d['QUALITY'];t=d['TIME'];f=d['SAP_FLUX'].astype(float);k=np.isfinite(t)&np.isfinite(f)&((q&~4096)==0);t,f=t[k],f[k]
            if len(t)<300: continue
            dt=np.median(np.diff(t))*86400
            if dt<400: b=np.floor(t*144).astype(int);b-=b[0];n=np.bincount(b);g=n>0;t=np.bincount(b,t)[g]/n[g];f=np.bincount(b,f)[g]/n[g];dt=600.
            O.append((tic,s,cam,round(dt),t,(f/np.median(f)).astype(np.float32)))
    return O
def sget(a):
    tic,s=a;t=f'{tic:016d}'
    for _ in range(3):
        try: return a,urllib.request.urlopen(f'{BS}s{s:04d}/target/{t[0:4]}/{t[4:8]}/{t[8:12]}/{t[12:16]}/hlsp_tess-spoc_tess_phot_{t}-s{s:04d}_tess_v1_lc.fits',timeout=30).read()
        except urllib.error.HTTPError: return a,None
        except Exception: time.sleep(.4)
    return a,None
def schunk(J):
    O=[]
    with ThreadPoolExecutor(20) as p:
        for (tic,s),b in p.map(sget,J):
            if b is None: continue
            try: d=fits.open(io.BytesIO(b))[1].data
            except Exception: continue
            t=d['TIME'];f=d['PDCSAP_FLUX'].astype(float);k=np.isfinite(t)&np.isfinite(f)&((d['QUALITY']&0b1000001010111111)==0);t,f=t[k],f[k]
            if len(t)<300: continue
            dt=np.median(np.diff(t))*86400
            if dt<400: b=np.floor(t*144).astype(int);b-=b[0];n=np.bincount(b);g=n>0;t=np.bincount(b,t)[g]/n[g];f=np.bincount(b,f)[g]/n[g];dt=600.
            O.append((tic,s,0,round(dt),t,(f/np.median(f)).astype(np.float32)))
    return O
def hf(x): f=x[5].astype(float);h=3 if x[3]<900 else 1;return np.median(np.abs(f[2*h:]-2*f[h:-h]+f[:-2*h]))
if __name__=='__main__':
    c=pd.read_csv(os.path.join(H,sys.argv[1]+'.csv')).drop_duplicates('tic');ra,de=(c.ra_deg,c.dec_deg) if 'ra_deg' in c else (c.ra,c.dec);sp=lambda J:[J[i:i+120] for i in range(0,len(J),120)]
    with Pool(4) as p:
        J=[x for r in p.map(where,list(zip(c.tic.astype(int),ra,de)),chunksize=20) for x in r];A={(x[0],x[1]):x for o in p.imap_unordered(chunk,sp(J)) for x in o}
        b=set(c[c.tess_mag<11.5].tic);n=0;Q=[x for o in p.imap_unordered(schunk,sp([k for k in A if k[0] in b and k[1]<=90])) for x in o]
    for x in Q:
        if hf(x)<hf(A[x[:2]]): A[x[:2]]=x;n+=1
    pickle.dump([A[k] for k in sorted(A)],open(os.path.join(K,sys.argv[1]+'.pkl'),'wb'));print(sys.argv[1],len(c),'stars,',len(A),'star-sectors,',n,'of them SPOC')
