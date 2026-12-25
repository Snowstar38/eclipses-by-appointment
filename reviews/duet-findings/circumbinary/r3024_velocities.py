"""R3024: what Gaia DR4's 78 epoch velocities (house pull, reviews/2026-12-25-fable51-rv-batch2) allow for the body that made the two dips.  On each orbit that joins them the body stands in front of star 1 at both dips, so its phase is known and only the size of the pull is free:
a body of mass m on a circular orbit moves the pair's centre by K sin(2 pi (t - 2827.19)/P), away from us after the dip.  Orbits of e 0.15 and 0.3 are run at eight periastron angles with the crossing kept.  The pair's own orbit is fitted at the same time (Fourier terms to the third harmonic of 16.3208 d).
For comparison, a faint star on the same orbits, and a free phase.  Run from the repository root:  python3 reviews/duet-findings/circumbinary/r3024_velocities.py   (offline, seconds)"""
import os,csv,numpy as np
H=os.path.dirname(os.path.abspath(__file__));q=[z for z in csv.DictReader(open(os.path.join(H,'..','..','2026-12-25-fable51-rv-batch2','R3024.csv'))) if z['rv_validity_flag']=='true' and z['radial_velocity']]
T,V,E=np.array(sorted((float(z['obs_time_rv'])-1802.5,float(z['radial_velocity']),float(z['radial_velocity_error'])) for z in q)).T;P1=16.3208;M12=1.0375+.191;D=(2827.19,3570.91);MJ=9.546e-4
def fit(B):
    M=np.array(B+[np.ones(len(T))]+[g(2*np.pi*k*T/P1) for k in(1,2,3) for g in(np.cos,np.sin)]).T;e=np.hypot(E,1.);w=1/e
    for _ in range(60): p=np.linalg.lstsq(M*w[:,None],V*w,rcond=None)[0];w=np.sqrt(5/(4+((V-M@p)/e)**2))/e
    C=np.linalg.inv((M*w[:,None]).T@(M*w[:,None]));return p,np.sqrt(np.diag(C)),(5*np.log1p(((V-M@p)/e)**2/4)).sum()
def shape(P,e,w):
    """Pair's velocity (away from us positive) for K = 1; w is the body's argument of periastron, crossing at nu + w = 270 deg measured with z away from us."""
    nu=1.5*np.pi-w;E0=2*np.arctan2(np.sqrt(1-e)*np.sin(nu/2),np.sqrt(1+e)*np.cos(nu/2));M=E0-e*np.sin(E0)+2*np.pi*(T-D[0])/P;x=M.copy()
    for _ in range(50): x=x-(x-e*np.sin(x)-M)/(1-e*np.cos(x))
    f=2*np.arctan2(np.sqrt(1+e)*np.sin(x/2),np.sqrt(1-e)*np.cos(x/2));return -(np.cos(f+w)+e*np.cos(w))/np.sqrt(1-e*e)
if __name__=='__main__':
    b=fit([]);k=np.hypot(b[0][1],b[0][2]);print('%d velocities, median error %.1f km/s; pair alone: K1 %.1f km/s, -2 ln L %.1f'%(len(T),np.median(E),k,b[2]))
    for n in(8,6,5,4,3,2):
        P=(D[1]-D[0])/n;O=[]
        for e,ws in((0.,(0.,)),(.15,np.arange(0,6.2,np.pi/4)),(.3,np.arange(0,6.2,np.pi/4))):
            for w in ws:
                # mass from K: K = 29.785 m / (M+m)^(2/3) / P_yr^(1/3)
                p,s,c=fit([shape(P,e,w)]);f=lambda K:np.interp(K,*(lambda m:(29.785*m/(M12+m)**(2/3)/(P/365.25)**(1/3),m/MJ))(np.linspace(0,1.5,3000)));O.append((f(max(p[0],0)+2*s[0]),p[0],s[0],b[2]-c,e))
        o=O[0];print('P %.1f d: K %+.2f +- %.2f km/s on a circle (gain %.1f), so under %.0f Jupiter masses at 2 sigma; over e 0-0.3 under %.0f-%.0f'%(P,o[1],o[2],o[3],o[0],min(x[0] for x in O),max(x[0] for x in O)))
