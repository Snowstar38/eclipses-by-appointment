"""Pair clock and Gaia's velocities fitted together: pair period, start, weight ratio giant/pair, with Gaia's orbit free inside its errors.  python3 fit3.py store.pkl sel.csv out.csv   (sel: row,P = period used for the clock)"""
import sys,pickle;A=sys.argv
import clock2 as K,inner as I,numpy as np,pandas as pd
from multiprocessing import Pool
def pieces(S,P):
    Q=[];sec=[]
    for s,T,y in S:
        n=(3 if P<1.5 else 2) if (T[-1]-T[0])>20 and P<4 else 1
        for m in np.array_split(np.arange(len(T)),n):
            if len(m)>150 or (len(m)>100 and n>1): Q.append((T[m],y[m]));sec.append(s)
    return Q,np.array(sec)
def z(t,p):   # p: P, ecosw, esinw, lam, K1 ; lam mean longitude at J2017.5
    P,ec,es,lam,k1=p;e=min(np.hypot(ec,es),.97);w=np.arctan2(es,ec);M=2*np.pi*(t-936.875)/P+lam-w;E=M+0.
    for _ in range(50): E=E-(E-e*np.sin(E)-M)/(1-e*np.cos(E))
    nu=2*np.arctan2(np.sqrt(1+e)*np.sin(E/2),np.sqrt(1-e)*np.cos(E/2));a=k1*P*86400*np.sqrt(1-e*e)/2/np.pi/299792.458/86400;return a*(1-e*e)/(1+e*np.cos(nu))*np.sin(nu+w)
def fit(a):
    r,S,P=a;o=K.q.loc[r];Q,sec=pieces(S,P);nh=min(10,max(3,int(P*16)));d,e=K.shifts(Q,P,nh);tm=np.array([x[0].mean() for x in Q]);g=e<.08*P;d,e,tm,sec=d[g],e[g],tm[g],sec[g]
    w0=np.radians(o.arg_periastron);e0=o.eccentricity;lam=w0-2*np.pi*o.t_periastron/o.period
    sK=max(o.ek,.003);p0=np.array([o.period,e0*np.cos(w0),e0*np.sin(w0),lam,o.k1]);sp=np.array([max(o.period_error,1e-3*o.period*sK*10),max(o.eccentricity_error,.005),max(o.eccentricity_error,.005),max(1.5*sK,.01),o.k1_error])*1.3
    zz=z(tm,p0);best=None;tr=tm-tm.mean();span=np.ptp(tm);dP=np.arange(-.06*P*P/27,.06*P*P/27,.04*P/span) if P<1 else np.arange(-.2*P/27,.2*P/27,.04*P/span)
    w=1/np.hypot(e,.0003)**2
    for k in np.arange(0,3.01,.05):
        u=(d+k*zz)[None]-dP[:,None]*tr[None]/P;c=np.exp(2j*np.pi*u/P);m=(c*w).sum(1);x=np.angle(c*np.conj(m/abs(m))[:,None])*P/2/np.pi
        sw,sx,sxx=w.sum(),(w*tr).sum(),(w*tr*tr).sum();sy=(w*x).sum(1);sxy=(w*tr*x).sum(1);D=sw*sxx-sx**2;b=(sw*sxy-sx*sy)/D;a0=(sxx*sy-sx*sxy)/D;v=np.minimum((x-a0[:,None]-b[:,None]*tr)**2*w,60).sum(1);j=int(v.argmin())
        if best is None or v[j]<best[0]: best=(v[j],k,P+dP[j]+b[j]*P,x[j]-k*zz-0*tr,dP[j],np.angle(m[j])*P/2/np.pi)
    _,k,P1,_,dp,a0=best
    # unwrap times: y = lag against period P1
    u=d+k*zz-dp*tr/P-a0;y=(u+P/2)%P-P/2-k*zz+dp*tr/P      # lag against P, cycles settled
    def res(x,j):
        pp=p0+x[3:]*sp;return np.r_[(y-x[0]-x[1]*tr/P+x[2]*z(tm,pp))/np.hypot(e,j),x[3:]]
    jit=.0003;x=np.r_[a0,P1-P,k,np.zeros(5)]
    for rep in range(4):
        for it in range(15):
            r0=res(x,jit);J=np.empty((len(r0),8));h=np.array([1e-5,1e-8,1e-3]+[1e-2]*5)
            for i in range(8): xx=x.copy();xx[i]+=h[i];J[:,i]=(res(xx,jit)-r0)/h[i]
            s=np.linalg.lstsq(J,-r0,rcond=None)[0];l=1.
            while (res(x+l*s,jit)**2).sum()>(r0**2).sum() and l>.02: l/=2
            x=x+l*s
            if abs(l*s[2])<1e-4: break
        r1=res(x,jit)[:len(y)];nu=max(len(y)-4,1);ch=(r1**2).sum()
        if ch/nu>1.05: jit=min(np.sqrt(jit**2+np.median(e)**2*0+(ch/nu-1)*np.median(np.hypot(e,jit)**2)),.02)
        else: break
    C=np.linalg.inv(J.T@J);pp=p0+x[3:]*sp;k=x[2];f=lambda p:1.0361e-7*p[4]**3*p[0]*(1-p[1]**2-p[2]**2)**1.5
    rng=np.random.default_rng(0);X=rng.multivariate_normal(x,C,4000);F=np.array([f(p0+v[3:]*sp) for v in X]);Mp=F*(1+X[:,2])**2;Mg=Mp*X[:,2]
    x0=np.r_[x[:2],0,x[3:]]
    # chi2 with no swing, same jitter
    Ax=np.c_[np.ones(len(y)),tr/P];ws=1/np.hypot(e,jit);q=np.linalg.lstsq(Ax*ws[:,None],y*ws,rcond=None)[0];c0=(((y-Ax@q)*ws)**2).sum();rs=res(x,jit)
    out=dict(row=r,pair_d=round(P+x[1],7),n=len(y),sectors=len(set(sec)),k=k,k_err=np.sqrt(C[2,2]),pair_msun=f(pp)*(1+k)**2,pair_err=Mp.std(),giant_msun=f(pp)*(1+k)**2*k,giant_err=Mg.std(),chi2=(rs**2).sum(),chi2_flat=c0,jit_min=jit*1440,swing_min=np.ptp(k*z(np.linspace(0,pp[0],300)+936,pp))*1440,P_fit=pp[0],pull=np.abs(x[3:]).max())
    return out,pd.DataFrame(dict(row=r,sector=sec,btjd=tm,lag_min=(y-x[0]-x[1]*tr/P)*1440,err_min=np.hypot(e,jit)*1440,path_min=-k*z(tm,pp)*1440,phase=((tm-936.875)/pp[0])%1))
if __name__=='__main__':
    S=pickle.load(open(A[1],'rb'));d=pd.read_csv(A[2])
    def ok(a):
        return a
    J=[(r,S[r],P) for r,P in zip(d.row,d.P) if r in S]
    with Pool(4) as p: O=p.map(fit,J,chunksize=1)
    pd.DataFrame([o[0] for o in O]).to_csv(A[3],index=False);pd.concat([o[1] for o in O]).round(4).to_csv(A[3].replace('.csv','-times.csv'),index=False);print(len(O))
