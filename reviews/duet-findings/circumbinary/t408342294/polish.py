"""photo.py's best orbits of 64 and of 28-35 days, each bettered by a wide search on the light itself -> polish.csv.   python3 polish.py"""
from photo import *;import time
def cost(p):
    try: r=resid_(p);return float(r@r)
    except Exception: return 1e9
def ev(a):
    c0,sp,sd,tmax=a;g=np.random.default_rng(sd);n=36;t0=time.time();c0=np.atleast_2d(c0);sp=np.array(sp);X=c0[g.integers(0,len(c0),n)]+sp*g.normal(size=(n,7));X[:len(c0)]=c0;f=np.array([cost(x) for x in X])
    while time.time()-t0<tmax:
        for i in range(n):
            a,b=X[g.integers(0,n,2)];B=X[f.argmin()] if g.random()<.6 else X[i];v=X[i]+g.random()*(B-X[i])+(.4+.5*g.random())*(a-b);v=np.where(g.random(7)<.9,v,X[i])
            z=cost(v)
            if z<f[i]: X[i],f[i]=v,z
        if np.ptp(f)<.5: break
    i=f.argmin()
    y=go(X[i]);return (y[0],)+tuple(y[1]) if y and y[0]<f[i] else (f[i],)+tuple(X[i])
if __name__=='__main__':
    d=np.loadtxt(H+'photo.csv',delimiter=',',skiprows=1);A=d[d[:,1]>60][:,1:];B=d[d[:,1]<40][:,1:];SP=[.15,.02,.02,.0012,.004,.05,.001]
    grp=lambda D,c,w:D[abs(D[:,0]-c)<w][:4]
    J=[(A[:1],SP,1,50),(A[:4],[.5,.04,.04,.002,.004,.1,.002],2,50),(A[:1]*np.r_[1,1,1,-1,-1,1,1],[.3,.03,.03,.001,.003,.1,.001],3,50),(A[:3],[.8,.06,.06,.002,.004,.2,.002],4,50)]+[(B[abs(B[:,0]-c)<w][:4],[.3,.03,.03,.002,.004,.1,.002],s,50) for c,w,s in((33.8,.5,5),(31.5,.45,6),(32.8,.4,7),(30.9,.3,8))]
    with ProcessPoolExecutor(4) as p: Z=sorted(p.map(ev,J))
    import csv;w=csv.writer(open(H+'polish.csv','w'),lineterminator='\n');w.writerow('chi2 P ecosw esinw cosi node T_front k'.split())
    for z in Z: w.writerow([round(z[0],2)]+[round(float(x),6) for x in z[1:]]);r,info,X=resid_(np.array(z[1:]),True);print('%.1f'%z[0],np.round(z[1:],4),'e %.3f'%np.hypot(z[2],z[3]),'empty %.0f'%(r[-60:]**2).sum(),'watched:',' '.join('%.1f:%.2f:%.0f'%(x[0],x[1],x[4]) for x in info if x[3]))
