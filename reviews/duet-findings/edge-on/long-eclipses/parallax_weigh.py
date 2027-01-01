"""Rough weights for the five slow pairs measured in pairfit.py: the giant's size from its light and distance, over its size in separations, gives the orbit in kilometres and so the weight of both stars together."""
import pickle,numpy as np,pandas as pd
R=pickle.load(open('pairfit.pkl','rb'));n=pd.read_csv('long-nb.csv').set_index('row');rng=np.random.default_rng(3);h=18212.
for r,p,e,c2,k,_,_ in R:
    P,T0,ec,es,rs,kk,ci,l2,u1=p;f=1/(1-n.l3[r]);l2*=f;kk*=f**.5;r1=rs/(1+kk);O=[]
    for _ in range(4000):
        Ag=rng.uniform(0,.35);c=n.bp_rp[r]-Ag/2;T1=5040/(.5323+.4775*c-.0344*c*c)+rng.normal()*100;d=1000/(n.plx[r]+rng.normal()*.02+.03);MG=n.G[r]-5*np.log10(d/10)-Ag-2.5*np.log10(1-1.15*l2)
        t=T1-5772;bc=.06+6.731e-5*t-6.647e-8*t*t+2.859e-11*t**3-7.197e-15*t**4;L=10**(-.4*(MG+bc-4.74));R1=L**.5*(5772/T1)**2;a=R1/r1;M=a**3*4*np.pi**2/2942.2/P**2;J=l2/(1-l2)/kk**2;T2=h/np.log(1+(np.exp(h/T1)-1)/J);O.append((T1,R1,R1*kk,T2,M))
    m,s=np.median(O,0),np.std(O,0);print(r[1:],'G %.2f  %.0f pc  P %.4f e %.3f  T1 %.0f+-%.0f  R1 %.1f+-%.1f  R2 %.2f+-%.2f  T2 %.0f+-%.0f  M1+M2 %.1f+-%.1f'%(n.G[r],1000/n.plx[r],P,np.hypot(ec,es),m[0],s[0],m[1],s[1],m[2],s[2],m[3],s[3],m[4],s[4]))
