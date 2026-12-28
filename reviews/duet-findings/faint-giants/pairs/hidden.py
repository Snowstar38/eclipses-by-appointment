"""What hides behind the eclipsing giants?  A fast signal in the TESS light (a close pair's eclipses, a pulsation) that stops while the giant is in front belongs to the hidden star, whoever else shares the pixels.
hidden.py fetch  QLP light of every eclipsing giant this folder knows (wide-giants-found, close-giants-eclipsers, giants-with-pairs), all sectors to 98
hidden.py pairs  a box search for a close pair outside the giant's eclipses, and the size (b) of its folded light inside them, 1 where it goes on and 0 where it stops: hidden-pairs.csv
hidden.py third  TIC 94327782: ZTF at the giant's dates and TESS's sector 111
hidden.py show   hidden.png
hidden.py ask    each star's strongest signals of 0.6-20 a day outside the giant's eclipses, and their size inside: hidden.csv
Cache: GP (default ~/.cache/duet-giant-pairs/C)"""
import os,sys;os.environ['OMP_NUM_THREADS']='1';H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path[:0]=[H,H+'..'];os.environ.setdefault('GP','~/.cache/duet-giant-pairs/C')
import numpy as np,pandas as pd;W=os.path.expanduser(os.environ['GP'])+'/'
def clocks():
    a=pd.read_csv(H+'../wide-giants-found.csv');b=pd.read_csv(H+'../close-giants-eclipsers.csv');return a[['source_id','tic','grade','conjunction','P','mid_btjd','T14_d','ingress','P_err','T_err']],b
def fetch():
    import tess_stars2px as T,subprocess;a,b=clocks();p=pd.concat([pd.read_csv(H+'../'+f)[['source_id','ra','dec']] for f in('wide-giants-pool.csv.gz','close-giants-pool.csv.gz')]).drop_duplicates('source_id').set_index('source_id')
    a=pd.concat([a[['source_id','tic']],b[['source_id','tic']]]).dropna().drop_duplicates('source_id');a=a[a.source_id.isin(p.index)];s=p.loc[a.source_id];r=T.tess_stars2px_function_entry(np.arange(len(a)),s.ra.values,s.dec.values);j=pd.DataFrame(dict(source_id=a.source_id.values[r[0]],tic=a.tic.astype('int64').values[r[0]],sector=r[3]));j=j[j.sector<99];os.makedirs(W,exist_ok=True);j.to_pickle(W+'jobs_all.pkl');print(len(a),'stars',len(j),'star-sectors',flush=True);subprocess.run([sys.executable,H+'fetch.py','all'])
def smooth(t,y,w=1.):
    """what a cubic in each stretch and waves slower than w days take away"""
    n=max(1,int(np.ptp(t)/w));x=(t-t[0])/max(np.ptp(t),.1);X=np.c_[np.ones(len(t)),x,x*x,*[np.cos(np.pi*k*x) for k in range(1,n+1)]];return X@np.linalg.lstsq(X,y,rcond=1e-8)[0]
def cut(t,m):
    """stretches of the chosen frames without gaps over half a day"""
    j=np.flatnonzero(m);return [] if len(j)<24 else [q for q in np.split(j,np.flatnonzero(np.diff(t[j])>.5)+1) if len(q)>=24]
FQ=np.arange(.6,20,.01)
def star(a):
    i,g,S=a;O=[]
    for s,t,f in S:
        ok=np.isfinite(f)&(f>.3*np.nanmedian(f));t,f=t[ok],f[ok]/np.median(f[ok]);inn=np.zeros(len(t),bool);out=np.ones(len(t),bool);dep=np.nan
        for c in g:
            d=(t-c['mid']+c['P']/2)%c['P']-c['P']/2;n=np.abs(np.round((t.mean()-c['mid'])/c['P']));sl=min(np.hypot(c['eT'],n*c['eP']),.3*c['T14']);out&=np.abs(d)>c['T14']/2+sl+.05;inn|=np.abs(d)<c['T14']/2-c['ing']-sl
        y=np.full(len(t),np.nan);co=cut(t,out);ci=cut(t,inn)
        if not ci or sum(map(len,co))<200: continue
        for q in co: y[q]=f[q]-smooth(t[q],f[q])
        o=np.concatenate(co);sd=1.4826*np.median(np.abs(y[o]-np.median(y[o])));o=o[np.abs(y[o])<8*sd];r=y[o].copy();r-=r.mean();v0=r.var();F=[]
        for k in range(4):
            A=2*np.pi*np.outer(FQ,t[o]-t[0]);pw=((np.cos(A)@r)**2+(np.sin(A)@r)**2)*2/len(o)/r.var();j=pw.argmax()
            if pw[j]<16: break
            F.append(FQ[j]);X=np.concatenate([[np.cos(2*np.pi*q*(t-t[0])),np.sin(2*np.pi*q*(t-t[0]))] for q in F]).T;c=np.linalg.lstsq(X[o],y[o],rcond=None)[0];r=y[o]-X[o]@c;r-=r.mean()
        if not F: O.append(dict(source_id=i,sector=s,f=np.nan));continue
        m=X@c;q=np.concatenate(ci);Y=np.concatenate([f[u]-smooth(t[u],f[u]) for u in ci]);M=np.concatenate([m[u]-smooth(t[u],m[u]) for u in ci]);b=(M@Y)/(M@M);e=Y-b*M;n=len(e)//4*4;rn=max(1.,4*e[:n].reshape(-1,4).mean(1).var()/e.var());er=np.sqrt(max(e.var(),r.var())/(M@M)*rn)
        O.append(dict(source_id=i,sector=s,f=F[0],fs='|'.join(f'{x:.2f}' for x in F),amp=1000*np.ptp(m[o])/2,share=1-r.var()/v0,b=b,err=er,n_in=len(q),depth=1-np.median(f[q])/np.median(f[o])))
    return O
