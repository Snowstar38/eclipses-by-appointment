"""Orbits of the smaller body under gravity: its crossings must fall on the three small dips with their lengths and heights, and on no watched time without one -> orbits.csv.   python3 orbits.py [Pmin Pmax step]"""
from dips import *
# time, length (d), error of length: from joint.py's best fits
EV=np.array([[2474.740,.185,.012],[2914.956,.285,.018],[3231.001,.106,.008]]);BB=np.array([.85,.85,.90]);K=.046
def cover():
    fn=os.path.expanduser('~/.cache/duet-tipping/t408-cover.npy')
    if os.path.exists(fn): return np.load(fn)
    Q=[]
    for s in S:
        t,y,c,bg,xy,_=light(s,30.);ok,z=flat(t,y/np.median(y));ok&=bg<np.median(bg)+8*1.48*np.median(abs(bg-np.median(bg)))+.01*np.median(y);w=np.array([(ok&(abs(t-x)<.12)).sum()>=9 and (ok&(t<x)&(t>x-.4)).sum()>4 and (ok&(t>x)&(t<x+.4)).sum()>4 for x in t]);Q.append(t[w])
    Q=np.concatenate(Q);np.save(fn,Q);return Q
CV=cover()
mm=np.r_[m,0.]
def score(p,full=False):
    P_,ec,es,ci,Om,T_=p;e=np.hypot(ec,es)
    if e>.35: return 1e5
    s_=state(mm,inn,[(P_,e,np.arctan2(es,ec),np.arccos(np.clip(ci,-1,1)),Om,T_)]);X=np.concatenate([crossings(mm,s_,a,b) for a,b in((2470.,3265.),)]);X=np.concatenate([X]) 
    c=0.;used=set()
    for (t,D,sD),b0 in zip(EV,BB):
        if not len(X): return 1e5
        j=abs(X[:,0]-t).argmin();dt=X[j,0]-t;b=X[j,1]/R[0];q=(1+K)**2-b*b;L_=2*np.sqrt(max(q,0))*R[0]/X[j,2];c+=min((dt/.004)**2,50+20*abs(dt))+min(((L_-D)/sD)**2,60)+((b-b0)/.07)**2;used.add(j)
    n=0
    for j in range(len(X)):
        if j in used or X[j,1]/R[0]>.99: continue
        if len(CV) and abs(CV-X[j,0]).min()<.03: c+=60*min(1,(1.02-X[j,1]/R[0])/.12);n+=1
    if full: return c,X,n
    return c
def de(a):
    lo,hi,seed=a;g=np.random.default_rng(seed);n=48
    lim=np.array([[lo,hi],[-.2,.2],[-.2,.2],[-.045,.045],[-.06,.06],[2914.4,2915.9]]);X=lim[:,0]+(lim[:,1]-lim[:,0])*g.random((n,6));X[:,1:3]*=g.random((n,1));f=np.array([score(x) for x in X])
    for it in range(110):
        for i in range(n):
            a,b,c=X[g.integers(0,n,3)];B=X[f.argmin()];v=X[i]+.6*(B-X[i])*(g.random()<.5)+.7*g.random()*(a-b)+(a-X[i])*(g.random()<.2);v=np.where(g.random(6)<.85,v,X[i]);v[0]=np.clip(v[0],lo,hi)
            z=score(v)
            if z<f[i]: X[i],f[i]=v,z
    i=f.argmin();return (f[i],)+tuple(X[i])
if __name__=='__main__':
    lo,hi,d=map(float,sys.argv[1:4]) if len(sys.argv)>3 else (26,68,1.);import time;t0=time.time();score([40,0,0,0.02,0,2915.3]);print('one',time.time()-t0,flush=True)
    J=[(a,a+d,sd) for a in np.arange(lo,hi,d) for sd in (0,)]
    with ProcessPoolExecutor(4) as p: Z=list(p.map(de,J))
    import csv;w=csv.writer(open(os.path.expanduser('~/orbits-%g-%g.csv'%(lo,hi)),'w'));
    for z in Z: w.writerow(z);print('%.1f  P %.3f e %.3f w %.0f cosi %+.4f Om %+.4f T %.3f'%(z[0],z[1],np.hypot(z[2],z[3]),np.degrees(np.arctan2(z[3],z[2])),z[4],z[5],z[6]),flush=True)
