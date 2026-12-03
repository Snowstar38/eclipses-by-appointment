"""Gaia DR4's epoch velocities of R1188, R1238 and R1382 against their circular light-travel orbits from the 10-20 ppt
timing sweep. Times: sector means of timing/etv-sweep-band10-sectors.csv; circular light travel fitted on a period
grid (linear trend and secondary offset free). Velocities: triples/dr4-epoch-rv/<id>.csv, valid rows,
BTJD = obs_time_rv - 1802.5; the pair's own orbit as a free sinusoid at the eclipse period, plus a constant, plus the
systemic velocity c d(delay)/dt that each timing orbit predicts, fixed ('chi2 fixed') or scaled ('scale').
A jitter brings the constant-gamma fit to reduced chi2 1. Needs numpy, pandas, scipy. Run from the repository root;
prints what is kept in triples/band10-dr4-rv-output.txt."""
import numpy as np, pandas as pd
from scipy.optimize import least_squares
D='reviews/duet-findings/'
sec=pd.read_csv(D+'timing/etv-sweep-band10-sectors.csv'); sw=pd.read_csv(D+'timing/etv-sweep-band10.csv').set_index('review_id')
C_KMS=299792.458
def circ(t,P,oc,s,isec):
    w=2*np.pi/P; A=np.vstack([np.ones_like(t),t-2500,isec,np.sin(w*t),np.cos(w*t)]).T/s[:,None]
    c,*_=np.linalg.lstsq(A,oc/s,rcond=None); return np.sum((oc/s-A@c)**2),c
for rid in ['R1188','R1238','R1382']:
    a=sec[sec.review_id==rid]; t=a.btjd.values; oc=a.oc_min.values; s=a.err_min.values; isec=(a.kind=='sec').values.astype(float)
    Ps=np.arange(800,12000,5.); x2=np.array([circ(t,P,oc,s,isec)[0] for P in Ps]); k=np.argmin(x2); Pb=Ps[k]
    ok=Ps[x2<x2[k]+9]
    rv=pd.read_csv(D+'triples/dr4-epoch-rv/%s.csv'%rid); rv=rv[rv.rv_validity_flag==True]
    T=rv.obs_time_rv.values-1802.5; v=rv.radial_velocity.values; e=rv.radial_velocity_error.values
    Pin=sw.loc[rid,'P_fit']; ph=2*np.pi*T/Pin
    def vgam(P):
        _,c=circ(t,P,oc,s,isec); w=2*np.pi/P
        # delay (min) = c3 sin + c4 cos; v = c * d(delay)/dt
        return (c[3]*w*np.cos(w*T)-c[4]*w*np.sin(w*T))*60/86400*C_KMS, np.hypot(c[3],c[4])
    def fit(extra,jit):
        A=np.vstack([np.ones_like(T),np.sin(ph),np.cos(ph)]+extra).T; W=1/np.hypot(e,jit)
        c,*_=np.linalg.lstsq(A*W[:,None],v*W,rcond=None); return np.sum(((v-A@c)*W)**2),c
    x0,c0=fit([],0); dof=len(T)-3
    jit=0.
    if x0>dof:
        from scipy.optimize import brentq; jit=brentq(lambda j:fit([],j)[0]-dof,0,50)
    print('%s: %d valid epoch RVs BTJD %.0f-%.0f; inner %.4f-d sinusoid K %.1f km/s; constant gamma chi2 %.1f for %d (raw), jitter %.2f'%(rid,len(T),T.min(),T.max(),Pin,np.hypot(c0[1],c0[2]),x0,dof,jit))
    xq,cq=fit([(T-800)/365.25,((T-800)/365.25)**2],jit); xl,cl=fit([(T-800)/365.25],jit); xc,_=fit([],jit)
    print('   with jitter: const %.1f, slope %.1f (%.2f km/s/yr), quadratic %.1f'%(xc,xl,cl[3],xq))
    print('   timing: best circular light-travel orbit %.0f d (chi2 %.1f), %.0f-%.0f d within delta chi2 9'%(Pb,x2[k],ok.min(),ok.max()))
    for P in sorted(set([Pb]+list(np.round(np.quantile(ok,[0.05,0.25,0.5]),-1)))):
        g,A=vgam(P); xf,_=fit([],jit); 
        W=1/np.hypot(e,jit); A_=np.vstack([np.ones_like(T),np.sin(ph),np.cos(ph)]).T
        cc,*_=np.linalg.lstsq(A_*W[:,None],(v-g)*W,rcond=None); xfix=np.sum(((v-g-A_@cc)*W)**2)
        xs,cs=fit([g],jit); 
        Ws=np.sqrt(np.linalg.inv((np.vstack([np.ones_like(T),np.sin(ph),np.cos(ph),g]).T*W[:,None]).T@(np.vstack([np.ones_like(T),np.sin(ph),np.cos(ph),g]).T*W[:,None]))[3,3])
        print('   P_out %5.0f d (timing chi2 %.1f, delay amp %.1f min): predicted gamma swing +-%.1f km/s over the Gaia epochs %.1f; chi2 fixed %.1f, scale %.2f +- %.2f (chi2 %.1f)'%(P,circ(t,P,oc,s,isec)[0],A,np.max(np.abs(vgam(P)[0])) if False else (2*np.pi/P*A*60/86400*C_KMS),np.ptp(g)/2,xfix,cs[3],Ws,xs))
