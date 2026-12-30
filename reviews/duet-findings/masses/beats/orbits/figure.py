"""orbits.png from light.npz, waves.csv and orbits.json.  python3 figure.py (1 min)"""
import json,run as R,fit as F,numpy as np,pandas as pd,matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
H=R.H;C=('#2a78d6','#eb6834','#1baf7a','#888888');O=json.load(open(H+'orbits.json'));fig,ax=plt.subplots(2,2,figsize=(13,9))
q=ax[0,0]
for t,c,lab in((29510249,C[0],'TIC 29510249, 59.7 d'),(378925584,C[1],'TIC 378925584, 145.9 d')):
    r=R.S.loc[t];E=R.light(t)[1]
    for k in np.unique(E[:,4]):
        x,f=E[E[:,4]==k][:,:2].T;d=(x-r['T']+r.P/2)%r.P-r.P/2
        if abs(d).max()<4: o=abs(d)>1.45;f=f/np.polyval(np.polyfit(d[o],f[o],1),d);q.plot(d,100*f-(0 if t==29510249 else 0),'.',ms=3,color=c,label=lab);lab=None
q.set_xlabel('days from the middle of the eclipse');q.set_ylabel('light (%)');q.set_title('The giant covers the vibrating star',fontsize=11);q.legend(frameon=False,fontsize=9)
q=ax[0,1]
for t,c,lab in((29510249,C[0],'TIC 29510249'),(378925584,C[1],'TIC 378925584')):
    r=R.S.loc[t];D,E=R.light(t);cl=F.Clock(D);cl.F=np.array([v[0] for v in O[str(t)]['waves']]);cl.a=O[str(t)]['a'];z=F.far(cl.t,r.P,r['T'],r.ecosw,r.esinw);cl.solve(z,1,hold=True);A=np.linspace(-1.2*cl.a,2.2*cl.a,15);q.plot(A,[cl.worse(z,v) for v in A],'o-',ms=4,color=c,label=lab)
q.axvline(0,color=C[3],lw=1);q.axvline(-107.4,color=C[0],lw=1,ls='--');q.text(-100,1080,"Gaia's velocities:\nthe giant's own side",fontsize=9,color=C[0]);q.set_xlabel('swing of the beats, light seconds');q.set_ylabel('misfit (chi2 above the best)');q.set_title('The beats swing on the hidden star\'s side',fontsize=11);q.legend(frameon=False,fontsize=9)
q=ax[1,0];t=339670265;r=R.S.loc[t];D,_=R.light(t);a,ec,es,T,P=O[str(t)]['orbit'];cl=F.Clock(D);cl.F=np.array([v[0] for v in O[str(t)]['waves']]);cl.a=a;z=F.far(cl.t,P,T,ec,es);cl.solve(z,2,hold=True);n=len(cl.F);Cc,S,u=cl.cols(z);d=-((2*np.pi*(cl.p[n:]*Cc-cl.p[:n]*S))@cl.F)/86400;ph=((cl.t-T)/P)%1;b=np.linspace(0,1,21);X,Y,E=[],[],[]
for l,h in zip(b[:-1],b[1:]):
    k=(ph>=l)&(ph<h);dd=(d[k]**2).sum();X.append((l+h)/2);Y.append((d[k]*cl.r[k]).sum()/dd+(a*z[k]*d[k]**2).sum()/dd);E.append(cl.unit/np.sqrt(dd))
g=np.linspace(0,1,300);q.errorbar(np.r_[X,np.array(X)+1],np.r_[Y,Y],np.r_[E,E],fmt='o',ms=4,color=C[0],label='beats, 43 sectors');q.plot(np.r_[g,g+1],np.tile(a*F.far(T+g*P,P,T,ec,es),2),color=C[1],lw=1.4,label=f'orbit from the beats, e {np.hypot(ec,es):.2f}');q.set_xlabel('orbits of 102.5 d, counted from the eclipse');q.set_ylabel('beats late by (s)');q.set_title('R4599: the whole orbit from the beats',fontsize=11);q.legend(frameon=False,fontsize=9)
q=ax[1,1];w=pd.read_csv(H+'waves.csv');w=w[(w.swing_err<.45*w.half_width_3suns)&w.off_px.notna()];y=np.hypot(w.swing_cos,w.swing_sin)/w.half_width_3suns;on=w.off_px<.5
for k,c,lab in((on,C[0],'vibrations on the eclipsing star'),(~on,C[1],"a neighbour's vibrations")): q.errorbar(w.off_px[k],y[k],(w.swing_err/w.half_width_3suns)[k],fmt='o',ms=5,color=c,label=lab)
q.axhline(0,color=C[3],lw=1);q.set_xlabel('where the vibrations come from: pixels from the star');q.set_ylabel('swing, in half-widths of a 3-sun pair');q.set_title('Stars that do not swing are neighbours',fontsize=11);q.legend(frameon=False,fontsize=9)
for q in ax.ravel(): q.spines[['top','right']].set_visible(False)
plt.tight_layout();plt.savefig(H+'orbits.png',dpi=90)
