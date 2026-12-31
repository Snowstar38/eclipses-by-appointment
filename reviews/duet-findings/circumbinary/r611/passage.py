"""The passage of BTJD 4388.675 as a dark round body before star 1 (limb-darkened), star 1 moving as the pair turns.   python3 passage.py 75 120 250 500 > passage-output.txt (4 min)"""
from times import L,T0,P;import numpy as np,mass as m
RJ=.10045
x=np.linspace(-1,1,161);X,Y=np.meshgrid(x,x);r2=X*X+Y*Y;mu=np.sqrt(np.clip(1-r2,0,1));I=np.where(r2<1,1-.35*(1-mu)-.22*(1-mu)**2,0);I/=I.sum()
def tab(b,k): D=np.linspace(0,1.3,66);return D,np.array([I[(X-d)**2+(Y-b)**2<k*k].sum() for d in D])
t,y,ex=L[111];i=abs(t-4388.675)<.8;t,y=t[i],y[i];s=1.48*np.median(abs(np.diff(y,2)))/6**.5;f=m.M2/(m.M1+m.M2);kms=1.496e8/86400
A=np.c_[np.ones(len(t)),t-4388.67,(t-4388.67)**2];Q=np.linalg.qr(A)[0];z0=((y-Q@(Q.T@y))**2).sum()/s**2
xs=np.array([-f*m.inner(q)[0][0]*1.496e8 for q in t])
print('points',len(t),'noise ppt',round(1e3*s,2),'no dip',round(z0,1))
import sys
for P3 in map(float,sys.argv[1:]):
    a=((m.M1+m.M2)*(P3/365.25)**2)**(1/3);v=2*np.pi*a/P3*1.496e8;R=[]
    for sense in(1,-1):
        for R1 in(.95,1.0,1.045,1.1):
            for b in np.arange(0,1.06,.05):
                for k in np.arange(.085,.151,.003):
                    D,T=tab(b,k) if (b,k) not in globals().setdefault('_C',{}) else _C[(b,k)];_C[(b,k)]=(D,T)
                    for tc in np.arange(4388.64,4388.711,.007):
                        d=abs(-sense*v*(t-tc)-(xs-np.interp(tc,t,xs)))/(R1*695700);h=1-np.interp(d,D,T,right=0);q=y+(1-h);r=q-Q@(Q.T@q);R.append(((r*r).sum()/s**2+((R1-1.045)/.05)**2,sense,R1,b,k,tc))
    R=np.array(R)
    for sense in(1,-1):
        q=R[R[:,1]==sense];g=q[:,0].argmin();sc=max(1,q[g,0]/(len(t)-7));w=np.exp(-(q[:,0]-q[g,0])/2/sc);rp=q[:,2]*q[:,4]/RJ;mean=(w*rp).sum()/w.sum();print(P3,'same way' if sense>0 else 'backwards','chi2 %.1f'%q[g,0],'R1 %.2f b %.2f k %.3f tc %.3f'%tuple(q[g,2:]),'body %.2f +- %.2f RJ'%(mean,np.sqrt((w*(rp-mean)**2).sum()/w.sum())),'b %.2f'%((w*q[:,3]).sum()/w.sum()))
