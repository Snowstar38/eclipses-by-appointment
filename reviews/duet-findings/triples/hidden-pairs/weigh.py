"""Three stars under gravity, fitted to every passage and every eclipse of R8508, R8295, R9284 and R9353 at once (gravity and discs from ../t259232393.py; each window with its own low-order baseline, each sector with its own depth factor near one).
Star A is the lone third star, B and C are the pair.  weigh-light.npz: BTJD, light, error, windows (full-frame cubes, 10- or 30-minute bins); weigh-solutions.json: the solutions, and the rivals they beat.
The light of R9353 has its neighbours' light taken out: each sector's depth set by its lost electrons a second.
python3 reviews/duet-findings/triples/hidden-pairs/weigh.py say        masses, sizes, chi2 of each solution and rival, dates to 2028, two tests on light in no fit (1 min)
python3 reviews/duet-findings/triples/hidden-pairs/weigh.py polish KEY SEC     random steps from a stored solution (4 processes), KEY as in the json
python3 reviews/duet-findings/triples/hidden-pairs/weigh.py date        R8508: e cos w held at each value, for the date of the pair's crossing in front (3 min; weigh-date.json)
python3 reviews/duet-findings/triples/hidden-pairs/weigh.py heldout     R9353: sectors left out, the rest refitted, the eclipses left out foretold (2 min)
python3 reviews/duet-findings/triples/hidden-pairs/weigh.py odds        R8508: that date weighed against looks in no fit: NEOWISE, SPHEREx, quiet TESS (1 min)
python3 reviews/duet-findings/triples/hidden-pairs/weigh.py figure      weigh.png"""
import os,sys;os.environ['OMP_NUM_THREADS']='1';H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path[:0]=[H+'..']
import numpy as np,json,time,numba as nb,t259232393 as M;M.xg,M.wg=np.polynomial.legendre.leggauss(80);M.xg=(M.xg+1)/2;M.wg=M.wg/2
from scipy.optimize import least_squares;from datetime import datetime,timedelta
RC=6.957e5/299792.458/86400;NAMES='mA mB mC RA RB RC fB fC/fB P1 Tc e1cosw e1sinw cosi1 P2 phase2 e2cosw e2sinw cosi2 node2'.split()
r1=lambda m:.97*m+.015 if m<1.05 else 1.034*(m/1.05)**.75
def el(q,behind):
    """t259232393's twenty elements; Tc is the crossing seen: the pair in front, or behind"""
    p=np.r_[q[:7],q[6],q[6],q[8:]];
    if behind:
        e=np.hypot(q[10],q[11]);w=np.arctan2(q[11],q[10]);A=lambda f:(lambda E:E-e*np.sin(E))(2*np.arctan2(np.sqrt(1-e)*np.sin(f/2),np.sqrt(1+e)*np.cos(f/2)));p[10]=q[9]-((A(1.5*np.pi-w)-A(.5*np.pi-w))%(2*np.pi))/(2*np.pi)*q[8]
    return p
@nb.njit(fastmath=True)
def base(m,x,y,w,gr,od,full):
    """each window's own polynomial, times the model; returns residuals over error (or the baseline)"""
    o=np.empty(len(y))
    for g in range(len(gr)-1):
        a,b=gr[g],gr[g+1];n=od[g]+1;N=np.zeros((n,n));v=np.zeros(n);c=np.empty(n)
        for i in range(a,b):
            s=m[i]*w[i]
            for k in range(n): c[k]=s;s*=x[i]
            for k in range(n):
                v[k]+=c[k]*y[i]*w[i]
                for l in range(n): N[k,l]+=c[k]*c[l]
        for k in range(n): N[k,k]*=1+1e-10
        p=np.linalg.solve(N,v)
        for i in range(a,b):
            s=0.
            for k in range(n-1,-1,-1): s=s*x[i]+p[k]
            o[i]=s if full else (y[i]-m[i]*s)*w[i]
    return o
