"""TIC 24972851's eclipse clock against the two outer orbits DR4 lists for it: 1,357 d from the sky, 1,611 d from the velocities.  Light travel only, the amplitude from the velocities, nothing fitted but a straight line for each kind of eclipse.
python3 reviews/duet-findings/triples/two-orbits/t24972851.py"""
import os,numpy as np,pandas as pd
T=pd.read_csv(os.path.dirname(os.path.abspath(__file__))+'/times.csv.gz');g=T[(T.tic==24972851)&(T.depth>0)&(T.err_d<.01)]
t,n,two,er=g.btjd.to_numpy(),g.cycle.to_numpy(),g.second.to_numpy()==1,np.hypot(g.err_d,.4/1440).to_numpy()
def chi(P,Tp,e,w,K,free=False):
    M=2*np.pi*(t-Tp-936.875)/P;E=M+e*np.sin(M)
    for _ in range(40): E-=(E-e*np.sin(E)-M)/(1-e*np.cos(E))
    v=2*np.arctan2(np.sqrt(1+e)*np.sin(E/2),np.sqrt(1-e)*np.cos(E/2));L=P*np.sqrt(1-e*e)/2/np.pi*(1-e*np.cos(E))*np.sin(v+np.radians(w))/299792.458
    X=np.c_[~two,two,n-np.median(n)].astype(float);y=t-K*L
    if free: X=np.c_[X,L];y=t
    c=np.linalg.lstsq(X/er[:,None],y/er,rcond=None)[0];return (((y-X@c)/er)**2).sum(),c[-1]
sky,vel=(1357.25,48.68,.2617,220.6),(1611.28,92.19,.3754,225.6)
print(len(t),'eclipse times; a steady clock: chi2 %.1f'%chi(*sky,0.)[0]);print('1,357-d orbit, 5.81 km/s: %.1f; amplitude free: %.1f at %.2f km/s'%(chi(*sky,5.81)[0],*chi(*sky,0,True)));print('1,611-d orbit, 6.27 km/s: %.1f; amplitude free: %.1f at %.2f km/s'%(chi(*vel,6.27)[0],*chi(*vel,0,True)))
for f in(.25,.5,.75): print('1,357-d orbit with its date %.2f of a turn off: %.1f'%(f,chi(sky[0],sky[1]+f*sky[0],*sky[2:],5.81)[0]))
