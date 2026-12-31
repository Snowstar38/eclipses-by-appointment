"""The rival orbits of 28-36 days, searched harder: crossing times first, then the light -> half.csv.   python3 half.py"""
from polish import *
def vec(p):
    e=np.hypot(p[1],p[2])
    if e>.4 or abs(p[3])>.08: return np.full(9+20,50.)
    s_=state(mm,inn,[(p[0],e,np.arctan2(p[2],p[1]),np.arccos(p[3]),p[4],p[5])]);X=crossings(mm,s_,2470.,3265.);r=[];used=[]
    if len(X)<3: return np.full(29,50.)
    for (t,D,sD),b0 in zip(EV,BB):
        j=abs(X[:,0]-t).argmin();b=X[j,1]/R[0];L_=2*np.sqrt(max((1+K)**2-b*b,0))*R[0]/X[j,2];r+=[(X[j,0]-t)/.02,(L_-D)/sD,(b-b0)/.06];used.append(j)
    ex=[]
    for j in range(len(X)):
        if j not in used and X[j,1]/R[0]<1.03 and abs(CV-X[j,0]).min()<.03: ex.append(4*(1.04-X[j,1]/R[0])/.05)
    return np.r_[r,(ex+[0.]*20)[:20]]
def stage(a):
    lo,hi,sd=a;z=de((lo,hi,sd));p=np.array(z[1:])
    for _ in range(3):
        try: p,c,C=lm(vec,p,[2e-3,1e-3,1e-3,1e-4,1e-3,3e-3],[(1,0,.12),(2,0,.12)],40)
        except Exception: break
    out=[]
    for k in(.046,): 
        y=go(np.r_[p,k])
        if y: out.append((y[0],)+tuple(y[1]))
    return min(out) if out else (1e9,)+tuple(p)+(.046,)
if __name__=='__main__':
    a,b,d,n=map(float,sys.argv[1:5]) if len(sys.argv)>4 else (29,36,.5,4)
    J=[(x,x+d,100+s) for x in np.arange(a,b,d) for s in range(int(n))];t0=time.time()
    with ProcessPoolExecutor(4) as p: Z=sorted(p.map(stage,J,chunksize=1))
    print(round(time.time()-t0),'s; best by start:',' '.join('%.0f/%.2f'%(z[0],z[1]) for z in Z[:30]))
    with ProcessPoolExecutor(4) as p: Y=sorted(p.map(ev,[([z[1:]],[.03,.008,.008,.0006,.001,.03,.0007],i,30) for i,z in enumerate(Z[:8])]))
    import csv;w=csv.writer(open(H+(sys.argv[5] if len(sys.argv)>5 else 'half.csv'),'w'),lineterminator='\n');w.writerow('chi2 P ecosw esinw cosi node T_front k'.split())
    for z in Y: w.writerow([round(z[0],2)]+[round(float(x),6) for x in z[1:]]);r,info,X=resid_(np.array(z[1:]),True);print('%.1f'%z[0],np.round(z[1:],4),'e %.3f'%np.hypot(z[2],z[3]),'empty %.0f'%(r[-60:]**2).sum(),'watched:',' '.join('%.1f:%.2f:%.0f'%(x[0],x[1],x[4]) for x in info if x[3]))
