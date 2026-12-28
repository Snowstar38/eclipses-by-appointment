"""light travel of the partner on Gaia's orbit of the giant"""
import numpy as np
def delay(t,r,shift=0.):
    """days by which the partner's light is late for k = 1 (K2 = K1)"""
    P,e=r.period,(0 if not np.isfinite(r.eccentricity) else r.eccentricity);w=np.radians(r.arg_periastron) if np.isfinite(r.arg_periastron) else 0.;M=2*np.pi*(((t-r.t_periastron-936.875)/P-shift)%1);E=M+e*np.sin(M)
    for _ in range(30): E=E-(E-e*np.sin(E)-M)/(1-e*np.cos(E))
    nu=2*np.arctan2(np.sqrt(1+e)*np.sin(E/2),np.sqrt(1-e)*np.cos(E/2));a=r.k1*P*86400*np.sqrt(1-e*e)/2/np.pi/299792.458/86400
    return -a*(1-e*e)/(1+e*np.cos(nu))*np.sin(nu+w)
