"""Three point masses in three dimensions, eighth-order symplectic (Kahan and Li's 17 stages, 16 steps an inner period: times good to 0.02 min over 7 years, where 6th order at 40 steps slips by minutes), and the moments when two of them line up as seen from here, light travel included.  Imported by clock.py."""
import os;os.environ['OMP_NUM_THREADS']='1'
import numpy as np,math,pandas as pd
from numba import njit
from scipy.optimize import least_squares
G=2.9591220828559e-4;C=173.1446327
b8=[.13020248308889008087881763,.56116298177510838456196441,-.38947496264484728640807860,.15884190655515560089621075,-.39590389413323757733623154,.18453964097831570709183254,.25837438768632204729397911,.29501172360931029887096624];W=np.array(b8+[1-2*sum(b8)]+b8[::-1]);CC=np.r_[W[0]/2,(W[1:]+W[:-1])/2,W[-1]/2];DD=np.r_[W,0]          # Kahan and Li's 8th order, 17 stages
@njit(cache=True)
def step(m,r,v,dt):
    for k in range(18):
        c=CC[k]*dt
        for i in range(3):
            for q in range(3): r[i,q]+=c*v[i,q]
        d=DD[k]*dt
        if d!=0:
            for i in range(3):
                for j in range(i+1,3):
                    a=r[j,0]-r[i,0];b=r[j,1]-r[i,1];z=r[j,2]-r[i,2];g=G*d/(a*a+b*b+z*z)**1.5
                    v[i,0]+=m[j]*g*a;v[i,1]+=m[j]*g*b;v[i,2]+=m[j]*g*z;v[j,0]-=m[i]*g*a;v[j,1]-=m[i]*g*b;v[j,2]-=m[i]*g*z
@njit(cache=True)
def events(m,r0,v0,dt,n,N):
    """closest approaches on the sky of stars 1 and 2: time, side (+1 star 2 in front), separation (au), with light travel; row 0 of out3: line-ups are left to track()"""
    r=r0.copy();v=v0.copy();out=np.empty((N,4));k=0;M=m[0]+m[1]
    dx=r[1]-r[0];dv=v[1]-v[0];g0=dx[0]*dv[0]+dx[1]*dv[1]
    for s in range(n):
        step(m,r,v,dt);dx=r[1]-r[0];dv=v[1]-v[0];g=dx[0]*dv[0]+dx[1]*dv[1]
        if (g0<0 and g>=0 and dt>0) or (g0>=0 and g<0 and dt<0):
            R=r.copy();V=v.copy();t=0.
            h=-dt*g/(g-g0)
            for it in range(4):
                step(m,R,V,h);t+=h;d=R[1]-R[0];w=V[1]-V[0];gg=d[0]*w[0]+d[1]*w[1];q=(d[0]**2+d[1]**2+d[2]**2)**1.5;ax=-G*M*d[0]/q;ay=-G*M*d[1]/q;gp=w[0]**2+w[1]**2+d[0]*ax+d[1]*ay;h=-gg/gp
                if abs(h)<1e-7: break
            zb=(m[0]*R[0,2]+m[1]*R[1,2])/M
            if k<N: out[k,0]=(s+1)*dt+t-zb/C;out[k,1]=1. if d[2]>0 else -1.;out[k,2]=math.sqrt(d[0]**2+d[1]**2);out[k,3]=math.sqrt(w[0]**2+w[1]**2);k+=1
        g0=g
    return out[:k]
def kep(mu,P,e,w,f,i,O):
    a=(mu*(P/2/math.pi)**2)**(1/3);p=a*(1-e*e);r=p/(1+e*math.cos(f));k=math.sqrt(mu/p);u=f+w
    X=np.array([r*math.cos(u),r*math.sin(u)]);V=np.array([-k*(math.sin(u)+e*math.sin(w)),k*(math.cos(u)+e*math.cos(w))]);ci,si,cO,sO=math.cos(i),math.sin(i),math.cos(O),math.sin(O)
    f3=lambda q:np.array([q[0]*cO-q[1]*ci*sO,q[0]*sO+q[1]*ci*cO,q[1]*si]);return f3(X),f3(V)          # z towards us: the moving body is in front at u = pi/2
def tanom(M,e):
    E=M+e*math.sin(M)
    for _ in range(30): E-=(E-e*math.sin(E)-M)/(1-e*math.cos(E))
    return 2*math.atan2(math.sqrt(1+e)*math.sin(E/2),math.sqrt(1-e)*math.cos(E/2))
def setup(P1,T1,h1,k1,P2,Tp,e2,w2,m3,M,q,i1=math.pi/2,i2=math.pi/2,dO=0.):
    """h1,k1 = e cos w, e sin w; w's are the companion's angle measured so that pi/2 is in front of the reference (= the pair's own spectroscopic w for the outer orbit)"""
    m2=M*q/(1+q);m1=M-m2;e1=math.hypot(h1,k1);w1=math.atan2(k1,h1);r1,v1=kep(G*M,P1,e1,w1,math.pi/2-w1,i1,0.);r2,v2=kep(G*(M+m3),P2,e2,w2,tanom(2*math.pi*(((T1-Tp)/P2+.5)%1-.5),e2),i2,dO)
    m=np.array([m1,m2,m3]);b=-m3/(M+m3)*r2;vb=-m3/(M+m3)*v2;return m,np.array([b-m2/M*r1,b+m1/M*r1,b+r2]),np.array([vb-m2/M*v1,vb+m1/M*v1,vb+v2])
def ecl(S,P1,T1,lo,hi):
    m,R,V=S;dt=P1/16;o=[]
    for sg,sp in((-1,T1-lo),(1,hi-T1)):
        n=int(sp/dt)+3
        if n<4: continue
        q=events(m,R,V,sg*dt,n,int(3*n*dt/P1)+20);q=q.copy();q[:,0]+=T1;o.append(q[::sg])
    return np.concatenate(o)
