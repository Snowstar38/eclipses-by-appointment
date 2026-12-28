"""Gaia's nominal scanning law for DR4's months (11 October 2014 to 20 January 2020), and what an orbit does along scan.  Ecliptic frame, times in days from the start.
The spin axis keeps 45 degrees from the Sun and moves at 4.220745 times the Sun's speed; a star is seen when the axis stands 90 degrees from it.
The law leaves two numbers open, and 696 dates of DR4 velocities of 43 stars (dates.py) set them: where the axis stood at the start (NU0) and the day its circling was reversed (REV, 30 June 2019).  Imported by holes.py, facing.py and velocity_gaps.py."""
import numpy as np
XI=np.radians(45.);S=4.220745;T0=2456941.5;SPAN=1927.;NU0=3.825;REV=1723.
def sunlon(jd):
    n=jd-2451545.;g=np.radians(357.528+.9856003*n);return np.radians(280.46+.9856474*n+1.915*np.sin(g)+.02*np.sin(2*g))
def axis(nu0=NU0,dt=.05):
    t=np.arange(0,SPAN,dt);L=sunlon(T0+t);nu=np.empty(len(t));nu[0]=nu0;c,s=np.cos(XI),np.sin(XI);Ld=np.gradient(L,dt)
    f=lambda v,ld,g:ld*(c*np.sin(v)+g*np.sqrt((c*np.sin(v))**2-(c*c+(s*np.cos(v))**2-S*S)))/s
    for i in range(len(t)-1):
        g=1 if t[i]<REV else -1;k=f(nu[i],Ld[i],g);nu[i+1]=nu[i]+dt*f(nu[i]+dt*k/2,Ld[i],g)
    X=np.c_[np.cos(L),np.sin(L),0*L];Y=np.c_[-np.sin(L),np.cos(L),0*L]
    return t,c*X+s*(np.cos(nu)[:,None]*Y+np.sin(nu)[:,None]*np.array([0,0,1.])),L
def visits(n,t,z,L):
    """times, sin and cos of the scan angle (north through east), weight (time spent in the field), and the five astrometric columns"""
    d=z@n;i=np.where(d[:-1]*d[1:]<0)[0];f=d[i]/(d[i]-d[i+1]);dt=t[1]-t[0];tc=t[i]+f*dt;zc=z[i]+f[:,None]*(z[i+1]-z[i]);zc/=np.linalg.norm(zc,axis=1)[:,None]
    w=1/np.maximum(abs(d[i+1]-d[i])/dt,.01);u=np.cross(zc,n);E=np.cross([0,0,1.],n);E/=np.linalg.norm(E);N=np.cross(n,E);psi=np.arctan2(u@E,u@N);sn,cs=np.sin(psi),np.cos(psi)
    lam=np.interp(tc,t,L);s=np.c_[np.cos(lam),np.sin(lam),0*lam];y=(tc-tc.mean())/365.25
    return tc,sn,cs,w,np.c_[sn,cs,y*sn,y*cs,(s@E)*sn+(s@N)*cs]
def thiele(c,O,o): return np.c_[np.cos(o)*np.cos(O)-np.sin(o)*np.sin(O)*c,np.cos(o)*np.sin(O)+np.sin(o)*np.cos(O)*c,-np.sin(o)*np.cos(O)-np.cos(o)*np.sin(O)*c,-np.sin(o)*np.sin(O)+np.cos(o)*np.cos(O)*c]
def signal(tc,sn,cs,p,e,ph,T):
    M=2*np.pi*(tc[None]-SPAN/2)/p[:,None]+ph[:,None];E=M+e[:,None]*np.sin(M)
    for _ in range(6): E=E-(E-e[:,None]*np.sin(E)-M)/(1-e[:,None]*np.cos(E))
    X=np.cos(E)-e[:,None];Y=np.sqrt(1-e[:,None]**2)*np.sin(E);return (T[:,0,None]*X+T[:,2,None]*Y)*cs+(T[:,1,None]*X+T[:,3,None]*Y)*sn,X,Y
def a0(T):
    A,B,F,G=np.moveaxis(T,-1,0);u=(A*A+B*B+F*F+G*G)/2;v=A*G-B*F;return np.sqrt(u+np.sqrt(np.maximum((u-v)*(u+v),0)))
