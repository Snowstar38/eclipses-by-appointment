"""R9284's seven passages as one: the bright star of the 8.5-d pair slides past a uniform disc (size 1), swinging as the pair turns.  Its size and share of the light say whether it goes behind the big star or in front.
python3 r9284_shape.py > r9284-shape-output.txt   (after r9284.py; 30 s)"""
import os;os.environ['OMP_NUM_THREADS']='1'
import r9284 as A,numpy as np;from r8508 import over;from multiprocessing import Pool;from scipy.optimize import least_squares
P,T0=A.P,A.T0;D=[]
for s,k,x in A.X:
    t,y=A.L[s];own=abs((t-T0+P/2)%P-P/2)<.24;c=1373.62+180.58*k-.68*np.sin(2*np.pi*(x-T0)/P);g=(abs(t-c)<1.6)&~own;t,y=t[g],y[g];D.append((k,t,y,np.full(len(t),1.48*np.median(abs(np.diff(y)))/1.41)))
def res(p):
    T,Q,V,a,r,l,b=p;o=[]
    for k,t,y,e in D:
        m=1-l*over(np.hypot(V*(t-T-k*Q)+a*np.sin(2*np.pi*(t-T0)/P),b),r);x=t-t.mean();B=np.array([m,m*x,m*x*x,m*x**3]).T;c=np.linalg.lstsq(B/e[:,None],y/e,rcond=None)[0];o.append((y-B@c)/e)
    return np.concatenate(o)
lo=[1373.,180.4,.8,.5,.03,.02,0];hi=[1374.3,180.8,8,6,.9,.12,.99]
def go(p): r=least_squares(res,p,bounds=(lo,hi),x_scale=[.05,.01,.3,.2,.05,.01,.2],loss='soft_l1',max_nfev=80);return (res(r.x)**2).sum(),r.x,r.jac
if __name__=='__main__':
    g=np.random.default_rng(1);J=[]
    for _ in range(40): V=g.uniform(1.3,4);J.append(np.array([1373.62,180.58,V,.68*V,g.uniform(.05,.5),.045,g.uniform(.05,.8)]))
    with Pool(4) as p: R=sorted(p.map(go,J),key=lambda z:z[0])
    n=sum(len(d[1]) for d in D);print(n,'half hours')
    for c,q,_ in R[:3]: print(f'chi2 {c:.0f}: lap {q[1]:.3f} d, speed {q[2]:.2f} radii/d, swing {q[3]:.2f} radii ({q[3]/q[2]:.3f} d), size {q[4]:.3f}, light {100*q[5]:.2f}%, off centre {q[6]:.2f}; in front it would block about {100*q[4]**2:.1f}%')
    for r in(.05,.1,.15,.2,.21,.25,.3,.35):
        i=4;f=lambda z:res(np.insert(z,i,r));b=min((least_squares(f,np.delete(R[0][1],i)*np.array([1,1,1,1,1,u]),bounds=(np.delete(lo,i),np.delete(hi,i)),x_scale=[.05,.01,.3,.2,.01,.2],loss='soft_l1',max_nfev=60) for u in(.3,1)),key=lambda z:z.cost);print(f'  size held at {r}: chi2 {(f(b.x)**2).sum():.0f}, light {100*b.x[4]:.2f}%, off centre {b.x[5]:.2f}, speed {b.x[2]:.2f}')
