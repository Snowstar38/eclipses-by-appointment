"""The second pairs on or bound to their catalogue star, on every QLP sector: periods, both eclipses' depths and phases (trapezoids on the folds), and, for R1997, eclipse times of both pairs sector by sector.
In a quadruple the two pairs' clocks swing in opposite senses.  Run from the repository root:  python3 reviews/duet-findings/second-eclipsers/quadruples.py > reviews/duet-findings/second-eclipsers/quadruples-output.txt"""
import os,sys,glob,numpy as np
from concurrent.futures import ThreadPoolExecutor
from scipy.optimize import least_squares
from astropy.io import fits
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H);import search as S,refine as R
E=S.ephem();trap=lambda x,c,w,g,d:-d*np.clip((w/2-np.abs(x-c))/np.maximum(g*w/2,1e-4),0,1)
from tess_stars2px import tess_stars2px_function_entry as X
def raw(tic,secs):
    for s in secs:
        for p in glob.glob(f'{S.qlp.CACHE}/{tic:016d}_{s}_*.fits'):
            d=fits.open(p)[1].data;k=d['QUALITY'];t=d['TIME'];f=d['SAP_FLUX'].astype(float);ok=np.isfinite(t)&np.isfinite(f)&((k&~4096)==0);yield s,t[ok],f[ok]/np.median(f[ok]);break
def series(rid,win=1.0,extra=None):
    tic=int(S.C.tic[rid]);sec=[int(s) for s in X(0,S.C.ra_deg[rid],S.C.dec_deg[rid])[3] if 0<s<=98]
    with ThreadPoolExecutor(12) as p: list(p.map(lambda s:S.qlp.get(tic,s),sec))
    out=[]
    for s,t,f in raw(tic,sec):
        if len(t)<300: continue
        m=S.mask(t,*E[tic]);use=~m
        if extra: P,T,h=extra;use&=np.abs(((t-T)/P+.5)%1-.5)*P>h;use&=np.abs(((t-T)/P)%1-.5)*P>h
        y=(f/S.rmed(t,f,use,win)-1)*1e3;g=np.diff(t)>.3;ed=np.zeros(len(t),bool)
        for e in np.r_[t[0],t[1:][g],t[:-1][g],t[-1]]: ed|=np.abs(t-e)<.12
        ok=np.isfinite(y)&~ed;y=y[ok];sd=1.4826*np.median(np.abs(y-np.median(y)));k=(y<5*sd)&(y>-400);out.append((s,t[ok][k],y[k],m[ok][k],sd))
    return tic,out
def pair(rid,P2,T2,h,win=1.0):
    tic,D=series(rid,win,(P2,T2,h));t=np.concatenate([d[1][~d[3]] for d in D]);y=np.concatenate([d[2][~d[3]] for d in D]);w=np.concatenate([np.full((~d[3]).sum(),1/d[4]) for d in D]);sp=np.ptp(t)
    def model(p,t): x=((t-p[1])/p[0]+.5)%1-.5;x2=((t-p[1])/p[0]-p[6]+.5)%1-.5;return p[5]+trap(x*p[0],0,p[2],p[3],p[4])+trap(x2*p[0],0,p[7],p[3],p[8])
    best=None
    for dP in np.arange(-3,3.01,.5)*.25*h*P2/sp:
        q=least_squares(lambda p:np.clip((model(p,t)-y)*w,-4,4),[P2+dP,T2,1.3*h,.6,-np.percentile(y,.5),0,.5,1.3*h,-np.percentile(y,.5)/2],bounds=([P2*.99,T2-h,.3*h,.02,0,-5,.3,.3*h,0],[P2*1.01,T2+h,4*h,1,400,5,.7,4*h,400]),x_scale=[1e-4,.01,.02,.1,1,.1,.01,.02,1],max_nfev=60)
        if best is None or q.cost<best.cost: best=q
    p=best.x;e=np.sqrt(np.diag(np.linalg.pinv(best.jac.T@best.jac))*max(1,2*best.cost/len(t)));null=(np.clip((np.median(y)-y)*w,-4,4)**2).sum()-2*best.cost
    print(f'{rid} (TIC {tic}; own P {E[tic][0]:.5f}): sectors {" ".join(str(d[0]) for d in D)}; second pair P {p[0]:.6f} +- {e[0]:.6f} d, T0 {p[1]:.4f} +- {e[1]:.4f}, depths {p[4]:.2f} +- {e[4]:.2f} and {p[8]:.2f} +- {e[8]:.2f} ppt, second at phase {p[6]:.4f} +- {e[6]:.4f}, lengths {24*p[2]:.2f} and {24*p[7]:.2f} h; dchi2 {null:.0f}',flush=True);return p,D
def times(D,P,T0,w,d,g,keep):
    for s,t,y,m,sd in D:
        for n in range(int(np.floor((t[0]-T0)/P)),int(np.ceil((t[-1]-T0)/P))+1):
            c=T0+n*P;i=np.abs(t-c)<1.3*w+.1
            if i.sum()<.6*2*(1.3*w+.1)/np.median(np.diff(t)) or (np.abs(t[i]-c)<w/2).sum()<4: continue
            q=least_squares(lambda p:(p[1]+p[2]*(t[i]-c)+trap(t[i],c+p[0],w,g,p[3])-y[i])/sd,[0,0,0,d],loss='soft_l1');C=np.linalg.pinv(q.jac.T@q.jac)
            if q.x[3]>.5*d: yield s,n,1440*q.x[0],1440*np.sqrt(C[0,0]),q.x[3]
if __name__=='__main__':
    P={}
    for a in(('R1997',11.78239,2035.9063,.12),('R2872',.557554,1625.6846,.035),('R1013',1.364983,3776.2596,.06),('R1914',1.944886,2391.3573,.07),('R2354',1.429795,2825.3123,.05,.4)):
        P[a[0]]=pair(*a)
    p,D=P['R1997'];tic=int(S.C.tic['R1997']);own=E[tic]
    _,D1=series('R1997',1.0,(p[0],p[1],.2));print("\nR1997, eclipse times against each pair's own line (min)")
    for nm,(PP,T,w,d,g) in {'8.593-d pair, primary':(own[0],own[1],.16,42,.6),'8.593-d pair, second':(own[0],own[1]+own[0]*(own[3] if own[3]==own[3] else .5),.16,9,.6),'11.782-d pair, primary':(p[0],p[1],p[2],p[4],p[3]),'11.782-d pair, second':(p[0],p[1]+p[0]*p[6],p[7],p[8],p[3])}.items():
        r=list(times(D1,PP,T,w,d,g,0));print('  '+nm+': '+'; '.join(f's{s} n{n} {o:+.1f} +- {e:.1f} ({dd:.1f} ppt)' for s,n,o,e,dd in r))
