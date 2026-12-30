"""Is R5122's hidden pair (TIC 377128527, 0.8601481 d) a white dwarf behind a red dwarf?  The eclipse is folded from the full-frame cubes of sectors 45, 46 and 72: its length, how steep its walls are, and whether every second one differs.
python3 r5122.py  (1 min) -> r5122-output.txt, r5122.png"""
import os,sys;H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path[:0]=[H+'../compact',H+'../../edge-on/unseen'];import numpy as np,psf
from scipy.optimize import least_squares
P,T0=.8601481,2567.93788;O=[]
def say(x): print(x);O.append(x)
X,Y,N=[],[],[]
for s in(45,46,72):
    t,y=psf.star('377128527',s,149.0946,10.987,4 if s==72 else 10);n=np.round((t-T0)/P);x=(t-T0-n*P)*24
    for k in np.unique(n):           # a straight line through each turn's light beside the eclipse
        m=(n==k)&(abs(x)<4.2);o=m&(abs(x)>1.2)
        if (o&(x<0)).sum()<5 or (o&(x>0)).sum()<5 or (m&~o).sum()<4: continue
        c=np.polyfit(x[o],y[o],1);r=y[m]/np.polyval(c,x[m])-1
        if np.std(r[abs(x[m])>1.2])<.006: X.append(x[m]);Y.append(r);N.append(np.full(m.sum(),k))
X,Y,N=map(np.concatenate,(X,Y,N));s=1.4826*np.median(abs(Y[abs(X)>1.2]));k=abs(Y)<8*s;X,Y,N=X[k],Y[k],N[k];ex=np.where(N>800,.0556,.1667)
def f(p,x,ex):
    o=0
    for u in(-.4,-.2,0,.2,.4): o=o-p[0]*np.clip((p[1]/2-abs(x-p[2]+u*ex))/(p[3]*p[1]/2),0,1)/5
    return o+p[4]
def go(m,q=None): r=least_squares(lambda p:(f(p,X[m],ex[m])-Y[m])/s,[.0075,1.5,0,.7,0] if q is None else q,bounds=([0,.2,-.5,.02,-.01],[.05,3,.5,1,.01]));return r.x,np.sqrt(np.diag(np.linalg.pinv(r.jac.T@r.jac))),2*r.cost
a=np.ones(len(X),bool);p,e,c=go(a);say(f'{len(np.unique(N))} eclipses; depth {1e3*p[0]:.2f} +- {1e3*e[0]:.2f} ppt, first to last contact {p[1]:.2f} +- {e[1]:.2f} h, walls {p[3]:.2f} +- {e[3]:.2f} of the half length; chi2 {c:.0f} for {len(X)}')
fl=least_squares(lambda q:(f([q[0],q[1],q[2],.05,q[3]],X,ex)-Y)/s,[.006,1.1,0,0]);say(f'steep-walled, as a white dwarf\'s would be: length {fl.x[1]:.2f} h, chi2 worse by {2*fl.cost-c:.0f}')
D=[]
for j in(0,1): q,z,_=go(N%2==j,p);D.append((q[0],z[0]));say(f'every second eclipse, set {j}: {1e3*q[0]:.2f} +- {1e3*z[0]:.2f} ppt')
b=[(np.mean(Y[k]),np.std(Y[k])/k.sum()**.5) for h in(0,) for k in[abs(((X+0)))<0]] if 0 else None
a1=lambda M,P: ((M*(P/365.25)**2)**(1/3))*215.03
for nm,PP in(('0.860 d',P),('1.720 d',2*P)): A=a1(1.06,PP);say(f'if the pair takes {nm}: stars {A:.2f} R_sun apart, radii together at least {A*np.sin(np.pi*p[1]/24/PP):.2f} R_sun')
open(H+'r5122-output.txt','w').write('\n'.join(O)+'\n')
import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
fig,ax=plt.subplots(figsize=(7.6,3.8),facecolor='#fcfcfb');B=np.linspace(-3,3,61);i=np.digitize(X,B)
for j,cl,lb in((0,'#2a78d6','one set of eclipses'),(1,'#d1495b','every second one')):
    q=[(X[k].mean(),100+100*Y[k].mean(),100*s/k.sum()**.5) for v in range(1,61) for k in[(i==v)&(N%2==j)] if k.sum()>3];q=np.array(q).T;ax.errorbar(q[0],q[1],q[2],fmt='o',ms=4,color=cl,elinewidth=.8,label=lb)
g=np.linspace(-3,3,400);ax.plot(g,100+100*f(p,g,.1),color='#52514e',lw=1.2);ax.set_xlabel('hours from mid-eclipse');ax.set_ylabel('light (%)');ax.legend(frameon=False,fontsize=9);ax.set_facecolor('#fcfcfb');[ax.spines[k].set_visible(False) for k in('top','right')];fig.tight_layout();fig.savefig(H+'r5122.png',dpi=100)
