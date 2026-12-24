"""R1787 and R3024: two alike extra dips each, on the target, and the periods left for them.  Each dip gets a trapezoid on a quadratic baseline (unflagged QLP SAP flux, own eclipses out); a period (interval / n) is ruled out where covered light at a predicted time dims by under 0.3 of the dips' depth.
R1787's remaining periods are then tried on ZTF DR23 (r1787-ztf.csv, season by season on the median): the dips' shape fitted to the points on that clock, 1 being TESS's depth.
Run from the repository root:  python3 reviews/duet-findings/triples/extra-dips/alike.py > reviews/duet-findings/triples/extra-dips/alike-output.txt"""
import os,sys,numpy as np,pandas as pd
from scipy.optimize import least_squares
from astropy.io import fits
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,os.path.join(H,'..','..','second-eclipsers'));import search as S
E=S.ephem()
def light(tic,secs):
    D={}
    for s in secs:
        p=S.qlp.get(tic,s)
        if not p: continue
        d=fits.open(p)[1].data;t,f,q=d['TIME'],d['SAP_FLUX'],d['QUALITY'];k=np.isfinite(t)&np.isfinite(f)&((q&~4096)==0);D[s]=(t[k],f[k]/np.median(f[k]))
    return D
def trap(x,h,g): return np.clip((h-np.abs(x))/(h*g),0,1)
def run(r,secs,ev,h0,maxP=None):
    tic=int(S.C.tic[r]);D=light(tic,secs);P,T0,du,ps=E[tic];print(r,tic,'sectors',{s:(round(float(t[0]),1),round(float(t[-1]),1)) for s,(t,f) in D.items()});R=[]
    for s,c in ev:
        t,f=D[s];m=S.mask(t,P,T0,du,ps);k=(np.abs(t-c)<5*h0)&~m;t,f=t[k],f[k];x=t-c;sd=1.48*np.median(np.abs(np.diff(f)))/1.41
        def F(p): A=np.c_[np.ones_like(x),x,x*x]*(1-p[1]*trap(x-p[0],p[2],p[3]))[:,None];b,*_=np.linalg.lstsq(A,f,rcond=None);return (f-A@b)/sd
        q=least_squares(F,[0,.01,h0,.7],bounds=([-.2,.001,.3*h0,.05],[.2,.5,2.2*h0,1]),x_scale=[.01,.002,.02,.2]);e=np.sqrt(np.diag(np.linalg.pinv(q.jac.T@q.jac))*max(1,2*q.cost/len(x)));R.append((c+q.x[0],e[0],q.x[1],e[1],q.x[2],e[2],q.x[3]));print('  s%d BTJD %.4f +- %.4f depth %.1f +- %.1f ppt, %.2f +- %.2f h, ingress %.2f; chi2/n %.2f'%(s,c+q.x[0],e[0],1e3*q.x[1],1e3*e[1],48*q.x[2],48*e[2],q.x[3],2*q.cost/len(x)))
    dt=R[1][0]-R[0][0];h=np.mean([a[4] for a in R]);dep=np.mean([a[2] for a in R]);ok=[]
    for n in range(1,int(dt/2)):
        Pn=dt/n;bad=0;cov=0;wo=9
        for s,(t,f) in D.items():
            for m in range(int(np.ceil((t[0]-R[0][0])/Pn)),int(np.floor((t[-1]-R[0][0])/Pn))+1):
                c=R[0][0]+m*Pn
                if min(abs(c-R[0][0]),abs(c-R[1][0]))<.05: continue
                own=min(abs(((c-T0)/P+.5)%1-.5)*P,abs(((c-T0)/P-(ps if ps==ps else .5)+.5)%1-.5)*P)<(du if du==du else 5)/48+h
                i=np.abs(t-c)<.5*h;l=(t<c-1.1*h)&(t>c-2.6*h);u=(t>c+1.1*h)&(t<c+2.6*h)
                if own or i.sum()<.6*h/np.median(np.diff(t)) or l.sum()<4 or u.sum()<4: continue
                cov+=1;z=.5*(np.median(f[l])+np.median(f[u]))-np.mean(f[i]);wo=min(wo,z/dep);bad+=z<.3*dep
        if not bad: ok.append((round(float(Pn),3),n,cov,round(float(wo),2) if cov else None))
    print('  interval %.4f; periods TESS allows:'%dt,[o[0] for o in ok]);return D,R,ok
if __name__=='__main__':
    D,R,ok=run('R1787',[19,59,86],[(19,1819.6),(59,2913.34)],.06);z=pd.read_csv(os.path.join(H,'r1787-ztf.csv'));t,y=z.btjd.values,z.flux.values;P,T0,du,ps=E[int(S.C.tic['R1787'])];m=S.mask(t,P,T0,du,ps)|(np.abs(y)>.08);t,y=t[~m],y[~m];y=y-np.median(y);s=1.48*np.median(np.abs(y));h=np.mean([r[4] for r in R]);dep=np.mean([r[2] for r in R]);out=[];left=[]
    for p,*_ in ok:
        x=np.abs(((t-R[0][0])/p+.5)%1-.5)*p;w=trap(x,h,.7);W=(w**2).sum();a,e=(-(w*y).sum()/W/dep,s/np.sqrt(W)/dep) if W>0 else (np.nan,np.inf);(out if a+3*e<1 else left).append(p if e==np.inf else (p,round(float(a),2),round(float(e),2)))
    print('  ZTF,',len(t),'points: rules out at 3 sigma (period, size against TESS, error)',out,'\n  left',left)
    run('R3024',[16,56,57,83,84],[(56,2827.18),(83,3570.93)],.19)
