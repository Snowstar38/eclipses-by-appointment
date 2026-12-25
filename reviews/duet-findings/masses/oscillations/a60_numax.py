"""A60 (TIC 142084127): is nu_max 126 uHz (here) or 67 (Beck et al. 2024)?  Fits each half of the sectors on its own at both, and runs the overtone comb around both.
Run from this folder:  python3 a60_numax.py > a60-numax-output.txt   (40 s)"""
import sys,os,numpy as np,osc,dnu
sys.path.insert(0,os.path.join(osc.D,'long-orbits'));import qlp
r=osc.stars('giants').loc[142084127].to_dict();mk=dnu.maskf(r);L=[]
for s,(t,f) in qlp.allsec(142084127).items():
    if s in(80,83,85): continue
    f=f/np.nanmedian(f);d=1800. if s<27 else 600.;i=np.floor((t-t[0])/(d/86400)+1e-6).astype(int);u=np.unique(i);n=np.bincount(i)[u]
    L.append((s,0,d,t[0]+(u+.5)*d/86400,np.bincount(i,f)[u]/n)) if s<27 else L.append((s,0,600.,t[0]+(u+.5)*600/86400,np.bincount(i,f)[u]/n))
print(len(L),'sectors',sorted(x[0] for x in L))
for nm,S in(('all',L),('odd sectors',L[::2]),('even sectors',L[1::2])):
    O=osc.spectra(S,mk);D,q=osc.scan(O);n0=min(osc.fit(O,x,False)[0] for x in osc.NU[::3]);o=[]
    for x in(67.,126.4):
        k=np.abs(osc.NU/x-1)<.12;j=np.flatnonzero(k)[np.argmax(D[k])];o.append('near %d: gain %.0f, hump %.2f+-%.2f of the expected power'%(x,D[j],q[j,1],q[j,2]))
    print(nm,'| best nu_max %.0f, gain %.0f |'%(osc.NU[np.argmax(D)],D.max()),' | '.join(o))
for x in(67.,126.4):
    d=dnu.dnu(L,mk,x);print('comb about %d uHz: dnu %.2f+-%.2f (expected %.2f), contrast %.2f, sig %.1f'%(x,d[0],d[1],d[7],d[3],d[4]))
