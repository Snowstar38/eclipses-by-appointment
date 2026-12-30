"""The steady waves of vibrating stars as clocks for their wide orbits.  A star that moves away from us sends its beats late; with a hidden eclipsing pair for a partner that delay weighs the pair, and set against the path Gaia sees it tells the pair's light.
delays.csv.gz: for each of 82 vibrating host stars, each steady wave and each week or so of TESS light, the beat's delay (minutes; whole beats and one constant a wave are free) and its error.
python3 reviews/duet-findings/triples/beats/beats.py           the fits, the control on wrong dates, the pairs' masses -> orbits.csv, output.txt, beats.png (1 min)
python3 reviews/duet-findings/triples/beats/beats.py measure   makes delays.csv.gz again from TESS's light (QLP to sector 98, full-frame cubes of 99-111; 15 min, downloads 8 GB)"""
import os,sys;os.environ['OMP_NUM_THREADS']='1';D9=os.path.dirname(os.path.abspath(__file__))+'/';sys.path[:0]=[D9,D9+'../apsides']
import common as K,numpy as np,pandas as pd
from scipy.optimize import least_squares
from concurrent.futures import ProcessPoolExecutor
W=K.wide();AU=499.004784/60
def roemer(t,o,v,turn=0.):
    """distance away from us of the star whose orbit o is, in units of a sin i.  v: Gaia's P, date, e and omega moved by so many of their errors (omega and the date together, as they are tied on round orbits)"""
    e=np.clip(o.eccentricity+v[2]*max(o.eccentricity_error,.003),0,.93);dw=v[3]*max(o.arg_periastron_error,.3);w=np.radians(o.arg_periastron+dw);P=o.period+v[0]*max(o.period_error,1e-3);T=o.t_periastron_btjd+dw/360*o.period+v[1]*min(max(o.t_periastron_error,.1),max(.02,o.eccentricity)*max(o.t_periastron_error,.1)+.01*P)
    M=2*np.pi*((t-T)/P-turn);E=M+e*np.sin(M)
    for _ in range(40): E-=(E-e*np.sin(E)-M)/(1-e*np.cos(E))
    return ((np.cos(E)-e)*np.sin(w)+np.sqrt(1-e*e)*np.sin(E)*np.cos(w))*AU
def comb(d,f,x,s,q):
    w=1/np.hypot(s*f,.05)**2;z=np.exp(-2j*np.pi*(f*d+np.outer(q,x)))@w;j=abs(z).argmax();return q[j],np.angle(z[j]),w.sum()-abs(z[j])
def fit(t,B,turn=0.,orbit=True,J=None,keep=None):
    """B: this star's rows of delays.csv.gz.  Each wave has its own phase and its own small change of pitch; a sin i is common.  Returns -2 ln L up to a constant"""
    o=W.loc[t];B=B[B.groupby('wave').sector.transform('nunique')>1];fs=np.unique(B.wave);f=B.wave.to_numpy();g=[f==q for q in fs];x=B.btjd.to_numpy()-3000;d=B.delay_min.to_numpy()/1440;s=B.err_min.to_numpy()/1440;n=len(fs);am=1.25*(5*(o.period/365.25)**2)**(1/3);q=np.arange(-.02,.02,1/(8*np.ptp(x)));m=.02 if J is None else J;best=None
    tau=lambda v:roemer(x+3000,o,v,turn)/1440
    def part(p):
        z=tau(p[:4])*p[4];r=np.empty(len(x))
        for i,k in enumerate(g): h=(d[k]-z[k])*fs[i]+p[5+2*i]/2/np.pi+p[6+2*i]*x[k];r[k]=((h+.5)%1-.5)
        return r
    z0=tau(np.zeros(4));C=[]
    for a in (np.linspace(0,am,45) if orbit else [0.]):
        c=0;mo=[]
        for i,k in enumerate(g): u,ph,l=comb(d[k]-a*z0[k],fs[i],x[k],s[k],q);mo+=[ph,u];c+=l
        C.append((c,a,mo))
    C.sort(key=lambda z:z[0])
    for c,a,mo in C[:4]:
        m=.02 if J is None else J;p=np.r_[np.zeros(4),a,mo];fr=np.arange(len(p)) if orbit else np.arange(5,len(p));lo=np.r_[-np.full(4,4.),-1e-9,np.tile([-25,-.1],n)];hi=np.r_[np.full(4,4.),am,np.tile([25,.1],n)];xs=np.r_[np.ones(4),.1,np.tile([.1,1e-5],n)]
        for it in range(5 if J is None else 2):
            def res(v): y=p.copy();y[fr]=v;return np.r_[part(y)/np.hypot(s*f,m),y[:4]]
            r=least_squares(res,np.clip(p[fr],lo[fr]+1e-9,hi[fr]-1e-9),bounds=(lo[fr],hi[fr]),x_scale=xs[fr],loss='soft_l1',f_scale=2.5,max_nfev=30);p[fr]=r.x
            if J is None: m=float(np.clip(m*np.sqrt(np.clip((1.48*np.median(abs(part(p)/np.hypot(s*f,m))))**2,.3,4)),.003,.08))
        l=2*r.cost+2*np.log(np.hypot(s*f,m)).sum()
        if best is None or l<best[0]: V=np.linalg.pinv(r.jac.T@r.jac);best=(l,p.copy(),m,np.sqrt(V[4,4]) if orbit else 0.)
    l,p,m,e=best;return dict(l=l,p=p,jit=m,a=p[4],err=e,fs=fs,n=len(x),sectors=B.sector.nunique(),res=part(p),B=B)
def job(z):
    t,B=z
    try:
        B=B[B.groupby('wave').sector.transform('nunique')>1]
        if B.sector.nunique()<3 or not np.isfinite(W.arg_periastron[t]): return t,None
        R={u:fit(t,B,u) for u in(0.,.5)};u=min(R,key=lambda k:R[k]['l']);r=R[u];J=r['jit'];r['turn']=u;r['none']=fit(t,B,u,False,J)['l']-fit(t,B,u,True,J)['l'];r['other']=R[.5-u]['l']-r['l'];l0=fit(t,B,u,True,J)['l'];r['wrong']=min(fit(t,B,q,True,J)['l'] for q in(.25,.75))-l0
        r['each']=[fit(t,B[B.wave==f],u,True,J)['a'] if B[B.wave==f].sector.nunique()>=4 else np.nan for f in r['fs']];return t,r
    except (ValueError,np.linalg.LinAlgError): return t,None
if __name__=='__main__':
    if sys.argv[1:]==['measure']: import measure;measure.main();sys.exit()
    import weigh;weigh.main()