class Star:
    def __init__(s,d,inf,TE,h,behind,prior,LO,HI,SC,sf=.06):
        s.SECT=np.array([z[1] for z in inf]);s.sf=sf
        s.t,s.y,s.e,s.g,s.o,s.xp=(np.asarray(d[k]) for k in('t','y','e','g','o','x'));s.TE,s.h,s.behind,s.prior=TE,h,behind,prior;s.LO,s.HI,s.SC=(np.array(z,float) for z in(LO,HI,SC));s.pick(np.ones(len(s.o),bool))
    def pick(s,keep):
        i=np.flatnonzero(keep);j=np.concatenate([np.arange(s.g[k],s.g[k+1]) for k in i]);n=np.array([s.g[k+1]-s.g[k] for k in i]);s.gr=np.r_[0,np.cumsum(n)].astype(np.int64);s.od=s.o[i].astype(np.int64);s.T,s.Y,s.W,s.X=s.t[j],s.y[j],1/s.e[j],s.xp[j];s.sec=np.repeat(s.SECT[i],n);s.k=np.repeat(np.arange(len(i)),n);s.win=i;m=np.array([s.T[a:b].mean() for a,b in zip(s.gr[:-1],s.gr[1:])]);s.x=s.T-m[s.k];return s
    def light(s,q,T=None):
        if T is None:
            b=np.flatnonzero(s.X>.012);T=np.r_[s.T,s.T[b]-s.X[b]/3,s.T[b]+s.X[b]/3];o=s.light(q,T);n=len(s.T);o[b]=(o[b]+o[n:n+len(b)]+o[n+len(b):])/3;return o[:n]
        p=el(q,s.behind);R,U,g0=M.path(p,s.TE,min(T.min(),s.TE)-3,max(T.max(),s.TE)+3,s.h);x=(T-g0)/s.h;i=x.astype(int);z=(p[1]*R[:,1,2]+p[2]*R[:,2,2])/(p[1]+p[2]);z=z[i]+(z[i+1]-z[i])*(x-i);return M.lightN(p,T+z*RC,np.zeros(len(T),np.int64),np.empty(len(T)),R,U,g0,s.h,q[7])
    def scaled(s,q):
        """model with each sector's depths times a factor near one (neighbours' light in the aperture)"""
        m=s.light(q);u,i=np.unique(s.sec,return_inverse=True)
        if s.sf<=0: return m,np.ones(len(u))
        f=np.ones(len(u));b=base(m,s.x,s.Y,s.W,s.gr,s.od,True)
        for _ in range(2):
            z=1-f[i]*(1-m);b=base(z,s.x,s.Y,s.W,s.gr,s.od,True);d=(1-m)*b*s.W;r=np.clip((s.Y-b)*s.W,-1e9,1e9);f=(np.bincount(i,-d*r)+1/s.sf**2)/(np.bincount(i,d*d)+1/s.sf**2)
        return 1-f[i]*(1-m),f
    def res(s,q,sc=1.):
        if np.hypot(q[15],q[16])>.8 or np.hypot(q[10],q[11])>.9: return np.full(len(s.T)+len(np.unique(s.sec))+len(s.prior(q)),50.)
        m,f=s.scaled(q);r=np.r_[base(m,s.x,s.Y,s.W,s.gr,s.od,False)/sc,(f-1)/s.sf,s.prior(q)];return np.where(np.isfinite(r),r,50.).clip(-300,300)
    def cost(s,q,cap=6): return (s.res(q,1).clip(-cap,cap)**2).sum()
    def fit(s,q,sc=1.,loss='soft_l1',n=30): return s.clip(least_squares(lambda p:s.res(p,sc),s.clip(q),bounds=(s.LO,s.HI),x_scale=s.SC,loss=loss,max_nfev=n).x)
    def clip(s,q): return np.clip(q,s.LO+1e-8,s.HI-1e-8)
