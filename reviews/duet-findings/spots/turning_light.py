"""Relativistic beaming inside the eclipse: a turning star's approaching half is brighter by a few parts in ten thousand, so the half of the eclipse that hides it should be the deeper one, spots or no spots.  For a star locked to its
orbit and circled the way it turns, lean = -alpha (V/c) (pi W/P) h: V the speed of the relative orbit, W the eclipse's whole length, alpha the beaming factor in TESS's band, h (1 for a small companion, 0.5 for an equal one, 0 for a larger one) from beaming_model.py.  It is of order 0.001.
Every row with P < 4.5 d, the known eclipsers of masses/pulsators and the bright hot pairs of bright_pool.py: QLP's light folded, both eclipses given one symmetric template each (free length, ingress, curvature), then sector by sector the eclipses, their shifts and
leans fitted together with three harmonics of the orbit and a straight line per spacecraft orbit.   Writes ~/.cache/duet-spots/turning-light.csv (one line per star and sector).
Run from the repository root:  python3 reviews/duet-findings/spots/turning_light.py download   and then   python3 reviews/duet-findings/spots/turning_light.py [n]   (2 min each); then turning_light_sum.py"""
import os,sys,re;os.environ['OMP_NUM_THREADS']=os.environ['OPENBLAS_NUM_THREADS']='1';H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path[:0]=[H+'../masses/lopsided',H+'../timing/light-travel']
from tilt import *
from fit import CA
H=os.path.dirname(os.path.abspath(__file__))+'/';INJ=float(os.environ.get('INJ',0))
def rows():
    C=pd.read_csv(H+'../../../catalogue/systems-table.csv',low_memory=False);num=lambda s:float(np.mean([float(x) for x in re.findall(r'\d+\.?\d*',str(s))[:2]])) if re.search(r'\d',str(s)) else np.nan
    C['d1']=C.primary_depth_ppt.map(num);C['P']=pd.to_numeric(C.eclipse_period_d,errors='coerce');C['T']=C.tess_mag.fillna(C.gaia_g_mag-.4);a=C[(C.P<4.5)&((C.d1>15)|C.d1.isna())&(C['T']<13.2)&C.tic.notna()][['row_id','tic','P','ra_deg','dec_deg']]
    p=pd.read_csv(H+'../masses/pulsators/tilted-known-pool.csv').merge(pd.read_csv(H+'../masses/pulsators/tilted-known-periods.csv')[['tic','P']],on='tic');p=p[(p.P<4.5)&~p.tic.isin(a.tic)];p['row_id']='K'+p.tic.astype(str);b=pd.read_csv(H+'bright-pool.csv') if os.path.exists(H+'bright-pool.csv') else a[:0];b=b[~b.tic.isin(a.tic)&~b.tic.isin(p.tic)&(b.power>.4)];return pd.concat([a,p[a.columns],b[a.columns]]).drop_duplicates('tic').reset_index(drop=True)
def download():
    from tess_stars2px import tess_stars2px_function_entry as S2;import urllib.request;from concurrent.futures import ThreadPoolExecutor
    d=rows();print(len(d));i,_,_,sec,*_=S2(np.arange(len(d)),d.ra_deg.values,d.dec_deg.values);J=[(int(d.tic.iloc[a]),int(b)) for a,b in zip(i,sec) if b<=98 and b not in(14,15)]
    def get(j):
        tic,s=j;t=f'{tic:016d}'
        for v in(('v02','v01') if 74<=s<=79 else ('v01',)):
            p=f'{CA}/{t}_{s}_{v}.fits'
            if os.path.exists(p): return 1
            try: x=urllib.request.urlopen(f'https://stpubdata.s3.amazonaws.com/mast/hlsp/qlp/s{s:04d}/{t[0:4]}/{t[4:8]}/{t[8:12]}/{t[12:16]}/hlsp_qlp_tess_ffi_s{s:04d}-{t}_tess_{v}_llc.fits',timeout=60).read();open(p+'.tmp','wb').write(x);os.rename(p+'.tmp',p);return 1
            except Exception: pass
        return 0
    with ThreadPoolExecutor(64) as p: print(len(J),sum(p.map(get,J)))
def segs(t):
    c=np.r_[0,np.flatnonzero(np.diff(t)>.5)+1,len(t)];return [(a,b) for a,b in zip(c[:-1],c[1:]) if b-a>40]
def fold(X,P):
    """total scatter of neighbours in phase: small when P is right"""
    x=np.concatenate([a for a,_ in X])/P%1;y=np.concatenate([b for _,b in X]);i=np.argsort(x);return np.abs(np.diff(y[i])).sum()
