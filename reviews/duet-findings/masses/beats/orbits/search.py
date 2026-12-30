"""Which slow eclipsing pairs hold a vibrating star, does its strength fall in either eclipse, and do its beats swing with the orbit?  Every eclipser at hand with a period of 3.5 d or more (catalogue, ../../../edge-on, ../../../faint-giants), to G 13.6 from 8 d on and G 12.8 below.
python3 search.py [TIC ...]  -> table on the screen (all: 40 min, network); its results, with the waves' place on the pixels from ../../../triples/beats/place.py, are waves.csv.
strength_eclipse1 and 2 are first looks: the slopes of short eclipses leak into them (values far from 0 to 1), so only eclipses longer than half a day count."""
import os,sys,io,threading,time;os.environ['OMP_NUM_THREADS']='1';H=os.path.dirname(os.path.abspath(__file__))+'/';D_=H+'../../../';sys.path[:0]=[D_+'timing',D_+'triples/beats']
import numpy as np,pandas as pd,requests
from astropy.io import fits
from concurrent.futures import ThreadPoolExecutor,ProcessPoolExecutor
def pool():
    R,D=D_+"../../",D_
    d=pd.read_csv(R+'catalogue/systems-table.csv',low_memory=False)
    def num(s): return pd.to_numeric(s.astype(str).str.extract(r'([\d.]+)')[0],errors='coerce')
    a=pd.DataFrame(dict(name=d.row_id,tic=d.tic,ra=d.ra_deg,dec=d.dec_deg,g=d.gaia_g_mag.fillna(d.tess_mag+.4),P=num(d.eclipse_period_d),depth=num(d.primary_depth_ppt)/1e3,src='cat',cat=d.method_category))
    e=pd.read_csv(D+'edge-on/eclipsers.csv');b=pd.DataFrame(dict(name='E'+e.tic.astype(str),tic=e.tic,ra=e.ra,dec=e.dec,g=e.g,P=e.P.fillna(e.gaia_period),depth=e.depth,src='edge'))
    e=pd.read_csv(D+'edge-on/second-looks-periods.csv');b2=pd.DataFrame(dict(name='E'+e.tic.astype(str),tic=e.tic,ra=e.ra,dec=e.dec,g=e.g,P=e.P,depth=e.depth,src='edge'))
    G=[]
    f=pd.read_csv(D+'faint-giants/wide-giants-found.csv');t=pd.read_csv(D+'faint-giants/wide-giants-pool.csv.gz')
    f=f.merge(t[['source_id','ra','dec']].drop_duplicates('source_id'),on='source_id',how='left');G.append(pd.DataFrame(dict(name='W'+f.tic.astype('Int64').astype(str),tic=f.tic,ra=f.ra,dec=f.dec,g=f.g,P=f.P,depth=f.dr,src='giant')))
    c=pd.read_csv(D+'faint-giants/close-giants-eclipsers.csv');G.append(pd.DataFrame(dict(name='W'+c.tic.astype('Int64').astype(str),tic=c.tic,ra=c.ra,dec=c.dec,g=c.g,P=c.P,depth=c.dr,src='giant')))
    c=pd.read_csv(D+'faint-giants/giant-eclipsers.csv').merge(pd.read_csv(D+'faint-giants/giant-tess-tic.csv'),on='source_id');G.append(pd.DataFrame(dict(name='W'+c.tic.astype(str),tic=c.tic,ra=c.ra,dec=c.dec,g=c.g,P=c.period,depth=.05,src='giant')))
    o=pd.concat([a,b2,b]+G);o=o[o.tic.notna()&o.P.notna()&o.ra.notna()];o['tic']=o.tic.astype(int);return o[((o.P>=8)&(o.g<13.6))|((o.P>=3.5)&(o.g<12.8))].drop_duplicates('tic')
B='https://stpubdata.s3.amazonaws.com/mast/hlsp/qlp/';TL=threading.local()
def one(a):
    tic,s=a;t=f'{tic:016d}'
    if not hasattr(TL,'s'): TL.s=requests.Session()
    for v in ('v01','v02') if s>=94 else ('v01',):
        for q in range(4):
            try: r=TL.s.get(f'{B}s{s:04d}/{t[0:4]}/{t[4:8]}/{t[8:12]}/{t[12:16]}/hlsp_qlp_tess_ffi_s{s:04d}-{t}_tess_{v}_llc.fits',timeout=30);break
            except Exception: time.sleep(.5*(q+1));r=None
        if r is not None and r.status_code==200:
            d=fits.open(io.BytesIO(r.content))[1].data;q=d['QUALITY'];x=np.asarray(d['TIME'],float);f=np.asarray(d['SAP_FLUX'],float);k=np.isfinite(x)&np.isfinite(f)&((q&~4096)==0)&(f>0);return x[k],f[k]