Z=dict(np.load(H+'weigh-light.npz'))
# priors: Gaia's period and eccentricity loosely, main-sequence sizes for the small stars, light and colour going with mass within a pair of like stars
def p8508(q): return np.array([(q[0]-1.55)/.25,(q[4]-r1(q[1]))/.08,(q[5]-r1(q[2]))/.08,(q[8]-307.95)/1.,(np.hypot(q[10],q[11])-.4248)/.06,np.log(q[7]/(q[2]/q[1])**4.5)/.3,np.log(q[7]/(q[5]/q[4])**2/(q[2]/q[1])**2.5)/.12])
def p8295(q): return np.array([(q[0]-4.)/.8,(q[3]-4.8)/1.5,(q[4]-r1(q[1]))/.15,(q[8]-444.017)/1.5,(np.hypot(q[10],q[11])-.2067)/.06,(q[5]-r1(q[2]))/.15,np.log(q[7]/(q[2]/q[1])**4)/.4,np.log(q[7]/(q[5]/q[4])**2/(q[2]/q[1])**2.)/.2])
def p9284(m,s): return lambda q:np.array([(q[1]-1.2)/.12,(q[4]-2.1)/.3,(q[3]-r1(q[0]))/.04,(q[5]-r1(q[2]))/.03,(q[0]-m)/s,(np.hypot(q[10],q[11])-.4064)/.05,(q[8]-180.4)/2.])
B8=([.9,.4,.4,1.2,.4,.4,.015,.3,304,1561.9,-.75,-.75,-.03,2.98,-.6,-.4,-.4,-.25,-7],[2.6,1.7,1.7,4.5,2.2,2.2,.15,3.,312,1562.9,.75,.75,.03,3.03,1.6,.4,.4,.25,7],[.05,.03,.03,.05,.03,.03,.002,.05,.1,.01,.03,.03,.002,.0005,.005,.01,.01,.02,.1])
B2=([1.8,.5,.08,2.,.4,.1,.005,.3,436,2369.5,-.45,-.45,-.08,4.2915,-.6,-.4,-.4,-.35,-7],[8,3.5,3.5,10,4.5,4.5,.2,3.,452,2373,.45,.45,.08,4.3315,1.6,.4,.4,.35,7],[.1,.05,.05,.1,.04,.03,.002,.05,.2,.02,.02,.02,.002,.0005,.005,.01,.01,.02,.1])
B9=([.15,.8,.08,.15,1.2,.08,.90,.0002,175,1372.,-.7,-.7,-.05,8.46,-.6,-.4,-.4,-.15,-7],[1.1,1.8,.7,1.1,3.6,.7,.9995,.02,186,1375.,.7,.7,.05,8.54,1.6,.4,.4,.15,7],[.03,.05,.02,.03,.05,.02,.002,.0003,.1,.02,.03,.03,.002,.001,.005,.01,.01,.01,.1])
def p9353(q): f=q[6]*(1+q[7]);return np.array([(q[0]-1.15)/.2,(q[1]-1.)/.2,(q[4]-r1(q[1]))/.1,(q[5]-r1(q[2]))/.1,(q[3]-r1(q[0]))/.25,(q[8]-140.02)/1.5,np.log(q[7]/(q[2]/q[1])**4.5)/.4,np.log((1-f)/q[6]/(q[0]/q[1])**4.5)/.8])
B3=([.5,.4,.4,.5,.4,.4,.03,.2,137,2228,-.7,-.7,-.03,9.2,-.6,-.4,-.4,-.15,-1.5],[2.,1.7,1.7,3.,2.2,2.2,.6,4.,144,2236,.7,.7,.03,9.5,1.6,.4,.4,.15,1.5],[.05,.03,.03,.05,.03,.03,.01,.05,.1,.02,.01,.01,.002,.001,.001,.003,.005,.01,.05])
K={'R9353':('R9353',2240.,.1,False,p9353,B3,.08),'R8508':('R8508',1562.4,.05,True,p8508,B8,.12),'R8508 forward':('R8508',1562.4,.05,True,p8508,B8,.12),'R8295':('R8295',2371.2,.05,False,p8295,B2,.05),'R8295 behind':('R8295',2371.2,.05,True,p8295,B2,.05),
 'R9284':('R9284',1373.6,.1,True,p9284(.45,.1),B9,.08),'R9284 K dwarf behind':('R9284',1373.6,.1,False,p9284(.76,.06),B9,.08)}
def make(k):
    n,TE,h,be,pr,b,sf=K[k];return Star({x:Z[f'{n}_{x}'] for x in'tyegox'},[(a,int(s)) for a,s in zip(Z[n+'_kind'],Z[n+'_sector'])],TE,h,be,pr,*b,sf)