def conj():
    a,b=clocks();b=b.assign(mid_btjd=b['T']);L=pd.concat([a,b])[['source_id','P','mid_btjd','T14_d','ingress','P_err','T_err']];return {i:[dict(P=r.P,mid=r.mid_btjd,T14=r.T14_d,ing=min(r.ingress if np.isfinite(r.ingress) else .25*r.T14_d,.45*r.T14_d),eP=r.P_err,eT=r.T_err) for r in g.itertuples()] for i,g in L.groupby('source_id')}
def ask():
    from concurrent.futures import ProcessPoolExecutor;d=np.load(W+'lcall/0000.npz');e=np.r_[0,np.cumsum(d['n'])];t,f=d['t'],d['f'].astype(float);G=conj();J={}
    for j,(i,s) in enumerate(zip(d['id'],d['s'])): J.setdefault(int(i),[]).append((int(s),t[e[j]:e[j+1]],f[e[j]:e[j+1]]))
    with ProcessPoolExecutor(4) as p: O=[y for x in p.map(star,[(i,G[i],S) for i,S in J.items() if i in G],chunksize=4) for y in x]
    o=pd.DataFrame(O);o.to_csv(W+'hidden-sectors.csv',index=False);print(len(o),'sectors with a total eclipse',o.source_id.nunique(),'stars; with a fast signal',o.f.notna().sum())
def basis(x,N): h=np.arange(1,N+1);a=2*np.pi*x[:,None]*h;return np.concatenate([np.cos(a),np.sin(a)],1)
def mask(t,g):
    out=np.ones(len(t),bool);inn=np.zeros(len(t),bool);ph=np.full(len(t),np.nan)
    for c in g: d=(t-c['mid']+c['P']/2)%c['P']-c['P']/2;n=np.abs(np.round((t.mean()-c['mid'])/c['P']));sl=min(np.hypot(c['eT'],n*c['eP']),.3*c['T14']);out&=np.abs(d)>c['T14']/2+sl+.05;inn|=np.abs(d)<c['T14']/2-c['ing']-sl
    return out,inn
