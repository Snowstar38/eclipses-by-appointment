"""The light-travel and pull formulas of pull.py against direct gravity (rebound), for a flat quadruple like R8998.   python3 pull_check.py > pull-check-output.txt   (30 s)"""
import rebound,numpy as np,sys
import os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));import pull as Q
P1,P2,P,e,w=5.774364,7.454361,1897.,.72,1.0
m1,m2=1.1,1.2;s=rebound.Simulation();s.G=0.00029591220828;AU=499.00478/86400
def pair(m,Pb,f):
    a=(s.G*m*(Pb/2/np.pi)**2)**(1/3);x=a*np.cos(f);z=a*np.sin(f);v=2*np.pi*a/Pb
    return [( .5*x*g,.5*z*g,-.5*v*np.sin(f)*g,.5*v*np.cos(f)*g) for g in(1,-1)]
M=m1+m2;t=rebound.Simulation();t.G=s.G;t.add(m=m2);t.add(m=m1,P=P,e=e,omega=w,M=0-2*np.pi*1500/P);t.move_to_com();p2,p1=t.particles[0],t.particles[1]
for (m,Pb,f,c) in((m1,P1,.3,p1),(m2,P2,1.1,p2)):
    for x,z,vx,vz in pair(m,Pb,f): s.add(m=m/2,x=c.x+x,y=c.y+z,vx=c.vx+vx,vy=c.vy+vz)
s.move_to_com();s.integrator='ias15'
# observer along +y (sin(v+w) = distance toward y); eclipse when x equal, sign crossing
T={0:[],1:[]};h=.25;old=None
X=lambda k:(s.particles[2*k].x-s.particles[2*k+1].x)
Y=lambda k:(s.particles[2*k].y-s.particles[2*k+1].y)
o=[X(0),X(1)]
while s.t<4200:
    t0=s.t;s.integrate(t0+h);n=[X(0),X(1)]
    ev=[k for k in(0,1) if o[k]<0<=n[k]]
    if ev:
        c=s.copy()
        for k in ev:
            z=s.copy();xx=lambda:z.particles[2*k].x-z.particles[2*k+1].x;vv=lambda:z.particles[2*k].vx-z.particles[2*k+1].vx
            for _ in range(5): z.integrate(z.t-xx()/vv())
            T[k].append((z.t,(z.particles[2*k].y+z.particles[2*k+1].y)/2*AU))
    o=n
A=[np.array(T[0]),np.array(T[1])]
tt=np.r_[A[0][:,0],A[1][:,0]];one=np.r_[np.ones(len(A[0]),bool),np.zeros(len(A[1]),bool)]
l,d=Q.model((tt,one),[np.log(P),e,w,1500,m1,m2],(P1,P2),parts=True)
for k,n in((one,'pair1'),(~one,'pair2')):
    a=A[0] if n=='pair1' else A[1];N=np.arange(len(a));dt=lambda y:1440*(y-np.polyval(np.polyfit(N,y,1),N))
    dm=lambda y:y-np.polyval(np.polyfit(N,y,1),N)
    g=dt(a[:,0]);G=dt(a[:,1]);print(n,'gravity pull half-range %.1f formula %.1f rms diff %.2f'%(np.ptp(g)/2,np.ptp(dm(d[k]))/2,np.std(g-dm(d[k]))),'| light %.1f formula %.1f rms diff %.2f (sign %+.2f)'%(np.ptp(G)/2,np.ptp(dm(l[k]))/2,np.std(G-dm(l[k])),np.corrcoef(G,l[k])[0,1]))