def polish(a):
    k,q,sd,TL=a;g=np.random.default_rng(sd);S=make(k);q=S.fit(q,1.,'linear',12);c=S.cost(q,1e3);t=time.time()
    while time.time()-t<TL:
        x=S.fit(S.fit(S.clip(q+S.SC*g.normal(size=19)*g.choice([.3,1,2])),2.,'soft_l1',10),1.,'linear',12);v=S.cost(x,1e3)
        if v<c: c,q=v,x
    return c,list(q)
day=lambda t:(datetime(2014,12,8,12)+timedelta(days=float(t))).strftime('%Y-%m-%d %Hh')
def passages(S,q,a,b):
    """(first contact, last, deepest, its depth %, which) of each passage"""
    p=el(q,S.behind);t=np.arange(a,b,.02);y=S.light(q,t);R,U,g0=M.path(p,S.TE,min(a,S.TE)-3,max(b,S.TE)+3,S.h);X=np.array([M.at(R,U,g0,S.h,x) for x in t]);s=(np.hypot(X[:,1:,0]-X[:,:1,0],X[:,1:,1]-X[:,:1,1])/(q[3]+q[4:6])).min(1);e=np.flatnonzero(np.diff(np.r_[0,(s<1).astype(int),0]));G=[]
    for u,v in zip(e[::2],e[1::2]):
        j=u+y[u:v].argmin();x=[t[u],t[v-1],t[j],100-100*y[j],'pair in front' if X[u,1,2]>0 else 'pair behind']
        if G and x[0]-G[-1][1]<8: G[-1][1]=x[1];G[-1][2:4]=x[2:4] if x[3]>G[-1][3] else G[-1][2:4]
        else: G.append(x)
    return G
def errors(S,q):
    """from the curvature, as if one point in four were its own"""
    r=S.res(q);n=len(S.T);J=np.empty((len(r),19));h=S.SC*.02
    for i in range(19): a,b=q.copy(),q.copy();a[i]+=h[i];b[i]-=h[i];J[:,i]=(S.res(a)-S.res(b))/(2*h[i])
    J[:n]/=np.sqrt(4*(r[:n]**2).mean());return np.sqrt(np.diag(np.linalg.pinv(J.T@J)))
def held(a):
    c,q=a;S=make('R8508');pr=S.prior;S.prior=lambda x:np.delete(pr(x),4);q=np.array(q);k=[i for i in range(19) if i!=10];o=[]
    for y in(q[11],0.):
        def full(v): x=q.copy();x[10]=c;x[k]=v;return x
        v=q[k].copy();v[k.index(11)]=y
        for s,l,n in((3.,'soft_l1',12),(1.,'linear',16)): v=least_squares(lambda v:S.res(full(v),s),np.clip(v,S.LO[k]+1e-8,S.HI[k]-1e-8),bounds=(S.LO[k],S.HI[k]),x_scale=S.SC[k],loss=l,max_nfev=n).x
        o.append((S.cost(full(v),1e3),full(v)))
    v,x=min(o,key=lambda z:z[0]);return c,v,x,[p for p in passages(S,x,2990.,3340.) if 'front' in p[4]][-1 if c>0 else 0]
def late(S,q):
    """minutes by which each window's light comes later than the model"""
    m=S.light(q);o=[]
    for a,b in zip(S.gr[:-1],S.gr[1:]):
        t,y,B=S.T[a:b],S.Y[a:b],[]
        for sh in np.arange(-.12,.1201,.002): X=np.c_[np.ones(len(t)),t-t.mean(),np.interp(t-sh,t,m[a:b])-1];c=np.linalg.lstsq(X,y,rcond=None)[0];B.append((((y-X@c)**2).sum(),sh))
        o.append(min(B)[1]*1440)
    return np.array(o)
def heldout(a):
    out,i,A=a;S=make('R9353');sc=S.SECT;S.pick(~np.isin(sc,out));g=np.random.default_rng(i);b=(1e99,None)
    for n in range(4):
        q=np.array(A[i%len(A)])+(S.SC*g.normal(size=19)*3 if n else 0);x=S.fit(S.fit(q,3.,'soft_l1',14),1.,'soft_l1',14);c=S.cost(x,1e2)
        if c<b[0]: b=(c,x)
    F=make('R9353').pick(np.isin(sc,out)&(Z['R9353_kind']!='wide'));return out,b[0]/len(S.T),late(F,b[1])
