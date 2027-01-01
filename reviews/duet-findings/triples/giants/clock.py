"""A giant and the eclipsing pair that circles it, weighed: the pair's eclipses come late when it is on the far side, by its distance from the centre of mass; Gaia's velocities give the giant's own distance from it; the two are in the ratio of the weights.
STORE=... MINE=... python3 clock.py GAIA_ID INNER_PERIOD_GUESS [parts per sector]      (light from ../../edge-on/long-eclipses/store.py)"""
import os,sys,pickle,json,numpy as np,pandas as pd
H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path[:0]=[H+'../../edge-on/long-eclipses',H+'../tipping',H+'../../ffi-pixels',H+'../../novelty']
import longfit as L,cut as lk
def light(r):
    S=pickle.load(open(os.path.expanduser(os.environ['STORE']),'rb'));q=pd.read_csv(L.C+'rows.csv').set_index('row_id').loc[r];O=[]
    for (k,f),(t,Cv,P,ok,cr) in S.items():
        if k!=r: continue
        g=ok&np.isfinite(Cv[r][0]);T=t[g];y=Cv[r][0][g];y=y/np.median(y);T=T+lk.delay(T,q.ra,q.dec)-lk.delay(T,*cr);O.append((int(f.split('-')[0]),T,y))
    return sorted(O,key=lambda o:o[0]),q
def z1(t,q,P=None,tp=None,e=None,w=None):
    """the giant's distance behind the centre of mass, light-days, from Gaia's velocities"""
    P=P or q.period;tp=q.t_periastron+936.875 if tp is None else tp;e=q.eccentricity if e is None else e;w=np.radians(q.arg_periastron) if w is None else w
    M=2*np.pi*(t-tp)/P;E=M+0.
    for _ in range(40): E=M+e*np.sin(E)
    nu=2*np.arctan2(np.sqrt(1+e)*np.sin(E/2),np.sqrt(1-e)*np.cos(E/2));a=q.k1*P*86400*np.sqrt(1-e*e)/2/np.pi/299792.458/86400;return a*(1-e*e)/(1+e*np.cos(nu))*np.sin(nu+w)
NH=12
def harm(ph,n=NH): k=np.arange(1,n+1);x=2*np.pi*np.outer(ph,k);return np.c_[np.cos(x),np.sin(x)]
def parts(S,Pin,n,cut):
    """light in pieces, slow drift out; the slow eclipses (cut: list of (mid, half width)) left out"""
    O=[]
    for s,T,y in S:
        k=np.ones(len(T),bool)
        for c,h in cut: k&=abs(T-c)>h
        T,y=T[k],y[k]
        for seg in np.split(np.arange(len(T)),np.flatnonzero(np.diff(T)>.6)+1):
            m=max(int(round((T[seg[-1]]-T[seg[0]])/(27./n))),1) if len(seg) else 1
            for p in np.array_split(seg,m):
                if len(p)>40 and T[p[-1]]-T[p[0]]>1.8*Pin: O.append((s,T[p],y[p]))
    return O
def model(Q,P,shift,nh):
    """one shape for all pieces, each with its own level, slope and curve"""
    A=[];Y=[];W=[]
    for (s,T,y),d in zip(Q,shift):
        u=(T-T.mean())/max(np.ptp(T),1);B=np.c_[np.ones(len(T)),u,u*u,u**3];q=np.linalg.qr(B)[0];h=harm(((T-d)/P)%1,nh);A.append(h-q@(q.T@h));Y.append(y-q@(q.T@y))
    A=np.concatenate(A);Y=np.concatenate(Y);c=np.linalg.lstsq(A,Y,rcond=None)[0];return c,Y-A@c
def phases(Q,P,nh=NH,it=4):
    """time shift of each piece against the common shape folded at P"""
    d=np.zeros(len(Q))
    s0=max({x[0] for x in Q},key=lambda s:sum(len(x[1]) for x in Q if x[0]==s));Z=[x for x in Q if x[0]==s0]
    for n in range(it):
        c=(model(Z,P,np.zeros(len(Z)),nh) if n==0 else model(Q,P,d,nh))[0];e=[]
        for i,(s,T,y) in enumerate(Q):
            u=(T-T.mean())/max(np.ptp(T),1);q=np.linalg.qr(np.c_[np.ones(len(T)),u,u*u,u**3])[0];yr=y-q@(q.T@y);B=[]
            g=np.arange(-.5,.5,.01)*P if n==0 else np.linspace(-.03,.03,61)*P
            for x in g: h=harm(((T-d[i]-x)/P)%1,nh)@c;h=h-q@(q.T@h);B.append(((yr-h)**2).sum())
            B=np.array(B);j=int(np.clip(B.argmin(),1,len(B)-2));p=np.polyfit(g[j-1:j+2]-g[j],B[j-1:j+2],2);x=-p[1]/2/p[0] if p[0]>0 else 0;d[i]+=g[j]+np.clip(x,-(g[1]-g[0]),g[1]-g[0]);e.append(np.sqrt(B.min()/(len(T)-6)/max(p[0],1e-12)))
    return d,np.array(e)
