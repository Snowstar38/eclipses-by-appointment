"""light.npz again: fast light (slow changes out, 10-minute means) and the light round the eclipses, for the stars of run.py.  python3 light.py  (network, 5 min; QLP and TESS-SPOC to sector 98, full-frame cubes from 99)"""
import os,sys,re,io,time,urllib.request;H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path[:0]=[H+'../../../'+d for d in('long-orbits','timing','triples/compact')]
import numpy as np,pandas as pd
from concurrent.futures import ThreadPoolExecutor
B='https://stpubdata.s3.amazonaws.com/'
def read(u):
    for q in range(5):
        try: return urllib.request.urlopen(u,timeout=60).read()
        except Exception: time.sleep(1+q)
    return b''
def spoc(a):
    from astropy.io import fits
    t,s=a;t=f'{t:016d}';p='/'.join((t[:4],t[4:8],t[8:12],t[12:]))
    for pre in(f'tess/public/tid/s{s:04d}/{p}/',f'mast/hlsp/tess-spoc/s{s:04d}/target/{p}/'):
        k=[x for x in re.findall('<Key>([^<]*)</Key>',read(f'{B}?list-type=2&prefix={pre}').decode()) if x.endswith('_lc.fits') and 'fast' not in x]
        if k: d=fits.open(io.BytesIO(read(B+k[0])))[1].data;x,f=np.asarray(d['TIME'],float),np.asarray(d['SAP_FLUX'],float);q=np.isfinite(x)&np.isfinite(f)&((d['QUALITY']&0b1010010010111111)==0)&(f>0);return x[q],f[q]
def all_light(tic,ra,dec):
    import qlp,psf
    from tess_stars2px import tess_stars2px_function_entry as tp
    D=dict(qlp.allsec(tic));D={s:(x[f>0],f[f>0]) for s,(x,f) in D.items()};S=[s for s in range(1,99) if s not in D]
    with ThreadPoolExecutor(16) as ex: D.update({s:r for s,r in zip(S,ex.map(spoc,[(tic,s) for s in S])) if r})
    for s in tp(tic,ra,dec)[3]:
        if 99<=s<=111:
            try: x,f=psf.star(str(tic),int(s),ra,dec,2)
            except Exception: continue
            k=np.isfinite(x)&np.isfinite(f)&(f>0);D[int(s)]=(x[k],f[k])
    return D
def fast(D,P,cuts,ra,dec,tic):
    import time_offsets as TO;O={}
    for s,(x,f) in D.items():
        if s in(14,15): continue
        if s==85: k=x<3623.4;x,f=x[k],f[k]
        if len(x)<300: continue
        dt=np.median(np.diff(x));n=max(5,int(.3/dt))|1;b=pd.Series(f).rolling(n,center=True,min_periods=n//3).median().rolling(n//2+1,center=True,min_periods=1).mean().to_numpy();y=(f-b)/np.median(f);ok=np.isfinite(y)&(abs(y)<6*1.48*np.nanmedian(abs(y)))
        for l,h in zip(np.r_[0,np.flatnonzero(np.diff(x)>.5)+1],np.r_[np.flatnonzero(np.diff(x)>.5)+1,len(x)]): ok[l:l+n//3]=False;ok[max(l,h-n//3):h]=False
        for T,w in cuts: ok&=abs((x-T+P/2)%P-P/2)>w
        x,y=x[ok],y[ok]
        if len(x)<300: continue
        if s in(80,83):
            try: x=x-np.ravel(TO.correction_min(s,x,ra,dec,tic=tic))/1440
            except Exception: pass
        if dt*1440<5: g=np.floor((x-x[0])/(3*dt)+.25).astype(int);i=np.unique(g,return_inverse=True)[1];m=np.bincount(i);k=m>1;x,y,dt=(np.bincount(i,x)/m)[k],(np.bincount(i,y)/m)[k],3*dt
        O[s]=(x,y,dt)
    return O
def around(D,P,dates,h):
    E=[]
    for s,(x,f) in sorted(D.items()):
        f=f/np.median(f);dt=np.median(np.diff(x))
        for j,T in enumerate(dates):
            for k in range(int((x[0]-T)/P)-1,int((x[-1]-T)/P)+2):
                q=abs(x-T-k*P)<h
                if (abs(x-T-k*P)<h/2).sum()>=.3*h/dt: g=np.floor(x[q]*96).astype(int) if h>1 else np.floor(x[q]*144).astype(int);i=np.unique(g,return_inverse=True)[1];m=np.bincount(i);E.append(np.c_[np.bincount(i,x[q])/m,np.bincount(i,f[q])/m,np.full(len(m),dt),np.full(len(m),s),np.full(len(m),len(E))])
    return np.vstack(E) if E else np.zeros((0,5))
if __name__=='__main__':
    S=pd.read_csv(H+'stars.csv');Z={}
    for r in S.itertuples():
        D=all_light(int(r.tic),r.ra,r.dec);cuts=[(float(v.split(':')[0]),float(v.split(':')[1])) for v in r.cuts.split()]
        for s,(x,y,dt) in fast(D,r.P,cuts,r.ra,r.dec,int(r.tic)).items(): Z[f'{r.tic}_{s}_t'],Z[f'{r.tic}_{s}_y'],Z[f'{r.tic}_{s}_d']=x,(1e6*y).round().astype('i4'),dt
        if r.half>0: Z[f'{r.tic}_eclipses']=around(D,r.P,[c[0] for c in cuts],r.half)
        print(r.tic,sorted(D),flush=True)
    np.savez_compressed(H+'light.npz',**Z)