def spherex(S,q):
    """NASA SPHEREx's light of R8508 through the passage of December 2025: each exposure over the star's own colour curve on other nights"""
    d=np.genfromtxt(H+'r8508-spherex.csv',delimiter=',',names=True);x,y=np.log(d['um']),np.log(d['f']);o=~((d['t']>4025.5)&(d['t']<4028.3));r=np.empty(len(x))
    for i in range(len(x)):
        k=o&(abs(x-x[i])<.05);k[i]=False;p=np.polyfit(x[k]-x[i],y[k],1);u=y[k]-np.polyval(p,x[k]-x[i]);g=abs(u)<3*1.48*np.median(abs(u));r[i]=np.exp(y[i]-np.polyfit((x[k]-x[i])[g],y[k][g],1)[1])
    s=np.hypot(d['e']/d['f'],.03);k=~o&(s<.15);t,r,s=d['t'][k],r[k],s[k];m=S.light(q,t)
    for n,i in(('due in the dip',m<.96),('due outside it',m>.985)): w=1/s[i]**2;print(f'    {n}: {i.sum()} exposures, BTJD {t[i].min():.2f}-{t[i].max():.2f}, foretold {100-100*m[i].mean():.1f}% missing (TESS\'s band), seen {100-100*(w*r[i]).sum()/w.sum():.1f} +- {100/np.sqrt(w.sum()):.1f}%')
