"""which way round does the third star go?  Eclipse times alone, three stars under gravity on Gaia's wide orbit, the third star started with the pair's motion and against it"""
from stars import *;import time
from concurrent.futures import ProcessPoolExecutor
T=times();HO,HB=hosts();WO=wide()
def data(t):
    g=T[(T.tic==t)&(T.err_d<.012)];q=[g[(g.second==i)&(g.depth>0)] for i in(0,1)];return [u[(u.depth>.35*u.depth.median())&(u.depth<2.8*u.depth.median())] for u in q]
class Star:
    def __init__(s,t,flip,M12=1.8,ln_q=(math.log(.5),.45)):
        s.t=t;s.flip=flip;z=WO.loc[t];s.P1=HO.period_days[t] if t in HO.index else HB.P[t];inc=z.inclination==z.inclination;s.w=dict(P=(z.period,z.period_error),Tp=(z.t_periastron_btjd,z.t_periastron_error),e=(z.eccentricity,max(z.eccentricity_error,.003)),w=(z.arg_periastron,z.arg_periastron_error),i=(z.inclination if inc else 90.,z.inclination_error if inc else 25.))
        s.q=data(t);s.M12=M12;s.lq=ln_q;tt=np.concatenate([u.btjd for u in s.q]);s.tm,s.tM=tt.min()-8-s.P1,tt.max()+8+s.P1;s.T0=(s.tm+s.tM)/2;s.gr=rate_gr(s.P1,M12,.05)
    def path(s,p):
        P1,T1,ec,es,dO,lq=p[:6];w=s.w;P3,Tp,e3,w3,i3=[w[k][0]+p[6+j]*w[k][1] for j,k in enumerate(('P','Tp','e','w','i'))];e3=min(max(e3,0),.93);M=s.M12;m3=math.exp(lq)*M;A.T0R=s.T0;h=P1/18
        W=math.radians(w3+s.flip);nu=1.5*math.pi-W;E=2*math.atan2(math.sqrt(1-e3)*math.sin(nu/2),math.sqrt(1+e3)*math.cos(nu/2));Tc=Tp+(E-e3*math.sin(E))*P3/2/math.pi;Tc+=P3*round((s.T0-Tc)/P3);T_=T1+P1*round((s.T0-T1)/P1)
        x,v,m=A.state(np.array([P1,T_,-ec,-es,89.5,P3,Tc,e3*math.cos(W),e3*math.sin(W),i3,dO,m3,M*.52,M*.48]),False);e2=ec*ec+es*es;a=(G*M*(P1/2/math.pi)**2)**(1/3);B=s.gr/365.25*P1/2/math.pi/(2.5*(1+1.5*e2)/(1-e2)**5)*a**5
        n1=int((s.tM-s.T0)/h)+3;n0=int((s.T0-s.tm)/h)+3;f=track(x,v,m,h,n1,B);b=track(x,v,m,-h,n0,B);return np.concatenate([b[0][:0:-1],f[0]]),np.concatenate([b[1][:0:-1],f[1]]),s.T0-h*n0,h
    def lean(s,p): i3=math.radians(s.w['i'][0]+p[10]*s.w['i'][1]);i=math.radians(89.5);return math.degrees(math.acos(max(-1,min(1,math.cos(i)*math.cos(i3)+math.sin(i)*math.sin(i3)*math.cos(math.radians(p[4]))))))
    def res(s,p):
        n=len(s.q[0])+len(s.q[1])+9
        if not np.isfinite(p).all() or np.hypot(p[2],p[3])>.75 or abs(p[5])>4: return np.full(n,30.)
        X,V,t0,h=s.path(p);r=[]
        for u,k in zip(s.q,(0,1)):
            if not len(u): continue
            c=conj(X,V,t0,h,k);tt=u.btjd.to_numpy()
            if len(c)<5: return np.full(n,30.)
            j=np.clip(np.searchsorted(c,tt),1,len(c)-1);b=np.where(abs(c[j]-tt)<abs(c[j-1]-tt),c[j],c[j-1]);z=(tt-b)/np.hypot(u.err_d.to_numpy(),1/1440);r.append(np.arcsinh(z/4)*4)
        return np.nan_to_num(np.r_[r[0],r[1] if len(r)>1 else [],p[6:11],(p[5]-s.lq[0])/s.lq[1],p[3]/.2,0,0],nan=30.)