def pair(a):
    """box search for a close pair outside the giant's eclipses, then the size of its folded light inside them"""
    import bls;i,g,S=a;tot=0;Q=[];n=0
    for s,t,f in S:
        out,inn=mask(t,g);h=np.where(out&(f>.3*np.nanmedian(f)),f,np.nan);c=bls.clean(t,h)
        if c is None: continue
        u,r,sg=c;y=np.clip(r/sg,-12,4);y=y-y.mean();B=bls.bls(u,y,FB,bls.NB,bls.WD)[0];tot=tot+B/max(np.median(B)/6,1);n+=1;Q.append((u,r-np.median(r),np.clip(r/sg,-12,4)))
    if not n: return None
    k=101;p=np.pad(tot,k//2,mode='reflect');z=tot-np.median(np.lib.stride_tricks.sliding_window_view(p,k),1);z/=1.4826*np.median(np.abs(z));j=int(z.argmax());f0=FB[j];t=np.concatenate([q[0] for q in Q]);r=np.concatenate([q[1] for q in Q]);y=np.concatenate([q[2] for q in Q]);best=(-1,)
    for m in(1,.5,2):
        F=np.arange(f0*m-.0025,f0*m+.0025,.012/max(np.ptp(t),27));F=F[(F>.05)&(F<3.5)]
        if not len(F): continue
        B,ph,wd=bls.bls(t,y-y.mean(),F,2*bls.NB,np.array([4,7,11,17,26]));q=B.argmax()
        if B[q]>best[0]*(1 if m==1 else 1.08): best=(B[q],1/F[q],ph[q],wd[q]/2/bls.NB)
    B,P,ph,w=best;x=(t/P-ph+.5)%1-.5;N=int(np.clip(1.6/w,6,24));X=basis(x,N);ok=np.abs(r)<np.inf;c=np.zeros(2*N)
    for _ in range(3): c=np.linalg.lstsq(X[ok],r[ok]-np.median(r[ok]),rcond=1e-6)[0];e=r-np.median(r[ok])-X@c;ok=np.abs(e)<5*1.4826*np.median(np.abs(e))
    dep=np.median(r[(np.abs(x)>w*.8)&(np.abs(x)<w*.8+.12)])-np.median(r[np.abs(x)<w*.3]);A=[];BB=[]
    for s,t,f in S:
        out,inn=mask(t,g);f=f/np.nanmedian(f);ok=np.isfinite(f)&(f>.3)
        for u in cut(t,inn&ok): m=basis(t[u]/P-ph,N)@c;A.append((m-smooth(t[u],m,2.),f[u]-smooth(t[u],f[u],2.)))
    o=dict(source_id=i,n=n,z=z[j],P=P,T0=ph*P,w_h=w*P*24,depth=1000*dep,box=B)
    if A:
        M=np.concatenate([a[0] for a in A]);Y=np.concatenate([a[1] for a in A]);b=(M@Y)/(M@M);e=Y-b*M;l=len(e)//4*4;rn=max(1.,4*e[:l].reshape(-1,4).mean(1).var()/e.var());o.update(b=b,err=np.sqrt(e.var()*rn/(M@M)),n_in=len(M))
    return o
FB=np.arange(.055,2.6,.001)
def pairs():
    from concurrent.futures import ProcessPoolExecutor;d=np.load(W+'lcall/0000.npz');e=np.r_[0,np.cumsum(d['n'])];t,f=d['t'],d['f'].astype(float);G=conj();J={}
    for j,(i,s) in enumerate(zip(d['id'],d['s'])): J.setdefault(int(i),[]).append((int(s),t[e[j]:e[j+1]],f[e[j]:e[j+1]]))
    with ProcessPoolExecutor(4) as p: O=[x for x in p.map(pair,[(i,G[i],S) for i,S in J.items() if i in G],chunksize=4) if x]
    o=pd.DataFrame(O);o.to_csv(W+'hidden-pairs.csv',index=False);print(len(o),(o.z>14).sum(),((o.z>14)&(o.err<.25)).sum())
def third():
    z=pd.read_parquet(os.path.expanduser('~/.cache/duet-ztf-giants/pairs-000.parquet'));z=z[z.source_id==3030785217649412864].copy();z['m']=z.mag-z.groupby(['obj','band']).mag.transform('median');T=4384.95
    for P in np.arange(177.2,178.21,.1):
        d=(z.t-T+P/2)%P-P/2;b=d.abs()<2;o=(d.abs()>3.6)&(d.abs()<25);print(f'{P:.1f} d',*[f'{c}: {1000*(z.m[b&(z.band==c)].median()-z.m[o&(z.band==c)].median()):+.0f} +- {1000*z.m[o&(z.band==c)].std()/max(1,(b&(z.band==c)).sum())**.5:.0f} mmag' for c in 'gr'],'in',z.t[b].sub(T).div(P).round().nunique(),'eclipses')
def show():
    import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt;c=os.path.expanduser('~/.cache/duet-giant-pairs/');F,A=plt.subplots(3,1,figsize=(10,8.5))
    for a,(f,ti,x0) in zip(A,((c+'raw/61504066-87.npz','TIC 61504066, sector 87: a red giant hides its pulsating partner every 37.07 days',3665),(c+'raw/223841615-54.npz','TIC 223841615, sector 54: a fast wave (a pulsation, or a pair that touches) hidden every 22.05 days',2774),(c+'B/late-3030785217649412864-111.npz','TIC 94327782, sector 111 (December 2026): the giant hides a whole eclipsing pair, 177.8 days a round',4372))):
        if not os.path.exists(f): f=f.replace('/B/','/A/')
        z=np.load(f);t,y=z['t'],z['f'];y=y/np.nanmedian(y);j=np.floor(t/.0208).astype(int);u,s=np.unique(j,return_index=True);n=np.diff(np.r_[s,len(j)]);t,y=np.add.reduceat(t,s)/n,np.add.reduceat(y,s)/n;g=(y>.8)&(y<1.1);a.plot(t[g],y[g],'.',color='#1f4e79',ms=3.5);a.set_title(ti,loc='left',fontsize=10);a.set_ylabel('light');a.spines[['top','right']].set_visible(False)
        if '6150' in f: a.set_xlim(3662.5,3678)
        if '2238' in f: a.set_xlim(2773,2790)
        if '3030' in f: a.set_ylim(.978,1.008)
    A[-1].set_xlabel('time (BJD - 2,457,000)');plt.tight_layout();plt.savefig(H+'hidden.png',dpi=120)
if __name__=='__main__': globals()[sys.argv[1]]()