if __name__=='__main__':
    J=json.load(open(H+'weigh-solutions.json'));do=sys.argv[1]
    if do=='polish':
        from concurrent.futures import ProcessPoolExecutor
        k,TL=sys.argv[2],float(sys.argv[3]);n=len(J[k])
        with ProcessPoolExecutor(4) as e: R=list(e.map(polish,[(k,np.array(J[k][i%n]),i,TL) for i in range(4)]))
        J[k]=[[round(float(v),8) for v in min(R[i::n],key=lambda z:z[0])[1]] for i in range(n)];json.dump(J,open(H+'weigh-solutions.json','w'),indent=0);print([round(r[0]) for r in R])
    if do=='heldout':
        from concurrent.futures import ProcessPoolExecutor
        with ProcessPoolExecutor(4) as e:
            for o,c,l in e.map(heldout,[(o,i,J['R9353']) for o in((110,111),(7,),(61,)) for i in(0,1)]): print(f'R9353 without sectors {o}: chi2/point {c:.2f} for the rest; the eclipses left out come late by (min) '+' '.join(f'{x:.0f}' for x in l))
        S=make('R9353');t=np.array([S.T[a:b][S.light(np.array(J['R9353'][0]))[a:b].argmin()] for a,b in zip(S.gr[:-1],S.gr[1:])]);w=Z['R9353_kind']!='wide';t=t[w];B=(1e9,)
        for h in np.arange(4.655,4.705,.00002):       # half a turn; every count of turns between the sectors is tried
            for f in(-.12,0.,.12):
                p=np.round((t-t[0])/h)%2;u=np.round((t-t[0]-p*f)/h);A=np.c_[np.ones(len(t)),u,u%2];r=t-A@np.linalg.lstsq(A,t,rcond=None)[0]
                if r.std()<B[0]: B=(r.std(),r)
        r=B[1];print(f'one steady clock for the {len(t)} eclipses, first and second kind each with its own phase, misses by {24*r.std():.1f} h (scatter), {24*abs(r).max():.1f} h at worst; the model by {late(S,np.array(J["R9353"][0]))[w].std():.0f} min')
    if do=='date':
        from concurrent.futures import ProcessPoolExecutor
        with ProcessPoolExecutor(4) as e: R=list(e.map(held,[(c,J['R8508'][0]) for c in(.25,.3,.35,.4,.45,.5,-.25,-.3,-.35,-.4,-.45,-.5)]))
        P=2156.337/7;json.dump([[c,v,[round(float(x),8) for x in q]] for c,v,q,_ in R],open(H+'weigh-date.json','w'))
        for c,v,q,p in R:
            f=p[0]-3102.590;print(f'e cos w {c:+.2f}: chi2 {v:.0f}, e {np.hypot(q[10],q[11]):.3f}; crossing in front BTJD {p[0]:.1f}-{p[1]:.1f}, {p[3]:.0f}%'+('; TESS sector 63 watched (3014.4-3041) and saw nothing' if 3014.5<p[0] and p[1]<3041 else '')+f'; four laps on {day(p[0]+4*P)} to {day(p[1]+4*P)}')
    if do=='odds':
        D=json.load(open(H+'weigh-date.json'));S=make('R8508');a=np.genfromtxt(H+'r8508-neowise.csv',delimiter=',',names=True);sp=np.genfromtxt(H+'r8508-spherex.csv',delimiter=',',names=True);sp=sp[(sp['e']/sp['f']<.08)&~((sp['t']>4025.5)&(sp['t']<4028.3))];x,y=np.log(sp['um']),np.log(sp['f']);r=np.array([np.exp(y[i]-np.median(y[(abs(x-x[i])<.05)&(x!=x[i])])) for i in range(len(x))])
        T=np.r_[a['btjd'],sp['t'],Z['R8508_quiet_t']];F=np.r_[10**(-.4*(a['w1mpro']-np.median(a['w1mpro']))),r,Z['R8508_quiet_y']];E=np.r_[np.hypot(a['w1sigmpro']/1.086,.03),np.hypot(sp['e']/sp['f'],.04),np.full(len(Z['R8508_quiet_t']),.02)];O=[]
        for sg in(1,-1):
            G=sorted([z for z in D if z[0]*sg>0 and z[1]<9700]);cs=np.array([z[0] for z in G]);Q=np.array([z[2] for z in G]);L=np.array([z[1] for z in G])
            for c in np.arange(cs.min(),cs.max()+1e-9,.004):
                q=np.array([np.interp(c,cs,Q[:,i]) for i in range(19)]);p=[z for z in passages(S,q,4380.,4600.) if 'front' in z[4] and z[3]>5][0];m=S.light(q,T);u=m<.97;t=(((F-m)/E).clip(-5,5)[u]**2).sum()-(((F-1)/E).clip(-5,5)[u]**2).sum() if u.any() else 0.;e=np.hypot(q[10],q[11]);O.append((c,e,p[0],p[1],p[3],np.interp(c,cs,L),t))
        O=np.array(O);w=np.exp(-.5*(((O[:,1]-.4248)/.06)**2+(O[:,5]-O[:,5].min())/3+O[:,6].clip(0,None)));w/=w.sum();o=np.argsort(O[:,2]);cw=np.cumsum(w[o]);A=O[:,0]>0
        print(f'{len(T)} looks in no fit (NEOWISE, SPHEREx, TESS sectors 36 63 90 111); share of the odds that the orbit points the way that gives May: {w[~A].sum():.2f}')
        print('first contact, January family (5 25 50 75 95%): '+', '.join(day(z) for z in np.interp([.05,.25,.5,.75,.95],np.cumsum(w[A][np.argsort(O[A,2])])/w[A].sum(),np.sort(O[A,2]))))
        for lo in np.arange(4400,4432,2.): k=A&(O[:,2]>=lo)&(O[:,2]<lo+2);print(f'   first contact {day(lo)} to {day(lo+2)}: {100*w[k].sum():.0f}%'+(f'  (best look against it: chi2 {O[k,6].min():+.0f} to {O[k,6].max():+.0f})' if k.any() else ''))
    if do=='say':
        for k in J:
            for q in J[k]:
                S=make(k);q=np.array(q);r=S.res(q);n=len(S.T);w=np.isin(S.k,np.flatnonzero(Z[K[k][0]+'_kind']=='wide'));print(f'\n{k}: chi2 {(r**2).sum():.0f}; light {(r[:n]**2).sum():.0f} for {n} points, the passages {(r[:n][w]**2).sum():.0f} for {w.sum()}; lean of the two orbits {M.lean(el(q,S.behind)):.1f} deg; e1 {np.hypot(q[10],q[11]):.3f}')
                print('  '+' '.join(f'{a}={v:.5g}({e:.1g})' for a,v,e in zip(NAMES,q,errors(S,q))))
                if k in('R8508','R8508 forward','R8295','R9284','R9353'):
                    for p in passages(S,q,4300.,4850.):
                        if p[3]>1: print(f'    {day(p[0])} to {day(p[1])}: {p[4]}, up to {p[3]:.0f}% at {day(p[2])}')
        print('\nR8508 in light of no fit, SPHEREx December 2025 (0.75-5 um):');spherex(make('R8508'),np.array(J['R8508'][0]))
        print('\nR9284, the rival with a K dwarf passing behind: half a lap on, the K dwarf must cross in front')
        S=make('R9284 K dwarf behind');q=np.array(J['R9284 K dwarf behind'][0]);t,y=Z['R9284_quiet_t'],Z['R9284_quiet_y']
        for x in(1461.70,1643.30,2185.20,2366.85,3090.15,3993.60):
            i=abs(t-x)<2.2;m=S.light(q,t[i]);a,b=m<.95,m>.999;print(f'    BTJD {x:.1f}: foretold {100-100*m.min():.1f}%, seen {100-100*np.median(y[i][a])/np.median(y[i][b]):+.2f}%')
    if do=='figure':
        import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
        f,a=plt.subplots(3,3,figsize=(15,11),facecolor='#fcfcfb')
        for row,(k,W,T) in enumerate((('R8508',None,'R8508: both stars of the pair hide behind the big one'),('R8295',None,'R8295: near-twins graze across a hot star'),('R9284',(2,62,95),'R9284: a red dwarf crosses a swinging star'))):
            S=make(k);q=np.array(J[k][0]);m,_=S.scaled(q);b=base(m,S.x,S.Y,S.W,S.gr,S.od,True);kd,sc=Z[K[k][0]+'_kind'],Z[K[k][0]+'_sector'];g=[i for i in range(len(kd)) if kd[i]=='wide' and(W is None or sc[i] in W)]
            for j in range(3):
                x=a[row,j]
                if j<len(g): i=slice(S.gr[g[j]],S.gr[g[j]+1]);c=S.T[i].mean();x.plot((S.T[i]-c)*24,100*S.Y[i]/b[i],'.',color='#0b0b0b',ms=4);x.plot((S.T[i]-c)*24,100*m[i],color='#2a78d6',lw=2);x.set_title((T+'\n' if j==0 else '')+f'sector {sc[g[j]]}, {day(c)[:7]}',fontsize=10,loc='left')
                elif k=='R8295' and j==2 or k=='R8508' and j==2 or k=='R8295' and j==1:
                    if k=='R8508': t=np.arange(-3,3,.01);p=[z for z in passages(S,q,4400.,4440.) if z[3]>5][0];c=(p[0]+p[1])/2;x.plot(t*24,100*S.light(q,c+t),color='#eb6834',lw=2);x.set_title('foretold: the pair crosses in front, January 2027\n(date good to about ten days)',fontsize=10,loc='left')
                    elif j==1:
                        for n,co in(('pri','#2a78d6'),('sec','#eb6834')):
                            u=np.concatenate([np.arange(S.gr[i],S.gr[i+1]) for i in range(len(kd)) if kd[i]==n]);ph=np.concatenate([S.T[S.gr[i]:S.gr[i+1]]-S.T[S.gr[i]:S.gr[i+1]][m[S.gr[i]:S.gr[i+1]].argmin()] for i in range(len(kd)) if kd[i]==n]);h=np.round(ph*72);v=np.unique(h);x.plot(v/3,[100*np.mean((S.Y/b)[u][h==w]) for w in v],'o',ms=4,color=co,label={'pri':'even','sec':'odd'}[n])
                        x.legend(frameon=False);x.set_title("the pair's own alternate eclipses, all sectors",fontsize=10,loc='left')
                    else: t=np.arange(-3.5,3.5,.01);p=[z for z in passages(S,q,4550.,4640.) if z[3]>1][0];c=(p[0]+p[1])/2;x.plot(t*24,100*S.light(q,c+t),color='#eb6834',lw=2);x.set_title('foretold: July 2027 (date good to a few days)',fontsize=10,loc='left')
                x.set_facecolor('#fcfcfb');x.grid(color='#e1e0d9',lw=.6);[x.spines[z].set_visible(False) for z in('top','right')]
            a[row,0].set_ylabel('light (%)')
        for x in a[2]: x.set_xlabel('hours')
        plt.tight_layout();plt.savefig(H+'weigh.png',dpi=95)