def ec0(s):
    a,b=s.q;P=s.P1
    if not len(b): return 0.
    d=[((x-a.btjd.iloc[abs(a.btjd-x).to_numpy().argmin()])/P)%1 for x in b.btjd];return float(np.clip(np.pi/2*(np.median(d)-.5),-.6,.6))
def job(a):
    t,flip,dO,es=a[:4];g=np.random.default_rng(a[4]) if len(a)>4 else None
    try:
        s=Star(t,flip);u=s.q[0];mid=u.btjd.iloc[abs(u.btjd-s.T0).to_numpy().argmin()];p=np.r_[s.P1,mid,ec0(s),es,dO,s.lq[0],np.zeros(5)]
        if g is not None: p[5]+=.6*g.normal();p[6:11]=.7*g.normal(size=5)
        xs=np.array([1e-4,1e-3,2e-3,.02,6,.1,1,1,1,1,1])
        for _ in range(4):   # the third star makes the pair's mean period differ from the one it starts with
            X,V,t0,h=s.path(p);c=conj(X,V,t0,h,0);tt=u.btjd.to_numpy()
            if len(c)<9: break
            Pm=np.polyfit(np.arange(len(c)),c,1)[0];p[0]*=s.P1/Pm;X,V,t0,h=s.path(p);c=conj(X,V,t0,h,0);d=tt-c[np.clip(np.searchsorted(c,tt),0,len(c)-1)];d-=np.round(d/s.P1)*s.P1;z=np.exp(2j*np.pi*d/s.P1).mean();p[1]+=np.angle(z)/2/np.pi*s.P1
        for fr,n in (([0,1,2],10),([0,1,2,3,5],8),(list(range(11)),14)):
            def f(v): z=p.copy();z[fr]=v;return s.res(z)
            r=least_squares(f,p[fr],x_scale=xs[fr],max_nfev=n);p[fr]=r.x
        return dict(tic=t,flip=flip,start=dO,es0=es,chi2=2*r.cost,lean=s.lean(p),n=len(s.q[0])+len(s.q[1]),ns=len(s.q[1]),q=math.exp(p[5]),ec=p[2],es=p[3],dO=p[4]%360,pri=float((p[6:11]**2).sum()),p=p)
    except Exception as x: return dict(tic=t,flip=flip,start=dO,es0=es,chi2=1e9,err=str(x)[:60])
if __name__=='__main__':
    ids=[int(x) for x in sys.argv[2].split(',')];dense=len(sys.argv)>4;fl=dict(zip(ids,map(int,sys.argv[4].split(',')))) if dense else {};J=[(t,f,d,e) for t in ids for f in((fl[t],) if dense else (0,180)) for d in(range(0,360,30) if dense else (0,30,-30,180,150,210)) for e in((-.08,.08) if dense else (.03,))];a0=time.time()
    if len(sys.argv)>5: g=np.random.default_rng(5);J=[(t,int(g.choice([0,180])),float(o+g.uniform(-50,50)),float(g.normal()*.06),i) for t in ids for o in(0,180) for i in range(int(sys.argv[5]))]
    with ProcessPoolExecutor(int(sys.argv[3])) as ex: R=pd.DataFrame(list(ex.map(job,J)))
    R.to_pickle(sys.argv[1]);print(round(time.time()-a0),'s')
    for t,g in R[R.chi2<1e8].groupby('tic'):
        w=g[g.lean<90].chi2.min();b=g[g.lean>=90].chi2.min();r=g.loc[g.chi2.idxmin()];print(t,'n %d (%d second)'%(r.n,r.ns),'with %.0f against %.0f'%(w,b),'flip %d lean %.0f q %.2f es %.3f priors %.1f'%(r.flip,r.lean,r.q,r.es,r.pri),flush=True)
