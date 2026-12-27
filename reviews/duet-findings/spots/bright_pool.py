"""Bright, hot, close eclipsing pairs for turning_light.py, found blind: every star that TESS ever put on its two-minute list has one sector of QLP light read (streamed, not kept); stars brighter than T 11 whose light dips by over 3% in a few
per cent of the time are kept, and folded.  The two-minute list comes from clusters/search/step8_keys.py.  Writes ~/.cache/duet-spots/bright-dips.pkl, then bright-pool.csv.
Run from the repository root:  python3 reviews/duet-findings/clusters/search/step8_keys.py;  python3 reviews/duet-findings/spots/bright_pool.py read N;  python3 reviews/duet-findings/spots/bright_pool.py fold"""
import os,sys,re,io,pickle,time,urllib3,numpy as np,pandas as pd;from multiprocessing import Pool;from concurrent.futures import ThreadPoolExecutor
os.environ['OMP_NUM_THREADS']='1';H=os.path.dirname(os.path.abspath(__file__))+'/';K=os.path.expanduser('~/.cache/duet-spots/');W=3660
def parse(x):
    """light curve of a QLP file from its bytes: header cards by search, table by its own dtype"""
    from astropy.io import fits
    h=x[:5760].decode('ascii','replace');g=lambda k:(lambda m:float(m.group(1)) if m else np.nan)(re.search(k+r'\s*=\s*([-\d.E+]+)',h));T=g('TESSMAG')
    if not T<11: return None
    te=g('TEFF')
    if te<5500: return None
    with fits.open(io.BytesIO(x),memmap=False) as f: d=f[1].data;q=d['QUALITY'];t=np.array(d['TIME'],float);y=np.array(d['SAP_FLUX'],float)
    k=np.isfinite(t)&np.isfinite(y)&((q&~4096)==0);t,y=t[k],y[k]
    if len(t)<300: return None
    ex=np.median(np.diff(t));n=max(1,int(round(.0208/ex)))
    if n>1: m=len(t)//n*n;t=t[:m].reshape(-1,n).mean(1);y=y[:m].reshape(-1,n).mean(1)
    c=np.r_[0,np.flatnonzero(np.diff(t)>.5)+1,len(t)];z=np.empty(len(t))
    for a,b in zip(c[:-1],c[1:]):
        if b-a<30: z[a:b]=1;continue
        s=t[a:b]-t[a];w=np.ones(b-a,bool)
        for _ in range(3): p=np.polyfit(s[w],y[a:b][w],1);r=y[a:b]/np.polyval(p,s);w=r>np.percentile(r,30)
        z[a:b]=r/np.median(r[w])
    lo=np.percentile(z,[1,5,50]);s=1.4826*np.median(np.abs(np.diff(z)))
    if 1-lo[0]>.03 and 1-lo[0]>12*s and (lo[2]-lo[0])>3*(np.percentile(z,99)-lo[2]) and (z<1-.5*(1-lo[0])).mean()<.25: return T,te,g('RA_OBJ'),g('DEC_OBJ'),t.astype('f8'),z.astype('f4')
def work(J):
    P=urllib3.PoolManager(maxsize=40,retries=urllib3.Retry(2,backoff_factor=.2),cert_reqs='CERT_REQUIRED',ca_certs=os.environ.get('SSL_CERT_FILE') or None) if not os.environ.get('HTTPS_PROXY') else urllib3.ProxyManager(os.environ['HTTPS_PROXY'],maxsize=40,retries=urllib3.Retry(2,backoff_factor=.2),ca_certs=os.environ.get('SSL_CERT_FILE') or os.environ.get('REQUESTS_CA_BUNDLE'))
    def get(j):
        t,s=f'{j[0]:016d}',j[1];v='v02' if 74<=s<=79 else 'v01'
        u=f'https://stpubdata.s3.amazonaws.com/mast/hlsp/qlp/s{s:04d}/{t[0:4]}/{t[4:8]}/{t[8:12]}/{t[12:16]}/hlsp_qlp_tess_ffi_s{s:04d}-{t}_tess_{v}_llc.fits'
        try:
            r=P.request('GET',u,timeout=30,headers={'Range':'bytes=0-5759'})          # the header first: only bright hot stars are read whole
            if r.status not in(200,206): return j,None
            h=r.data.decode('ascii','replace');g=lambda k:(lambda m:float(m.group(1)) if m else np.nan)(re.search(k+r'\s*=\s*([-\d.E+]+)',h))
            if not g('TESSMAG')<11 or g('TEFF')<5500: return j,b''
            r=P.request('GET',u,timeout=30);return j,(r.data if r.status==200 else None)
        except Exception: return j,None
    O=[];n=0
    with ThreadPoolExecutor(32) as ex:
        for j,x in ex.map(get,J):
            if x is None: continue
            n+=1
            if not x: continue
            try: r=parse(x)
            except Exception: r=None
            if r: O.append((j[0],j[1])+r)
    return O,n
