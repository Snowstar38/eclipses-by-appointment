"""Fold every star's light on DR4's period, any date."""
import os,sys,glob,pickle,time,warnings;warnings.filterwarnings('ignore');os.environ['OMP_NUM_THREADS']='1';sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))+'/../white-dwarfs')
import numpy as np,pandas as pd,numba as nb;from concurrent.futures import ProcessPoolExecutor
W=os.path.expanduser(os.environ.get('EDGE','~/.cache/duet-edge/'))
@nb.njit(cache=True)
def poly(t,f,T,W,g):
    n=len(g);y=np.full(n,np.nan);s=np.full(n,np.nan)
    for i in range(n):
        c=g[i];a=np.searchsorted(t,c-.58*T-W);b=np.searchsorted(t,c+.58*T+W);L=.58*T+W
        M=np.zeros((3,3));v=np.zeros(3);nl=0;nr=0;ni=0;sn=0.
        for j in range(a,b):
            x=(t[j]-c)/L;ax=abs(t[j]-c)
            if ax>.58*T:
                p=(1.,x,x*x)
                for k in range(3):
                    v[k]+=p[k]*f[j]
                    for l in range(3): M[k,l]+=p[k]*p[l]
                if x<0: nl+=1
                else: nr+=1
            elif ax<.5*T: ni+=1
        if nl<.6*W*48 or nr<.6*W*48 or ni<.7*T*48 or ni<2: continue
        q=np.linalg.solve(M,v);so=0.;no=0
        for j in range(a,b):
            x=(t[j]-c)/L;d=f[j]-(q[0]+q[1]*x+q[2]*x*x);ax=abs(t[j]-c)
            if ax<.5*T: sn+=d
            elif ax>.58*T: so+=d*d;no+=1
        y[i]=sn/ni;s[i]=np.sqrt(so/(no-3))
    return y,s
@nb.njit(cache=True)
def fold(g,y,e,P0,dP,nP,h):
    # best of leave-strongest-out significance over period and phase; h: phase step
    best=np.zeros(8)
    for ip in range(-nP,nP+1):
        P=P0+ip*dP;nbn=int(P/h)+1;num=np.zeros(nbn);den=np.zeros(nbn);mx=np.zeros(nbn);mxw=np.zeros(nbn);cnt=np.zeros(nbn);cyc=np.full(nbn,-10**9);sq=np.zeros(nbn)
        for i in range(len(g)):
            u=g[i]/P;N=np.floor(u);b=int((u-N)*P/h)
            if b>=nbn: b=nbn-1
            if cyc[b]==N: continue
            cyc[b]=N;w=1/e[i]**2;z=y[i]*w;num[b]+=z;den[b]+=w;cnt[b]+=1;sq[b]+=y[i]*z
            if y[i]/e[i]>mx[b]: mx[b]=y[i]/e[i];mxw[b]=w
        for b in range(nbn):
            if cnt[b]<2: continue
            n2=num[b]-mx[b]*np.sqrt(mxw[b]);d2=den[b]-mxw[b]
            if d2<=0: continue
            s2=n2/np.sqrt(d2);S=num[b]/np.sqrt(den[b]);m=num[b]/den[b];c2=(sq[b]-num[b]**2/den[b])
            q=min(s2,S)-0.0
            if q>best[0]: best[:]=(q,S,P,(b+.5)*h,cnt[b],m,c2,mx[b])
    return best
@nb.njit(cache=True)
def second(g,y,e,P,b0,h,T):   # best leave-one-out score at the found period away from the found phase
    nbn=int(P/h)+1;num=np.zeros(nbn);den=np.zeros(nbn);cnt=np.zeros(nbn);cyc=np.full(nbn,-10**9);mx=np.zeros(nbn);mxw=np.zeros(nbn)
    for i in range(len(g)):
        u=g[i]/P;N=np.floor(u);b=min(int((u-N)*P/h),nbn-1)
        if cyc[b]==N: continue
        cyc[b]=N;w=1/e[i]**2;num[b]+=y[i]*w;den[b]+=w;cnt[b]+=1
        if y[i]/e[i]>mx[b]: mx[b]=y[i]/e[i];mxw[b]=w
    r=np.zeros(4)
    for b in range(nbn):
        d=abs((b+.5)*h-b0);d=min(d,P-d)
        if d<1.6*T or cnt[b]<1: continue
        S=num[b]/np.sqrt(den[b])
        if S>r[0]: r[:]=(S,(b+.5)*h,cnt[b],num[b]/den[b])
    return r
