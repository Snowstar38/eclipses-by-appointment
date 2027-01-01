"""Kepler's long-cadence light of the giants in kepler-giants.csv -> one file a star (BTJD barycentric, flux over the quarter's middle)"""
from match import *
import pandas as pd,time,os,math
from concurrent.futures import ProcessPoolExecutor
os.makedirs('light',exist_ok=True)
def table(b):
    def hdr(o):
        H={};i=o
        while 1:
            c=b[i:i+80].decode('latin1');i+=80
            if c.startswith('END'): break
            if c[8]=='=': H[c[:8].strip()]=c[10:].split('/')[0].strip().strip("'").strip()
        return H,o+math.ceil((i-o)/2880)*2880
    H,o=hdr(0);H,o=hdr(o);T={'D':'>f8','E':'>f4','J':'>i4','I':'>i2','K':'>i8'};dt=[]
    for i in range(1,int(H['TFIELDS'])+1):
        f=H['TFORM%d'%i];n=int(f[:-1] or 1);dt.append((H['TTYPE%d'%i],T[f[-1]])+(((n,),) if n>1 else ()))
    return np.frombuffer(b,np.dtype(dt),int(H['NAXIS2']),o)
def one(a):
    s,k=a;f='light/%d.npz'%s
    if os.path.exists(f): return 1
    def get(u):
        for _ in range(4):
            try: return urllib.request.urlopen(B+u,timeout=60).read()
            except Exception: pass
    with ThreadPoolExecutor(8) as p: R=list(p.map(get,D[k]))
    t=[];y=[];q=[]
    for i,b in enumerate(R):
        if not b: continue
        z=table(b);ok=np.isfinite(z['TIME'])&np.isfinite(z['SAP_FLUX'])&((z['SAP_QUALITY']&~(1<<13|1<<7|1<<9))==0)
        x=z['SAP_FLUX'][ok].astype(float);
        if len(x)<100: continue
        t.append(z['TIME'][ok].astype(float)-2167);y.append(x/np.median(x));q.append(np.full(len(x),i))
    if not t: return 0
    np.savez(f[:-4]+'.tmp.npz',t=np.concatenate(t),y=np.concatenate(y),q=np.concatenate(q));os.replace(f[:-4]+'.tmp.npz',f);return 1
if __name__=='__main__':
    m=pd.read_csv('kepler-giants.csv');t0=time.time()
    with ProcessPoolExecutor(10) as p: print(sum(p.map(one,list(zip(m.source_id,m.kic)))),time.time()-t0)