def allsec(tic,n=24):
    with ThreadPoolExecutor(n) as p: r=list(p.map(one,[(tic,s) for s in range(1,99)]))
    return {s:x for s,x in zip(range(1,99),r) if x is not None}
def flat(D):
    """fast light y (slow changes out) and slow light b, per sector"""
    O={}
    for s,(x,f) in D.items():
        if s in(14,15): continue
        if s==85: k=x<3623.4;x,f=x[k],f[k]
        if len(x)<300: continue
        dt=np.median(np.diff(x));n=max(5,int(.3/dt))|1;b=pd.Series(f).rolling(n,center=True,min_periods=n//3).median().rolling(n//2+1,center=True,min_periods=1).mean().to_numpy();m=np.median(f);y=(f-b)/m;sd=1.48*np.nanmedian(abs(y));ok=np.isfinite(y)&(abs(y)<6*sd)
        # rid of points by a gap, where the running middle is one-sided
        i=np.arange(len(x));g=np.flatnonzero(np.diff(x)>.5);ed=np.r_[0,g+1,len(x)];
        for l,h in zip(ed[:-1],ed[1:]):
            ok[l:min(l+n//3,h)]=False;ok[max(l,h-n//3):h]=False
        if ok.sum()>250 and sd>0: O[s]=(x[ok],y[ok],dt,b[ok]/m)
    return O
def eclipse(D,P):
    """primary and secondary from the folded slow light: (epoch, half-width at a quarter depth, depth, phase of second, hw2, depth2)"""
    X,Y=[],[]
    for s,(x,y,dt,b) in D.items():
        w=max(1,int(1/24/dt));k=slice(None,None,w);X.append(x[k]);Y.append(b[k])
    n=int(np.ceil(P/.05));X=np.concatenate(X);
    # each sector to its own upper level
    Y=np.concatenate([v/np.percentile(v,75) for v in Y]);ph=(X%P)/P;i=(ph*n).astype(int)%n;c=np.bincount(i,minlength=n);v=pd.Series(Y).groupby(i).median().reindex(range(n)).to_numpy()
    def dip(mask):
        best=(0,0,0)
        for w in sorted({max(1,int(q/.05)) for q in(.05,.1,.15,.25,.4,.6,.9,1.3,2.,3.) if q<P/6}):
            V=np.where(mask|~np.isfinite(v),np.nan,v);T=np.r_[V,V,V];cs=np.r_[0,np.nancumsum(T)];cn=np.r_[0,np.cumsum(np.isfinite(T))]
            j=np.arange(n,2*n)
            def mean(a,b): N=cn[b]-cn[a];return np.where(N>=.6*(b-a),(cs[b]-cs[a])/np.maximum(N,1),np.nan)
            m=mean(j-w//2,j-w//2+w);l=mean(j-w//2-w-1,j-w//2-1-w//2+0) if w>1 else mean(j-2,j-1);r=mean(j-w//2+w+1+w//2,j-w//2+2*w+1) if w>1 else mean(j+2,j+3)
            d=np.minimum(l,r)-m;z=d*np.sqrt(w)
            if np.isfinite(z).any():
                q=np.nanargmax(z)
                if z[q]>best[0]: best=(z[q],q,w)
        return best
    O=[];mask=np.zeros(n,bool)
    for _ in(0,1):
        z,q,w=dip(mask)
        if z<=0: break
        a=(np.arange(-2*w-4,2*w+5)+q)%n;loc=v[a];top=np.nanmedian(np.r_[loc[:max(2,w//2)],loc[-max(2,w//2):]]);dep=top-np.nanmedian(v[(np.arange(-(w//2),w-w//2)+q)%n]);O.append((q*.05*0+(q+.5)/n*P,w*P/n,dep));mask[(np.arange(-2*w,2*w+1)+q)%n]=True
    sd=1.48*np.nanmedian(abs(np.diff(v)))/1.41;return O,sd
def star(a):
    import measure as M
    name,tic,P=a;D=flat(allsec(tic))
    if not D: return dict(name=name,tic=tic,P=P,sectors=0)
    dd={s:v[:3] for s,v in D.items()};Ec,sd=eclipse(D,P);R=dict(name=name,tic=tic,P=P,sectors=len(D),noise=np.median([np.std(v[1]) for v in D.values()]))
    for k,e in enumerate(Ec): R[f't{k+1}'],R[f'w{k+1}'],R[f'd{k+1}']=e
    R['sd']=sd
    # take both eclipses out before the search for waves
    def off(x,k): return (x-Ec[k][0]+P/2)%P-P/2
    Q={}
    for s,(x,y,dt) in dd.items():
        m=np.ones(len(x),bool)
        for k in range(len(Ec)): m&=abs(off(x,k))>Ec[k][1]*.8+.05
        if m.sum()>200: Q[s]=(x[m],y[m],dt)
    if not Q: return R
    O=M.modes(Q,nm=20,fmin=5.);R['modes']=len(O);R['f']=' '.join(f'{f:.3f}' for f,_ in O);R['z']=' '.join(f'{z:.0f}' for _,z in O)
    if not O: return R
    F=np.array([f for f,_ in O]);H={s:[] for s in dd};amp=[]
    U,V,W,PH=[],[],[],[];SE=[]
    for s,(x,y,dt) in dd.items():
        if s not in Q: continue
        g=F[F<.49/dt]
        if not len(g): continue
        xx,yy,_=Q[s];c=lambda u:np.c_[np.cos(2*np.pi*np.outer(u-xx[0],g)),np.sin(2*np.pi*np.outer(u-xx[0],g))]
        p=np.linalg.lstsq(c(xx),yy,rcond=None)[0];m=c(x)@p;amp.append(p[:len(g)]**2+p[len(g):]**2);r=yy-c(xx)@p
        U.append(x);V.append(y);W.append(m);SE.append(np.full(len(x),r.std()))
    if not U: return R
    x,y,m,se=map(np.concatenate,(U,V,W,SE));R['rms_model']=m.std();
    def st(k): d=(m[k]**2/se[k]**2).sum();return ((m[k]*y[k]/se[k]**2).sum()/d,d**-.5) if d>0 else (np.nan,np.nan)
    for k in range(len(Ec)):
        h=Ec[k][1]*.35;q=abs(off(x,k))<h;R[f'n{k+1}']=q.sum()
        if q.sum()<8: continue
        R[f's{k+1}'],R[f'es{k+1}']=st(q);Z=[]
        for u in np.arange(.06,.95,.045)*P:
            z=abs((x-Ec[k][0]-u+P/2)%P-P/2)<h
            if all(abs((Ec[k][0]+u-e[0]+P/2)%P-P/2)>e[1]+h for e in Ec) and z.sum()>=.3*q.sum(): Z.append(st(z)[0])
        if len(Z)>3: R[f'c{k+1}'],R[f'sc{k+1}']=np.median(Z),1.48*np.median(abs(np.array(Z)-np.median(Z)))
    return R
def prep(raw,Ec,P,dec=None,ra=None,tic=None):
    import time_offsets as TO
    D=flat(raw);O={}
    for s,(x,y,dt,b) in D.items():
        m=np.ones(len(x),bool)
        for t0,w,_ in Ec: m&=abs((x-t0+P/2)%P-P/2)>w*.8+.05
        x,y=x[m],y[m]
        if len(x)<300: continue
        if s in(80,83) : 
            try: x=x-np.ravel(TO.correction_min(s,x,ra,dec,tic=tic))/1440
            except Exception as e: pass
        O[s]=(x,y,dt)
    return O
def design(x,g):
    a=2*np.pi*np.outer(x-x.mean(),g);return np.cos(a),np.sin(a)
def refine(D,F,n=4):
    F=np.array(F,float)
    for _ in range(n):
        N=np.zeros((len(F),len(F)));B=np.zeros(len(F))
        for s,(x,y,dt) in D.items():
            k=np.flatnonzero(F<.49/dt)
            if not len(k): continue
            C,Q=design(x,F[k]);M=np.c_[C,Q];p=np.linalg.lstsq(M,y,rcond=None)[0];r=y-M@p;J=2*np.pi*(x-x.mean())[:,None]*(p[len(k):]*C-p[:len(k)]*Q);J=J-M@np.linalg.lstsq(M,J,rcond=None)[0];v=r.var();N[np.ix_(k,k)]+=J.T@J/v;B[k]+=J.T@r/v
        d=np.linalg.lstsq(N+np.eye(len(F))*1e-9*N.max(),B,rcond=None)[0];F=F+np.clip(d,-.004,.004)
    return F
def swing(D,F,taus,per=False,drift=True):
    """linear strengths of the delay shapes taus(x)->(n,k), seconds; per: each wave its own"""
    K=None;N=0;B=0;chi=0
    for s,(x,y,dt) in D.items():
        g=F[F<.49/dt];idx=np.flatnonzero(F<.49/dt)
        if not len(g): continue
        C,Q=design(x,g);M=np.c_[C,Q];n=len(g);p=np.linalg.lstsq(M,y,rcond=None)[0];w=2*np.pi*g/86400;d=-(p[n:]*C-p[:n]*Q)*w      # dy for one second of delay
        T=taus(x);
        A=np.concatenate([d[:,:,None]*T[:,None,:]],2)          # n,modes,k
        u=(x-x.mean())/np.ptp(x)
        M2=np.c_[M,(d*u[:,None])] if drift else M
        if per: J=np.zeros((len(x),len(F),T.shape[1]));J[:,idx]=A;J=J.reshape(len(x),-1)
        else: J=A.sum(1)
        q=np.linalg.lstsq(M2,np.c_[y,J],rcond=None)[0];R=np.c_[y,J]-M2@q;r=R[:,0];J=R[:,1:];v=1.0*np.var(r)
        # noise in quarter-hours over white
        m=max(1,int(.01/dt*1.0));m=max(2,int(round(.0104/dt)));z=np.add.reduceat(r,np.arange(0,len(r),m))[:-1];v*=max(1,(z**2).mean()/m/r.var())
        N=N+J.T@J/v;B=B+J.T@r/v
    V=np.linalg.pinv(N);return V@B,np.sqrt(np.diag(V)),B@V@B
def circ(t0,P): return lambda x:np.c_[np.cos(2*np.pi*(x-t0)/P),np.sin(2*np.pi*(x-t0)/P)]
def beats(r,raw=None,zmin=25,full=False):
    raw=raw or allsec(int(r.tic));P=r.P;Ec=[(r['t%d'%k],r['w%d'%k],r['d%d'%k]) for k in(1,2) if r.get('t%d'%k)==r.get('t%d'%k)];D=prep(raw,Ec,P,r.dec,r.ra,int(r.tic))
    F=np.array([float(v) for v in str(r.f).split()]);z=np.array([float(v) for v in str(r.z).split()]);F=F[z>=zmin]
    # leave out waves closer to one another than a sector resolves
    G=[]
    for f in F:
        if all(abs(f-h)>.03 for h in G): G.append(f)
    F=refine(D,np.array(G));o=dict(name=r['name'],tic=r.tic,P=P,g=r.g,waves=len(F),sectors=len(D))
    if not D or not len(F): return o
    a,e,X=swing(D,F,circ(r.t1,P));o.update(c=a[0],s=a[1],e=e[0],es=e[1],chi=X)
    # the same with false periods
    Z=[]
    for q in(.62,.71,.79,.86,1.16,1.27,1.39,1.55):
        b,eb,Xb=swing(D,F,circ(r.t1,P*q));Z.append(Xb/2)
    o['null']=np.mean(Z);o['nullmax']=max(Z)*2
    if full: return o,D,F
    return o
def go(r):
    try:
        o=star((r['name'],int(r['tic']),r['P']))
        if o.get('modes',0) and float(o['z'].split()[0])>=60: x=pd.Series({**r,**o});b=beats(x);o.update({k:b.get(k) for k in('c','s','e','chi','null')})
        return o
    except Exception as e: return dict(name=r['name'],tic=r['tic'],err=repr(e)[:80])
if __name__=='__main__':
    o=pool();T=[int(v) for v in sys.argv[1:]];o=o[o.tic.isin(T)] if T else o
    with ProcessPoolExecutor(4) as ex: R=pd.DataFrame(list(ex.map(go,o.to_dict('records'))))
    print(R.to_csv(index=False,float_format='%.4g'))
