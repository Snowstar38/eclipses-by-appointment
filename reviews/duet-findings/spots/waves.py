"""The starspot wave of every row and its slope at every eclipse.  Eclipses masked, light averaged to 30 min, each spacecraft orbit freed of a straight line; the period (0.35-14 d) that two harmonics fit best over all sectors
together is the star's rotation, refined by up to 8% in each orbit (or sector, for periods over 6 d).  The slope at each eclipse of events.csv.gz is the harmonics' derivative per radian of turning, over the level; height = the wave itself there; quality =
the share of the variance they take.  Straight-line drifts of the detector's background thus do not count as waves.
Writes ~/.cache/duet-spots/slopes.csv.gz (one line per eclipse) and rotation.csv.  Run from the repository root:  python3 reviews/duet-findings/spots/waves.py [n]   (after measure.py; 1 min)"""
import os,sys;H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path[:0]=[H+'../masses/lopsided',H+'../timing/light-travel']
from tilt import *
from rows import table
H=os.path.dirname(os.path.abspath(__file__))+'/';PG=np.exp(np.arange(np.log(.35),np.log(14),.022))
def binned(t,f,k):
    t,f=t[k],f[k];b=np.floor(t*48).astype(int);u,i=np.unique(b,return_inverse=True);n=np.bincount(i);return np.bincount(i,t)/n,np.bincount(i,f)/n
def prep(L,r):
    phs=[(0.,r.W),(r.phase if r.phase==r.phase else .5,r.W2 if r.W2==r.W2 else r.W)];S=[]
    for s,t,f,ex in L:
        k=np.ones(len(t),bool)
        for q,w in phs: k&=np.abs(((t-r['T0'])/r.P-q+.5)%1-.5)*r.P>.6*w
        if k.sum()<200: continue
        x,y=binned(t,f,k);c=np.r_[0,np.flatnonzero(np.diff(x)>.7)+1,len(x)];seg=[(x[a:b],y[a:b]) for a,b in zip(c[:-1],c[1:]) if b-a>60]
        good=[]
        for x,y in seg:
            m=np.median(y);k=np.abs(y-m)<6*1.4826*np.median(np.abs(y-m))+1e-9
            if k.sum()>60: good.append((x[k],y[k]))
        if good: S.append((s,good))
    return S
def resid(x,y): Q=np.linalg.qr(np.c_[np.ones(len(x)),x-x.mean()])[0];return Q,y-Q@(Q.T@y)
def power(seg,P):
    """drop in the sum of squares for two harmonics at each period, all segments sharing nothing"""
    d=np.zeros(len(P));v=0
    for x,y in seg:
        Q,z=resid(x,y);a=2*np.pi*x[:,None]/P[None];C=np.stack([np.cos(a),np.sin(a),np.cos(2*a),np.sin(2*a)],2);C-=np.einsum('ij,jkl->ikl',Q,np.einsum('ij,ikl->jkl',Q,C));N=np.einsum('ikl,ikm->klm',C,C)+1e-3*np.eye(4);b=np.einsum('ikl,i->kl',C,z)
        d+=np.einsum('kl,kl->k',b,np.linalg.solve(N,b[...,None])[...,0]);v+=(z**2).sum()
    return d,v
def model(seg,P):
    x=np.concatenate([a for a,_ in seg]);y=np.concatenate([b for _,b in seg]);w=2*np.pi/P;T=[]
    for i,(a,_) in enumerate(seg):
        m=np.concatenate([np.full(len(b),j==i,float) for j,(b,_) in enumerate(seg)]);T+=[m,m*(x-a.mean())]
    h=[np.cos(w*x),np.sin(w*x),np.cos(2*w*x),np.sin(2*w*x)];A=np.array(T+h).T;c=np.linalg.lstsq(A,y,rcond=None)[0];r=y-A@c;n=len(T);C=np.linalg.pinv(A.T@A)[n:,n:]*r.var();z=np.concatenate([resid(a,b)[1] for a,b in seg])
    return c[n:],C,1-r.var()/z.var(),np.mean(y),w,max(np.corrcoef(r[1:],r[:-1])[0,1],0)
def job(a):
    r,ev=a;L=load(int(r.tic));S=prep(L,r) if L else []
    if not S: return [],None
    U=S if len(S)<=8 else [S[i] for i in np.linspace(0,len(S)-1,8).astype(int)];p=np.zeros(len(PG))
    for s,g in U: d,v=power(g,PG); p+=d/v                                    # each sector counts alike
    p/=len(U);i=p.argmax();P0=PG[i];O=[];fits=[]
    for s,g in S:
        for gg in ([[q] for q in g] if P0<6 else [g]):
            G=P0*np.linspace(.92,1.08,17);d,v=power(gg,G);Pb=G[d.argmax()];c,C,q,l,w,rho=model(gg,Pb);fits.append((s,gg[0][0][0]-.3,gg[-1][0][-1]+.3,Pb,c,C*(1+rho)/(1-min(rho,.9)),q,l,w))
    for _,e in ev.iterrows():
        for s,lo,hi,Pb,c,C,q,l,w in fits:
            if s==e.sector and lo<=e.t<=hi:
                a=w*(e.t+e['shift']/1440);v=np.array([-np.sin(a),np.cos(a),-2*np.sin(2*a),2*np.cos(2*a)])/l;O.append((r.row_id,e.kind,e.n,Pb,v@c,np.sqrt(v@C@v),q,np.hypot(c[0],c[1])/l,np.array([np.cos(a),np.sin(a),np.cos(2*a),np.sin(2*a)])@c/l));break
    return O,dict(row_id=r.row_id,P=r.P,Prot=P0,power=p[i],at_orbit=p[np.abs(PG-r.P).argmin()] if r.P<14 else np.nan,sectors=len(S),amplitude=np.median([np.hypot(f[4][0],f[4][1])/f[7] for f in fits]),quality=np.median([f[6] for f in fits]))
if __name__=='__main__':
    os.environ['OMP_NUM_THREADS']='1';o=table();d=pd.read_csv(os.path.expanduser('~/.cache/duet-spots/events.csv.gz'));G={k:v for k,v in d.groupby('row_id')};J=[(r,G[r.row_id]) for _,r in o.iterrows() if r.row_id in G]
    if len(sys.argv)>1: J=J[::int(sys.argv[1])]
    with Pool(4) as p: R=p.map(job,J,chunksize=6)
    a=pd.DataFrame([x for v,_ in R for x in v],columns='row_id kind n Prot s se quality amp height'.split());a.round(dict(Prot=4,s=6,se=6,quality=3,amp=5,height=6)).to_csv(os.path.expanduser('~/.cache/duet-spots/slopes.csv.gz'),index=False,lineterminator='\n',compression=dict(method='gzip',mtime=1))
    b=pd.DataFrame([x for _,x in R if x]).round(dict(P=5,Prot=3,power=3,at_orbit=3,amplitude=5,quality=3));b.to_csv(H+'rotation.csv',index=False,lineterminator='\n');print(len(a),len(b),(b.quality>.6).sum())
