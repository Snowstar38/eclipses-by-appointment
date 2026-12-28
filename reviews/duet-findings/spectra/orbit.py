"""An orbit's velocity in units of its K: cos(nu+w) + e cos w."""
import numpy as np
def shape(t,P,Tp,e,w):
    M=np.mod(2*np.pi*(np.asarray(t,float)-Tp)/P,2*np.pi);E=M+e*np.sin(M)
    for _ in range(60): E=E-(E-e*np.sin(E)-M)/(1-e*np.cos(E))
    return np.cos(2*np.arctan2(np.sqrt(1+e)*np.sin(E/2),np.sqrt(1-e)*np.cos(E/2))+np.radians(w))+e*np.cos(np.radians(w))
