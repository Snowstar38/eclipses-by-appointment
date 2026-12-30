"""R2958: the eclipse clock on Gaia DR4's 1,451-d orbit.  First light travel and the third star's pull with free sizes; then both tied to one third mass, Gaia's orbit moving within its errors, for either way round.
python3 clock.py -> clock-output.txt"""
import os,sys,numpy as np,pandas as pd;H=os.path.dirname(os.path.abspath(__file__))+'/'
from scipy.optimize import least_squares
e=pd.read_csv(H+'events.csv');e=e[e.et<.002];e['et']=np.hypot(e.et,8/86400)
sys.path.insert(0,H+'../../masses/beats/orbits');import fit as F
PO,ee,w,tp=1450.7442,.45033,np.radians(38.325),261.9546
def nuM(t,PO=PO,ee=ee,tp=tp):
    M=2*np.pi*(t-tp)/PO;E=M+ee*np.sin(M)
    for _ in range(60): E=E-(E-ee*np.sin(E)-M)/(1-ee*np.cos(E))
    nu=2*np.arctan2(np.sqrt(1+ee)*np.sin(E/2),np.sqrt(1-ee)*np.cos(E/2));return nu,E,(M+np.pi)%(2*np.pi)-np.pi
t=e.t.values;n=e.k.values+.5*e.j.values
def design(PO=PO,ee=ee,w=w,tp=tp):
    nu,E,M=nuM(t,PO,ee,tp);z=(1-ee*ee)/(1+ee*np.cos(nu))*np.sin(nu+w);S=np.angle(np.exp(1j*(nu-M)))+ee*np.sin(nu);return z,S
def lin(cols):
    A=np.c_[(np.ones(len(t)),n,e.j.values)+tuple(cols)];W=1/e.et.values;x,*_=np.linalg.lstsq(A*W[:,None],t*W,rcond=None);r=(t-A@x)*W;return x,(r@r),np.sqrt(np.diag(np.linalg.inv((A*W[:,None]).T@(A*W[:,None])))),(t-A@x)*1440
L=[]
def print(*a): v=' '.join(map(str,a));sys.stdout.write(v+'\n');L.append(v)
z,S=design()
for nm,c in(('line',[]),('light travel on DR4',[z]),('pull',[S]),('both',[z,S])): x,c2,er,r=lin(c);print(nm,'chi2 %.0f for %d'%(c2,len(t)-3-len(c)),'P',round(x[1],7),'amps (min)',np.round(x[3:]*1440,2),np.round(er[3:]*1440,2));print('   residual by sector',pd.Series(r).groupby(e.s.values).mean().round(2).to_dict())
print(e.groupby(['s','j'])[['h','d','ed','et']].mean().round(4).to_string())
j=e.j.values;C=499.005/86400
def model(p):
    PO,ee,w,tp,m3,mb=p;M=mb+m3;a=(M*(PO/365.25)**2)**(1/3);z,S=design(PO,ee,w,tp);d=a*m3/M*C*.99*z+(1/2/np.pi)*m3/M*6.98394**2/PO*(1-ee**2)**-1.5*S;return d
def res(p,full=False):
    d=model(p);A=np.c_[np.ones(len(t)),n,j];W=1/e.et.values;y=t-d;x,*_=np.linalg.lstsq(A*W[:,None],y*W,rcond=None);r=(y-A@x)*W
    if full: return x,r,d
    PO,ee,w,tp,m3,mb=p;return np.r_[r,(PO-1450.7)/28.5,(ee-.4503)/.102,(np.angle(np.exp(1j*(w-W0))))/np.radians(11.4),(tp-261.95)/47.4,(mb-2.01)/.10]
for flip in(0,180):
    W0=np.radians(38.325+flip);B=None
    for m in(.4,.9,1.3):
        for de in(-.1,0,.1):
            for dw in(-.2,0,.2):
                z=least_squares(res,[1450.7,.45+de,W0+dw,262,m,2.01],bounds=([1200,0,-1,-100,.02,1.2],[1700,.9,7,600,4,2.8]),x_scale=[20,.05,.1,30,.2,.05]);B=z if B is None or z.cost<B.cost else B
    r=res(B.x);nd=len(t);inf=max(1,(r[:nd]**2).sum()/(nd-8));J=B.jac.copy();J[:nd]/=np.sqrt(inf);s=np.sqrt(np.diag(np.linalg.pinv(J.T@J)));p=B.x;M=p[4]+p[5];a=(M*(p[0]/365.25)**2)**(1/3);x,rr,d=res(p,True)
    print(f'omega branch +{flip}: chi2 times {(r[:nd]**2).sum():.0f} ({nd}), priors {(r[nd:]**2).sum():.1f}',[f'{u} {v:.3f}+-{q:.3f}' for u,v,q in zip(('P','e','w','tp','m3','mb'),np.r_[p[:2],np.degrees(p[2]),p[3:]],np.r_[s[:2],np.degrees(s[2]),s[3:]])],f'P1 {x[1]:.7f} second at {0.5+x[2]/x[1]:.6f}; pair swings {a*p[4]/M:.3f} au; residuals by sector (s)',(pd.Series(rr*e.et.values*86400).groupby(e.s.values).mean().round(1)).to_dict())
    f3=p[4]/M
    for b in(.30,.35,.40): print(f'   third star {b} of the light: middle of the light moves by {a*(f3-b):+.3f} au (DR4 0.147, no sign)')

# foretold for TESS's sector 112 and later in 2027: the better branch, its errors, and a steady clock through sectors 8-99
W0=np.radians(38.325);z=least_squares(res,[1560,.38,W0+.1,165,.88,2.01],bounds=([1200,0,-1,-100,.02,1.2],[1900,.9,7,600,4,2.8]),x_scale=[20,.05,.1,30,.2,.05]);V=np.linalg.pinv(z.jac.T@z.jac);rg=np.random.default_rng(2);X=[z.x]+list(rg.multivariate_normal(z.x,V,400));tt,nn=t.copy(),n.copy();K=np.array([410,411,412,413,414,436,462]);N=np.r_[K,K+.5];Y=[]
for p in X:
    if not(0<p[1]<.9): continue
    x,_,_=res(p,True);T=x[0]+x[1]*N+x[2]*(N%1>0);t=T;Y.append(T+model(p));t=tt
Y=np.array(Y);A=np.c_[np.ones(len(t)),n,j];x=np.linalg.lstsq(A/e.et.values[:,None],t/e.et.values,rcond=None)[0]
for i in np.argsort(N): print(f"{'first' if N[i]%1==0 else 'second'} eclipse BTJD {Y[0][i]:.4f} +- {1440*Y[1:,i].std():.1f} min; the steady clock has it {1440*(x[0]+x[1]*N[i]+x[2]*(N[i]%1>0)-Y[0][i]):+.1f} min away")
open(H+'clock-output.txt','w').write('\n'.join(L)+'\n')
