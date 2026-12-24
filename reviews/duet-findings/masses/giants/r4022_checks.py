"""R4022 (TIC 390450232): how the light-curve masses move with the gravity darkening, the limb darkening and the baseline, and what a giant of ordinary mass costs (q fixed).
Run from the repository root:  python3 reviews/duet-findings/masses/giants/r4022_checks.py > reviews/duet-findings/masses/giants/r4022-checks-output.txt"""
import os,sys,json,pickle,numpy as np;H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H);sys.argv=sys.argv[:1];import lightcurve as L
from multiprocessing import Pool
from scipy.optimize import least_squares
T=390450232;r=L.s.loc[T];X=np.array(json.load(open(os.path.join(H,'lightcurve.json')))[str(T)]['light']['x'])
O=L.prep([(s,x,f.astype(float)) for t,s,x,f in pickle.load(open(os.path.expanduser('~/.cache/duet-qlp-binned.pkl'),'rb')) if t==T],r)
M0=L.model
def job(a):
    n,fix,u=a;L.model=lambda *p:M0(*p,*u);F=[i for i in range(8) if i not in fix];x=X.copy()
    for i,v in fix.items(): x[i]=v
    if 0 in fix:
        w=np.sin(np.pi*r.dur/24/r.P);x[1]=min((w-.055)/L.R.lobe(x[0]),.95);x[2]=88
    def g(z): p=x.copy();p[F]=z;return L.resid(p,O,r)
    z=least_squares(g,np.clip(x[F],np.array(L.LO)[F]+1e-4,np.array(L.HI)[F]-1e-4),bounds=(np.array(L.LO)[F],np.array(L.HI)[F]),x_scale=np.array(L.XS)[F],max_nfev=9,diff_step=3e-3);p=x.copy();p[F]=z.x;M1,M2=L.m12(r.f,p[0],p[2]);aa=215.03*((M1+M2)*(r.P/365.25)**2)**(1/3)
    return '%-34s chi2 %.0f  q %.2f fill %.2f i %.1f y %.2f  M1 %.2f M2 %.2f R1 %.1f R2 %.1f'%(n,2*z.cost,p[0],p[1],p[2],p[5],M1,M2,p[1]*L.R.lobe(p[0])*aa,p[3]*aa)
if __name__=='__main__':
    U=(.45,.15);J=[('as fitted',{},U),('gravity darkening 0.25',{5:.25},U),('gravity darkening 0.40',{5:.40},U),('limb darkening 0.35, 0.25',{},(.35,.25)),('limb darkening 0.60, 0.10',{},(.60,.10)),('no heating',{6:0},U)]+[('q %.1f'%q,{0:q},U) for q in(1.5,2.2,3.,4.,7.)]
    with Pool(4) as p:
        for o in p.imap(job,J): print(o,flush=True)
    f=r.f
    for m in(.3,.5,.8,1.2,1.6):
        from scipy.optimize import brentq
        M=brentq(lambda v:v**3/(m+v)**2-f,.1,30);a=215.03*((m+M)*(r.P/365.25)**2)**(1/3);r1=np.sin(np.pi*r.dur/24/r.P)-.06;print('edge-on giant of %.1f Msun: companion %.2f, the eclipse length asks for at least %.1f Rsun (Gaia %.1f), tide %.0f ppt'%(m,M,r1*a,r.RG,-1e3*L.R.amp(M/m,r1)[1]))
