"""R8508 (TIC 132489308): two passages, 2019 and 2025, of the 3.004-d pair and its third star.  Plain picture on the sky: the two stars swing either side of their centre, whose phase the pair's own eclipses fix, while the centre slides past a uniform disc in a straight line; each star has one size and one share of the light.
python3 r8508.py > r8508-output.txt   (cubes, 1 min the first time; fit 40 s on four cores)   -> r8508.png"""
import os,sys;os.environ['OMP_NUM_THREADS']='1';sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))+'/../../edge-on/unseen');from common import *
from multiprocessing import Pool;from scipy.optimize import least_squares
B=os.path.dirname(os.path.abspath(__file__))+'/';TIC,RA,DE=132489308,148.73519739211076,-51.96255005569549;P,T0=3.004124,1589.13693
E=cubes([(TIC,s,RA,DE) for s in(9,10,36,37,63,89,90,99,111)],'three-triples.pkl');D=[]
for s,lo,hi in((9,1559.2,1565.2),(89,3718.,3723.)):
    t,y=(np.asarray(z,float) for z in E[(TIC,s)][:2]);g=np.isfinite(t*y)&(t>lo)&(t<hi);t,y=t[g],y[g]/np.percentile(y[g],90);b=np.round(t*48);u,i=np.unique(b,return_inverse=True);n=np.bincount(i);t,y=np.bincount(i,t)/n,np.bincount(i,y)/n;h=abs((t-T0+P/4)%(P/2)-P/4)<.07;D.append((t[~h],y[~h],np.full((~h).sum(),max(.0015,1.48*np.median(abs(np.diff(y)))/1.41))))
def over(d,r):
    """share of a star of size r covered by a disc of size 1 at distance d"""
    d=np.maximum(d,1e-6);o=np.zeros_like(d);o[d<=1-r]=1.;k=(d>abs(1-r))&(d<1+r);x=d[k];a=np.arccos(np.clip((x*x+r*r-1)/(2*x*r),-1,1));b=np.arccos(np.clip((x*x+1-r*r)/(2*x),-1,1));o[k]=(r*r*a+b-.5*np.sqrt(np.clip((-x+r+1)*(x+r-1)*(x-r+1)*(x+r+1),0,None)))/(np.pi*r*r);return o
def star(t,Tc,q):
    V,a1,a2,r1,r2,l1,l2,b=q;s=np.sin(2*np.pi*(t-T0)/P);x=V*(t-Tc);return l1*over(np.hypot(x+a1*s,b),r1),l2*over(np.hypot(x-a2*s,b),r2)
def res(p,full=False):
    o=[]
    for (t,y,e),Tc in zip(D,p[:2]):
        m=1-sum(star(t,Tc,p[2:]));A=np.c_[m,m*(t-t.mean())];c=np.linalg.lstsq(A/e[:,None],y/e,rcond=None)[0];o.append((t,y/(A@c/m),m,(y-A@c)/e))
    return o if full else np.concatenate([z[3] for z in o])
lo=[1560.5,3717.2,.5,.3,.3,.03,.03,.02,.02,0];hi=[1564.,3720.8,12,12,12,.9,.9,.2,.2,.98]
def go(p):
    try: r=least_squares(res,np.clip(p,np.array(lo)+1e-6,np.array(hi)-1e-6),bounds=(lo,hi),x_scale=[.1,.1,.5,.5,.5,.05,.05,.01,.01,.2],loss='soft_l1',max_nfev=120);return (res(r.x)**2).sum(),r.x,r.jac
    except Exception: return (1e9,p,None)
if __name__=='__main__':
    g=np.random.default_rng(4);J=[np.r_[g.uniform(1561.4,1562.9),g.uniform(3718.2,3719.8),g.uniform(1.5,6),g.uniform(1,5,2),g.uniform(.1,.4,2),.08,.08,g.uniform(0,.7)] for _ in range(160)]
    with Pool(4) as p: R=sorted(p.map(go,J,chunksize=4),key=lambda z:z[0])
    n=sum(len(d[0]) for d in D);flat=sum((((d[1]-np.median(d[1]))/d[2])**2).sum() for d in D);print(f'{n} half hours; no passage {flat:.0f}')
    for c,q,_ in R[:6]: print(f'chi2 {c:.0f}: middles {q[0]:.3f} {q[1]:.3f} ({(q[1]-q[0])/7:.3f} d a lap, seven laps), speed {q[2]:.2f} radii/d, swings {q[3]:.2f} {q[4]:.2f}, sizes {q[5]:.2f} {q[6]:.2f}, light {100*q[7]:.1f} {100*q[8]:.1f}%, off centre {q[9]:.2f}')
    c,q,J=R[0];C=np.linalg.inv(J.T@J)*c/(n-10);print('errors of the first: '+' '.join(f'{z:.3f}' for z in np.sqrt(np.diag(C))))
    from astropy.time import Time;L=(q[1]-q[0])/7;print('next middles: '+', '.join(Time(2457000+q[1]+k*L,format='jd').iso[:13]+'h' for k in(1,2,3,4)))
    import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
    F,x=plt.subplots(1,2,figsize=(12,4.6),sharey=True)
    for a,(t,y,m,r),Tc,nm in zip(x,res(q,True),q[:2],('March 2019','February 2025')):
        a.plot((t-Tc)*24,100*y,'o',ms=3.5,color='#8fb3dd');T=np.linspace(t[0],t[-1],900);u,v=star(T,Tc,q[2:]);a.plot((T-Tc)*24,100*(1-u-v),color='#eb6834',lw=1.6);a.set_title(f'R8508, {nm}',loc='left',fontsize=11);a.set_xlabel('hours from the middle');[a.spines[k].set_visible(False) for k in('top','right')]
        for w,l,c_,h in((u,'one star of the pair','#444',89.6),(v,'the other','#1baf7a',88.9)):
            j=w>.3*w.max();a.plot((T[j]-Tc)*24,np.full(j.sum(),h),'s',ms=3,color=c_,label=f'{l} out of sight')
    x[0].set_ylabel('light, %');x[1].legend(fontsize=9,frameon=False,loc='lower right');F.tight_layout();F.savefig(B+'r8508.png',dpi=110)