if __name__=='__main__':
    r='G'+sys.argv[1];P=float(sys.argv[2]);n=int(sys.argv[3]) if len(sys.argv)>3 else 2;S,q=light(r);cut=json.loads(sys.argv[4]) if len(sys.argv)>4 else [];nh=int(sys.argv[5]) if len(sys.argv)>5 else NH
    Q=parts(S,P,n,cut);tm=np.array([T.mean() for _,T,_ in Q]);print(r,'G %.2f'%q.g,len(Q),'pieces, sectors',sorted({s for s,_,_ in Q}))
    # inner period: best common shape inside sectors, then across them with the giant's path allowed for
    def inner(p):   # each sector its own shape? no: own phase
        d,e=phases(Q,p,nh,2);return d,e
    z=z1(tm,q);best=None
    G=P*(1+np.linspace(-1,1,81)*.15*P/27/2)
    o=[]
    for p in G:
        c=0
        for s in sorted({x[0] for x in Q}):
            Z=[x for x in Q if x[0]==s];c+=(model(Z,p,np.zeros(len(Z)),nh)[1]**2).sum()
        o.append(c)
    P=G[int(np.argmin(o))];print('period inside sectors %.5f'%P)
    d,e=phases(Q,P,nh);s0=np.median(e)
    R=[]
    for dp in np.arange(-.01,.01,2e-7*max(1,P/1.)) * P:   # cycles joined: every period near P, the lag q free
        x=(tm-tm[0])*dp/P;y=d-x     # what is left if the period is P+dp
        y=(y/P-np.round((y[0])/P))*P
        # circular fit for start and lag
        b=None
        for k in np.linspace(-1,4,26):
            u=(y+k*z*1.0)*2*np.pi/P;m=np.angle(np.mean(np.exp(1j*u)/1));c=(np.abs(np.angle(np.exp(1j*(u-m))))*P/2/np.pi/np.hypot(e,2e-4));v=np.minimum(c**2,400).sum()
            if b is None or v<b[0]: b=(v,k)
        R.append((b[0],P+dp,b[1]))
    R.sort();print('best joins (chi2, period, weight ratio):',[(round(a,1),round(b,6),round(c,2)) for a,b,c in R[:6]])
    p=R[0][1];k=R[0][2]
    for _ in range(3):
        d,e=phases(Q,p,nh);y=d;u=(y+k*z)*2*np.pi/p;m=np.angle(np.mean(np.exp(1j*u)));y=(np.angle(np.exp(1j*(u-m)))*p/2/np.pi)-k*z;A=np.c_[np.ones(len(tm)),(tm-tm.mean())/p,-z];w=1/np.hypot(e,1e-4);C=np.linalg.inv((A.T*w**2)@A);x=C@((A.T*w**2)@y);rs=y-A@x;ch=(rs**2*w**2).sum();p=p+x[1];k=x[2]
    f=np.sqrt(max(ch/max(len(tm)-3,1),1));ek=np.sqrt(C[2,2])*f
    print('pair %.7f d; weight ratio giant/pair %.3f +- %.3f; chi2 %.1f for %d, scatter %.2f min'%(p,k,ek,ch,len(tm)-3,np.std(rs)*1440))
    fm=1.0361e-7*q.k1**3*q.period*(1-q.eccentricity**2)**1.5
    for kk in(k-ek,k,k+ek): mp=fm*(1+kk)**2;print('  ratio %.3f: pair %.2f, giant %.2f Msun (edge-on)'%(kk,mp,mp*kk))
    print(pd.DataFrame(dict(s=[x[0] for x in Q],t=tm,lag_min=y*1440,err=e*1440,path=-k*z*1440,left=rs*1440)).round(3).to_string(index=False))
