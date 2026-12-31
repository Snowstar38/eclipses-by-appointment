"""flatness.py's bell of leans by the third star's period (under 150, 150-300, 300-600, 600-1,000, over 1,000 d) with each assumption moved.  python3 flatness_checks.py -> flatness-checks-output.txt"""
import flatness as Z,numpy as np,pandas as pd
OUT=[]
def rep(nm,mode=''):
    R=Z.table(mode);PB=[0,150,300,600,1000,3000];b=np.digitize(Z.p.Pg,PB);o=[]
    for k in range(1,6):
        s=(b==k)&(Z.p.yr<1000).values;l,s1,a,c=Z.one(R,s);o.append(f'{s1:.2f} ({a:.2f}-{c:.2f})')
    s=f'{nm:42s}'+' | '.join(o);print(s,flush=True);OUT.append(s)
rep('as it stands')
Z.FULL=.425;rep('half of the changes missed / half false');Z.FULL=1.;rep('none missed');Z.FULL=.85
Z.DM=.12;rep('only deeper eclipses count (12%)');Z.DM=.01;rep('shallow ones too (1%)');Z.DM=.03
Z.CUT=.35;rep('changes over 35% only');Z.CUT=.27
rep('light third stars','light');rep('heavy third stars','heavy')
# the law that Gaia's sky tilts alone gave (../tilt_law.py): 78% of the triples in a half-normal of 11.5 deg x (P3/500 d)^0.74, the rest at random
R=Z.table();b=np.digitize(Z.p.Pg,[0,150,300,600,1000,3000]);fast=(Z.p.yr<1000).values;iso=Z.weights('iso',0);f=np.linspace(0,np.pi/2,20001);E=np.r_[0,np.sqrt(Z.LEAN[1:]*Z.LEAN[:-1]),90]
def halfn(s): c=np.cumsum(np.exp(-.5*(f/np.radians(s))**2));return np.diff(np.interp(np.radians(E),f,c/c[-1]))
for nm,A,x in(('sky-tilt law',11.5,.74),('the same, exponent 1.04',11.5,1.04),('half as wide',5.75,.74),('a quarter as wide',2.9,.74),('2.9 deg, exponent 1.5',2.9,1.5)):
    pc=np.zeros(len(Z.p));
    for i,P in enumerate(Z.p.Pg.values): w=.78*halfn(A*(P/500)**x)+.22*iso;pc[i]=Z.FULL*(w*R[i,:,1]).sum()/max((w*R[i,:,0]).sum(),1e-9)
    c=Z.p.ch.values;pc=np.clip(pc,.002,.99);s=f'{nm:42s}changes foretold '+' | '.join(f'{100*pc[(b==k)&fast].mean():.0f}% (seen {100*c[(b==k)&fast].mean():.0f})' for k in range(1,6))+f'; log L {np.where(c,np.log(pc),np.log(1-pc))[fast].sum():.0f}';print(s);OUT.append(s)
# the law's three numbers from the changing eclipses themselves
u=np.unique(np.r_[np.geomspace(.03,60,70)]);H_=np.array([halfn(v) for v in u]);D=Z.p.ch.values[fast];P3=Z.p.Pg.values[fast];A0=(H_[None]*R[fast][:,None,:,0]).sum(2);A1=(H_[None]*R[fast][:,None,:,1]).sum(2);I0,I1=(iso*R[fast][:,:,0]).sum(1),(iso*R[fast][:,:,1]).sum(1);n=np.arange(fast.sum());T=[]
for x in np.arange(0,4.01,.25):
    for A in np.geomspace(.3,30,31):
        w=np.log(np.clip(A*(P3/500)**x,.03,60)/.03)/np.log(60/.03)*69;j=np.clip(w.round().astype(int),0,69);a0,a1=A0[n,j],A1[n,j]
        for r in np.arange(0,.61,.05): pc=np.clip(Z.FULL*((1-r)*a1+r*I1)/np.maximum((1-r)*a0+r*I0,1e-9),.002,.99);T.append((np.where(D,np.log(pc),np.log(1-pc)).sum(),x,A,r))
T=np.array(T);t=T[T[:,0].argmax()];k=T[T[:,0]>t[0]-2];k3=T[T[:,1]==0];s=f'best law: {100*(1-t[3]):.0f}% in a half-normal of {t[2]:.1f} deg x (P3/500 d)^{t[1]:.2f} (within 2 in log L: {k[:,2].min():.1f}-{k[:,2].max():.1f} deg, exponent {k[:,1].min():.2f}-{k[:,1].max():.2f}, random share {k[:,3].min():.2f}-{k[:,3].max():.2f}), log L {t[0]:.1f}; one width for all periods {k3[:,0].max():.1f}';print(s);OUT.append(s)
open(Z.H+'flatness-checks-output.txt','w').write('\n'.join(OUT)+'\n')