def harm(ph): return np.c_[tuple(f(2*np.pi*m*ph) for m in(1,2,3) for f in(np.cos,np.sin))]
def job(r):
    L=load(int(r.tic));O=[]
    if not L: return O
    X=[]
    for s,t,f,ex in L:
        for a,b in segs(t):
            z=f[a:b]/np.median(f[a:b]);q=np.polyfit(t[a:b]-t[a],z,1,w=(z>np.percentile(z,40)).astype(float)+.01);X.append((t[a:b],z-np.polyval(q,t[a:b]-t[a])))
    if not X: return O
    span=max(np.ptp(np.concatenate([a for a,_ in X])),27);P=r.P;Y=[(a[::max(1,len(a)//400)],b[::max(1,len(a)//400)]) for a,b in X];w=.1*P                      # refine the period: neighbours in phase agree
    for st in(np.linspace(-1,1,61)*min(.02*P/27*P*6,.002*P),np.linspace(-1,1,81)*.06*P*P/span,np.linspace(-1,1,41)*.004*P*P/span): v=[fold(Y,P+d) for d in st];P=P+st[int(np.argmin(v))]
    x=np.concatenate([a for a,_ in X]);y=np.concatenate([b for _,b in X]);nb=240;i=(x/P%1*nb).astype(int);m=np.array([np.median(y[i==j]) if (i==j).sum()>1 else np.nan for j in range(nb)])
    if np.isnan(m).any(): return O
    ms=(m+np.roll(m,1)+np.roll(m,-1))/3;p0=(ms.argmin()+.5)/nb;ph=((np.arange(nb)+.5)/nb-p0+.5)%1-.5;ex=np.median([l[3] for l in L]);g=((ph+.5+.5)%1)-.5   # g: phase from 0.5
    def res(q,full=False):
        W1,t1,c1,d1,W2,t2,p2,d2=q;z2=((ph-p2+.5)%1-.5)*P;A=np.c_[np.ones(nb),harm(ph),-shape((ph-d1)*P,W1,t1,c1,ex),-shape(z2,W2,t2,c1,ex)];co=np.linalg.lstsq(A,m,rcond=None)[0];return (m-A@co,co) if full else (m-A@co)/2e-4
    best=None
    for W in(.07,.13,.2):
        try: k=least_squares(res,[W*P,.3,.2,0,W*P,.3,.5,0],bounds=([.02*P,.03,-.3,-.03,.02*P,.03,.4,-1],[.3*P,.5,2,.03,.3*P,.5,.6,1]),x_scale=[.01*P,.05,.2,.003,.01*P,.05,.003,1],loss='soft_l1',max_nfev=60)
        except Exception: continue
        if best is None or k.cost<best.cost: best=k
    if best is None: return O
    q=best.x;rs,co=res(q,True);W1,t1,c1,d1,W2,t2,p2,_=q;D1,D2=co[-2],co[-1]
    if D1<.01 or np.std(rs)>.03*D1 or W1>.28*P: return O
    T0=(p0+d1)*P
    for s,t,f,ex in L:
        S=segs(t)
        if not S: continue
        C=[];Z=[];base=[]
        for j,(a,b) in enumerate(S):
            tt=t[a:b];z=f[a:b]/np.median(f[a:b]);n=np.round((tt-T0)/P);x1=tt-T0-n*P;x2=(((tt-T0)/P-(p2-d1)+.5)%1-.5)*P;ph=((tt-T0)/P)%1;B=np.zeros((b-a,2*len(S)));B[:,2*j]=1;B[:,2*j+1]=(tt-tt.mean())/10
            if INJ: z=z-INJ*(D1*shape(x1,W1,t1,c1,ex)*x1*2/W1+max(D2,0)*shape(x2,W2,t2,c1,ex)*x2*2/W2)
            C.append((B,ph,x1,x2));Z.append(z)
        z=np.concatenate(Z);B=np.vstack([c[0] for c in C]);ph,x1,x2=(np.concatenate([c[i] for c in C]) for i in(1,2,3));dt=[0.,0.];k=np.ones(len(z),bool)
        try:
            for it in range(5):
                E=[]
                for x,W,ta,d in((x1,W1,t1,dt[0]),(x2,W2,t2,dt[1])): h=W/200;S_=lambda v:shape(v,W,ta,c1,ex);T=S_(x-d);E+=[-T,(S_(x-d+h)-S_(x-d-h))/(2*h),-T*(x-d)*2/W]
                A=np.c_[B,harm(ph),np.array(E).T];c_=np.linalg.lstsq(A[k],z[k],rcond=None)[0];rr=z-A@c_;e=c_[-6:]
                for j in(0,1):
                    if e[3*j]>.002: dt[j]+=float(np.clip(e[3*j+1]/e[3*j],-.03*P,.03*P))
                if it<4: k=np.abs(rr)<4.5*1.4826*np.median(np.abs(rr[k]))
            n=k.sum()-A.shape[1];s2=(rr[k]**2).sum()/n;rho=np.clip(np.corrcoef(rr[k][1:],rr[k][:-1])[0,1],0,.9);V=np.linalg.inv(A[k].T@A[k])*s2*(1+rho)/(1-rho);hc=c_[B.shape[1]:B.shape[1]+6]
            for j,Wj in((0,W1),(1,W2)):
                if e[3*j]>.005: O.append((r.row_id,int(r.tic),j,s,round(ex*1440,1),P,Wj,e[3*j],e[3*j+2]/e[3*j],np.sqrt(V[-4+3*j,-4+3*j])/e[3*j],dt[j]*1440,(hc[1]+2*hc[3]+3*hc[5])*(1 if j==0 else 0)+(-hc[1]+2*hc[3]-3*hc[5])*(j==1),np.sqrt(s2),p2-d1,np.std(rs)/D1,(t1,t2)[j],c1))
        except np.linalg.LinAlgError: pass
    return O
if __name__=='__main__':
    if sys.argv[1:]==['download']: download();sys.exit()
    d=rows()
    if len(sys.argv)>1: d=d.iloc[::int(sys.argv[1])]
    with Pool(4) as p: R=[x for v in p.imap_unordered(job,[r for _,r in d.iterrows()],chunksize=2) for x in v]
    a=pd.DataFrame(R,columns='row_id tic kind sector cad P W D lean err shift slope rms phase misfit tau curve'.split()).sort_values(['row_id','kind','sector']);a.round(dict(P=6,W=5,D=5,lean=6,err=6,shift=3,slope=6,rms=6,phase=5,misfit=4,tau=3,curve=3)).to_csv(os.path.expanduser('~/.cache/duet-spots/')+('turning-light-injected.csv' if INJ else 'turning-light.csv'),index=False,lineterminator='\n');print(len(d),a.row_id.nunique(),len(a))
