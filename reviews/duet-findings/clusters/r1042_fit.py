"""R1042: the radii sum over the orbit from its two eclipses.  Every eclipse gets its own cubic baseline and depth scale (the star is spotted; sectors hold different neighbour light); common: (R1+R2)/a, closest approach, radius ratio (grid), e cos w, e sin w.
Run:  python3 r1042_fit.py   (r1042_light.py first)"""
import os,sys,numpy as np
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H);import r999_fit as F
from scipy.optimize import least_squares
P=14.0841;T0=4029.7315;d=np.load(os.path.join(H,'r1042-light.npz'));ev=[]
for k in ('q6','c98','c110'):
    t,f=d[k];q=np.median(np.diff(t))
    for kind,ph in ((1,0.),(2,.335)):
        n=np.round((t-T0)/P-ph)
        for c in np.unique(n):
            x=t-T0-(c+ph)*P;w=np.abs(x)<.45;o=w&(np.abs(x)>.18);g=np.linspace(-.18,.18,7);
            if (x[o]<0).sum()<8 or (x[o]>0).sum()<8 or (np.histogram(x[w],g)[0]==0).any(): continue
            X,Y=x[w],f[w]
            if q<.01: b=np.floor(X/(1/72.)).astype(int);u=np.unique(b);Y=np.array([Y[b==j].mean() for j in u]);X=np.array([X[b==j].mean() for j in u])
            ev.append((kind,k,int(c),X,Y))
print([(e[0],e[1],e[2],len(e[3])) for e in ev])
SD=.0009
def shape(kind,x,rs,ci,k,ec,es,smear=0):
    e=np.hypot(ec,es);w=np.arctan2(es,ec);r1,r2=rs/(1+k),rs*k/(1+k);dd=F.track(x,1.,e,w,ci,kind);return F.lost(dd,r1,r2,.35,.25) if kind==1 else F.lost(dd,r2,r1,.35,.25)
F.P=P
def res(p,k,full=False):
    rs,y,ec,es=p[:4];r=[];A=[]
    for i,(kind,s,c,X,Y) in enumerate(ev):
        dt=p[4+i];ci=y*rs if 1 else 0
        if s=='q6': m=np.mean([shape(kind,X-dt+h,rs,ci,k,ec,es) for h in(-.008,0,.008)],0)
        else: m=shape(kind,X-dt,rs,ci,k,ec,es)
        B=np.c_[np.ones(len(X)),X,X**2,X**3,-m];q,_,_,_=np.linalg.lstsq(B,Y,rcond=None);r.append((Y-B@q)/SD);A.append(q[4])
    return (np.concatenate(r),A) if full else np.concatenate(r+[[(es)/.4]])
if __name__=='__main__':
    for k in (.6,.8,1.):
        S=[]
        for es in (-.35,-.1,.1,.35):
            for y in (.3,.8):
                q=least_squares(res,[.1,y,-.26,es]+[0]*len(ev),args=(k,),bounds=([.03,0,-.33,-.7]+[-.12]*len(ev),[.25,1.4,-.2,.7]+[.16]*len(ev)),x_scale=[.01,.1,.01,.05]+[.005]*len(ev),max_nfev=60);S.append(q)
        b=min(S,key=lambda q:q.cost);n=len(b.fun);s2=2*b.cost/(n-4*len(ev)-4);C=np.linalg.pinv(b.jac.T@b.jac)*s2;e=np.sqrt(np.diag(C));p=b.x;A=res(p,k,True)[1]
        print('k %.1f chi2 %.0f for %d | (R1+R2)/a %.4f+-%.4f b/sum %.2f+-%.2f e cos w %.3f e sin w %+.2f+-%.2f e %.2f | (R1+R2)/Mtot^(1/3) %.2f+-%.2f | hidden-light depths %s'%(k,2*b.cost,n,p[0],e[0],p[1],e[1],p[2],p[3],e[3],np.hypot(p[2],p[3]),p[0]*4.2083*P**(2/3),e[0]*4.2083*P**(2/3),' '.join('%.2f'%a for a in A)))
        print('    other minima: '+' | '.join('dchi2 %.0f rs %.3f es %+.2f'%(2*(q.cost-b.cost)/s2,q.x[0],q.x[3]) for q in sorted(S,key=lambda q:q.cost)[1:5]))
    # smallest radii sum the eclipses allow: profile at k 0.8 with the sum held
    g=(.055,.062,.068,.074,.080,.088,.096,.105)
    for rs in g:
        S=[least_squares(lambda p:res(np.r_[rs,p],.8),[y,-.26,es]+[0]*len(ev),bounds=([0,-.33,-.7]+[-.12]*len(ev),[1.4,-.2,.7]+[.16]*len(ev)),x_scale=[.1,.01,.05]+[.005]*len(ev),max_nfev=40) for es in(-.25,.05,.35) for y in(.3,.8)]
        q=min(S,key=lambda q:q.cost);print('sum/a %.3f: chi2 %.0f, (R1+R2)/Mtot^(1/3) %.2f, e sin w %+.2f'%(rs,2*q.cost,rs*4.2083*P**(2/3),q.x[2]))
