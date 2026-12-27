"""TIC 85997715: the white dwarf 7.4 arcsec from a dwarf on a 21-d Gaia orbit.  Mass and temperature from its Gaia G, BP-RP, parallax and GALEX FUV (Montreal DA models).
Run from the repository root:  python3 reviews/duet-findings/ultraviolet/orbits_neighbour.py > reviews/duet-findings/ultraviolet/neighbour-output.txt"""
import os,sys,warnings;warnings.filterwarnings('ignore');H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H);import numpy as np,cooling
G,c,FUV,plx,eplx,E=16.731,-.167,16.026,6.736,.076,.01;R=[]
for m,t in cooling.tab(tuple(np.round(np.arange(.45,1.01,.05),2))).items():
    for T in np.arange(9000,35000,100):
        v={b:np.interp(T,t.Teff,t[b]) for b in('G3','G3_BP','G3_RP','FUV')};a=np.interp(T,t.Teff,t.Age)/1e6
        for dp in(-2,-1,0,1,2): mu=5*np.log10(1000/(plx+dp*eplx))-5;R.append((((v['G3']+mu+2.7*E-G)/.03)**2+((v['G3_BP']-v['G3_RP']+1.31*E-c)/.04)**2+((v['FUV']+mu+7.25*E-FUV)/.15)**2+dp**2,m,T,a))
R=np.array(R);w=np.exp(-.5*(R[:,0]-R[:,0].min()));w/=w.sum();b=R[R[:,0].argmin()];print('best chi2 %.1f: %.2f Msun, %.0f K, cooling %.0f Myr'%tuple(b))
for i,n in((1,'mass'),(2,'Teff'),(3,'cooling Myr')): m=(w*R[:,i]).sum();print(n,'%.3g +- %.2g'%(m,np.sqrt((w*(R[:,i]-m)**2).sum())))
print('projected separation %.0f au'%(7.40*1000/plx))
