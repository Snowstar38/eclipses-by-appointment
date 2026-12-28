"""Which multiple of the period, and which count of cycles between the sectors: every strong coherent peak near each multiple is folded, and the fold of one half of the light (three-day blocks) must foretell the other half"""
import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));import numpy as np,pandas as pd,coh
from orbit import delay
M=[1/3,1/2,2/3,1,3/2,2,3]
def peaks(t,y,P,H=6,n=7):
    """coherent periods within 0.0025/d: strongest peaks of the power in H harmonics"""
    f0=1/P;span=np.ptp(t);F=np.arange(f0-.0022,f0+.0022,.1/span/2);t=t-t.mean();S=np.zeros(len(F))
    for h in range(1,H+1):
        e=np.exp(-2j*np.pi*h*F[0]*t)*y;st=np.exp(-2j*np.pi*h*(F[1]-F[0])*t)
        for j in range(len(F)): S[j]+=abs(e.sum())**2;e=e*st
    o=[];Z=S.copy();w=.6/span
    for _ in range(n): j=Z.argmax();o.append((1/F[j],S[j]));Z[abs(F-F[j])<w]=0
    return [p for p,q in o if q>.6*o[0][1]]
def star(a):
    i,P,T0,k,r,q=a;t,l,y,s=coh.joined(coh.light(q,i));t=t-k*delay(t,r);sg=1.4826*np.median(np.abs(l-np.median(l)));l=np.clip(l,None,4*sg);Y=np.clip(y,-8,3);Y=Y-Y.mean();n=np.floor((t-t[0])/3.).astype(int)%2;S={}
    for m in M:
        if not .2<P*m<14: continue
        for p in {P*m,*peaks(t,Y,P*m,H=8,n=3)}:
            nb=int(np.clip(p*24*1.5,16,140));b=(((t-T0)/p)%1*nb).astype(int)%nb;e=0
            for h in(0,1): u=n==h;f=(np.bincount(b[u],l[u],nb)+l.mean())/(np.bincount(b[u],minlength=nb)+1);e+=((l[~u]-f[b[~u]])**2).sum()
            S[p]=e/sg**2
    lo=min(S.values());p=min(p for p in S if S[p]<lo+8);return i,P,p,{p:S[p]-lo for p in S}
