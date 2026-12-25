"""R999 (TIC 372913432) in NGC 2516: the published double-lined orbit of star 147-012265 (Lipartito et al. 2021, arXiv 2110.01815, table 3) with TESS's eclipses.
Two limb-darkened spheres on the published orbit; free: R1, R2, sin i's angle, companion's share of the TESS light, one contamination factor per sector.
Run:  python3 r999_fit.py   (TESS 2-min light curves from the public bucket, cached in ~/.cache/duet-spoc)"""
import os,sys,numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import spoc
from scipy.optimize import least_squares
TIC=372913432;P=13.478167;T0=3018.16777
E,EE=.6143,.0028;W,WE=5.0877,.0070;K1,K1E=61.18,.25;K2,K2E=84.33,.35      # e, omega (rad) of the brighter star, km/s
CROWD={31:.2558,34:.4589,35:.6508,36:.4819,37:.6051}                        # CROWDSAP of each file
def sini_masses(e=E,k1=K1,k2=K2):
    c=1.036149e-7*(1-e*e)**1.5*(k1+k2)**2*P;return c*k2,c*k1,0.0197656*(k1+k2)*P*np.sqrt(1-e*e)
def kepler(M,e):
    x=M+e*np.sin(M)
    for _ in range(40): x=x-(x-e*np.sin(x)-M)/(1-e*np.cos(x))
    return x
def conj(e,w,which):      # true anomaly at which star `which` is behind
    return (np.pi/2 if which==1 else 1.5*np.pi)-w
def track(x,a,e,w,ci,which):     # x: days from conjunction; projected separation in a's unit
    f0=conj(e,w,which);E0=2*np.arctan(np.sqrt((1-e)/(1+e))*np.tan(f0/2));M0=E0-e*np.sin(E0)
    EA=kepler(M0+2*np.pi*x/P,e);f=2*np.arctan2(np.sqrt(1+e)*np.sin(EA/2),np.sqrt(1-e)*np.cos(EA/2))
    r=a*(1-e*np.cos(EA));s=np.sin(f+w);return r*np.sqrt(np.clip(1-(1-ci*ci)*s*s,0,None))
G=(np.arange(60)+.5)/60;MU=np.sqrt(1-G**2)
def lost(d,Rb,Rf,u1,u2):          # share of the back star's light hidden by a disc of radius Rf at distance d
    I=(1-u1*(1-MU)-u2*(1-MU)**2)*G;r=G*Rb;d=np.maximum(np.abs(d),1e-9)[:,None]
    c=(d*d+r*r-Rf*Rf)/(2*d*r);return (np.arccos(np.clip(c,-1,1))/np.pi*I).sum(1)/I.sum()
def data():
    D=[]
    for s,k,t,f,p,q in spoc.allsec(TIC,sorted(CROWD)):
        m=np.isfinite(f)&(q==0);t=t[m];f=f[m]/np.nanmedian(f[m]);n=np.round((t-T0)/P)
        for c in np.unique(n):
            x=t-T0-c*P;w=np.abs(x)<.22;o=w&(np.abs(x)>.075)
            if (x[o]<0).sum()<30 or (x[o]>0).sum()<30: continue
            y=f[w]/np.polyval(np.polyfit(x[o],f[o],2),x[w])-1;X=x[w];b=np.floor(X/(1/144.)).astype(int)
            sd=1.4826*np.median(np.abs(y[np.abs(X)>.075]-np.median(y[np.abs(X)>.075])));u=np.unique(b)
            D+=[(s,c,X[b==j].mean(),y[b==j].mean(),max(sd/np.sqrt((b==j).sum()),4e-4)) for j in u if (b==j).sum()>=3]
    return np.array(D)
def model(p,D,which,secs,cyc):
    R1,R2,ci,f2,dt,e,w,K=p[:8];cr=p[8:];a=0.0197656*K*P*np.sqrt(1-e*e)/np.sqrt(1-ci*ci)
    d=track(D[:,2]-dt,a,e,w,ci,which)
    L=(1-f2)*lost(d,R1,R2,.27,.25) if which==1 else f2*lost(d,R2,R1,.36,.22)
    return -L*np.array([cr[secs.index(s)] for s in D[:,0]])
def fit(D,which,rprior=None):
    secs=sorted(set(D[:,0]));best=None
    def res(p):
        r=[(D[:,3]-model(p,D,which,secs,None))/D[:,4],[(p[5]-E)/EE,(p[6]-W)/WE,(p[7]-K1-K2)/.45,(p[3]-.24)/.04]]
        r+=[[(np.log(p[8+i]/CROWD[int(s)]))/.10 for i,s in enumerate(secs)]]
        if rprior: r+=[[(p[0]-rprior[0])/rprior[1],(p[1]-rprior[2])/rprior[3]]]
        return np.concatenate(r)
    lo=[.5,.4,0,.05,-.02,.55,W-.1,140]+[.05]*len(secs);hi=[2.,1.5,.25,.5,.02,.68,W+.1,150]+[1.3]*len(secs)
    for r1 in (.95,1.1):
        for ci in (.04,.08,.11,.13):
            q=least_squares(res,[r1,.75,ci,.234,0,E,W,K1+K2]+[CROWD[int(s)] for s in secs],bounds=(lo,hi),x_scale=[.1,.1,.01,.02,.002,.003,.007,.5]+[.1]*len(secs))
            if best is None or q.cost<best.cost: best=q
    return best,secs
if __name__=='__main__':
    m1,m2,asi=sini_masses();print('published orbit: M1 sin3i %.3f  M2 sin3i %.3f  a sin i %.2f Rsun'%(m1,m2,asi))
    for wh in (1,2):
        f=conj(E,W,wh);r=asi*(1-E*E)/(1+E*np.cos(f));print('star %d behind at true anomaly %.0f deg, separation %.1f Rsun'%(wh,np.degrees(f)%360,r))
    D=data();print(len(D),'10-min points,',len(set(map(tuple,D[:,:2]))),'eclipses')
    for wh in (2,1):
        for pr in (None,(1.19,.03,.79,.03)):
            q,secs=fit(D,wh,pr);p=q.x;C=np.linalg.pinv(q.jac.T@q.jac);er=np.sqrt(np.diag(C));chi=(((D[:,3]-model(p,D,wh,secs,None))/D[:,4])**2).sum()
            ss=np.sqrt(C[0,0]+C[1,1]+2*C[0,1]);s3=(1-p[2]**2)**1.5;M1,M2,_=sini_masses(p[5],p[7]*K1/(K1+K2),p[7]*K2/(K1+K2))
            print('star %d eclipsed, radius prior %s: chi2 %.0f total %.0f | R1 %.3f+-%.3f R2 %.3f+-%.3f i %.2f+-%.2f f2 %.3f+-%.3f e %.4f w %.1f | M1 %.3f M2 %.3f | R1+R2 %.3f+-%.3f | light on target/CROWDSAP %s'%(wh,pr,chi,2*q.cost,p[0],er[0],p[1],er[1],np.degrees(np.arccos(p[2])),np.degrees(er[2]),p[3],er[3],p[5],np.degrees(p[6]),M1/s3,M2/s3,p[0]+p[1],ss,' '.join('%.2f'%(p[8+i]/CROWD[int(s)]) for i,s in enumerate(secs))))