def read(N):
    k=pickle.load(open(os.path.expanduser('~/.cache/duet-clusters/keys.pkl'),'rb'));S={}
    for x in k:
        m=re.search(r'-s(\d{4})-(\d{16})-',x);s,t=int(m[1]),int(m[2])
        if s<=98 and s not in(14,15): S.setdefault(t,[]).append(s)
    J=[(t,s[len(s)//2]) for t,s in sorted(S.items())];rng=np.random.default_rng(0);rng.shuffle(J);J=[tuple(map(int,j)) for j in J][:N];print(len(S),'stars,',len(J),'to read',flush=True);C=[J[i:i+400] for i in range(0,len(J),400)];O=[];n=0;t0=time.time()
    with Pool(8) as p:
        for i,(o,m) in enumerate(p.imap_unordered(work,C)):
            O+=o;n+=m
            if i%120==0: print(i*400,n,len(O),round(time.time()-t0),flush=True);pickle.dump(O,open(K+'bright-dips.pkl','wb'))
    pickle.dump(O,open(K+'bright-dips.pkl','wb'));print('done',n,len(O),round(time.time()-t0))
from numba import njit
@njit(cache=True)
def bls(t,y,F,nb,qs):
    """best box in phase at each frequency; returns power and the best phase and width"""
    out=np.zeros((len(F),3))
    for i in range(len(F)):
        n=np.zeros(nb);m=np.zeros(nb)
        for j in range(len(t)): b=int((t[j]*F[i])%1*nb);n[b]+=1;m[b]+=y[j]
        N=len(t);best=0.
        for q in qs:
            a=0.;c=0.
            for b in range(q): a+=m[b];c+=n[b]
            for b in range(nb):
                if c>=4 and c<.35*N and a<0:
                    v=a*a/(c*(1-c/N))
                    if v>best: best=v;out[i,1]=(b+q/2)/nb;out[i,2]=q/nb
                a+=m[(b+q)%nb]-m[b];c+=n[(b+q)%nb]-n[b]
        out[i,0]=best
    return out
def one(o):
    tic,sec,T,te,ra,de,t,z=o;t=t-t[0];y=np.asarray(z,float);y=np.clip(y,None,1.05)-1;y=y-y.mean();F=np.arange(1/4.6,1/.3,.12/27);r=bls(t,y,F,80,np.array([4,8,14,20]));i=r[:,0].argmax();F2=F[i]+np.linspace(-1,1,41)*.12/27;r2=bls(t,y,F2,120,np.array([5,9,14,20,28]));k=r2[:,0].argmax();f,p,w=F2[k],r2[k,1],r2[k,2];sr=(y**2).sum()
    if r2[k,0]/sr<.25: return None
    for _ in range(2):                                                                   # half the period?  a fold at 2P with unlike depths, or no second eclipse at P, says so
        x=(t*f-p+.5)%1-.5;a=np.abs(x)<w/2.5;b=np.abs(np.abs(x)-.5)<w/2.5;oot=np.median(y[(np.abs(x)>w)&(np.abs(np.abs(x)-.5)>w)]) if ((np.abs(x)>w)&(np.abs(np.abs(x)-.5)>w)).sum()>10 else np.percentile(y,80);d1=oot-np.median(y[a]) if a.sum()>2 else 0;d2=oot-np.median(y[b]) if b.sum()>2 else 0
        if d1>0 and d2<.06*d1 and 2/f<9.5 and _==0: f/=2;w/=2;p=p/2
        else: break
    if d2>d1: p=(p+.5)%1;d1,d2=d2,d1
    return dict(row_id=f'B{tic}',tic=tic,P=1/f,ra_deg=ra,dec_deg=de,T=T,Teff=te,d1=d1,d2=d2,w=w,power=r2[k,0]/sr)
if __name__=='__main__':
    if sys.argv[1]=='fold':
        O=pickle.load(open(K+'bright-dips.pkl','rb'));O=[o for o in O if o[2]<10.6]
        with Pool(4) as p: R=[x for x in p.imap_unordered(one,O,chunksize=20) if x]
        d=pd.DataFrame(R);d=d[(d.d1>.03)&(d.P<4.6)&(d.w<.24)].sort_values('tic').drop_duplicates('tic').round(6);d.to_csv(H+'bright-pool.csv',index=False,lineterminator='\n');print(len(O),len(R),len(d),(d.Teff>6300).sum())
    if sys.argv[1]=='read': read(int(float(sys.argv[2])))
