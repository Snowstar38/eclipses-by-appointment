"""QLP light in half-hour bins: lc/*.npz (300 files a second; 85,000 star-sectors in 5 min).  `all`: every sector to 98 of the stars in jobs_all.pkl, into lcall/"""
import os,sys,time,io,numpy as np,pandas as pd,urllib3
from concurrent.futures import ThreadPoolExecutor,ProcessPoolExecutor
B='https://stpubdata.s3.amazonaws.com/mast/hlsp/qlp/';W=os.path.expanduser(os.environ.get('GP','~/.cache/duet-giant-pairs/A'))+'/';P=None;LC='lcall' if sys.argv[1:]==['all'] else 'lc'
def get(tic,s):
    global P
    if P is None: P=urllib3.PoolManager(maxsize=40,num_pools=2,retries=2,timeout=40)
    t=f'{tic:016d}'
    for v in(('v02','v01') if 74<=s<=79 else ('v01',)):
        for k in range(3):
            try: r=P.request('GET',f'{B}s{s:04d}/{t[0:4]}/{t[4:8]}/{t[8:12]}/{t[12:16]}/hlsp_qlp_tess_ffi_s{s:04d}-{t}_tess_{v}_llc.fits')
            except Exception: time.sleep(.5);continue
            if r.status==200: return r.data
            if r.status in(403,404): break
            time.sleep(.5)
    return None
def parse(b):
    """hand-read binary table: TIME, SAP_FLUX, KSPSAP_FLUX, QUALITY"""
    n=0;h={}
    def head(p):
        h={}
        while True:
            for i in range(36):
                c=b[p+80*i:p+80*i+80];k=c[:8].decode().strip()
                if k=='END': return h,p+2880
                if c[8:10]==b'= ': h[k]=c[10:].split(b'/')[0].decode().strip().strip("'").strip()
            p+=2880
    _,p=head(0);h,p=head(p);nf=int(h['TFIELDS']);C={'D':'>f8','E':'>f4','J':'>i4','K':'>i8','I':'>i2'};dt=[]
    for i in range(1,nf+1):
        f=h[f'TFORM{i}'];n=int(f[:-1] or 1);dt.append((h[f'TTYPE{i}'],C[f[-1]]) if n==1 else (h[f'TTYPE{i}'],C[f[-1]],(n,)))
    a=np.frombuffer(b,np.dtype(dt),int(h['NAXIS2']),p);m=((a['QUALITY']&0b0001001011111111)==0)&np.isfinite(a['TIME'])&np.isfinite(a['SAP_FLUX'])
    k='KSPSAP_FLUX' if 'KSPSAP_FLUX' in a.dtype.names else 'DET_FLUX'
    return a['TIME'][m].astype(float),a['SAP_FLUX'][m].astype(float),a[k][m].astype(float)
def binit(t,*Y,w=1/48):
    j=np.floor(t/w).astype(np.int64);u,s=np.unique(j,return_index=True);n=np.diff(np.r_[s,len(t)]);return [np.add.reduceat(t,s)/n]+[np.add.reduceat(y,s)/n for y in Y]+[n]
def job(a):
    i,tic,s=a;b=get(tic,s)
    if b is None: return None
    try:
        t,f,k=parse(b)
        if len(t)<200: return None
        t,f,k,n=binit(t,f,k);return i,s,t,f.astype('f4'),k.astype('f4')
    except Exception as e: return repr(e)[:80]
def shard(a):
    q,L=a;fn=W+LC+f'/{q:04d}.npz'
    if os.path.exists(fn): return 0,0,''
    with ThreadPoolExecutor(24) as p: r=list(p.map(job,L))
    e=[x for x in r if isinstance(x,str)];r=[x for x in r if x and not isinstance(x,str)]
    n=[len(x[2]) for x in r];np.savez(W+LC+f'/tmp{q}.npz',id=np.array([x[0] for x in r]),s=np.array([x[1] for x in r]),n=n,t=np.concatenate([x[2] for x in r]),f=np.concatenate([x[3] for x in r]),k=np.concatenate([x[4] for x in r]));os.rename(W+LC+f'/tmp{q}.npz',fn);return len(L),len(r),(e[0] if e else '')
if __name__=='__main__':
    os.makedirs(W+LC,exist_ok=True);ALL=sys.argv[1:]==['all'];d=pd.read_pickle(W+('jobs_all.pkl' if ALL else 'jobs.pkl'));ids=d.source_id.unique();q=pd.Series(np.arange(len(ids))//(9999 if ALL else 60),ids);d['q']=d.source_id.map(q)
    J=[(k,list(g[['source_id','tic','sector']].itertuples(index=False,name=None))) for k,g in d.groupby('q')];t0=time.time();N=M=0
    with ProcessPoolExecutor(4) as p:
        for j,(n,m,e) in enumerate(p.map(shard,J)):
            N+=n;M+=m
            if j%5==0 or e: print(j,len(J),N,M,round(time.time()-t0),e,flush=True)
