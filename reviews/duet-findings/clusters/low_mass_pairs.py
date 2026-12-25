"""Two new low-mass eclipsing pairs with a cluster's age, from QLP light: TIC 456941299 (Hyades) and TIC 458123688 (UPK 640); and TIC 157459952 (UBC 7) from the 2-min search.
Both eclipses fitted together with two limb-darkened spheres; the radius ratio is held on a grid; free: (R1+R2)/a, closest approach, companion's light share, e cos w, e sin w.
Run:  python3 low_mass_pairs.py"""
import os,sys,pickle,numpy as np
H=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[H,os.path.join(H,'..','long-orbits')];import qlp,r999_fit as F
from scipy.optimize import least_squares
from multiprocessing import Pool
S={456941299:dict(P=13.884435,T0=3251.97338,ph=.5357,cont=.05,W=.13,name='Hyades, 790 Myr'),458123688:dict(P=4.2703788,T0=3834.40548,ph=.4949,cont=.19,W=.14,name='UPK 640, 21 Myr'),157459952:dict(P=6.24337,T0=2245.8808,ph=.4175,cont=0.,W=.12,name='UBC 7, 32 Myr')}
def load2(tic,q):
    f=open(os.path.expanduser('~/.cache/duet-clusters/ev2.pkl'),'rb');a=(0,)
    while a[0]!=tic: a=pickle.load(f)
    O=[]
    for k,ph in enumerate((0,q['ph'])):
        X=np.concatenate([np.c_[(((x[1]-q['T0'])/q['P']-ph+.5)%1-.5)*q['P'],x[2],np.full(len(x[1]),x[3])] for x in a[4]]);X=X[np.abs(X[:,0])<.12];b=np.floor(X[:,0]*144).astype(int)
        for j in np.unique(b):
            i=b==j
            if i.sum()>1: O.append((k,X[i,0].mean(),X[i,1].mean(),X[i,2].mean()/i.sum()**.5))
    return np.array(O)
def load(tic,q):
    if tic==157459952: return load2(tic,q)
    D=[[],[]]
    for s,(t,f) in qlp.allsec(tic,range(27,99)).items():
        f=f/np.nanmedian(f)
        for k,ph in enumerate((0,q['ph'])):
            n=np.round((t-q['T0'])/q['P']-ph)
            for c in np.unique(n):
                x=t-q['T0']-(c+ph)*q['P'];w=np.abs(x)<.24;o=w&(np.abs(x)>.09)
                if (x[o]<0).sum()<8 or (x[o]>0).sum()<8 or (np.abs(x)<.05).sum()<5: continue
                y=(f[w]/np.polyval(np.polyfit(x[o],f[o],3),x[w])-1)/(1-q['cont']);sd=1.4826*np.median(np.abs(y[np.abs(x[w])>.09]-np.median(y[np.abs(x[w])>.09])))
                D[k].append(np.c_[x[w],y,np.full(w.sum(),sd)])
    O=[]
    for k in (0,1):
        n=len(D[k]);d=np.concatenate(D[k]);b=np.floor(d[:,0]*144).astype(int)
        for j in np.unique(b):
            i=b==j
            if i.sum()>2: O.append((k,d[i,0].mean(),np.average(d[i,1],weights=d[i,2]**-2),max((d[i,2]**-2).sum()**-.5,8e-4)))
        print(['primary','secondary'][k],n,'eclipses',flush=True)
    return np.array(O)
def model(p,D,k,P):
    rs,y,f2,ec,es,t1,t2=p;e=np.hypot(ec,es);w=np.arctan2(es,ec);r1,r2=rs/(1+k),rs*k/(1+k);o=np.zeros(len(D));F.P=P
    for kind,t in((0,t1),(1,t2)):
        m=D[:,0]==kind;d=F.track(D[m,1]-t,1.,e,w,y*rs,kind+1);o[m]=-(1-f2)*F.lost(d,r1,r2,.2,.4) if kind==0 else -f2*F.lost(d,r2,r1,.2,.4)
    return o
def go(a):
    tic,k,D=a;q=S[tic];ec0=np.pi/2*(q['ph']-.5);best=None
    for es in(-.25,-.08,.08,.25):
        for y,r0 in((.2,.6),(.5,.8),(.7,1.)):
            z=least_squares(lambda p:np.r_[(D[:,2]-model(p,D,k,q['P']))/D[:,3],p[4]/.4],[r0*{456941299:.04,458123688:.14,157459952:.09}[tic],y,.35 if tic!=458123688 else .2,ec0,es,0,0],bounds=([.02,0,.01,ec0-.01,-.6,-.03,-.03],[.4,1.2,.7,ec0+.01,.6,.03,.03]),x_scale=[.01,.1,.05,.005,.05,.002,.002],max_nfev=80)
            if best is None or z.cost<best.cost: best=z
    p=best.x;s2=max(1,2*best.cost/(len(D)-7));e=np.sqrt(np.diag(np.linalg.pinv(best.jac.T@best.jac)*s2));u=4.2083*q['P']**(2/3)
    return 'TIC %d (%s) k %.2f chi2 %.0f/%d | (R1+R2)/a %.4f+-%.4f, closest %.2f of the sum, companion light %.3f, surface ratio %.2f, e cos w %+.4f, e sin w %+.3f+-%.3f | (R1+R2)/Mtot^(1/3) %.3f+-%.3f'%(tic,q['name'],k,2*best.cost,len(D)-7,p[0],e[0],p[1],p[2],p[2]/(1-p[2])/k**2,p[3],p[4],e[4],p[0]*u,e[0]*u)
if __name__=='__main__':
    J=[(t,k,D) for t in S for D in [load(t,S[t])] for k in(.6,.7,.8,.9,1.)]
    with Pool(4) as p:
        for r in p.imap(go,J): print(r,flush=True)
