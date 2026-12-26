"""R1013's second pair in K2 campaign 15 (87 days of 2017) against its TESS sector 91 clock: period, whether 0.68 or 1.36 d, and the light it takes.  Run from the repository root:  python3 reviews/duet-findings/k2/r1013.py"""
import os,sys,numpy as np
D=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,D);import extra as X,clocks as K
from scipy.optimize import least_squares
nm,t,f,m,s=X.clean('R1013')[0];k=~m&(f<1+4*s)&(f>.985);t,y=t[k],f[k];t0=1030.
def mod(p):
    P,T1,ph,d1,d2,w1,w2,c,a1,b1,a2,b2=p;x=lambda T:((t-T)/P+.5)%1*P-.5*P;h=2*np.pi*(t-T1)/P;return c-d1*K.trap(x(T1),w1,.1,.0204)-d2*K.trap(x(T1+ph*P),w2,.1,.0204)+a1*np.cos(h)+b1*np.sin(h)+a2*np.cos(2*h)+b2*np.sin(2*h)
best=None
for P in np.arange(1.3625,1.3680,.0002):
    ph=((t-t0)/P)%1;b=np.array([np.median(y[(np.abs((ph-q+.5)%1-.5)<.012)]) for q in np.arange(0,1,.01)]);T=t0+P*np.argmin(b)/100
    q=least_squares(lambda p:(y-mod(p))/s,[P,T,.5,.004,.003,.12,.12,1,0,0,0,0],x_scale=[1e-4,.01,.01,.001,.001,.02,.02,1e-4]+[1e-4]*4,loss='soft_l1',bounds=([1.36,0,.35,0,0,.03,.03,.9]+[-.01]*4,[1.37,2000,.65,.02,.02,.4,.4,1.1]+[.01]*4))
    if best is None or q.cost<best.cost: best=q
q=best;V=np.linalg.inv(q.jac.T@q.jac)*(2*q.cost/len(t));e=np.sqrt(np.diag(V))
for n,a,b in zip('P T1 phase2 depth1 depth2 width1_d width2_d'.split(),q.x,e): print('%-9s %.6f +- %.6f'%(n,a,b))
print('scatter %.0f ppm, %d points; the two depths differ by %.1f sigma'%(1e6*np.std(y-mod(q.x)),len(t),abs(q.x[3]-q.x[4])/np.hypot(e[3],e[4])))
