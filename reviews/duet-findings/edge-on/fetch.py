"""QLP light of the sample: half-hour medians, float32 -> chunks/*.pkl"""
import os,sys,io,pickle,time,warnings;warnings.filterwarnings('ignore');os.environ['OMP_NUM_THREADS']='1'
import numpy as np,pandas as pd,urllib3
from concurrent.futures import ProcessPoolExecutor,ThreadPoolExecutor,as_completed
import numba as nb
W=os.path.expanduser(os.environ.get('EDGE','~/.cache/duet-edge/'));PM=None
@nb.njit(cache=True,nogil=True)
def med(w,b):
    o=np.empty(len(b)-1)
    for i in range(len(b)-1): o[i]=np.median(w[b[i]:b[i+1]])
    return o
def qlp(a):
    from astropy.io import fits
    i,s=a;t=f'{int(i):016d}'
    for v in((2,1) if 74<=s<=79 else (1,)):
        u=f'https://stpubdata.s3.amazonaws.com/mast/hlsp/qlp/s{s:04d}/{t[:4]}/{t[4:8]}/{t[8:12]}/{t[12:]}/hlsp_qlp_tess_ffi_s{s:04d}-{t}_tess_v{v:02d}_llc.fits';r=None
        for _ in range(4):
            try:
                r=PM.request('GET',u,timeout=40)
                if r.status in(200,403,404): break
            except Exception: r=None
        if r is not None and r.status==200: break
    else: return (i,s,None if r is not None else 'err')
    try: d=fits.open(io.BytesIO(r.data))[1].data
    except Exception: return (i,s,'err')
    k2='KSPSAP_FLUX' if 'KSPSAP_FLUX' in d.names else 'DET_FLUX';ok=np.isfinite(d['TIME'])&np.isfinite(d['SAP_FLUX'])&((d['QUALITY']&~4096)==0)
    if ok.sum()<200: return (i,s,None)
    k=np.floor(d['TIME'][ok]*48).astype(int);c=np.flatnonzero(np.diff(k))+1
    X=[]
    for n in('TIME','SAP_FLUX',k2,'SAP_X','SAP_Y'):
        w=d[n][ok].astype(float);b=np.r_[0,c,len(w)];X.append(med(w,b))
    X=np.array(X);X[1]/=np.median(X[1]);return i,s,X[0],X[1:].astype('f4')
def job(L):
    global PM
    if PM is None: PM=urllib3.PoolManager(maxsize=32,num_pools=1,retries=False)
    with ThreadPoolExecutor(28) as p: return list(p.map(qlp,L))
def PP(b):
    from tess_stars2px import tess_stars2px_function_entry as tp
    z=tp(b.tic.values,b.ra.values,b.dec.values);return [(int(i),int(s)) for i,s in zip(z[0],z[3]) if 0<s<=98]
if __name__=='__main__':
    os.makedirs(W+'chunks',exist_ok=True);q=pd.read_csv(W+'tic.csv').drop_duplicates('tic');q=q[q.Tmag<14.2];t0=time.time()
    if not os.path.exists(W+'pairs.pkl'):

        with ProcessPoolExecutor(4) as p: L=[y for x in p.map(PP,[q.iloc[i::16] for i in range(16)]) for y in x]
        pickle.dump(L,open(W+'pairs.pkl','wb'))
    L=sorted(set(pickle.load(open(W+'pairs.pkl','rb'))));print(len(L),'star-sectors',time.time()-t0,flush=True);J=[L[i:i+200] for i in range(0,len(L),200)];n=g=e=0
    todo=[(j,x) for j,x in enumerate(J) if not os.path.exists(W+f'chunks/{j:04d}.pkl')]
    with ProcessPoolExecutor(4) as p:
        F={p.submit(job,x):j for j,x in todo}
        for f in as_completed(F):
            R=f.result();pickle.dump(R,open(W+f'chunks/{F[f]:04d}.pkl','wb'));n+=len(R);g+=sum(len(r)==4 for r in R);e+=sum(len(r)==3 and r[2]=='err' for r in R)
            if n%5000==0: print(n,g,e,round(time.time()-t0),flush=True)
    print('done',n,g,e,round(time.time()-t0))
