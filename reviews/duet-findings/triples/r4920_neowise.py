"""R4920's solution against NEOWISE's 3.4- and 4.6-micron exposures of 2014-2024, none of them fitted (r4920-neowise.csv, from infrared/neowise.py): the orbit and radii stay, only the three stars' shares of the light are fitted in each band, first to the pair's own eclipses and the light between them, and then to all.
The visit of 2017 February 2-3 (BTJD 787.4-788.1) falls on a crossing.  Run from the repository root:  python3 reviews/duet-findings/triples/r4920_neowise.py > reviews/duet-findings/triples/r4920-neowise-output.txt"""
import json,os,numpy as np,pandas as pd,r4920_photodyn as R;from scipy.optimize import least_squares
H=R.H;a=pd.read_csv(os.path.join(H,'r4920-neowise.csv'));x=np.array(json.load(open(R.JS))['x']);t=a.btjd.values;D=np.loadtxt(os.path.join(H,'r4920-draws.csv'),delimiter=',',skiprows=1) if os.path.exists(os.path.join(H,'r4920-draws.csv')) else []
def basis(x,t):   # light lost from each star, for unit shares
    B=[]
    for i in range(3): p=x.copy();p[17:19]=[(0,0),(1,0),(0,1)][i];B.append(1-R.flux(p,t,np.full(len(t),1e-4),f=10,b=R.TR-t.min()+5))
    return np.array(B)
C=(t>787.3)&(t<788.2);U=basis(x,t)
print('foretold middle of the crossing',R.iso(787.76),'UTC;',C.sum(),'exposures')
for b in('w1','w2'):
    m,s=a[b+'mpro'].values,a[b+'sigmpro'].values;g=np.isfinite(m)&np.isfinite(s);y=10**(-.4*(m-np.nanmedian(m)));e=np.hypot(y*s*.921,.01)
    def fit(k,U=U):
        f=lambda q:(y[k]-q[2]*(1-(1-q[0]-q[1])*U[0,k]-q[0]*U[1,k]-q[1]*U[2,k]))/e[k];q=least_squares(f,[.17,.65,1],bounds=([0.02,.3,.9],[.45,.95,1.1]),loss='soft_l1',f_scale=3);J=np.linalg.pinv(q.jac.T@q.jac);return q.x,J[1,1]**.5,(f(q.x)**2).sum()
    ch=lambda q,k,U=U:(((y-q[2]*(1-(1-q[0]-q[1])*U[0]-q[0]*U[1]-q[1]*U[2]))/e)[k]**2).sum()
    n=len(t);q0,s0,_=fit(g&~C);q,sq,_=fit(g);k=g&C;sh=[];TT=np.arange(-240,241,10)
    for d in TT: V=basis(x,t[C]-d/1440);W=U.copy();W[:,C]=V;sh.append(ch(q,k,W))
    i=int(np.argmin(sh));c=np.polyfit(TT[max(0,i-2):i+3],sh[max(0,i-2):i+3],2);d0=-c[1]/2/c[0]
    print(f'{b.upper()}: scatter of the quiet light {np.std(((y-1)/e)[g&(U.sum(0)==0)]):.2f} of the errors; third star gives {q0[1]:.2f} +- {s0:.2f} of the light from the pair\'s eclipses alone ({(g&~C&(U.sum(0)>0)).sum()} exposures inside them), {q[1]:.2f} +- {sq:.2f} with the crossing (TESS {x[18]:.2f}); the {k.sum()} exposures of the crossing: chi2 {ch(q0,k):.0f} with the shares of the pair\'s eclipses, {ch(q,k):.0f} with the shares fitted, {(((y-1)/e)[k]**2).sum():.0f} with no crossing; best moved by {d0:+.0f} +- {c[0]**-.5:.0f} min')
    if b=='w1':
        for j in np.flatnonzero(C): print('   BTJD %.4f  seen %.2f +- %.2f  foretold %.2f'%(t[j],y[j],e[j],q[2]*(1-(1-q[0]-q[1])*U[0,j]-q[0]*U[1,j]-q[1]*U[2,j])))