def curves(LL,T,col=0):
    G=[];Y=[];E=[];Sx=[]
    for s,t,X in LL:
        f=X[col].astype(float);k=np.isfinite(f);t=t[k];f=f[k]
        if len(t)<250: continue
        f=f/np.median(f);Wd=max(.7*T,.35);g=np.arange(t[0]+T/2+.3,t[-1]-T/2-.3,1/24.)
        if len(g)<60: continue
        y,sc=poly(t,f,T,Wd,g);k=np.isfinite(y)
        if k.sum()<60: continue
        g,y,sc=g[k],-y[k],sc[k];e=max(1.48*np.median(abs(y-np.median(y))),np.quantile(abs(y),.8)/1.28,60e-6);loc=np.maximum(e,e*sc/np.median(sc))
        G.append(g);Y.append(y);E.append(loc);Sx.append(np.full(len(g),s))
    if not G: return None
    return [np.concatenate(v) for v in(G,Y,E,Sx)]
def star(a):
    r,LL=a;O=[];LL=sorted(LL,key=lambda x:x[1][0]);span=max(LL[-1][1][-1]-LL[0][1][0],1)
    for u in(.3,.55,.9):
        T=min(max(u*r['dur'],2.5),60)/24;c=curves(LL,T)
        if c is None: continue
        g,y,e,_=c;j=int(np.argmax(y/e));O.append((u,T,'one',y[j]/e[j],0,0,g[j],1,y[j],0,0,0,0,0,0))
        h=max(T/5,1/24.)
        for tag,k in(('P',1.),('c1',.83),('c2',1.17)):
            P=r['period']*k;dP=.35*T/(span/P+1);nP=int(min(np.ceil(4.5*r['sP']*k/dP),1500));b=fold(g,y,e,P,dP,nP,h)
            if b[0]<=0: continue
            z=second(g,y,e,b[2],b[3],h,T);O.append((u,T,tag)+tuple(b)+tuple(z))
    return [(r['source_id'],r['tic'],r['solution_type'])+o for o in O]
def load(limit=None):
    D={}
    for f in sorted(glob.glob(W+'chunks/*.pkl')):
        for x in pickle.load(open(f,'rb')):
            if len(x)==4: D.setdefault(x[0],[]).append(x[1:])
    return D
def table():
    s=pd.read_parquet(W+'sample.parquet').merge(pd.read_csv(W+'tic.csv',dtype={'source_id':str}),on='source_id');s=s.sort_values('significance',ascending=False).drop_duplicates('tic')
    s["sP"]=np.minimum(3.6e-4*s.period**2/s.significance,.06*s.period);return s
def best():
    o=pd.read_parquet(W+'folds.parquet')
    c=pd.read_csv('catalogue/systems-table.csv',dtype=str);c['tic']=pd.to_numeric(c.tic);c['eP']=pd.to_numeric(c.eclipse_period_d,errors='coerce')
    s=pd.read_parquet(W+'sample.parquet').merge(pd.read_csv(W+'tic.csv',dtype={'source_id':str}),on='source_id').sort_values('significance',ascending=False).drop_duplicates('tic').merge(c[['tic','eP','row_id']].drop_duplicates('tic'),on='tic',how='left')
    B={k:o[o.tag==k].sort_values('q').drop_duplicates('tic',keep='last').set_index('tic') for k in('P','c1','c2')}
    one=o[o.tag=='one'].sort_values('q').drop_duplicates('tic',keep='last').set_index('tic')
    s=s.set_index('tic');s=s.join(B['P'][['u','T','q','S','P','b0','n','m','c2','mx','s2','ph2','n2','m2']]);s['ctl']=pd.concat([B['c1'].q,B['c2'].q],axis=1).max(axis=1).reindex(s.index);s['one']=one.q.reindex(s.index);
    s.to_parquet(W+'best.parquet')
if __name__=='__main__':
    t0=time.time();s=table();D=load();s=s[s.tic.isin(D)];print(len(s),'stars with light',time.time()-t0,flush=True);J=[(r,D[r['tic']]) for r in s.to_dict('records')]
    with ProcessPoolExecutor(4) as p: O=[y for x in p.map(star,J,chunksize=20) for y in x]
    o=pd.DataFrame(O,columns='source_id tic type u T tag q S P b0 n m c2 mx s2 ph2 n2 m2'.split());o.to_parquet(W+'folds.parquet');print(len(o),time.time()-t0)
    best()
