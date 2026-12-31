"""Three stars under gravity (gravity.c: ../tipping's, with one function more) against every sector's folded eclipses (light.json.gz) and Gaia DR4's wide orbit (../pull/).  Stars 1 and 2 are the pair, star 3 the lone one that Gaia follows.
Blind starts first meet the eclipses' times and depths, then all the light; numpy only.  flip 0 or 1: which of the wide orbit's two ends is nearer, which Gaia's sky orbit alone leaves open.
python3 fit3.py ROW SECONDS SEED      -> sol/ROW.json in the cache, kept where better (4 processes; 30 s a star here); solutions.json holds the readings used"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,json,gzip,time,ctypes,warnings,numpy as np,pandas as pd;warnings.simplefilter('ignore');np.seterr(all='ignore')
H=os.path.dirname(os.path.abspath(__file__))+'/';C=os.path.expanduser('~/.cache/duet-changers/');os.makedirs(C,exist_ok=True);SOL=C+'sol/';os.makedirs(SOL,exist_ok=True)
if not os.path.exists(C+'g.so') or os.path.getmtime(C+'g.so')<os.path.getmtime(H+'gravity.c'): os.system(f'gcc -O3 -march=native -ffast-math -shared -fPIC -o {C}g.so {H}gravity.c -lm')
Lb=ctypes.CDLL(C+'g.so');dp=ctypes.POINTER(ctypes.c_double);p_=lambda a:a.ctypes.data_as(dp);cd=ctypes.c_double;G=2.959122082855911e-4;RS=215.032
NAM='lnm1 lnm2 lnm3 lnR1 lnR2 lnJ lnL P1 dT ec1 es1 ci1 P3 dT3 ec3 es3 ci3 node'.split()
def kep(t,P,T,e):
    M=(2*np.pi*(t-T)/P+np.pi)%(2*np.pi)-np.pi;E=M+e*np.sin(M)
    for _ in range(14): E=E-(E-e*np.sin(E)-M)/(1-e*np.cos(E))
    return E,2*np.arctan2(np.sqrt(1+e)*np.sin(E/2),np.sqrt(1-e)*np.cos(E/2))
def tper(tc,P,e,w): nu=np.pi/2-w;E=2*np.arctan2(np.sqrt(1-e)*np.sin(nu/2),np.sqrt(1+e)*np.cos(nu/2));return tc-P*(E-e*np.sin(E))/2/np.pi
def body(t,P,T,e,w,ci,Om,mt):
    a=(G*mt*P*P/4/np.pi**2)**(1/3);E,nu=kep(t,P,T,e);r=a*(1-e*np.cos(E));n=2*np.pi/P;q=n*a/np.sqrt(1-e*e);u=nu+w;vr=q*e*np.sin(nu);vt=q*(1+e*np.cos(nu));si=np.sqrt(1-ci*ci);cO,sO=np.cos(Om),np.sin(Om)
    A=np.array([cO*np.cos(u)-sO*np.sin(u)*ci,sO*np.cos(u)+cO*np.sin(u)*ci,-np.sin(u)*si]);B=np.array([-cO*np.sin(u)-sO*np.cos(u)*ci,-sO*np.sin(u)+cO*np.cos(u)*ci,-np.cos(u)*si]);return r*A,vr*A+vt*B
rms=lambda m:m**.9 if m<1.1 else 1.09*(m/1.1)**.6
orb=pd.concat([pd.read_csv(H+'../pull/orbits.csv.gz'),pd.read_csv(H+'../pull/orbits-fainter.csv.gz')]).drop_duplicates('review_id').set_index('review_id')
cat=pd.read_csv(C+'rows.csv').set_index('row_id')
LIGHT=json.load(gzip.open(H+'light.json.gz')) if os.path.exists(H+'light.json.gz') else {}
class S:
    def __init__(s,row,flip=0,drop=()):
        s.row=row;z=LIGHT[row] if row in LIGHT else json.load(open(f'{C}light-{row}.json'));s.P,s.T0,s.ph=z['P'],z['T0'],z['ph'];W=[w for w in z['win'] if w['s'] not in drop];s.W=W
        s.t=np.concatenate([np.array(w['t']) for w in W]);s.y=np.concatenate([w['y'] for w in W]);s.e=np.concatenate([w['e'] for w in W]);s.id=np.concatenate([[i]*len(w['t']) for i,w in enumerate(W)]);s.sec=np.array([w['s'] for w in W]);s.kind=np.array([w['k'] for w in W])
        s.o=np.argsort(s.t,kind='stable');s.io=np.argsort(s.o);s.Ec=s.T0+s.P*np.round((np.median(s.t)-s.T0)/s.P);s.E0=s.Ec+.5*s.ph*s.P;s.ex=np.full(len(s.t),z['ex']);s.e=np.hypot(s.e,.03*np.clip(1-s.y,0,.2))
        s.A=[];us=np.unique(s.sec)
        for i in range(len(W)): j=np.flatnonzero(s.id==i);x=s.t[j]-s.t[j].mean();s.A.append((j,np.linalg.qr(np.c_[np.ones(len(j)),x/np.ptp(x)]/s.e[j][:,None])[0]))
        s.gs=[np.flatnonzero(np.isin(s.id,np.flatnonzero(s.sec==u))) for u in us]
        s.ob=np.array([[w['tc'],w['etc'],w['dep'],w['edep'],w['k']] for w in W if np.isfinite([w['tc'],w['etc'],w['dep'],w['edep']]).all()],float)
        o=orb.loc[row].copy();nosky=not np.isfinite(o.inclination)
        if nosky: o['inclination'],o['inclination_error'],o['semi_major_axis'],o['semi_major_axis_error'],o['parallax']=90.,15.,1.,1e6,1.
        s.g=dict(P=o.period,sP=max(o.period_error,.2),e=min(o.eccentricity,.9),se=max(o.eccentricity_error,.03),w=np.radians(o.arg_periastron)+np.pi*flip,sw=np.radians(min(o.arg_periastron_error,90)),Tp=o.t_periastron_btjd,sT=max(o.t_periastron_error,1.),ci=abs(np.cos(np.radians(o.inclination))),si=max(np.radians(o.inclination_error),.02),a0=o.semi_major_axis/o.parallax,sa=1e6 if nosky else max(o.semi_major_axis_error/o.semi_major_axis,.1),plx=o.parallax,sig=o.significance)
        g=s.g;tc0=g['Tp']-tper(0,g['P'],g['e'],g['w']);s.kc=round((s.E0-tc0)/g['P']);s.Tc=tc0+s.kc*g['P'];s.sTc=np.hypot(max(.5/g['sig']/np.pi*g['P'],1.5),.3*g['P']*g['sw']*g['e']/2)
        MG=cat.gaia_g_mag[row]+5*np.log10(o.parallax/100);s.MG=MG;s.giant=o.parallax<.6 and MG<2.5;s.mb=1.3 if nosky else np.clip(10**((4.75-MG)/2.5/4.4),.5,3.);s.giant=s.giant or nosky;s.sg=np.array([.1,.1,.1,.08,.08,.15,.15,.0005*s.P,.004,.005,.02,.004,max(.3,.3*g['sP']),max(1.,.3*s.sTc),.03,.03,.03,.1]);s.h=s.P/110;s.ld=np.array([.35,.35,.4]);s.nu=0
    def bounds(s): g=s.g;return np.array([-2.3,-2.5,-2.3,-2.2,-2.5,-6,-6,s.P*.985,-.05*s.P,-.8,-.8,-.4,g['P']*.93,-.2*g['P'],-.92,-.92,-1,-9]),np.array([1.7,1.6,1.8,1.5,1.4,1.5,.0,s.P*1.015,.05*s.P,.8,.8,.4,g['P']*1.07,.2*g['P'],.92,.92,1,9])
    def unpack(s,x): m=np.exp(x[:3]);R=np.array([np.exp(x[3]),np.exp(x[4]),rms(m[2])*(2.5 if s.giant else 1.)]);J=np.exp(x[5]);k=(R[1]/R[0])**2;L=np.exp(x[6])*np.array([1,J*k])/(1+J*k);return m,R,np.array([L[0],L[1],1-L.sum(),0.])
    def st(s,x):
        m,R,L=s.unpack(x);P1,dT,ec,es,ci=x[7:12];P3,d3,c3,s3,ci3,node=x[12:18];e=min(np.hypot(ec,es),.95);w=np.arctan2(es,ec);e3=min(np.hypot(c3,s3),.95);w3=np.arctan2(s3,c3);tE=s.E0
        r,v=body(tE,P1,tper(s.Ec+dT,P1,e,w),e,w,ci,node,m[0]+m[1]);Rr,V=body(tE,P3,tper(s.Tc+d3,P3,e3,w3),e3,w3,ci3,0.,m.sum());M=m.sum();mb=m[0]+m[1];C=Rr*m[2]/M;c=V*m[2]/M
        return m,R,L,np.concatenate([C+r*m[1]/mb,C-r*m[0]/mb,-Rr*mb/M,c+v*m[1]/mb,c-v*m[0]/mb,-V*mb/M])
    def model(s,x,t=None,ex=None):
        m,R,L,st=s.st(x);srt=t is None;t=s.t[s.o] if srt else np.ascontiguousarray(t,float);ex=s.ex if srt else np.ascontiguousarray(ex,float);o=np.empty(len(t));rv=np.empty((len(t),3));z=np.empty((len(t),2))
        Lb.run(p_(m),p_(st),cd(s.E0),cd(s.h),p_(t),p_(ex),len(t),p_(R),p_(L),p_(s.ld),p_(o),p_(rv),p_(z));return o[s.io] if srt else o
    def passes(s,x,t1,n=6000,f=1.):
        m,R,L,st=s.st(x);o=np.empty((n,3));k=Lb.passes(p_(m),p_(st),cd(s.E0),cd(s.h*f),cd(t1),n,p_(o));return m,R,L,o[:k]
    def allpass(s,x,a,b,f=1.): A=[s.passes(x,q,int(abs(q-s.E0)/s.P*2.3)+50,f) for q in(a,b)];o=np.concatenate([A[0][3],A[1][3]]);o=o[o[:,0].argsort()];return (*A[0][:3],o)
    def firstP(s,x):
        """osculating period and date that keep the seen main eclipses on their line"""
        q=s.ob[(s.ob[:,4]==0)&(s.ob[:,1]<.2)];q=q if len(q)>1 else s.ob[s.ob[:,1]<.2];kk=q[:,4][0];q=q[q[:,4]==kk];x=x.copy()
        for _ in range(6):
            m,R,L,o=s.allpass(x,s.t.min()-2*s.P,s.t.max()+2*s.P,1.4);T=o[(o[:,2]<0) if kk==0 else (o[:,2]>=0),0]
            if len(T)<5: return x
            i0=abs(T-s.Ec).argmin();n=np.round((q[:,0]-s.Ec-(s.ph*s.P if kk else 0))/s.P).astype(int);j=np.clip(i0+n,0,len(T)-1);d=T[j]-q[:,0]
            if np.ptp(n)>3: b,a=np.polyfit(n,d,1)
            else: a,b=d.mean(),0.
            x[7]-=b;x[8]=x[8]-a if abs(x[8]-a)<.05*s.P else x[8]
            if abs(d-a-b*n).max()<.02 and abs(a)<.003 and abs(b)<1e-5*s.P: break
        return x
    def dep(s,R,L,o):
        """light lost at each passage: star 1 hidden (z<0) or star 2"""
        d=np.empty(len(o))
        for w,(f,q) in ((o[:,2]<0,(0,1)),(o[:,2]>=0,(1,0))):
            if w.any(): a=np.ascontiguousarray(o[w,1]/R[f]);k=np.full(w.sum(),R[q]/R[f]);b=np.empty(w.sum());Lb.hidv(p_(a),p_(k),len(a),cd(.35),p_(b));d[w]=L[f]*b
        return d
    def prior(s,x):
        m,R,L=s.unpack(x);g=s.g;P3,d3,c3,s3,ci3,node=x[12:18];l=m**4.5;sh=l[:2].sum()/l.sum();a3=(m.sum()*(P3/365.25)**2)**(1/3);a0=a3*abs(m[:2].sum()/m.sum()-sh);tight=.13
        sw=min(np.hypot(g['sw'],.03),1.2)
        return np.array([(P3-g['P'])/np.hypot(1.3*g['sP'],.6*g['P']*(s.P/g['P'])**(4/3)),(c3-g['e']*np.cos(g['w']))/np.hypot(g['se'],g['e']*sw*abs(np.sin(g['w']))),(s3-g['e']*np.sin(g['w']))/np.hypot(g['se'],g['e']*sw*abs(np.cos(g['w']))),(d3-s.kc*(P3-g['P']))/s.sTc,(abs(ci3)-g['ci'])/g['si'],np.log(max(a0,1e-4)/g['a0'])/np.hypot(g['sa'],.12),
            (x[3]-np.log(rms(m[0])))/tight,(x[4]-np.log(rms(m[1])))/tight,(x[5]+2*(x[4]-x[3])-4.5*(x[1]-x[0]))/.5,(x[6]-np.log(sh))/.6 if x[6]<np.log(sh) else (x[6]-np.log(sh))/.35,np.log(max(m)/s.mb)/(.5 if s.giant else .25),np.minimum(1.3-x[0],0)*3])
    def clip(s,r): r=np.nan_to_num(np.clip(r,-1e3,1e3),nan=1e3);return np.sign(r)*np.where(abs(r)<5,abs(r),np.sqrt(np.maximum(10*abs(r)-25,0)))
    def r1(s,x):
        """times and depths only"""
        a,b=s.t.min()-s.P,s.t.max()+s.P
        try: m,R,L,o=s.allpass(x,a,b,1.4)
        except Exception: return np.full(2*len(s.ob)+12,1e3)
        if len(o)<5: return np.full(2*len(s.ob)+12,1e3)
        d=s.dep(R,L,o);r=[]
        for k in (0,1):
            w=(o[:,2]<0) if k==0 else (o[:,2]>=0);q=s.ob[s.ob[:,4]==k]
            if not len(q): continue
            if not w.any(): r+=[50.]*(2*len(q));continue
            T,D=o[w,0],d[w];j=abs(T[None]-q[:,:1]).argmin(1);gap=np.maximum(0,o[w,1][j]/(R[0]+R[1])-1);r+=list((T[j]-q[:,0])/np.hypot(q[:,1],.003))+list((D[j]-q[:,2]-.03*np.minimum(gap,3)*(q[:,2]>3*q[:,3]))/np.hypot(q[:,3],.06*q[:,2]+.0007))
        return s.clip(np.r_[r,s.prior(x)])
    def light(s,x,full=False):
        o=s.model(x);w=1/s.e;a=(s.y-1)*w;b=(o-1)*w
        for i,Q in s.A: a[i]-=Q@(Q.T@a[i]);b[i]-=Q@(Q.T@b[i])
        r=a-b;gs=[]
        for j in s.gs: c=(r[j]@b[j])/(b[j]@b[j]+1/.05**2);r[j]-=c*b[j];gs.append(c)
        return (r,np.array(gs),o) if full else np.r_[r,np.array(gs)/.05]
    def r2(s,x):
        try: r=s.light(x)
        except Exception: r=np.full(len(s.t)+len(s.gs),1e3)
        return s.clip(np.r_[r,s.prior(x)])
    def start(s,g):
        x=np.zeros(18);G_=s.g;a=np.exp(g.normal()*.15)*s.mb;q=g.uniform(.45,1.);q1=g.uniform(.4,1.3);m3=a;m1=a*q1;m2=m1*q;f=a/max(m1,m3);x[:3]=np.log(np.array([m1,m2,m3])*f);m=np.exp(x[:3]);x[3],x[4]=np.log(rms(m[0])),np.log(rms(m[1]));l=m**4.5;x[5]=4.5*(x[1]-x[0])-2*(x[4]-x[3]);x[6]=min(np.log(l[:2].sum()/l.sum()),-.05);x[7]=s.P;x[9]=np.pi/2*(s.ph-.5);x[10]=g.normal()*(.05 if abs(x[9])<.02 else .15)
        ap=4.2083*((m[0]+m[1])*s.P**2)**(1/3);x[11]=g.uniform(-1,1)*(np.exp(x[3])+np.exp(x[4]))/ap;w=G_['w']+g.normal()*min(G_['sw'],.5);x[12]=G_['P']+g.normal()*G_['sP'];x[13]=s.kc*(x[12]-G_['P'])+g.normal()*s.sTc;x[14],x[15]=G_['e']*np.cos(w),G_['e']*np.sin(w);x[16]=np.clip(G_['ci']+g.normal()*G_['si'],-.98,.98);x[17]=g.uniform(-np.pi,np.pi);return x
def lm(f,x,sg,lo,hi,n=30,tol=.02):
    r=f(x);c=r@r;mu=.03
    for it in range(n):
        J=np.empty((len(r),len(x)))
        for i in range(len(x)):
            y=x.copy();h=.02*sg[i];y[i]+=h if y[i]+h<hi[i] else -h;J[:,i]=(f(y)-r)/(y[i]-x[i])*sg[i]
        J=np.nan_to_num(np.clip(J,-1e6,1e6));A=J.T@J;b=-J.T@r;ok=False
        for _ in range(6):
            d=np.linalg.solve(A+mu*np.diag(np.diag(A)+1e-3),b);d=np.nan_to_num(d);y=np.clip(x+np.clip(d,-12,12)*sg,lo+1e-9,hi-1e-9);q=f(y);k=q@q
            if k<c: ok=True;break
            mu=max(mu*5,1e-4)
        if not ok: break
        dc=c-k;x,r,c=y,q,k;mu*=.25
        if dc<tol+1e-4*c: break
    return c,x
def lean(x): return np.degrees(np.arccos(np.clip(x[11]*x[16]+np.sqrt((1-x[11]**2)*(1-x[16]**2))*np.cos(x[17]),-1,1)))
Y=lambda t:2015+(np.asarray(t)-23.5)/365.25;T_=lambda y:(y-2015)*365.25+23.5
def run(a):
    row,sec,seed,flip,drop=a;s=S(row,flip,drop);g=np.random.default_rng(seed);lo,hi=s.bounds();t0=time.time();B=[]
    while time.time()-t0<sec*.5:
        x=np.clip(s.firstP(s.start(g)),lo+1e-6,hi-1e-6);c,x=lm(s.r1,x,s.sg,lo,hi,6,5.)
        if B and c>8*min(b[0] for b in B)+400: B.append((c,x));continue
        B.append(lm(s.r1,x,s.sg,lo,hi,25,.3))
    n=len(B);B.sort(key=lambda b:b[0]);O=[];K=[]
    for c,x in B:
        if any(abs(lean(x)-lean(v))<3 and abs(abs(x[11])-abs(v[11]))<.01 for v in K): continue
        K.append(x)
    for x in K:
        if time.time()-t0>sec: break
        c,y=lm(s.r2,x,s.sg,lo,hi,25,1.);O.append((c,flip,y.tolist()))
    return n,B[0][0],O
def seasons(s,x,thr=.002,y0=1950,y1=2150):
    m,R,L,o=s.allpass(x,T_(y0),T_(y1));d=s.dep(R,L,o);yr=Y(o[:,0]);out=[]
    for w in (o[:,2]<0,o[:,2]>=0):
        on=yr[w&(d>thr)]
        if not len(on): out.append([]);continue
        g=np.flatnonzero(np.diff(on)>max(2.5,3*s.P/365));out.append([(round(float(a),1),round(float(b),1)) for a,b in zip(np.r_[on[0],on[g+1]],np.r_[on[g],on[-1]])])
    return out
def summary(s,c,x):
    m,R,L=s.unpack(x);se=seasons(s,x);r=s.light(x,True)[0];pr=s.prior(x);return f'chi2 {c:.0f} (light {r@r:.0f}/{len(r)}, prior {pr@pr:.0f}) lean {lean(x):.0f} m {m[0]:.2f} {m[1]:.2f} {m[2]:.2f} L12 {np.exp(x[6]):.2f} e1 {np.hypot(x[9],x[10]):.3f} e3 {np.hypot(x[14],x[15]):.2f} | '+' || '.join(', '.join(f'{a}-{b}' for a,b in q if b>2010 and a<2060) for q in se)
if __name__=='__main__':
    from concurrent.futures import ProcessPoolExecutor
    row,sec,seed=sys.argv[1],float(sys.argv[2]),int(sys.argv[3]);F=f'{SOL}{row}.json';old=json.load(open(F)) if os.path.exists(F) else []
    with ProcessPoolExecutor(4) as p: Q=list(p.map(run,[(row,sec,seed+i,i%2,()) for i in range(4)]))
    O=sorted(old+[list(o) for q in Q for o in q[2]],key=lambda o:o[0]);U=[]
    for o in O:
        if o[0]<O[0][0]*1.5+300 and all(o[1]!=u[1] or abs(lean(o[2])-lean(u[2]))>4 or abs(abs(o[2][16])-abs(u[2][16]))>.1 for u in U): U.append(o)
    json.dump(U[:10],open(F,'w'));print(row,[q[0] for q in Q],'starts; r1',[round(q[1]) for q in Q],len(O))
    for c,f,x in U[:6]: print('  flip',f,summary(S(row,f),c,np.array(x)))
